"""
Week 2 Day 3 - can simple rules stop wind and other background sound from raising threat alarms?

Uses the cached YAMNet scores from week2_day3_yamnet.py (no YAMNet rerun). Rules for a file to
raise a threat alarm (frame = 0.96 s YAMNet frame, hop 0.48 s):
  A  any frame with threat >= THR                                   (Day 3 baseline)
  B  any frame with threat >= THR and threat > background score in the same frame
  C  rule B on at least 2 consecutive frames (about 1.4 s of sound)

Output: data/results/week2_day3_gating.md

Usage:
    python scripts/week2_day3_gating.py
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import load_yamnet  # noqa: E402
from week2_day3_yamnet import AUDIO, CACHE, CATEGORIES  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "results" / "week2_day3_gating.md"
THR = 0.3


def rules(scores, ti, bi):
    threat = scores[:, ti].max(1)
    bg = scores[:, bi].max(1)
    a = threat >= THR
    b = a & (threat > bg)
    c = bool(np.any(b[1:] & b[:-1])) if len(b) > 1 else False
    return {"A": bool(a.any()), "B": bool(b.any()), "C": c}


def main():
    _, names = load_yamnet()
    idx = {n: i for i, n in enumerate(names)}
    ti = [idx[n] for n in CATEGORIES["threat"] if n in idx]
    bi = [idx[n] for n in CATEGORIES["background"] if n in idx]
    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = list(csv.DictReader(f))
    res = defaultdict(list)
    for it in items:
        cache = CACHE / (it["file"] + ".npz")
        if not cache.exists():
            continue
        r = rules(np.load(cache)["scores"].astype(np.float32), ti, bi)
        res[it["group"]].append(r)
        if it["label"] in {"wind", "rain", "thunderstorm"}:
            res[it["label"]].append(r)

    lines = [f"## Week 2 Day 3: threat alarm rules (threat threshold {THR})\n",
             "Share of files that raise a threat alarm. For the threat group higher is better "
             "(recall); for every other row lower is better (false alarms).\n",
             "| files | n | A: peak >= thr | B: + threat > background | C: B on 2 consecutive frames |",
             "|---|---|---|---|---|"]
    for g in ["threat", "human", "confuser", "species", "background", "wind", "rain", "thunderstorm"]:
        rs = res[g]
        lines.append(f"| {g} | {len(rs)} | " + " | ".join(f"{np.mean([r[k] for r in rs]):.0%}" for k in "ABC") + " |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
