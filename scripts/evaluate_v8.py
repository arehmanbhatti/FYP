"""
v4 (in use) vs v8 species model, on photos neither was trained on. Same method as evaluate_v7.py.

v8 has a ninth name, "dog". Where a dog and a species box cover the same object only the surer one counts, and a dog
answer is no species answer: it can lose an animal, but it is not a false alarm. A dog box is counted on its own at the
end: how many dogs are called dog, and which other animals are.

Usage:
    python scripts/evaluate_v8.py
"""

from collections import Counter

import cv2
from ultralytics import YOLO

import evaluate_v7 as e7
from evaluate_v2 import FLOOR, IMGSZ

base, e2 = e7.base, e7.base.e2
V8 = base.ROOT / "data" / "yolo_dataset_v8"
DOG = 8
v7_groups = base.test_groups
base.test_groups = lambda root: base_groups(root) if root == V8 else v7_groups(root)
base.NEW_SETS = [V8, *base.NEW_SETS]
base.MODELS = {v: base.ROOT / "runs" / f"species_{v}" / "weights" / "best.pt" for v in ("v4", "v8")}
base.OUT = base.ROOT / "data" / "results" / "v8_evaluation.md"
base.CONF, base.CHOSEN = 0.40, {"v4": 0.40}


def base_groups(root):
    """The new jackals, peafowl, elk and red deer. New dogs come under "neg": no species name is right there."""
    return {("neg new dog" if g == "dog" else g.replace("neg ", "neg new ") if g.startswith("neg ") else f"new {g}"): f
            for g, f in e7.plain(root).items()}


def predict(model, files, ir=False, dogs=False):
    out = {}
    for f in files:
        r = model.predict(str(f), conf=FLOOR, imgsz=IMGSZ, agnostic_nms=len(model.names) > DOG, verbose=False)[0]
        out[f.stem] = [(int(b.cls[0]), float(b.conf[0]), tuple(b.xyxyn[0].tolist())) for b in r.boxes
                       if (int(b.cls[0]) == DOG) == dogs]
    return out


e2.predict = predict


def dog_table():
    model, rows, n = YOLO(str(base.MODELS["v8"])), Counter(), Counter()
    files = sorted((V8 / "images" / "test").glob("*.jpg"))
    for stem, x in predict(model, files, dogs=True).items():
        label = (V8 / "labels" / "test" / f"{stem}.txt").read_text()
        kind = "dogs" if label.startswith(f"{DOG} ") else (
            stem.removeprefix("neg_").rstrip("0123456789").rstrip("_").removesuffix("_ct"))
        n[kind] += 1
        rows[kind] += any(c >= 0.40 for _, c, _ in x)
    return ["\n### E. v8 only: test photos in which it says \"dog\" (0.40)\n", "| Photos of | called dog |", "|---|---|"] + [
        f"| {k} | {rows[k]} / {n[k]} |" for k, _ in rows.most_common() if rows[k]]


if __name__ == "__main__":
    base.main()
    lines = dog_table()
    with open(base.OUT, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
