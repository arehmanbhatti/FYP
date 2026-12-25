"""
Does a person check before the species name help in the clips? v4 and v7, each with and without it.

The check (check_people in video_pipeline.py): MegaDetector looks at a frame in which the species model named something.
A box on which it sees a person (at least CHECK_CONF, and more surely than an animal) becomes a person. The rule and its limit
were chosen on the validation photos, not on these clips: there it removed 1 of 701 right boxes of v4. Asking for an
animal at the same place as well would have lost 28 to 40 right mugger boxes, so that is not done.

Needs the boxes of compare_v7_pipeline.py and of `guard_cache.py clips`; tracking is replayed, which takes seconds.

Usage:
    python scripts/compare_guard.py
"""

import json
from collections import Counter

from day7_videos import EXPECT
from guard_cache import CACHE, EVERY, RAW, ROOT
from tracking import MultiTracker
from video_pipeline import CHECK_CONF, check_people, overlap, resolve

OUT = ROOT / "data" / "results" / "guard_comparison.md"
RUNS = [("v4", False), ("v4", True), ("v7", False), ("v7", True)]


def replay(raw, seen, model, guard):
    tracker, asked = MultiTracker(updates_per_sec=raw["fps"] / EVERY), 0
    for (t, d), md in zip(raw["frames"], seen):
        species, persons = [b for b in d[model] if b[1] >= 0.40], d["person"]
        if guard and species:
            asked += 1
            species, persons = check_people(species, persons, [m for m in md if m[1] >= CHECK_CONF])
        found = resolve(species, persons)
        for g in d["generic"]:
            if all(overlap(g[2], f[2]) < 0.3 for f in found):
                found.append(g)
        tracker.update(found, t)
    return Counter(st.label for st in tracker.tracks.values() if st.confirmed), asked


def main():
    head = [m + (" + check" if g else "") for m, g in RUNS]
    lines = ["## A person check before the species name, in the full video pipeline\n",
             "Confirmed tracks per label, no sound, species confidence 0.40.\n",
             "| Clip | expected | " + " | ".join(head) + " |", "|---|---|" + "---|" * len(RUNS)]
    hit, wrong, asked, total = [0] * 4, [0] * 4, [0] * 4, 0
    for clip, exp in sorted(EXPECT.items()):
        raw = json.loads((RAW / f"{clip}.json").read_text())
        seen, cells = json.loads((CACHE / f"clip_{clip}.json").read_text()), []
        total += len(seen)
        for i, run in enumerate(RUNS):
            c, n = replay(raw, seen, *run)
            asked[i] += n
            hit[i] += exp is not None and exp in c
            wrong[i] += sum(k for lab, k in c.items() if lab not in (exp, "person", "unknown_animal"))
            cells.append(", ".join(f"{lab} {k}" for lab, k in c.most_common()) or "-")
        lines.append(f"| {clip} | {exp or 'none'} | " + " | ".join(cells) + " |")
    n = sum(e is not None for e in EXPECT.values())
    for name, cells in (("clips where the expected label is found", [f"{h} / {n}" for h in hit]),
                        ("tracks with a wrong species", map(str, wrong)),
                        ("frames the check has to look at", [f"{a} / {total}" for a in asked])):
        lines.append(f"| **{name}** | | " + " | ".join(cells) + " |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
