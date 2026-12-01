#!/usr/bin/python3
"""Find the opening sequence and the start of the closing credits in every episode
of a season folder, clamp against embedded subtitle speech cues, and write
<folder>/.vinhetas.json for the mpv script pula-vinhetas.lua.

    vinhetas.py <season folder>

- Opening and shared closing themes are matched across episodes on log band-energy features.
- When closing music varies across episodes (no spectral consensus), falls back to fast
  keyframe blackdetect on the last 7 minutes, clamped after the final speech cue (+0.5 s).
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

SR, HOP, HEAD, TAIL = 8000, 800, 900, 420  # 0.1 s frames; first 15 min, last 7 min
MIN_RUN = 20.0                              # shortest shared segment that counts (s)
LYRIC_RUN = 4                               # trailing italic-only cues that count as a credits song


def _ep_sort_key(p):
    m = re.search(r"[Ss](\d+)[Ee](\d+)", p.name)
    if m:
        return (int(m.group(1)), int(m.group(2)), p.name)
    m2 = re.search(r"(?<=[ ._])[Ee](\d\d)(?=[ ._])", p.name)
    return (1, int(m2.group(1)), p.name) if m2 else (9999, 9999, p.name)


def audio(path, start, dur):
    args = ["ffmpeg", "-v", "error", "-ss", str(start), "-i", str(path), "-t", str(dur),
            "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    return np.frombuffer(subprocess.run(args, capture_output=True, check=True).stdout, np.int16)


def features(x):
    x = x.astype(np.float32); n = len(x) // HOP
    X = np.abs(np.fft.rfft(x[:n * HOP].reshape(n, HOP) * np.hanning(HOP), axis=1))
    fr, edges = np.fft.rfftfreq(HOP, 1 / SR), np.geomspace(100, 3800, 25)
    E = np.stack([X[:, (fr >= edges[i]) & (fr < edges[i + 1])].sum(1) for i in range(24)], 1)
    L = np.log(E + 1e-3); L -= L.mean(1, keepdims=True)
    return L / (L.std(1, keepdims=True) + 1e-6)


def shared(A, B):
    """Longest run where A[t] matches B[t-d] at the best offset d; returns (start, end) in A, seconds."""
    n = len(A) + len(B)
    z = lambda M: (M - M.mean(0)) / (M.std(0) + 1e-6)
    c = np.fft.irfft(np.fft.rfft(z(A), n, axis=0) * np.conj(np.fft.rfft(z(B), n, axis=0)), n, axis=0).sum(1)
    d = int(np.argmax(c)); d = d if d < len(A) else d - n
    sim = np.zeros(len(A))
    lo, hi = max(0, d), min(len(A), len(B) + d)
    sim[lo:hi] = (A[lo:hi] * B[lo - d:hi - d]).sum(1) / A.shape[1]
    good = np.convolve(sim, np.ones(30) / 30, "same") > 0.6
    best, i = (0, 0), 0
    while i < len(good):
        j = i
        while j < len(good) and good[j] == good[i]: j += 1
        if good[i] and j - i > best[1] - best[0]: best = (i, j)
        i = j
    return best[0] / 10, best[1] / 10


def consensus(runs):
    runs = sorted(r for r in runs if r[1] - r[0] >= MIN_RUN)
    for s, _ in runs:
        near = [r for r in runs if s <= r[0] <= s + 3]
        if len(near) >= 2:
            e = float(np.median([e for _, e in near]))
            return min(r[0] for r in runs if r[0] < e and r[1] > s), e
    return None


def speech_cues(mkv):
    """Extract non-music speech intervals [(start, end)] from first non-Forced subtitle track."""
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "s",
             "-show_entries", "stream=index,codec_name:stream_tags=language,title", "-of", "json", str(mkv)],
            text=True,
        )
        streams = [s for s in json.loads(out).get("streams", []) if s.get("codec_name") == "subrip"]
        idx = next(
            (s["index"] for s in streams
             if s.get("tags", {}).get("language", "").lower() in ("eng", "en")
             and "forced" not in s.get("tags", {}).get("title", "").lower()),
            streams[0]["index"] if streams else None,
        )
        if idx is None:
            return []
        srt = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(mkv), "-map", f"0:{idx}", "-f", "srt", "-"],
            text=True,
        )
    except Exception:
        return []
    cues = []
    for m in re.finditer(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)[^\n]*\n(.*?)(?:\n\n|\Z)", srt, re.S):
        txt = m.group(9).strip()
        if "♪" in txt or txt.startswith("[") and txt.endswith("]"):
            continue
        g = [int(x) for x in m.groups()[:8]]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        cues.append((s, e, bool(re.fullmatch(r"(?:-\s*)?<i>.*</i>", txt.replace("\r", "").replace("\n", " ")))))
    return cues


def last_speech(cues):
    """End of the last spoken cue. A trailing run of >= LYRIC_RUN italic-only cues is the end-credits song
    (lyrics subtitled without ♪) and does not count as speech."""
    n = len(cues)
    while n and cues[n - 1][2]:
        n -= 1
    if len(cues) - n < LYRIC_RUN:
        n = len(cues)
    return max((e for _, e, _ in cues[:n]), default=0.0)


def blackdetect_credits(mkv, dur, last_speech):
    start = max(0.0, dur - TAIL)
    res = subprocess.run(
        ["ffmpeg", "-threads", "2", "-skip_frame", "nokey", "-ss", str(start), "-i", str(mkv),
         "-vf", "scale=480:-2,blackdetect=d=8:pix_th=0.10", "-an", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    blacks = []
    for m in re.finditer(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)", res):
        bs = start + float(m.group(1))
        bd = float(m.group(3))
        if bs >= last_speech - 1.0:
            blacks.append((bd, bs))
    if not blacks:
        return None
    blacks.sort(reverse=True)
    return round(max(blacks[0][1], last_speech + 0.5), 1)


def main(folder):
    folder = Path(folder)
    eps = sorted((p for p in folder.iterdir() if p.suffix.lower() in (".mkv", ".mp4", ".m4v")), key=_ep_sort_key)
    dur = {p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                   capture_output=True, text=True).stdout) for p in eps}
    with ThreadPoolExecutor(6) as ex:
        head = dict(zip(eps, ex.map(lambda p: features(audio(p, 0, HEAD)), eps)))
        tail = dict(zip(eps, ex.map(lambda p: features(audio(p, max(0, dur[p] - TAIL), TAIL)), eps)))
        sp = dict(zip(eps, ex.map(speech_cues, eps)))

    vpath = folder / ".vinhetas.json"
    out = json.loads(vpath.read_text()) if vpath.exists() else {}

    for p in eps:
        key = re.search(r"[Ss]\d+[Ee]\d+", p.name) or re.search(r"(?<=[ ._])[Ee]\d\d(?=[ ._])", p.name)
        key = key.group(0).upper() if key else p.stem
        others = [q for q in eps if q != p]
        op = consensus([shared(head[p], head[q]) for q in others]) if others else None
        cl = consensus([shared(tail[p], tail[q]) for q in others]) if others else None
        item = out.setdefault(key, {})
        cues = sp[p]
        last_sp = last_speech(cues)

        if op:
            a0, a1 = round(op[0] + 1.0, 1), round(op[1], 1)
            for s, e, _ in cues:
                if e > a0 + 0.2 and s < a1 - 0.2:
                    if abs(s - a0) < 10:
                        a0 = round(e + 0.5, 1)
                    elif abs(e - a1) < 10:
                        a1 = round(s - 0.3, 1)
            item["abertura"] = [a0, a1]

        if cl:
            item["creditos"] = round(max(max(0, dur[p] - TAIL) + cl[0] + 0.5, last_sp + 0.5), 1)
        elif "creditos" not in item:
            bd_cred = blackdetect_credits(p, dur[p], last_sp)
            if bd_cred is not None:
                item["creditos"] = bd_cred

        fmt = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"
        print(key, "abertura", " a ".join(map(fmt, item["abertura"])) if "abertura" in item else "-",
              "| créditos", fmt(item["creditos"]) if "creditos" in item else "-")

    vpath.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
