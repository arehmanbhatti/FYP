"""
v4 training set = the v3 set, unchanged, plus the photos of scripts/download_v4.py.

Photos of v2 / v3 keep their split, so the old test split stays unseen and v3 / v4 can be compared on it.
New photos follow the v3 rules: boxes from two detectors for the species, empty labels for look-alikes and COCO
photos, synthetic IR copies of part of the training photos, about 70 / 15 / 15 by photographer. Somebody who
already has photos in the set stays on that side (train if they are on several).

Usage:
    python scripts/build_yolo_dataset_v4.py
"""

import csv
import json
import os
import shutil
from collections import Counter

import cv2
import numpy as np

import build_yolo_dataset_v2 as v2

ROOT = v2.ROOT
V3, OUT = ROOT / "yolo_dataset_v3", ROOT / "yolo_dataset_v4"
IR_SHARE = 0.20                     # the old boar / jackal photos already have IR copies
GRAY = 12                           # mean colour saturation below this: a real night (IR) photo


def person(attribution):
    """Photographer without the licence text: the same person can use several licences. None if unnamed."""
    who = attribution.split(", some rights")[0].split(", no rights")[0].strip()
    return None if not who or who.lower().startswith("no rights") or "COCO" in who else who


def photographers():
    """{photographer: split} of everybody with photos in the v3 set."""
    placed = {f.stem: s for s in ("train", "val", "test") for f in (V3 / "images" / s).iterdir()}
    out = {}
    for name in ("attribution.csv", "manifest_v2.csv", "manifest_v3.csv"):
        with open(ROOT / "dataset" / name, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                stem, who = r["file"].replace("\\", "/").split("/")[-1][:-4], person(r["attribution"])
                s = placed.get(stem) or placed.get(f"neg_{stem}")
                if who and s:
                    out[who] = "train" if "train" in (s, out.get(who)) else s
    return out


def main():
    v2.CACHE = ROOT / "results" / "autolabels_v4.json"
    with open(ROOT / "dataset" / "manifest_v4.csv", encoding="utf-8") as fh:
        manifest = {r["file"]: r for r in csv.DictReader(fh)}
    files = {d.name: sorted(f for f in d.glob("*.jpg") if f.name in manifest)
             for d in sorted((ROOT / "dataset_v4").iterdir())}
    cache = v2.autolabel(files)
    known = photographers()

    if OUT.exists():
        shutil.rmtree(OUT)
    for kind in ("images", "labels"):
        for s in ("train", "val", "test"):
            (OUT / kind / s).mkdir(parents=True)
            for f in (V3 / kind / s).iterdir():
                os.link(f, OUT / kind / s / f.name)

    rng = np.random.default_rng(44)
    stats, review, groups = Counter(), [], {}

    def add(f, name, text, group, ir_share):
        img = cv2.imread(str(f))
        if img is None:
            stats[group, "dropped"] += 1
            return
        who = person(manifest[f.name]["attribution"])
        s = known.get(who) or v2.split_of(who or f.name)
        shutil.copy(f, OUT / "images" / s / name)
        stem = name[:-4]
        (OUT / "labels" / s / f"{stem}.txt").write_text(text)
        night = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 1].mean() < GRAY
        stats[group, s] += 1
        stats[group, "night"] += night
        groups[stem] = [group, s, bool(night)]
        if s == "train" and not night and rng.random() < ir_share:
            cv2.imwrite(str(OUT / "images" / s / f"{stem}_ir.jpg"), v2.to_ir(img, rng))
            (OUT / "labels" / s / f"{stem}_ir.txt").write_text(text)
            stats[group, "ir"] += 1

    for sp, photos in files.items():
        cid = v2.CLASSES.index(sp)
        for f in photos:
            entry = cache[f"{sp}/{f.name}"]
            boxes = v2.merge(entry)
            if not boxes:
                stats[sp, "dropped"] += 1
                continue
            w, h = entry["wh"]
            text = "".join(f"{cid} {(a + c) / 2 / w:.6f} {(b + d) / 2 / h:.6f} {(c - a) / w:.6f} {(d - b) / h:.6f}\n"
                           for a, b, c, d in boxes)
            add(f, f.name, text, sp, IR_SHARE)
            review.append((f, sp, boxes))
    for folder in sorted(d for d in (ROOT / "negatives_v4").iterdir() if d.is_dir()):
        for f in sorted(f for f in folder.glob("*.jpg") if f.name in manifest):
            add(f, f"neg_{f.name}", "", f"neg {folder.name}", IR_SHARE / 2)

    names = "\n".join(f"  {i}: {sp}" for i, sp in enumerate(v2.CLASSES))
    (OUT / "data.yaml").write_text(f"path: {OUT.as_posix()}\ntrain: images/train\nval: images/val\n"
                                   f"test: images/test\nnames:\n{names}\n")
    (OUT / "new_photos.json").write_text(json.dumps(groups))

    sheets = ROOT / "results" / "v2_review"
    keep = sheets.with_name("v2_review_keep")      # write_review_sheets() always clears v2_review
    if sheets.exists():
        sheets.rename(keep)
    v2.write_review_sheets(review)
    shutil.rmtree(sheets.with_name("v4_review"), ignore_errors=True)
    sheets.rename(sheets.with_name("v4_review"))
    if keep.exists():
        keep.rename(sheets)

    cols = ("dropped", "train", "ir", "val", "test", "night")
    lines = ["## Photos added for v4\n",
             "| Group | dropped (no box) | train | +IR copies | val | test | of these real night photos |",
             "|---|" + "---|" * len(cols)]
    for g in dict.fromkeys(g for g, _ in stats):
        lines.append(f"| {g} | " + " | ".join(str(stats[g, k]) for k in cols) + " |")
    lines.append("\nWhole v4 set (v3 + new): " + ", ".join(
        f"{s} {len(list((OUT / 'images' / s).iterdir()))}" for s in ("train", "val", "test")) + " images.")
    (ROOT / "results" / "v4_dataset_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
