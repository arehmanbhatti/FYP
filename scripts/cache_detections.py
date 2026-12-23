"""
Week 2 Day 5 - run the visual detectors once per test clip and cache the raw detections.

Fusion rules are then tuned and scored on the cache in seconds, without rerunning YOLO.
Same detectors and settings as week2_tracking_eval.py (species_v2 + person + unknown-animal,
conf 0.25, every 3rd frame). Frames in between are only grabbed, not converted, which matters
on the 4K clips.

Times are the container's own timestamps (not frame index / fps), because fusion has to line
the video up with the sound and boar_berlin reports a broken frame rate.

Output: data/results/cache/<clip>.json   (clips already cached are skipped; --force redoes them)

Usage:
    python scripts/cache_detections.py
"""

import argparse
import json
import sys
import time
from pathlib import Path

import cv2
from ultralytics import YOLO

sys.path.insert(0, str(Path(__file__).resolve().parent))
from video_pipeline import PERSON_MODEL, SPECIES_MODEL, detect, load_generic  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "data"
CACHE = ROOT / "results" / "cache"
CONF, EVERY = 0.25, 3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    clips = [f for f in sorted((ROOT / "sample_videos").glob("*.webm"))
             if args.force or not (CACHE / f"{f.stem}.json").exists()]
    if not clips:
        print("all clips cached")
        return
    CACHE.mkdir(parents=True, exist_ok=True)
    species, person, generic = YOLO(str(SPECIES_MODEL)), YOLO(PERSON_MODEL), load_generic()
    for f in clips:
        t0 = time.time()
        cap = cv2.VideoCapture(str(f))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frames, idx, t = [], 0, 0.0
        while cap.grab():
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if idx % EVERY == 0:
                ok, frame = cap.retrieve()
                if not ok:
                    break
                frames.append({"idx": idx, "t": round(t, 3),
                               "found": detect(species, person, frame, CONF, 320, generic)})
            idx += 1
        cap.release()
        out = {"clip": f.stem, "meta_fps": fps, "n_frames": idx, "last_t": round(t, 3), "every": EVERY,
               "conf": CONF, "frames": frames}
        (CACHE / f"{f.stem}.json").write_text(json.dumps(out), encoding="utf-8")
        print(f"{f.stem}: {idx} frames, last t {t:.2f}s, meta fps {fps:.1f}, "
              f"{sum(len(x['found']) for x in frames)} boxes, took {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
