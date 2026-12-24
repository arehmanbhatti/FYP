"""
v3 training set = the v2 set, unchanged, plus the photos of scripts/download_v3.py.

v2 photos keep their split, so the v2 test split stays unseen and v2 / v3 can be compared on it.
New photos use the same rules as v2: two-detector boxes for nilgai, empty labels for look-alikes,
about 70 / 15 / 15 split, synthetic IR copies of part of the training photos.
The split goes by photographer, not by photo: one person often uploads several shots of the same animal,
and those must not end up on both sides.

Usage:
    python scripts/build_yolo_dataset_v3.py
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
V2, OUT = ROOT / "yolo_dataset_v2", ROOT / "yolo_dataset_v3"
NILGAI = v2.CLASSES.index("nilgai")


ANON = "no rights reserved"  # CC0 photos often carry no name: those are split by file name


def v2_photographers():
    """{photographer: split} for people with photos in v2, so a new photo joins the side they are already on."""
    out = {}
    for name in ("attribution.csv", "manifest_v2.csv"):
        with open(ROOT / "dataset" / name, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                s = v2.split_of(r["file"].replace("\\", "/").split("/")[-1])
                who = r["attribution"]
                if who.lower().startswith(ANON):
                    continue
                out[who] = "train" if "train" in (s, out.get(who)) else s
    return out


def main():
    v2.CACHE = ROOT / "results" / "autolabels_v3.json"
    files = sorted((ROOT / "dataset_v3" / "nilgai").glob("*.jpg"))
    cache = v2.autolabel({"nilgai": files})

    if OUT.exists():
        shutil.rmtree(OUT)
    for kind in ("images", "labels"):
        for s in ("train", "val", "test"):
            (OUT / kind / s).mkdir(parents=True)
            for f in (V2 / kind / s).iterdir():
                os.link(f, OUT / kind / s / f.name)

    with open(ROOT / "dataset" / "manifest_v3.csv", encoding="utf-8") as fh:
        manifest = {r["file"]: r for r in csv.DictReader(fh)}
    known = v2_photographers()
    rng = np.random.default_rng(43)
    stats, review, groups = Counter(), [], {}

    def add(f, name, text, group, ir_share):
        who = manifest[f.name]["attribution"]
        who = f.name if who.lower().startswith(ANON) else who
        s = known.get(who) or v2.split_of(who)
        shutil.copy(f, OUT / "images" / s / name)
        stem = name[:-4]
        (OUT / "labels" / s / f"{stem}.txt").write_text(text)
        stats[group, s] += 1
        groups[stem] = [group, s]
        if s == "train" and rng.random() < ir_share:
            cv2.imwrite(str(OUT / "images" / s / f"{stem}_ir.jpg"), v2.to_ir(cv2.imread(str(f)), rng))
            (OUT / "labels" / s / f"{stem}_ir.txt").write_text(text)
            stats[group, "ir"] += 1

    for f in files:
        group = "nilgai " + manifest[f.name]["group"]
        boxes = v2.merge(cache[f"nilgai/{f.name}"])
        if not boxes:
            stats[group, "dropped"] += 1
            continue
        w, h = cache[f"nilgai/{f.name}"]["wh"]
        text = "".join(f"{NILGAI} {(a + c) / 2 / w:.6f} {(b + d) / 2 / h:.6f} {(c - a) / w:.6f} {(d - b) / h:.6f}\n"
                       for a, b, c, d in boxes)
        add(f, f.name, text, group, v2.IR_SHARE)
        review.append((f, group.replace(" ", "_"), boxes))
    for folder in sorted((ROOT / "negatives_v3").iterdir()):
        for f in sorted(folder.glob("*.jpg")):
            add(f, f"neg_{f.name}", "", "look-alikes", v2.IR_SHARE / 2)

    names = "\n".join(f"  {i}: {sp}" for i, sp in enumerate(v2.CLASSES))
    (OUT / "data.yaml").write_text(f"path: {OUT.as_posix()}\ntrain: images/train\nval: images/val\n"
                                   f"test: images/test\nnames:\n{names}\n")
    (OUT / "new_photos.json").write_text(json.dumps(groups))

    sheets = ROOT / "results" / "v2_review"
    keep = sheets.with_name("v2_review_keep")      # write_review_sheets() always clears v2_review
    if sheets.exists():
        sheets.rename(keep)
    v2.write_review_sheets(review)
    shutil.rmtree(sheets.with_name("v3_review"), ignore_errors=True)
    sheets.rename(sheets.with_name("v3_review"))
    if keep.exists():
        keep.rename(sheets)

    lines = ["## Photos added for v3\n", "| Group | dropped (no box) | train | +IR copies | val | test |", "|---|---|---|---|---|---|"]
    for g in sorted({g for g, _ in stats}):
        lines.append(f"| {g} | " + " | ".join(str(stats[g, k]) for k in ("dropped", "train", "ir", "val", "test")) + " |")
    lines.append("\nWhole v3 set (v2 + new): " + ", ".join(
        f"{s} {len(list((OUT / 'images' / s).iterdir()))}" for s in ("train", "val", "test")) + " images.")
    (ROOT / "results" / "v3_dataset_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
