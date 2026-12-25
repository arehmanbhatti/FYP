"""
v7 data - real camera-trap photos: night, blur, half an animal at the edge of the picture.

Why: v5 and v6 showed that more clear iNaturalist photos no longer help on video.

Source: the LILA BC camera-trap library (https://lila.science), Community Data License Agreement, permissive
variant. It has leopard, wild boar (partly feral pigs) and striped hyena; none of the other five species.

Adds, next to the older photos (which are not touched):
  data/dataset_v7/<species>/          leopard, wild_boar, striped_hyena
  data/negatives_v7/camera_other/     other animals from the same kind of cameras
  data/negatives_v7/camera_empty/     pictures without an animal
Listed in data/dataset/manifest_v7.csv. "attribution" holds the camera, so that all photos of one camera end up in
the same split. At most one photo per burst and a few per camera are taken.

Input: two extracts of https://lila.science/public/lila_image_urls_and_labels.csv.zip (rows of our species, and a
random sample of rows of other animals / empty pictures).

Usage:
    python scripts/download_v7.py species.csv others.csv      # can be stopped and started again
"""

import csv
import random
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

import download_v4 as d4
from download_more import ROOT

LICENCE = "CDLA-Permissive-1.0"
LONG_SIDE = 1280
# {species: {dataset: photos}}. Left out on purpose: Island Conservation (pink farm pigs), Missouri (one camera, deer
# labelled as boar), Snapshot Safari 2024 hyenas (they look like aardwolves)
WANTED = {
    "wild_boar": {"SWG Camera Traps": 450, "WCS Camera Traps": 200, "NACTI": 200,
                  "Felidae Conservation Fund 2020-2025": 150, "Trail Camera Images of New Zealand Animals": 170,
                  "Wellington Camera Traps": 30},
    "leopard": {"Snapshot Safari 2024 Expansion": 550, "WCS Camera Traps": 280, "Snapshot Serengeti": 260,
                "Nkhotakota Camera Traps": 50, "Snapshot Enonkishu": 10},
    "striped_hyena": {"WCS Camera Traps": 330, "Snapshot Serengeti": 170},
}
LATIN = {"wild_boar": "sus scrofa", "leopard": "panthera pardus", "striped_hyena": "hyaena hyaena"}
OTHER, EMPTY = 550, 250


def pick(rows, n, rng):
    """n rows spread over the cameras: one per burst, cameras take turns."""
    cameras = defaultdict(dict)
    for r in rows:
        cameras[r["location_id"]].setdefault(r["sequence_id"], r)
    piles = [rng.sample(list(c.values()), len(c)) for c in cameras.values()]
    rng.shuffle(piles)
    out = []
    while piles and len(out) < n:
        out += [p.pop() for p in piles]
        piles = [p for p in piles if p]
    return out[:n]


def read(path):
    by_set = defaultdict(list)
    with open(path, encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh, fieldnames=HEAD):
            if r["url_gcp"] and r["url_gcp"].startswith("http"):
                by_set[r["dataset_name"], r["scientific_name"], r["original_label"].lower()].append(r)
    return by_set


HEAD = ("dataset_name,url_gcp,url_aws,url_azure,image_id,sequence_id,location_id,frame_num,original_label,"
        "scientific_name,common_name,datetime").split(",")


def fetch(job):
    group, path, r = job
    if not path.exists():
        try:
            url = urllib.parse.quote(r["url_gcp"], safe=":/%")
            req = urllib.request.Request(url, headers={"User-Agent": "wildlife-dataset/1.0"})
            with urllib.request.urlopen(req, timeout=60) as f:
                img = cv2.imdecode(np.frombuffer(f.read(), np.uint8), cv2.IMREAD_COLOR)
            k = LONG_SIDE / max(img.shape[:2])
            if k < 1:
                img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
            path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(path), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        except Exception as e:
            return f"{path.name}: {type(e).__name__}"
    # ", some rights" is where build_yolo_dataset_v4.person() cuts the text
    return dict(zip(d4.FIELDS, [group, path.name, r["image_id"], r["url_gcp"], LICENCE,
                                f"camera {r['location_id']}, some rights: {r['original_label']}", "https://lila.science"]))


def main():
    rng = random.Random(47)
    ours, others = read(sys.argv[1]), read(sys.argv[2])
    jobs = []

    def add(group, folder, key, rows):
        for i, r in enumerate(rows):
            jobs.append((group, ROOT / folder / key / f"{key}_ct_{i:05d}.jpg", r))

    for sp, sets in WANTED.items():
        rows = []
        for name, n in sets.items():
            rows += pick([r for (d, s, _), L in ours.items() if d == name and s == LATIN[sp] for r in L], n, rng)
        add("species", "dataset_v7", sp, rows)
    labels = defaultdict(list)
    for (_, s, label), L in others.items():
        if s not in LATIN.values():
            labels["empty" if label == "empty" else s or label].extend(L)
    empty = labels.pop("empty", [])
    per = OTHER // max(1, len(labels)) + 1
    rows = [r for L in labels.values() for r in pick(L, per, rng)]
    rest = [r for L in labels.values() for r in L]
    have = {r["image_id"] for r in rows}
    rows += pick([r for r in rest if r["image_id"] not in have], max(0, OTHER - len(rows)), rng)
    add("lookalike", "negatives_v7", "camera_other", rows[:OTHER])
    by_set = defaultdict(list)
    for r in empty:
        by_set[r["dataset_name"]].append(r)
    add("lookalike", "negatives_v7", "camera_empty",
        [r for L in by_set.values() for r in pick(L, EMPTY // len(by_set) + 1, rng)])
    print(Counter(j[1].parent.name for j in jobs), flush=True)
    print({k: len(v) for k, v in labels.items()}, flush=True)

    done, failed = [], []
    with ThreadPoolExecutor(max_workers=12) as pool:
        for n, r in enumerate(pool.map(fetch, jobs), 1):
            (done if isinstance(r, dict) else failed).append(r)
            if n % 100 == 0:
                print(f"{n}/{len(jobs)} photos, {len(failed)} failed", flush=True)
    with open(ROOT / "dataset" / "manifest_v7.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, d4.FIELDS)
        w.writeheader()
        w.writerows(done)
    print(f"done, {len(done)} photos, {len(failed)} failed {failed[:5]}", flush=True)


if __name__ == "__main__":
    main()
