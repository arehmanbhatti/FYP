"""
v4 vs v8 in the real video pipeline as it is now: person check, unknown animals with a second look, tracking.
Uses video_pipeline.detect() itself, so nothing is replayed. Sound is left out.

Usage:
    python scripts/compare_v8_pipeline.py
"""

import re
from collections import Counter
from multiprocessing import Pool

import cv2
from ultralytics import YOLO

import video_pipeline as vp
from day7_videos import EXPECT
from tracking import MultiTracker

RES = vp.ROOT / "data" / "results"
OUT = RES / "v8_pipeline_comparison.md"
NETS = {}


def load():
    NETS.update({v: YOLO(str(vp.ROOT / "runs" / f"species_{v}" / "weights" / "best.pt")) for v in ("v4", "v8")},
                person=YOLO(vp.PERSON_MODEL), generic=vp.load_generic(), check=vp.load_check())


def clip(job):
    name, model, conf = job
    cap, i, last = cv2.VideoCapture(str(vp.ROOT / "data" / "sample_videos" / f"{name}.webm")), 0, 0.0
    fps = cap.get(cv2.CAP_PROP_FPS)
    tracker = MultiTracker(updates_per_sec=(fps if 1 <= fps <= 120 else 30) / 3)
    while cap.grab():
        last = max(last, cap.get(cv2.CAP_PROP_POS_MSEC) / 1000)
        if i % 3 == 0:
            tracker.update(vp.detect(NETS[model], NETS["person"], cap.retrieve()[1], conf, 320, NETS["generic"],
                                     NETS["check"]), last)
        i += 1
    return job, Counter(tracker.summary())


def main():
    chosen = re.findall(r"^\| v8 \| (0\.\d+) \|", (RES / "v8_evaluation.md").read_text(encoding="utf-8"), re.M)
    runs = [("v4", 0.40)] + [("v8", c) for c in dict.fromkeys((0.40, float(chosen[-1])))]
    size = {n: (vp.ROOT / "data" / "sample_videos" / f"{n}.webm").stat().st_size for n in EXPECT}
    jobs = [(n, *r) for n in sorted(EXPECT, key=size.get, reverse=True) for r in runs]
    with Pool(4, initializer=load) as pool:
        got = {}
        for job, c in pool.imap_unordered(clip, jobs):
            got[job] = c
            print(*job, dict(c), flush=True)
    lines = ["## v4 vs v8 in the full video pipeline\n",
             "Confirmed tracks per label. Person check, second look at unknown animals and tracking included, no sound.\n",
             "| Clip | expected | " + " | ".join(f"{m} @ {c:.2f}" for m, c in runs) + " |", "|---|---|" + "---|" * len(runs)]
    hit, wrong = Counter(), Counter()
    for n, exp in sorted(EXPECT.items()):
        cells = []
        for r in runs:
            c = got[n, *r]
            hit[r] += exp is not None and exp in c
            wrong[r] += sum(k for lab, k in c.items() if lab not in (exp, "person", "unknown_animal", "dog"))
            cells.append(", ".join(f"{lab} {k}" for lab, k in c.most_common()) or "-")
        lines.append(f"| {n} | {exp or 'none'} | " + " | ".join(cells) + " |")
    total = sum(e is not None for e in EXPECT.values())
    lines.append("| **clips where the expected label is found** | | " + " | ".join(f"{hit[r]} / {total}" for r in runs) + " |")
    lines.append("| **tracks with a wrong species** | | " + " | ".join(str(wrong[r]) for r in runs) + " |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
