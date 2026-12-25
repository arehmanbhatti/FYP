"""
v8 training set = the v7 set plus the photos of scripts/download_v8.py, with "dog" as a ninth name.

Until now dogs were photos of "nothing". Those older dog photos keep their split but get dog boxes here, otherwise
the model would learn both that a dog is a dog and that it is nothing. COCO photos use COCO's own boxes, all others
MegaDetector's (see build_yolo_dataset_v7.py). The files of the v7 set are not changed.

Usage:
    python scripts/build_yolo_dataset_v8.py
"""

import csv
import json
import re

import cv2

import build_yolo_dataset_v7 as v7

base, v2 = v7.base, v7.v2
ROOT = base.ROOT
base.NEW, base.OLD, base.SEED = "v8", "v7", 48
base.OLD_MANIFESTS += ("manifest_v7.csv",)
v2.CLASSES.append("dog")
DOG = v2.CLASSES.index("dog")
# Left out after looking at the boxes: a boot, skull, paw print or droppings boxed as the animal, or other animals
# (buffaloes, storks, vultures) boxed next to it.
BAD = {f"golden_jackal_{i}" for i in """
    102734499 103148690 144002685 144056624 144484804 144910396 118340633 104630550 134824676 134835277
    149759990 150194637 151373569 153814010 162962734 171560384 175834027 174176405 184665846 152337865
    179499297 191090185 196004549 192713069 184409503 204545984 42611133 62800986 68775116 83259823 91948694
    50182775 199988757 167339188 160852938 197585341 60175990 42881363""".split()} | {f"indian_peafowl_{i}" for i in "104031964 120918832".split()}
EXTRA = 0.90                # a second box at the edge of the photo is often a blurred bush: it has to be this sure
OLD_DOGS = ROOT / "results" / "autolabels_v8_old_dogs.json"


def good(key, entry):
    return key.split("/")[1][:-4] not in BAD and max((b[1] for b in entry["boxes"]), default=0) >= v7.SURE


def clean(entry):
    """Without the unsure extra boxes that touch the edge of the photo."""
    w, h = entry["wh"]
    top = max((b[1] for b in entry["boxes"]), default=0)
    edge = lambda b: b[0] <= 0.01 * w or b[1] <= 0.01 * h or b[2] >= 0.99 * w or b[3] >= 0.99 * h
    return {**entry, "boxes": [b for b in entry["boxes"] if b[1] == top or b[1] >= EXTRA * top or not edge(b[0])]}


def coco_boxes():
    return {int(i): [[x, y, x + w, y + h] for x, y, w, h in b]
            for i, b in json.loads((ROOT / "dataset_v8" / "coco_dog_boxes.json").read_text()).items()}


def autolabel(files):
    coco = coco_boxes()
    ours = {sp: [f for f in fs if not f.name.startswith("dog_coco_")] for sp, fs in files.items()}
    out = {k: clean(e) for k, e in v7.autolabel(ours, good).items()}
    for f in files["dog"]:
        if f.name.startswith("dog_coco_") and f.stem not in BAD:
            out[f"dog/{f.name}"] = {"wh": list(cv2.imread(str(f)).shape[1::-1]),
                                    "boxes": [(b, 1.0, "coco") for b in coco[int(f.stem.rsplit("_", 1)[1])]]}
        elif f.stem in BAD:
            out[f"dog/{f.name}"] = {"wh": [1, 1], "boxes": []}
    return out


def camera_dogs():
    with open(ROOT / "dataset" / "manifest_v7.csv", encoding="utf-8") as fh:
        return {"neg_" + r["file"][:-4] for r in csv.DictReader(fh)
                if r["file"].startswith("camera_other") and re.search(r"familiaris|\bdog\b", r["attribution"])}


def fix_old(out):
    """Dog boxes for the older photos that show dogs. A photo without a sure box is taken out of the set."""
    coco, cams, todo, wrote, gone = coco_boxes(), camera_dogs(), [], 0, 0
    for s in ("train", "val", "test"):
        for f in sorted((out / "images" / s).glob("neg_*.jpg")):
            stem = f.stem.removesuffix("_ir")
            if stem.startswith("neg_canis_familiaris_") or stem in cams:
                todo.append((s, f, stem, None))
            elif stem.startswith("neg_coco") and int(stem.rsplit("_", 1)[1]) in coco:
                todo.append((s, f, stem, coco[int(stem.rsplit("_", 1)[1])]))
    cache = json.loads(OLD_DOGS.read_text()) if OLD_DOGS.exists() else {}
    ask = [t for t in todo if t[3] is None and not t[1].stem.endswith("_ir") and t[2] not in cache]
    if ask:
        from ultralytics import YOLO
        model = YOLO(str(v7.WEIGHTS))
        for _, f, stem, _ in ask:
            whole, small = v7.look(model, f, 640), v7.look(model, f, 1280)
            cache[stem] = whole + [b for b in small if all(v7.inside(b[0], w[0]) < 0.5 for w in whole)]
        OLD_DOGS.write_text(json.dumps(cache))
    review = []
    for s, f, stem, boxes in todo:
        h, w = cv2.imread(str(f)).shape[:2]
        if boxes is None:
            found = cache[stem]
            sure = stem not in BAD and max((b[1] for b in found), default=0) >= v7.SURE
            boxes = v2.merge(clean({"wh": [w, h], "boxes": found})) if sure else []
        label = out / "labels" / s / f"{f.stem}.txt"
        label.unlink()                      # a hard link: writing into it would change the v7 set too
        if not boxes:
            f.unlink()
            gone += 1
            continue
        label.write_text("".join(f"{DOG} {(a + c) / 2 / w:.6f} {(b + d) / 2 / h:.6f} {(c - a) / w:.6f} {(d - b) / h:.6f}\n"
                                 for a, b, c, d in boxes))
        wrote += 1
        if not f.stem.endswith("_ir"):
            review.append((f, "old_dog", [tuple(b) for b in boxes]))
    print(f"older dog photos: {wrote} got dog boxes, {gone} left out (no sure box)")
    old_review.extend(review)


old_review = []

if __name__ == "__main__":
    v2.autolabel, base.fix_old = autolabel, fix_old
    sheets = v2.write_review_sheets
    v2.write_review_sheets = lambda review: sheets(review + old_review)
    base.main()
