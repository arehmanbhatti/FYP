"""
Would a dog check help, like the person check? Result: no, it takes too many jackals (README). Not in the pipeline.

The person model (YOLO11n, COCO) also knows "dog". Rule: a named box on which it sees a dog, more surely than the
species model is of its name, becomes unknown_animal. Measured for v4 on the validation photos and on the 14 clips,
for every name and for wild_boar only. Needs `guard_cache.py photos` and `guard_cache.py clips`.

Usage:
    python scripts/compare_dog_check.py
"""

import json
from collections import Counter

import cv2
from ultralytics import YOLO

from compare_guard import EXPECT, MultiTracker
from guard_cache import CACHE, EVERY, LOW, RAW, ROOT, boxes
from video_pipeline import CHECK_CONF, check_people, iou, overlap, resolve

V7 = ROOT / "data" / "yolo_dataset_v7"
NAMES = list(YOLO(str(ROOT / "runs" / "species_v4" / "weights" / "best.pt")).names.values())
RULES = {"no check": (), "every name": NAMES, "wild_boar only": ["wild_boar"]}


def cached(name, images):
    path = CACHE / f"dog_{name}.json"
    if not path.exists():
        model = YOLO(str(ROOT / "yolo11n.pt"))
        path.write_text(json.dumps({k: boxes(model, im, conf=LOW, classes=[16]) for k, im in images()}))
    return json.loads(path.read_text())


def is_dog(box, dogs, names):
    return box[0] in names and max((d[1] for d in dogs if iou(d[2], box[2]) >= 0.3), default=0) > max(box[1], 0.25)


def truth(stem, size):
    h, w = size
    for line in (V7 / "labels" / "val" / f"{stem}.txt").read_text().splitlines():
        if line.strip():
            c, x, y, a, b = map(float, line.split())
            yield NAMES[int(c)], [(x - a / 2) * w, (y - b / 2) * h, (x + a / 2) * w, (y + b / 2) * h]


def photos():
    data = json.loads((CACHE / "photos_val.json").read_text())
    dogs = cached("val", lambda: ((s, cv2.imread(str(V7 / "images" / "val" / f"{s}.jpg"))) for s in data))
    out = {r: [Counter(), Counter()] for r in RULES}
    for stem, p in data.items():
        real = list(truth(stem, p["size"]))
        for b in p["v4"]:
            right = any(n == b[0] and iou(b[2], q) >= 0.5 for n, q in real)
            for r, names in RULES.items():
                if is_dog(b, dogs[stem], names):
                    out[r][0 if right else 1][b[0]] += 1
    return out


def frames(path):
    cap, i = cv2.VideoCapture(str(path)), 0
    while cap.grab():
        if i % EVERY == 0:
            yield str(i // EVERY), cap.retrieve()[1]
        i += 1


def clips():
    found, wrong = Counter(), Counter()
    for clip, exp in EXPECT.items():
        raw, md = (json.loads(f.read_text()) for f in (RAW / f"{clip}.json", CACHE / f"clip_{clip}.json"))
        dogs = cached(clip, lambda: frames(ROOT / "data" / "sample_videos" / f"{clip}.webm"))
        for r, names in RULES.items():
            tracker = MultiTracker(updates_per_sec=raw["fps"] / EVERY)
            for i, ((t, d), m) in enumerate(zip(raw["frames"], md)):
                species, persons = check_people([b for b in d["v4"] if b[1] >= 0.40], d["person"],
                                                [x for x in m if x[1] >= CHECK_CONF])
                species = [("unknown_animal", *b[1:]) if is_dog(b, dogs[str(i)], names) else b for b in species]
                boxes_now = resolve(species, persons)
                for g in d["generic"]:
                    if all(overlap(g[2], f[2]) < 0.3 for f in boxes_now):
                        boxes_now.append(g)
                tracker.update(boxes_now, t)
            c = Counter(s.label for s in tracker.tracks.values() if s.confirmed)
            found[r] += exp is not None and exp in c
            wrong[r] += sum(n for lab, n in c.items() if lab not in (exp, "person", "unknown_animal"))
    return found, wrong


if __name__ == "__main__":
    ph, (found, wrong) = photos(), clips()
    for r in RULES:
        print(f"{r}: right names lost {ph[r][0].total()} {dict(ph[r][0])}, wrong names removed {ph[r][1].total()}, "
              f"clips found {found[r]} / 10, wrong tracks {wrong[r]}")
