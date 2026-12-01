#!/usr/bin/env python3
"""Automatically delete watched episodes from qBittorrent and disk once the
player crosses 10 minutes (600 s) into the following episode.

Usage:
    limpa-assistidos.py [--sock /tmp/mpv-cinema.sock] [--api http://127.0.0.1:8080/api/v2] [--min-sec 600]
"""

import argparse
import json
import os
import re
import shutil
import socket
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

EP_RE = re.compile(r"[Ss](\d+)[Ee](\d+)|(?<![A-Za-z0-9])[Ee](\d{2,3})(?![A-Za-z0-9])")
VIDEO_EXTS = (".mkv", ".mp4", ".avi", ".mov", ".ts", ".m4v", ".webm")


def mpv_get(sock_path, prop):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(2)
            s.connect(sock_path)
            s.sendall((json.dumps({"command": ["get_property", prop]}) + "\n").encode())
            data = b""
            while not data.endswith(b"\n"):
                chunk = s.recv(4096)
                if not chunk:
                    break
                data += chunk
        resp = json.loads(data.decode("utf-8", "ignore"))
        return resp.get("data") if resp.get("error") == "success" else None
    except Exception:
        return None


def mpv_cmd(sock_path, cmd_list):
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
            s.settimeout(2)
            s.connect(sock_path)
            s.sendall((json.dumps({"command": cmd_list}) + "\n").encode())
            return True
    except Exception:
        return False


def parse_ep(name):
    m = EP_RE.search(name)
    if not m:
        return None
    if m.group(1) is not None:
        return (int(m.group(1)), int(m.group(2)))
    return (1, int(m.group(3)))


def format_ep(ep_tuple):
    return f"S{ep_tuple[0]:02d}E{ep_tuple[1]:02d}"


def qbit_get(api, path):
    with urllib.request.urlopen(f"{api}/{path}", timeout=10) as r:
        return json.loads(r.read())


