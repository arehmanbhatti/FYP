"""
Week 2 Day 2 - quality check of the audio test set and of the test clips' sound tracks.

For every file: does it decode, duration, loudness (RMS, dBFS), and YAMNet's top classes
averaged over the file. Flags:
  silent   RMS below -60 dBFS (no usable sound)
  music    YAMNet 'Music' is the top class (edited footage / soundtrack, not field audio)
  short    under 1 s (less than one YAMNet frame)

Output:
  data/results/week2_day2_audio_check.md   per-label summary of the test set + per-clip table
  data/audio/check.csv                     one row per file

Usage:
    python scripts/check_audio.py
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import SR, load_audio, load_yamnet, yamnet_frames  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "data" / "audio"
VIDEOS = ROOT / "data" / "sample_videos"
OUT = ROOT / "data" / "results" / "week2_day2_audio_check.md"
SILENT_DBFS = -60


def analyse(path, names):
    try:
        w = load_audio(path)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": str(e)[:80]}
    if len(w) == 0:
        return {"ok": True, "dur": 0.0, "dbfs": -120.0, "top": [], "flags": ["no audio"]}
    rms = float(np.sqrt(np.mean(w ** 2)))
    dbfs = 20 * np.log10(max(rms, 1e-6))
    scores, _, _ = yamnet_frames(w)
    mean = scores.mean(0)
    top = [(names[i], float(mean[i])) for i in np.argsort(-mean)[:3]]
    flags = []
    if dbfs < SILENT_DBFS:
        flags.append("silent")
    if top[0][0] == "Music":
        flags.append("music")
    if len(w) < SR:
        flags.append("short")
    return {"ok": True, "dur": len(w) / SR, "dbfs": dbfs, "top": top, "flags": flags}


def main():
    _, names = load_yamnet()
    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = list(csv.DictReader(f))

    rows, by_label = [], defaultdict(list)
    for i, it in enumerate(items, 1):
        r = analyse(AUDIO / it["file"], names)
        rows.append((it, r))
        by_label[(it["group"], it["label"])].append(r)
        if i % 50 == 0:
            print(f"{i}/{len(items)}", flush=True)

    with open(AUDIO / "check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "group", "label", "decodes", "duration_s", "dbfs", "flags", "yamnet_top3"])
        for it, r in rows:
            w.writerow([it["file"], it["group"], it["label"], r["ok"], f"{r.get('dur', 0):.1f}",
                        f"{r.get('dbfs', 0):.1f}", " ".join(r.get("flags", [])) or r.get("error", ""),
                        "; ".join(f"{n} {s:.2f}" for n, s in r.get("top", []))])

    lines = ["## Week 2 Day 2: audio test set check\n",
             "Duration and loudness are medians. 'YAMNet top class' = most common top-1 class over the label's files.\n",
             "| group | label | files | decode errors | median s | median dBFS | silent | music | most common YAMNet top class |",
             "|---|---|---|---|---|---|---|---|---|"]
    for (g, lab), rs in sorted(by_label.items()):
        good = [r for r in rs if r["ok"]]
        tops = defaultdict(int)
        for r in good:
            if r["top"]:
                tops[r["top"][0][0]] += 1
        common = max(tops, key=tops.get) if tops else "-"
        lines.append(f"| {g} | {lab} | {len(rs)} | {len(rs) - len(good)} | "
                     f"{np.median([r['dur'] for r in good]):.1f} | {np.median([r['dbfs'] for r in good]):.0f} | "
                     f"{sum('silent' in r['flags'] for r in good)} | {sum('music' in r['flags'] for r in good)} | "
                     f"{common} ({tops.get(common, 0)}/{len(good)}) |")

    lines += ["", "## Sound tracks of the 14 test clips\n",
              "| clip | duration s | dBFS | flags | YAMNet top 3 (mean score) |", "|---|---|---|---|---|"]
    for f in sorted(VIDEOS.glob("*.webm")):
        r = analyse(f, names)
        top = ", ".join(f"{n} {s:.2f}" for n, s in r.get("top", [])) or "-"
        lines.append(f"| {f.stem} | {r.get('dur', 0):.1f} | {r.get('dbfs', -120):.0f} | "
                     f"{' '.join(r.get('flags', [])) or '-'} | {top} |")
        print(lines[-1], flush=True)

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
