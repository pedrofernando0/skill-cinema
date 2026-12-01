#!/usr/bin/env python3
"""Sequential episode queue, integrity validator, and live playlist feeder for qBittorrent.

Usage:
    qbit-fila.py <name_regex> [--pasta-destino <dir>] [--api <url>] [--sock /tmp/mpv-cinema.sock]

Requires qBittorrent WebUI active on 127.0.0.1:8080 with
"Bypass authentication for clients on localhost" enabled.
"""

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_BASE = "http://127.0.0.1:8080/api/v2"
EP_RE = re.compile(r"[Ss](\d+)[Ee](\d+)|(?<![A-Za-z0-9])[Ee](\d{2,3})(?![A-Za-z0-9])")
VIDEO_EXTS = (".mkv", ".mp4", ".avi", ".mov", ".ts", ".m4v")
POLL_SEC = 5
STALL_STAGES = [45, 90, 150, 210]  # seconds without byte progress before retry 1, 2, 3, and fail
SCRIPTS_DIR = Path(__file__).resolve().parent


def api_get(base, path):
    with urllib.request.urlopen(f"{base}/{path}", timeout=10) as resp:
        return json.loads(resp.read())


def api_post(base, path, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(f"{base}/{path}", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status


def parse_sort_key(name):
    m = EP_RE.search(name)
    if not m:
        return (9999, 9999, name.lower())
    if m.group(1) is not None:
        return (int(m.group(1)), int(m.group(2)), name.lower())
    return (1, int(m.group(3)), name.lower())


def format_label(key, name):
    if key[0] == 9999:
        return name[:40]
    return f"S{key[0]:02d}E{key[1]:02d}"


def normalize_filename(filename):
    p = Path(filename)
    stem = p.stem.replace(".", " ")
    stem = re.sub(r"\s+", " ", stem).strip()
    return f"{stem}{p.suffix}"


def find_video_file(content_path):
    if not content_path or not os.path.exists(content_path):
        return None
    if os.path.isfile(content_path):
        return content_path if content_path.lower().endswith(VIDEO_EXTS) else None
    candidates = []
    for root, _, files in os.walk(content_path):
        for f in files:
            if f.lower().endswith(VIDEO_EXTS) and "sample" not in f.lower():
                full = os.path.join(root, f)
                candidates.append((os.path.getsize(full), full))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0][1]


def verify_media(torrent, full_audio_decode=False):
    video = find_video_file(torrent.get("content_path", ""))
    if not video:
        return False, None, f"no video file found at {torrent.get('content_path')}"
    try:
        out = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration,size",
                "-show_entries",
                "stream=codec_type,codec_name",
                "-of",
                "json",
                video,
            ],
            text=True,
            timeout=20,
        )
        info = json.loads(out)
    except Exception as exc:
        return False, video, f"ffprobe failed on {video}: {exc}"

    streams = info.get("streams", [])
    has_video = any(s.get("codec_type") == "video" for s in streams)
    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    try:
        duration = float(info.get("format", {}).get("duration", 0) or 0)
    except (TypeError, ValueError):
        duration = 0.0

    if not has_video or not has_audio or duration < 600:
        return (
            False,
            video,
            f"invalid media in {video}: has_video={has_video}, has_audio={has_audio}, duration={duration:.1f}s",
        )

    if full_audio_decode:
        dec = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", video, "-map", "0:a:0", "-f", "null", "-"],
            capture_output=True,
            text=True,
        )
        if dec.returncode != 0 or dec.stderr.strip():
            return False, video, f"audio decode failed on {video}: {dec.stderr.strip()[:200]}"

    return True, video, f"ok ({duration/60:.1f}m, {os.path.basename(video)})"


def mpv_append_if_needed(sock_path, dst_path):
    if not sock_path or not os.path.exists(sock_path):
        return
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(2)
            s.connect(sock_path)
            s.sendall(b'{"command":["get_property","playlist"]}\n')
            data = b""
            while not data.endswith(b"\n"):
                chunk = s.recv(4096)
                if not chunk:
                    break
                data += chunk
        playlist = json.loads(data.decode("utf-8", "ignore")).get("data") or []
        if any(item.get("filename") == str(dst_path) for item in playlist):
            return
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(2)
            s.connect(sock_path)
            cmd = json.dumps({"command": ["loadfile", str(dst_path), "append"]}) + "\n"
            s.sendall(cmd.encode())
        print(f"[mpv] Appended {dst_path.name} to active playlist", flush=True)
    except Exception as exc:
        print(f"[warn] Could not append to mpv socket: {exc}", flush=True)