def qbit_post(api, path, data):
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(f"{api}/{path}", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.status


def find_matching_single_torrents(api, video_path, ep_tuple, target_ino):
    """Return hashes of single-episode torrents matching video_path (by inode or SxxEyy)."""
    try:
        torrents = qbit_get(api, "torrents/info")
    except Exception as exc:
        print(f"[warn] Could not query qBittorrent API: {exc}", flush=True)
        return []

    series_words = re.split(r"[\W_]+", video_path.name.lower())
    series_prefix = series_words[0] if series_words else ""
    matched_hashes = []

    for t in torrents:
        cp = Path(t.get("content_path", ""))
        t_ep = parse_ep(t.get("name", ""))
        inode_match = False
        if cp.exists() and target_ino is not None:
            if cp.is_file():
                try:
                    inode_match = cp.stat().st_ino == target_ino
                except OSError:
                    pass
            elif cp.is_dir() and t_ep is not None:
                for sub in cp.rglob("*"):
                    if sub.is_file():
                        try:
                            if sub.stat().st_ino == target_ino:
                                inode_match = True
                                break
                        except OSError:
                            pass
        if inode_match:
            matched_hashes.append(t["hash"])
            continue
        if t_ep == ep_tuple and series_prefix and series_prefix in t.get("name", "").lower():
            matched_hashes.append(t["hash"])

    return matched_hashes


def unlink_remaining_hardlinks(parent_downloads, folder, target_ino):
    """If the original hardlink in ~/Downloads still exists (e.g. torrent was already removed), unlink it."""
    if target_ino is None or not parent_downloads.is_dir():
        return
    for entry in list(parent_downloads.iterdir()):
        if entry == folder:
            continue
        if entry.is_file():
            try:
                if entry.stat().st_ino == target_ino:
                    entry.unlink()
                    print(f"[clean] Removed original hardlink: {entry}", flush=True)
            except OSError:
                pass
        elif entry.is_dir():
            for sub in list(entry.iterdir()):
                if sub.is_file():
                    try:
                        if sub.stat().st_ino == target_ino:
                            sub.unlink()
                            print(f"[clean] Removed original hardlink in subdir: {sub}", flush=True)
                            # If subdir has no remaining video files, remove it
                            rem_videos = [x for x in entry.rglob("*") if x.is_file() and x.suffix.lower() in VIDEO_EXTS]
                            if not rem_videos:
                                shutil.rmtree(entry, ignore_errors=True)
                    except OSError:
                        pass


def clean_episode(api, sock_path, folder, video_path, ep_tuple):
    label = format_ep(ep_tuple)
    print(f"[clean] Removing watched episode {label}: {video_path.name}", flush=True)

    target_ino = None
    try:
        target_ino = video_path.stat().st_ino
    except OSError:
        pass

    # 1. Delete matching single-episode torrent(s) + files in qBittorrent
    hashes = find_matching_single_torrents(api, video_path, ep_tuple, target_ino)
    if hashes:
        try:
            qbit_post(api, "torrents/delete", {"hashes": "|".join(hashes), "deleteFiles": "true"})
            print(f"[clean] Deleted torrent(s) in qBittorrent for {label}: {hashes}", flush=True)
            time.sleep(1.0)
        except Exception as exc:
            print(f"[warn] Failed to delete torrent in qBittorrent for {label}: {exc}", flush=True)

    # 2. Remove video file and sidecar subtitles in season folder
    stem = video_path.stem
    for f in list(folder.iterdir()):
        if f == video_path or (f.name.startswith(stem) and f.suffix.lower() in (".srt", ".ass", ".vtt", ".sub")):
            try:
                f.unlink()
                print(f"[clean] Removed file: {f}", flush=True)
            except OSError as exc:
                print(f"[warn] Could not unlink {f}: {exc}", flush=True)

    # 3. Guarantee original hardlink in parent ~/Downloads is also gone
    unlink_remaining_hardlinks(folder.parent, folder, target_ino)

    # 4. Update .vinhetas.json
    vjson = folder / ".vinhetas.json"
    if vjson.exists():
        try:
            data = json.loads(vjson.read_text())
            if label in data:
                data.pop(label, None)
                vjson.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
                print(f"[clean] Removed {label} from {vjson}", flush=True)
        except Exception as exc:
            print(f"[warn] Could not update {vjson}: {exc}", flush=True)

    # 5. Remove from mpv playlist if before current playlist-pos
    playlist = mpv_get(sock_path, "playlist") or []
    cur_pos = mpv_get(sock_path, "playlist-pos")
    if isinstance(cur_pos, int):
        for idx, item in enumerate(playlist):
            if idx < cur_pos and item.get("filename") == str(video_path):
                mpv_cmd(sock_path, ["playlist-remove", str(idx)])
                print(f"[clean] Removed playlist index {idx} from mpv", flush=True)
                break


def main():
    parser = argparse.ArgumentParser(description="Delete watched episodes after 10 min into the next episode")
    parser.add_argument("--sock", default="/tmp/mpv-cinema.sock")
    parser.add_argument("--api", default="http://127.0.0.1:8080/api/v2")
    parser.add_argument("--min-sec", type=float, default=600.0)
    args = parser.parse_args()

    print(f"[start] Watching {args.sock} (threshold={args.min_sec:.0f}s into next episode)", flush=True)
    idle_misses = 0

    while True:
        if not os.path.exists(args.sock):
            idle_misses += 1
            if idle_misses > 60:
                print("[stop] mpv socket gone for >10 min, exiting.", flush=True)
                sys.exit(0)
            time.sleep(10)
            continue

        path_str = mpv_get(args.sock, "path")
        pos = mpv_get(args.sock, "time-pos")
        if not path_str or pos is None:
            idle_misses += 1
            time.sleep(10)
            continue

        idle_misses = 0
        cur_path = Path(path_str)
        cur_ep = parse_ep(cur_path.name)
        if not cur_ep or float(pos) < args.min_sec:
            time.sleep(10)
            continue

        folder = cur_path.parent
        if not folder.is_dir():
            time.sleep(10)
            continue

        for candidate in sorted(folder.iterdir()):
            if not candidate.is_file() or candidate.suffix.lower() not in VIDEO_EXTS:
                continue
            cand_ep = parse_ep(candidate.name)
            if cand_ep and cand_ep[0] == cur_ep[0] and cand_ep[1] < cur_ep[1]:
                clean_episode(args.api, args.sock, folder, candidate, cand_ep)

        time.sleep(10)


if __name__ == "__main__":
    main()
