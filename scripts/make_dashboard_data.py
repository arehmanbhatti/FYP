"""
Numbers and photos for the dashboard's Species and Model performance pages.

Reads the project's own results, so the dashboard never shows a figure that is typed in by hand:
  runs/species_v3/results.csv             training curve
  data/results/v2_evaluation.md           v1 / v2 / v12 on the test split
  data/results/v3_evaluation.md           v2 / v3, per species, false alarms
  data/results/week2_day7_holdout.md      sound alarm on held-out sounds
  data/yolo_dataset_v3/                   photos per species
and runs the v3 model once on the v2 test split for the confusion matrix.

Writes frontend/src/data/model.json and frontend/public/species/*.jpg. Run it again after a new training.

Usage:
    python scripts/make_dashboard_data.py
"""

import csv
import json
import re
import shutil
from pathlib import Path

import cv2
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent.parent
RESULTS, RUN, DATA = ROOT / "data" / "results", ROOT / "runs" / "species_v3", ROOT / "data" / "yolo_dataset_v3"
OUT = ROOT / "frontend" / "src" / "data" / "model.json"
PHOTOS = ROOT / "frontend" / "public" / "species"
CONF = 0.30      # the pipeline's own threshold
# picked by eye: one clear photo of a live animal per species (iNaturalist observation id)
PICK = {"leopard": 121559715, "chinkara": 306191574, "wild_boar": 410536, "striped_hyena": 36373790,
        "golden_jackal": 246512496, "indian_peafowl": 149135754, "nilgai": 42128270, "mugger": 268750224}


def tables(path):
    """Every markdown table in a file as a list of {column: cell}."""
    out, head = [], None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            head = None
            continue
        cells = [c.strip().strip("*") for c in line.strip().strip("|").split("|")]
        if head is None:
            head = cells
            out.append([])
        elif not set("".join(cells)) <= set("-: "):
            out[-1].append(dict(zip(head, cells)))
    return out


def num(text):
    return float(re.search(r"\d+(?:\.\d+)?", text).group())


def history():
    """v1, v2 and v12 on the same photos (without the ones v1 had seen), each at its own best threshold."""
    return [{"model": r["Model"], "map50": num(r["mAP@50"]), "precision": num(r["precision"]),
             "recall": num(r["recall"]), "false_alarms": num(next(v for k, v in r.items() if "false alarm" in k)),
             "night_recall": num(next(v for k, v in r.items() if "IR" in k))}
            for r in tables(RESULTS / "v2_evaluation.md")[0]]


def curve():
    with open(RUN / "results.csv", newline="") as fh:
        rows = [{k.strip(): v for k, v in r.items()} for r in csv.DictReader(fh)]
    return [{"epoch": int(r["epoch"]), "map50": round(float(r["metrics/mAP50(B)"]), 3),
             "precision": round(float(r["metrics/precision(B)"]), 3),
             "recall": round(float(r["metrics/recall(B)"]), 3),
             "train_loss": round(float(r["train/cls_loss"]), 3), "val_loss": round(float(r["val/cls_loss"]), 3)}
            for r in rows]


def photo_counts(names):
    out = {n: {} for n in names}
    for split in ("train", "val", "test"):
        files = [f.stem for f in (DATA / "images" / split).glob("*.jpg")]
        for n in names:
            mine = [f for f in files if f.startswith(n + "_")]
            out[n][split] = sum(not f.endswith("_ir") for f in mine)
            if split == "train":
                out[n]["night"] = sum(f.endswith("_ir") for f in mine)
    total = {s: len(list((DATA / "images" / s).glob("*.jpg"))) for s in ("train", "val", "test")}
    total["negatives"] = len(list((DATA / "images" / "train").glob("neg_*.jpg")))
    return out, total


def confusion(names):
    import evaluate_v2 as e2
    m = YOLO(str(RUN / "weights" / "best.pt")).val(data=str(e2.DATA / "data_local.yaml"), split="test", imgsz=e2.IMGSZ,
                                                   conf=CONF, verbose=False, plots=True, workers=2, exist_ok=True,
                                                   project=str(ROOT / "runs"), name="dashboard_val")
    shutil.rmtree(ROOT / "runs" / "dashboard_val", ignore_errors=True)      # only the matrix is needed
    # ultralytics: rows = predicted, columns = true, last = background. Turned so that rows = true.
    return {"labels": names, "rows": [[int(v) for v in row] for row in m.confusion_matrix.matrix.T]}


def photos():
    credit = {}
    for name in ("attribution.csv", "manifest_v2.csv"):
        with open(ROOT / "data" / "dataset" / name, newline="", encoding="utf-8") as fh:
            credit |= {r["file"]: r for r in csv.DictReader(fh)}
    PHOTOS.mkdir(parents=True, exist_ok=True)
    out = {}
    for sp, oid in PICK.items():
        f = f"{sp}_{oid}.jpg"
        im = cv2.imread(str(ROOT / "data" / "dataset" / sp / f))
        k = 900 / im.shape[1]
        cv2.imwrite(str(PHOTOS / f"{sp}.jpg"), cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA),
                    [cv2.IMWRITE_JPEG_QUALITY, 82])
        r = credit[f]
        out[sp] = {"credit": r["attribution"], "licence": r["license"], "url": r["source_url"]}
    return out


def main():
    a, per_species, negatives, new, clips = tables(RESULTS / "v3_evaluation.md")
    names = [r["Species"] for r in per_species]
    pair = lambda s: [float(x) for x in s.split("/")]
    counts, total = photo_counts(names)
    held = tables(RESULTS / "week2_day7_holdout.md")[0]
    data = {
        "conf": CONF,
        "species": {r["Species"]: {"precision": pair(r["v3"])[0], "recall": pair(r["v3"])[1],
                                   "v2_precision": pair(r["v2"])[0], "v2_recall": pair(r["v2"])[1],
                                   "photos": counts[r["Species"]]} for r in per_species},
        "models": [{"model": r["Model"], "conf": num(r["conf"]), "map50": num(r["mAP@50"]),
                    "map": num(r["mAP@50-95"]), "precision": num(r["precision"]), "recall": num(r["recall"]),
                    "false_alarms": int(num(r["false alarm on negatives"]))} for r in a],
        "history": history(),
        "negatives": [{"group": r["Negative type"], "v2": r["v2"], "v3": r["v3"]} for r in negatives],
        "new_photos": [{"group": r["Group"], "v2": r["v2"], "v3": r["v3"]} for r in new],
        "clips": [{"clip": r["Clip"], "expected": r["expected"], "v3": r["v3"]} for r in clips],
        "sound": [{"sound": r["sound"], "alarm": int(num(r["held-out clips"])),
                   "range": re.search(r"\((.+)\)", r["held-out clips"]).group(1), "n": int(r["n held out"])}
                  for r in held],
        "photos": total, "curve": curve(), "confusion": confusion(names), "credits": photos(),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: data[k] for k in ("species", "models", "sound", "photos", "confusion", "credits")}, indent=0)[:6000])


if __name__ == "__main__":
    main()
