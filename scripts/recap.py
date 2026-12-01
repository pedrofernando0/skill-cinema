#!/usr/bin/env python3
"""Find the "previously on" recap at the start of every episode of a season folder
and add it as "recap": [start, end] to <folder>/.vinhetas.json (pula-recap.lua skips it).

    recap.py <season folder> [first episode number]

- Matches the first minutes of each episode's embedded subtitle against all earlier
  episodes in the folder (word 3-grams).
- Fallback for episode 1 of seasons 2+ (or when earlier episodes are already deleted):
  if a cue in the first 25 s contains "previously on" / "anteriormente" (in embedded or
  sidecar .pt-BR.srt), finds the recap end at the first speech gap >= 5.5 s (confirmed by
  keyframe blackdetect when present) between 35 s and 120 s.
"""
import json, re, subprocess, sys
from pathlib import Path

HEAD = 300.0      # only the first 5 min can hold a recap (s)
NEW_RUN = 3       # this many consecutive unseen lines end the recap
MIN_HITS = 4      # fewer matched lines than this is not a recap
GAP = 8.0         # a recap is continuous: this long without a repeated line ends it (s)
RECAP_MARKER_RE = re.compile(r"previously\s+on|anteriormente", re.IGNORECASE)


def _ep_sort_key(p):
    m = re.search(r"[Ss](\d+)[Ee](\d+)", p.name)
    return (int(m.group(1)), int(m.group(2)), p.name) if m else (9999, 9999, p.name)


def parse_srt_text(srt):
    srt = srt.replace("\r", "")
    out = []
    for m in re.finditer(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)[^\n]*\n(.*?)(?:\n\n|\Z)", srt, re.S):
        g = [int(x) for x in m.groups()[:8]]
        raw = m.group(9)
        text = re.sub(r"<[^>]+>|\{[^}]*\}|^-\s*|\s-\s", " ", raw, flags=re.M)
        text = re.sub(r"[^a-z0-9 ]", "", text.lower().replace("\n", " ")).strip()
        out.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000,
                    g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                    text,
                    not re.search(r"[.?!\u266a]\W*$", raw.strip()),
                    raw))
    return out


def cues(mkv):
    srt = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mkv), "-map", "0:s:0", "-f", "srt", "-"],
                         capture_output=True, text=True, check=True).stdout
    return parse_srt_text(srt)


def fallback_marker_recap(mkv, cs):
    """Detect recap on premiere/first available episode when 'Previously on'/'Anteriormente' is present."""
    has_marker = any(s <= 25.0 and RECAP_MARKER_RE.search(raw) for s, _, _, _, raw in cs)
    if not has_marker:
        pt = mkv.with_suffix(".pt-BR.srt")
        if pt.exists():
            pt_cs = parse_srt_text(pt.read_text(encoding="utf-8", errors="ignore"))
            has_marker = any(s <= 25.0 and RECAP_MARKER_RE.search(raw) for s, _, _, _, raw in pt_cs)
    if not has_marker:
        return None

    speech = [(s, e) for s, e, t, _, raw in cs if t and "♪" not in raw and s < 140.0]
    for i in range(len(speech) - 1):
        end_cur = speech[i][1]
        start_nxt = speech[i + 1][0]
        if 35.0 <= end_cur <= 115.0 and (start_nxt - end_cur) >= 5.5:
            return [0.0, round(min(end_cur + 1.2, start_nxt - 0.5), 1)]
    return None


def grams(words, n=3):
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def seen(text, corpus, prev):
    if len(text) < 8 or "music" in text:
        return None
    w = text.split()
    if len(w) < 3:
        return f" {text} " in corpus
    g = grams(w)
    return len(g & prev) / len(g) >= 0.6


def main(folder, first=1):
    folder = Path(folder)
    eps = sorted((p for p in folder.glob("*.mkv") if re.search(r"[Ss]\d+[Ee]\d+", p.name)), key=_ep_sort_key)
    data_path = folder / ".vinhetas.json"
    data = json.loads(data_path.read_text()) if data_path.exists() else {}
    prev_lines = []
    for mkv in eps:
        key = re.search(r"[Ss]\d+[Ee]\d+", mkv.name).group(0).upper()
        n = int(re.search(r"[Ee](\d+)", key).group(1))
        try:
            cs = cues(mkv)
        except subprocess.CalledProcessError:
            print(f"{key}: ilegível (download incompleto?), pulado")
            continue
        corpus = " " + " ".join(prev_lines) + " "
        prev = grams(corpus.split())
        end, hits, misses = None, 0, 0
        last = None
        for idx, (s, e, t, _, _) in enumerate(cs):
            if s >= HEAD or (end is not None and s - end > GAP):
                break
            v = seen(t, corpus, prev) if prev_lines else False
            if v is None:
                continue
            if v:
                end, hits, misses, last = e, hits + 1, 0, idx
            else:
                misses += 1
                if misses >= NEW_RUN and end is not None:
                    break
        while last is not None and cs[last][3] and last + 1 < len(cs) and cs[last + 1][0] - cs[last][1] < 1.0:
            last += 1; end = cs[last][1]
        if n < first:
            prev_lines += [t for _, _, t, _, _ in cs if t]
            continue
        entry = data.setdefault(key, {})
        if end is not None and hits >= MIN_HITS:
            nxt = next((c[0] for c in cs if c[0] > end), end + 1.0)
            entry["recap"] = [0.0, round(min(end + 0.5, nxt - 0.3), 1)]
            print(f"{key}: recap 0-{entry['recap'][1]} s ({hits} falas repetidas)")
        else:
            fb = fallback_marker_recap(mkv, cs)
            if fb:
                entry["recap"] = fb
                print(f"{key}: recap 0-{entry['recap'][1]} s (marcador inicial)")
            elif "recap" not in entry:
                print(f"{key}: sem recap ({hits} falas repetidas)")
        prev_lines += [t for _, _, t, _, _ in cs if t]
    data_path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1)
