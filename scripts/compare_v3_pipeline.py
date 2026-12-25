"""
v2 vs v3 species model inside the real video pipeline (person model, unknown-animal detector, tracking).

evaluate_v3.py part C looks at single frames of the species model; what the user sees is the label of a
confirmed track. Same settings as video_pipeline.py (every 3rd frame). Each model is scored at the
pipeline's 0.30 and at its own threshold, chosen on the v2 validation split by evaluate_v3.py (not on
these clips). Only the species threshold changes, person and unknown-animal ones stay as they are.

The detectors run once per clip and their boxes are cached in data/results/cache/v3_raw/ (delete it after
retraining); tracking is then replayed per model and threshold, which takes seconds.

Usage:
    python scripts/compare_v3_pipeline.py              (3 clips at a time; --workers 1 on a small machine)
"""

import json
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import cv2
from ultralytics import YOLO

from day7_videos import EXPECT
from evaluate_v3 import MODELS, PIPELINE_CONF, ROOT
from tracking import MultiTracker
from video_pipeline import PERSON_CONF, PERSON_MODEL, UNKNOWN_CONF, load_generic, overlap, resolve

RES = ROOT / "data" / "results"
RAW = RES / "cache" / "v3_raw"
EVERY = 3
OUT, TITLE = RES / "v3_pipeline_comparison.md", "v2 vs v3"      # compare_v4_pipeline.py sets its own
NOTE = "0.40 (v2) and 0.50 (v3) are the best-F1 thresholds of the v2 validation split."
RUNS = [("v2", PIPELINE_CONF), ("v2", 0.40), ("v3", PIPELINE_CONF), ("v3", 0.50)]
NETS = {}


def load():
    NETS.update({k: YOLO(str(p)) for k, p in MODELS.items()}, person=YOLO(PERSON_MODEL), generic=load_generic())


def boxes(key, frame, **kw):
    r = NETS[key].predict(frame, verbose=False, **kw)[0]
    name = {"person": lambda c: "person", "generic": lambda c: "unknown_animal"}.get(key, lambda c: r.names[c])
    return [(name(int(b.cls[0])), float(b.conf[0]), tuple(int(v) for v in b.xyxy[0].tolist()), key == "person")
            for b in r.boxes]


def cache_clip(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames, idx, t = [], 0, 0.0
    while cap.grab():
        t = max(t, cap.get(cv2.CAP_PROP_POS_MSEC) / 1000)
        if idx % EVERY == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            found = {k: boxes(k, frame, conf=PIPELINE_CONF, imgsz=320) for k in MODELS}
            found["person"] = boxes("person", frame, conf=PERSON_CONF, classes=[0])
            found["generic"] = boxes("generic", frame, conf=UNKNOWN_CONF)
            frames.append((t, found))
        idx += 1
    cap.release()
    stem = Path(path).stem
    (RAW / f"{stem}.json").write_text(json.dumps({"fps": fps if 1 <= fps <= 120 else 30, "frames": frames}))
    return stem


def replay(raw, model, conf):
    """Same merging as video_pipeline.detect(), then the tracker."""
    tracker = MultiTracker(updates_per_sec=raw["fps"] / EVERY)
    for t, d in raw["frames"]:
        found = resolve([b for b in d[model] if b[1] >= conf], d["person"])
        for g in d["generic"]:
            if all(overlap(g[2], f[2]) < 0.3 for f in found):
                found.append(g)
        tracker.update(found, t)
    return Counter(st.label for st in tracker.tracks.values() if st.confirmed)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    todo = [str(f) for f in sorted((ROOT / "data" / "sample_videos").glob("*.webm"), key=lambda f: -f.stat().st_size)
            if not (RAW / f"{f.stem}.json").exists()]
    if todo:
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
        with Pool(min(workers, len(todo)), initializer=load) as pool:
            for stem in pool.imap_unordered(cache_clip, todo, chunksize=1):
                print("cached", stem, flush=True)
    head = [f"{m} @ {c:.2f}" for m, c in RUNS]
    lines = [f"## {TITLE} in the full video pipeline\n",
             "Confirmed tracks per label. Person model, unknown-animal detector and tracking included, no sound.",
             NOTE + "\n",
             "| Clip | expected | " + " | ".join(head) + " |", "|---|---|" + "---|" * len(RUNS)]
    hit, wrong = [0] * len(RUNS), [0] * len(RUNS)
    for clip, exp in sorted(EXPECT.items()):
        raw, cells = json.loads((RAW / f"{clip}.json").read_text()), []
        for i, run in enumerate(RUNS):
            c = replay(raw, *run)
            hit[i] += exp is not None and exp in c
            wrong[i] += sum(n for lab, n in c.items() if lab not in (exp, "person", "unknown_animal"))
            cells.append(", ".join(f"{lab} {n}" for lab, n in c.most_common()) or "-")
        lines.append(f"| {clip} | {exp or 'none'} | " + " | ".join(cells) + " |")
    n = sum(e is not None for e in EXPECT.values())
    lines.append("| **clips where the expected label is found** | | " + " | ".join(f"{h} / {n}" for h in hit) + " |")
    lines.append("| **tracks with a wrong species** | | " + " | ".join(map(str, wrong)) + " |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
