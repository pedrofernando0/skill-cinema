#!/usr/bin/env python3
"""Ensure UTF-8 .pt-BR.srt subtitles for a media file or season folder and
align them to 0.000 s median offset against embedded English subrip (or via
audio VAD when no embedded subrip exists).

Usage:
    sincroniza-legendas.py <mkv_or_folder>
"""
import bisect
import json
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

TS_RE = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
VIDEO_EXTS = (".mkv", ".mp4", ".m4v", ".avi", ".mov")


def parse_times(txt):
    out = []
    for m in TS_RE.finditer(txt):
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        out.append((s, e))
    return out


def fmt_ts(sec):
    sec = max(0.0, sec)
    ms = int(round(sec * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def get_subtitle_streams(mkv):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "s",
         "-show_entries", "stream=index,codec_name:stream_tags=language,title",
         "-of", "json", str(mkv)],
        text=True,
    )
    return json.loads(out).get("streams", [])


def extract_embedded_ptbr_if_missing(mkv, pt_path, streams):
    if pt_path.exists():
        # Ensure UTF-8 encoding
        enc = subprocess.check_output(["file", "-bi", str(pt_path)], text=True).lower()
        if "utf-8" not in enc and "us-ascii" not in enc:
            raw = pt_path.read_bytes()
            pt_path.write_text(raw.decode("cp1252", errors="ignore"), encoding="utf-8")
        return True

    candidates = []
    for st in streams:
        if st.get("codec_name") != "subrip":
            continue
        tags = st.get("tags", {})
        lang = tags.get("language", "").lower()
        title = tags.get("title", "").lower()
        if lang in ("por", "pt", "pt-br") and "forced" not in title:
            score = 2 if ("brazil" in title or "br" in title or lang == "pt-br") else 1
            candidates.append((score, st["index"]))
    if not candidates:
        return False

    def extract(i):
        return subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(mkv), "-map", f"0:{i}", "-f", "srt", "-"],
            text=True,
        )

    # Untitled por tracks (streaming releases often ship pt-BR and pt-PT both as "por"): break ties by vocabulary.
    pt_pt = re.compile(r"\b(estás|estou a|connosco|facto|equipa|ámen|fixe|miúd\w*|rapariga\w*|casa de banho|telemóvel|fufa\w*)\b", re.I)
    br = re.compile(r"\b(você\w*|cara|legal|garot\w*|banheiro|celular|ônibus)\b", re.I)
    texts = {i: extract(i) for _, i in candidates}
    candidates.sort(key=lambda c: (c[0], len(br.findall(texts[c[1]])) - len(pt_pt.findall(texts[c[1]]))), reverse=True)
    srt = texts[candidates[0][1]]
    if srt.count("-->") < 50:
        return False
    pt_path.write_text(srt, encoding="utf-8")
    return True


def extract_reference_en_subrip(mkv, streams):
    for st in streams:
        if st.get("codec_name") != "subrip":
            continue
        tags = st.get("tags", {})
        lang = tags.get("language", "").lower()
        title = tags.get("title", "").lower()
        if lang in ("eng", "en") and "forced" not in title and "sdh" not in title:
            return subprocess.check_output(
                ["ffmpeg", "-v", "error", "-i", str(mkv), "-map", f"0:{st['index']}", "-f", "srt", "-"],
                text=True,
            )
    for st in streams:
        if st.get("codec_name") == "subrip" and st.get("tags", {}).get("language", "").lower() in ("eng", "en"):
            return subprocess.check_output(
                ["ffmpeg", "-v", "error", "-i", str(mkv), "-map", f"0:{st['index']}", "-f", "srt", "-"],
                text=True,
            )
    return None


def median_offset(pt_times, en_starts):
    diffs = []
    for s, _ in pt_times:
        i = bisect.bisect_left(en_starts, s)
        cands = []
        if i < len(en_starts):
            cands.append(s - en_starts[i])
        if i > 0:
            cands.append(s - en_starts[i - 1])
        d = min(cands, key=abs)
        if abs(d) < 3.0:
            diffs.append(d)
    return statistics.median(diffs) if diffs else 0.0


def sync_one(mkv):
    pt_path = mkv.with_suffix(".pt-BR.srt")
    streams = get_subtitle_streams(mkv)
    if not extract_embedded_ptbr_if_missing(mkv, pt_path, streams):
        print(f"{mkv.name}: sem .pt-BR.srt nem faixa por completa embutida", flush=True)
        return False

    en_txt = extract_reference_en_subrip(mkv, streams)
    if en_txt:
        en_starts = [s for s, _ in parse_times(en_txt)]
        pt_txt = pt_path.read_text(encoding="utf-8", errors="ignore")
        pt_times = parse_times(pt_txt)
        if en_starts and pt_times:
            med = median_offset(pt_times, en_starts)
            if abs(med) > 0.25:
                with tempfile.NamedTemporaryFile(suffix=".srt", mode="w", encoding="utf-8") as f:
                    f.write(en_txt)
                    f.flush()
                    subprocess.run(["uvx", "ffsubsync", f.name, "-i", str(pt_path), "-o", str(pt_path)], capture_output=True)
                pt_txt = pt_path.read_text(encoding="utf-8", errors="ignore")
                pt_times = parse_times(pt_txt)
                med = median_offset(pt_times, en_starts)
            if abs(med) > 0.005:
                def repl(m):
                    g = [int(x) for x in m.groups()]
                    s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000 - med
                    e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000 - med
                    return f"{fmt_ts(s)} --> {fmt_ts(e)}"
                pt_txt = TS_RE.sub(repl, pt_txt)
                pt_path.write_text(pt_txt, encoding="utf-8")
                pt_times = parse_times(pt_txt)
            final_med = median_offset(pt_times, en_starts)
            print(f"{mkv.name}: mediana={final_med:+.3f}s (ref=subrip)", flush=True)
            return True

    # Fallback: audio VAD sync
    subprocess.run(
        ["uvx", "ffsubsync", str(mkv), "-i", str(pt_path), "-o", str(pt_path),
         "--start-seconds", "60", "--max-offset-seconds", "30"],
        capture_output=True,
    )
    print(f"{mkv.name}: sincronizado via áudio (VAD)", flush=True)
    return True


def main():
    target = Path(sys.argv[1])
    files = [target] if target.is_file() else sorted(
        p for p in target.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS
    )
    for f in files:
        sync_one(f)


if __name__ == "__main__":
    main()
