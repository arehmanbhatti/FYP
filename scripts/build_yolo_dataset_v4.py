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
NEW, OLD = "v4", "v3"               # build_yolo_dataset_v5.py sets its own, also the three below
OLD_MANIFESTS = ("attribution.csv", "manifest_v2.csv", "manifest_v3.csv")
SEED = 44
SKIP = set()                         # observation ids whose boxes sit on another animal, found by eye
IR_SHARE = 0.20                     # the old boar / jackal photos already have IR copies
GRAY = 12                           # mean colour saturation below this: a real night (IR) photo


def person(attribution):
    """Photographer without the licence text: the same person can use several licences. None if unnamed."""
    who = attribution.split(", some rights")[0].split(", no rights")[0].strip()
    return None if not who or who.lower().startswith("no rights") or "COCO" in who else who


def photographers():
    """{photographer: split} of everybody with photos in the older set."""
    old = ROOT / f"yolo_dataset_{OLD}"
    placed = {f.stem: s for s in ("train", "val", "test") for f in (old / "images" / s).iterdir()}
    out = {}
    for name in OLD_MANIFESTS:
        with open(ROOT / "dataset" / name, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                stem, who = r["file"].replace("\\", "/").split("/")[-1][:-4], person(r["attribution"])
                s = placed.get(stem) or placed.get(f"neg_{stem}")
                if who and s:
                    out[who] = "train" if "train" in (s, out.get(who)) else s
    return out


def fix_old(out):
    """For a later version that has to change labels of older photos (build_yolo_dataset_v8.py)."""


def main():
    old, out = ROOT / f"yolo_dataset_{OLD}", ROOT / f"yolo_dataset_{NEW}"
    v2.CACHE = ROOT / "results" / f"autolabels_{NEW}.json"
    with open(ROOT / "dataset" / f"manifest_{NEW}.csv", encoding="utf-8") as fh:
        manifest = {r["file"]: r for r in csv.DictReader(fh)}
    files = {d.name: sorted(f for f in d.glob("*.jpg") if f.name in manifest)
             for d in sorted(p for p in (ROOT / f"dataset_{NEW}").iterdir() if p.is_dir())}
    cache = v2.autolabel(files)
    known = photographers()

    if out.exists():
        shutil.rmtree(out)
    for kind in ("images", "labels"):
        for s in ("train", "val", "test"):
            (out / kind / s).mkdir(parents=True)
            for f in (old / kind / s).iterdir():
                os.link(f, out / kind / s / f.name)

    rng = np.random.default_rng(SEED)
    stats, review, groups = Counter(), [], {}

    def add(f, name, text, group, ir_share):
        img = cv2.imread(str(f))
        if img is None:
            stats[group, "dropped"] += 1
            return
        who = person(manifest[f.name]["attribution"])
        s = known.get(who) or v2.split_of(who or f.name)
        shutil.copy(f, out / "images" / s / name)
        stem = name[:-4]
        (out / "labels" / s / f"{stem}.txt").write_text(text)
        night = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)[..., 1].mean() < GRAY
        stats[group, s] += 1
        stats[group, "night"] += night
        groups[stem] = [group, s, bool(night)]
        if s == "train" and not night and rng.random() < ir_share:
            cv2.imwrite(str(out / "images" / s / f"{stem}_ir.jpg"), v2.to_ir(img, rng))
            (out / "labels" / s / f"{stem}_ir.txt").write_text(text)
            stats[group, "ir"] += 1

    for sp, photos in files.items():
        cid = v2.CLASSES.index(sp)
        for f in photos:
            entry = cache[f"{sp}/{f.name}"]
            boxes = [] if int(f.stem.rsplit("_", 1)[1]) in SKIP else v2.merge(entry)
            if not boxes:
                stats[sp, "dropped"] += 1
                continue
            w, h = entry["wh"]
            text = "".join(f"{cid} {(a + c) / 2 / w:.6f} {(b + d) / 2 / h:.6f} {(c - a) / w:.6f} {(d - b) / h:.6f}\n"
                           for a, b, c, d in boxes)
            add(f, f.name, text, sp, IR_SHARE)
            review.append((f, sp, boxes))
    for folder in sorted(d for d in (ROOT / f"negatives_{NEW}").iterdir() if d.is_dir()):
        for f in sorted(f for f in folder.glob("*.jpg") if f.name in manifest):
            add(f, f"neg_{f.name}", "", f"neg {folder.name}", IR_SHARE / 2)

    fix_old(out)
    names = "\n".join(f"  {i}: {sp}" for i, sp in enumerate(v2.CLASSES))
    (out / "data.yaml").write_text(f"path: {out.as_posix()}\ntrain: images/train\nval: images/val\n"
                                   f"test: images/test\nnames:\n{names}\n")
    (out / "new_photos.json").write_text(json.dumps(groups))

    sheets = ROOT / "results" / "v2_review"
    keep = sheets.with_name("v2_review_keep")      # write_review_sheets() always clears v2_review
    if sheets.exists():
        sheets.rename(keep)
    v2.write_review_sheets(review)
    shutil.rmtree(sheets.with_name(f"{NEW}_review"), ignore_errors=True)
    sheets.rename(sheets.with_name(f"{NEW}_review"))
    if keep.exists():
        keep.rename(sheets)

    cols = ("dropped", "train", "ir", "val", "test", "night")
    lines = [f"## Photos added for {NEW}\n",
             "| Group | dropped (no box) | train | +IR copies | val | test | of these real night photos |",
             "|---|" + "---|" * len(cols)]
    for g in dict.fromkeys(g for g, _ in stats):
        lines.append(f"| {g} | " + " | ".join(str(stats[g, k]) for k in cols) + " |")
    lines.append(f"\nWhole {NEW} set ({OLD} + new): " + ", ".join(
        f"{s} {len(list((out / 'images' / s).iterdir()))}" for s in ("train", "val", "test")) + " images.")
    (ROOT / "results" / f"{NEW}_dataset_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