def run_folder_pipeline(dest_dir, dst_video, sock_path):
    sync_script = SCRIPTS_DIR / "sincroniza-legendas.py"
    vinhetas_script = SCRIPTS_DIR / "vinhetas.py"
    recap_script = SCRIPTS_DIR / "recap.py"
    if sync_script.exists():
        subprocess.run(["python3", str(sync_script), str(dst_video)], check=False)
    if vinhetas_script.exists():
        subprocess.run(["python3", str(vinhetas_script), str(dest_dir)], check=False)
    if recap_script.exists():
        subprocess.run(["python3", str(recap_script), str(dest_dir), "1"], check=False)
    mpv_append_if_needed(sock_path, dst_video)


def ensure_sequential_flags(base, torrents):
    need_seq = [t["hash"] for _, t in torrents if not t.get("seq_dl") and t["progress"] < 1.0]
    need_fl = [t["hash"] for _, t in torrents if not t.get("f_l_piece_prio") and t["progress"] < 1.0]
    if need_seq:
        api_post(base, "torrents/toggleSequentialDownload", {"hashes": "|".join(need_seq)})
    if need_fl:
        api_post(base, "torrents/toggleFirstLastPiecePrio", {"hashes": "|".join(need_fl)})


def main():
    parser = argparse.ArgumentParser(description="Sequential qBittorrent episode queue monitor")
    parser.add_argument("pattern", help="Regex matching torrent names (case-insensitive)")
    parser.add_argument("--pasta-destino", help="Optional folder to hardlink verified completed videos into")
    parser.add_argument("--api", default=DEFAULT_BASE, help="qBittorrent WebUI API v2 base URL")
    parser.add_argument("--sock", default="/tmp/mpv-cinema.sock", help="mpv IPC socket for live append")
    args = parser.parse_args()

    name_re = re.compile(args.pattern, re.IGNORECASE)
    dest_dir = Path(args.pasta_destino) if args.pasta_destino else None
    if dest_dir:
        dest_dir.mkdir(parents=True, exist_ok=True)

    print(f"[start] Queue monitor active for pattern={args.pattern!r}", flush=True)
    verified = {}
    current_hash = None
    last_completed = -1
    last_progress_ts = time.monotonic()
    retry_stage = 0
    error_retries = 0
    last_log_ts = 0.0
    conn_failures = 0

    while True:
        try:
            all_t = api_get(args.api, "torrents/info")
            conn_failures = 0
        except Exception as exc:
            conn_failures += 1
            print(f"[warn] qBittorrent API error ({conn_failures}): {exc}", flush=True)
            if conn_failures >= 6:
                print("[ALERT] Lost connection to qBittorrent WebUI API.", flush=True)
                sys.exit(2)
            time.sleep(POLL_SEC)
            continue

        matched = [(parse_sort_key(t["name"]), t) for t in all_t if name_re.search(t["name"])]
        matched.sort(key=lambda x: x[0])

        if not matched:
            print(f"[ALERT] No torrents matching {args.pattern!r} found in qBittorrent.", flush=True)
            sys.exit(2)

        ensure_sequential_flags(args.api, matched)

        for key, t in matched:
            h = t["hash"]
            if t["progress"] >= 1.0 and t["state"] not in ("checkingDL", "checkingResumeData") and h not in verified:
                ok, video, msg = verify_media(t, full_audio_decode=bool(dest_dir))
                verified[h] = (ok, msg)
                label = format_label(key, t["name"])
                print(f"[verify] {label}: {msg}", flush=True)
                if not ok:
                    print(f"[ALERT] {label} completed but media check failed: {msg}", flush=True)
                    sys.exit(3)
                if dest_dir and video:
                    dst = dest_dir / normalize_filename(os.path.basename(video))
                    if not dst.exists():
                        os.link(video, dst)
                        print(f"[link] {label} -> {dst}", flush=True)
                    run_folder_pipeline(dest_dir, dst, args.sock)

        incomplete = [(key, t) for key, t in matched if t["progress"] < 1.0]
        if not incomplete:
            print("[done] All matching episodes completed and verified:", flush=True)
            for key, t in matched:
                label = format_label(key, t["name"])
                _, msg = verified.get(t["hash"], (True, "ok"))
                print(f"  - {label}: {t['size']/1024**3:.2f} GiB | {msg}", flush=True)
            sys.exit(0)

        target_key, target = incomplete[0]
        target_label = format_label(target_key, target["name"])
        th = target["hash"]

        to_pause = [t["hash"] for _, t in incomplete[1:] if t["state"] not in ("pausedDL", "stoppedDL")]
        if to_pause:
            api_post(args.api, "torrents/pause", {"hashes": "|".join(to_pause)})
            print(f"[queue] Paused {len(to_pause)} later item(s); active={target_label}", flush=True)

        if target["state"] in ("pausedDL", "stoppedDL"):
            api_post(args.api, "torrents/resume", {"hashes": th})
            print(f"[queue] Resumed {target_label} ({target['progress']*100:.1f}%)", flush=True)
            last_progress_ts = time.monotonic()
            retry_stage = 0

        now = time.monotonic()
        if th != current_hash:
            current_hash = th
            last_completed = target["completed"]
            last_progress_ts = now
            retry_stage = 0
            error_retries = 0
            print(
                f"[active] {target_label}: {target['progress']*100:.1f}% | "
                f"state={target['state']} | seeds={target['num_seeds']}/{target['num_complete']} | "
                f"avail={target.get('availability', -1):.2f} | {target['name']}",
                flush=True,
            )

        if target["state"] in ("error", "missingFiles"):
            error_retries += 1
            print(f"[warn] {target_label} in state={target['state']} (attempt {error_retries})", flush=True)
            if error_retries >= 3:
                print(
                    f"[ALERT] {target_label} stuck in state={target['state']} after {error_retries} attempts: "
                    f"{target['name']} (hash={th})",
                    flush=True,
                )
                sys.exit(2)
            api_post(args.api, "torrents/resume", {"hashes": th})
            api_post(args.api, "torrents/reannounce", {"hashes": th})
            time.sleep(15)
            continue
        else:
            error_retries = 0

        if target["completed"] > last_completed or target["state"] in ("checkingDL", "checkingResumeData", "allocating"):
            last_completed = max(last_completed, target["completed"])
            last_progress_ts = now
            retry_stage = 0
        else:
            stalled_for = now - last_progress_ts
            if retry_stage < len(STALL_STAGES) and stalled_for >= STALL_STAGES[retry_stage]:
                if retry_stage == 0:
                    print(f"[retry 1/3] {target_label} stalled {stalled_for:.0f}s, reannouncing...", flush=True)
                    api_post(args.api, "torrents/reannounce", {"hashes": th})
                    retry_stage = 1
                elif retry_stage in (1, 2):
                    attempt_num = retry_stage + 1
                    print(
                        f"[retry {attempt_num}/3] {target_label} still stalled {stalled_for:.0f}s "
                        f"(state={target['state']}, seeds={target['num_seeds']}), bouncing pause/resume + reannounce...",
                        flush=True,
                    )
                    api_post(args.api, "torrents/pause", {"hashes": th})
                    time.sleep(3)
                    api_post(args.api, "torrents/resume", {"hashes": th})
                    api_post(args.api, "torrents/reannounce", {"hashes": th})
                    retry_stage += 1
                else:
                    print(
                        f"[ALERT] {target_label} stalled for {stalled_for:.0f}s after 3 retry attempts.\n"
                        f"  Name: {target['name']}\n"
                        f"  Hash: {th}\n"
                        f"  Progress: {target['progress']*100:.1f}%\n"
                        f"  State: {target['state']}\n"
                        f"  Seeds: {target['num_seeds']} (swarm {target['num_complete']})\n"
                        f"  Availability: {target.get('availability', -1):.3f}",
                        flush=True,
                    )
                    sys.exit(2)

        if now - last_log_ts >= 30:
            last_log_ts = now
            print(
                f"[status] {target_label}: {target['progress']*100:.1f}% | "
                f"{target['dlspeed']/1024/1024:.2f} MB/s | eta={target['eta']}s | "
                f"seeds={target['num_seeds']} | seq={target['seq_dl']}",
                flush=True,
            )

        time.sleep(POLL_SEC)


if __name__ == "__main__":
    main()
