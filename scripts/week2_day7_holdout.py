"""
Week 2 Day 7 - the threat alarm rule on sounds it was not tuned on.

The Day 3 rule was chosen on 20 ESC-50 clips per class. ESC-50 has 40, so the other 20 are a real
hold-out. Clips cut from a Freesound recording that is already in the tuning set are dropped,
because they are near-copies of tuned data. The rule is run once, unchanged.
Intervals are 95% Wilson intervals over clips.

Output: data/results/week2_day7_holdout.md   (clips in data/audio/holdout/, scores cached)

Usage:
    python scripts/week2_day7_holdout.py
"""

import csv
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import load_audio, load_yamnet, yamnet_frames  # noqa: E402
from download_audio import ESC50, ESC50_RAW, download  # noqa: E402
from week2_day3_rules import Rule  # noqa: E402
from week2_day3_yamnet import AUDIO, CACHE  # noqa: E402

HOLD = AUDIO / "holdout"
OUT = Path(__file__).resolve().parent.parent / "data" / "results" / "week2_day7_holdout.md"


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{p:.0%} ({max(0, mid - half):.0%}-{min(1, mid + half):.0%})"


def main():
    with open(AUDIO / "esc50" / "esc50.csv", newline="", encoding="utf-8") as f:
        meta = list(csv.DictReader(f))
    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        used = {r["file"].split("/")[-1]: r for r in csv.DictReader(f) if r["source"] == "ESC-50"}
    used_src = {m["src_file"] for m in meta if m["filename"] in used}
    group = {c: g for g, cs in ESC50.items() for c in cs}
    left = [m for m in meta if m["category"] in group and m["filename"] not in used]
    hold = [m for m in left if m["src_file"] not in used_src]
    print(f"{len(left)} unused clips, {len(left) - len(hold)} dropped (same recording as a tuning clip)", flush=True)
    with ThreadPoolExecutor(8) as ex:
        ok = list(ex.map(lambda m: download(f"{ESC50_RAW}/audio/{m['filename']}", HOLD / m["filename"]), hold))
    if not all(ok):
        raise SystemExit(f"{ok.count(False)} clips could not be downloaded; run again")

    _, names = load_yamnet()
    rule = Rule(names)
    new, old = defaultdict(list), defaultdict(list)
    for m in hold:
        cache = CACHE / "holdout" / (m["filename"] + ".npy")
        if not cache.exists():
            cache.parent.mkdir(parents=True, exist_ok=True)
            np.save(cache, yamnet_frames(load_audio(HOLD / m["filename"]))[0].astype(np.float16))
        alarm = rule.alarm(rule.frames(np.load(cache).astype(np.float32)))
        for key in (group[m["category"]], m["category"]):
            new[key].append(alarm)
    for r in used.values():
        s = np.load(CACHE / (r["file"] + ".npz"))["scores"].astype(np.float32)
        for key in (r["group"], r["label"]):
            old[key].append(rule.alarm(rule.frames(s)))

    lines = ["## Week 2 Day 7: threat alarm rule on held-out sounds\n",
             f"{len(hold)} ESC-50 clips that were not used to choose the rule ({len(left) - len(hold)} more were "
             "dropped because they come from the same recording as a tuning clip). Share of clips that raise a "
             "threat alarm, with 95% interval. Threat rows = recall, all others = false alarms.\n",
             "| sound | tuning clips (Day 3) | held-out clips | n held out |", "|---|---|---|---|"]
    for g, classes in ESC50.items():
        for key in [g, *classes]:
            name = f"**{key}**" if key == g else key
            if new[key]:
                lines.append(f"| {name} | {np.mean(old[key]):.0%} | {wilson(sum(new[key]), len(new[key]))} | {len(new[key])} |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
