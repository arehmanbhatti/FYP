"""
v7 training set = the v5 set, unchanged, plus the camera-trap photos of scripts/download_v7.py.

Old photos keep their split. New ones are split by camera, so the test cameras were never seen in training. Boxes come
from MegaDetector (md_v1000 "larch", https://github.com/agentmorris/MegaDetector), which is made for camera traps; the
two detectors used before miss most night pictures. The species name comes from the library.

Usage:
    python scripts/build_yolo_dataset_v7.py
"""

import json

import build_yolo_dataset_v4 as base

v2 = base.v2
WEIGHTS = v2.PROJECT / "models" / "md_v1000.0.0-larch.pt"
CONF = 0.35
base.NEW, base.OLD, base.SEED = "v7", "v5", 47
base.OLD_MANIFESTS += ("manifest_v4.csv", "manifest_v5.csv")
BAD = set()                          # photos whose box or species is wrong, found by eye


def autolabel(files_by_species):
    from ultralytics import YOLO
    cache = json.loads(v2.CACHE.read_text()) if v2.CACHE.exists() else {}
    model = YOLO(str(WEIGHTS))
    for sp, files in files_by_species.items():
        todo = [f for f in files if f"{sp}/{f.name}" not in cache]
        print(f"labelling {sp}: {len(todo)} new", flush=True)
        for n, f in enumerate(todo, 1):
            r = model.predict(str(f), conf=CONF, imgsz=1280, half=True, device=0, verbose=False)[0]
            cache[f"{sp}/{f.name}"] = {"wh": list(r.orig_shape[::-1]), "boxes": [
                ([round(v, 1) for v in b.xyxy[0].tolist()], round(float(b.conf), 3), "megadetector")
                for b in r.boxes if int(b.cls) == 0]}
            if n % 50 == 0:
                print(f"{sp} {n}/{len(todo)} photos labelled", flush=True)
                v2.CACHE.write_text(json.dumps(cache))
        v2.CACHE.write_text(json.dumps(cache))
    return {k: dict(e, boxes=[]) if k.split("/")[1][:-4] in BAD else e for k, e in cache.items()}


if __name__ == "__main__":
    v2.autolabel = autolabel
    base.main()
