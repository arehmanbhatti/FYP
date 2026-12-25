"""
v4 vs v7 species model, on photos neither was trained on. Same method as evaluate_v4.py, whose code is used here.

B also holds the camera-trap photos of v7's test part, night and day apart. Their cameras have no photo in the
training part, but they come from the same library, which v4 never saw: a win there is expected, A and D show
whether the older photos and the clips got better or worse.

Usage:
    python scripts/evaluate_v7.py
"""

import json

import evaluate_v4 as base

V7 = base.ROOT / "data" / "yolo_dataset_v7"
plain = base.test_groups


def groups(root):
    if root != V7:
        return plain(root)
    out = {}
    for stem, (group, split, night) in json.loads((root / "new_photos.json").read_text()).items():
        if split == "test":
            when = "night" if night else "day"
            name = f"neg {group[4:]} {when}" if group.startswith("neg ") else f"camera trap {group}, {when}"
            out.setdefault(name, []).append(root / "images" / "test" / f"{stem}.jpg")
    return dict(sorted(out.items()))


base.test_groups = groups
base.NEW_SETS = base.NEW_SETS + [base.ROOT / "data" / "yolo_dataset_v5", V7]
base.MODELS = {v: base.ROOT / "runs" / f"species_{v}" / "weights" / "best.pt" for v in ("v4", "v7")}
base.OUT = base.ROOT / "data" / "results" / "v7_evaluation.md"
base.CONF, base.CHOSEN = 0.40, {"v4": 0.40}

if __name__ == "__main__":
    base.main()
