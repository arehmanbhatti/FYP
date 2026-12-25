"""
Boxes of MegaDetector (animal / person / vehicle) for compare_guard.py, on

  clips   the same frames of the test clips as compare_v7_pipeline.py (run that one first)
  photos  the validation photos of data/yolo_dataset_v7, together with the boxes of v4 and v7

Everything above a very low confidence is kept in data/results/cache/guard/, the limits are chosen afterwards.

Usage:
    python scripts/guard_cache.py clips
    python scripts/guard_cache.py photos
"""

import json
import sys
import time
from pathlib import Path

import cv2
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "results" / "cache" / "guard"
RAW = ROOT / "data" / "results" / "cache" / "v7_raw"
WEIGHTS = ROOT / "models" / "md_v1000.0.0-larch.pt"
EVERY, LOW = 3, 0.05


def boxes(model, image, **kw):
    r = model.predict(image, verbose=False, **kw)[0]
    return [(r.names[int(b.cls[0])], round(float(b.conf[0]), 4), [int(v) for v in b.xyxy[0].tolist()]) for b in r.boxes]


def clips(md):
    for path in sorted((ROOT / "data" / "sample_videos").glob("*.webm"), key=lambda f: f.stat().st_size):
        cap, out, idx, spent = cv2.VideoCapture(str(path)), [], 0, 0.0
        while cap.grab():
            if idx % EVERY == 0:
                ok, frame = cap.retrieve()
                if not ok:
                    break
                t = time.perf_counter()
                out.append(boxes(md, frame, conf=LOW, imgsz=640))
                spent += time.perf_counter() - t
            idx += 1
        cap.release()
        n = len(json.loads((RAW / f"{path.stem}.json").read_text())["frames"])
        assert n == len(out), (path.stem, n, len(out))
        (CACHE / f"clip_{path.stem}.json").write_text(json.dumps(out))
        print(f"{path.stem}: {n} frames, {1000 * spent / n:.0f} ms a frame", flush=True)


def photos(md):
    nets = {"md": (md, 640)} | {v: (YOLO(str(ROOT / "runs" / f"species_{v}" / "weights" / "best.pt")), 320)
                               for v in ("v4", "v7")}
    out = {}
    for f in sorted((ROOT / "data" / "yolo_dataset_v7" / "images" / "val").glob("*.jpg")):
        img = cv2.imread(str(f))
        out[f.stem] = {"size": img.shape[:2]} | {
            k: boxes(m, img, conf=LOW if k == "md" else 0.40, imgsz=s) for k, (m, s) in nets.items()}
    (CACHE / "photos_val.json").write_text(json.dumps(out))
    print(len(out), "photos")


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    {"clips": clips, "photos": photos}[sys.argv[1]](YOLO(str(WEIGHTS)))
