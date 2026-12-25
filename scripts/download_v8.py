"""
v8 data - dogs as a ninth name, more golden jackal and peafowl, more elk.

Why: a black dog was called "wild boar", and a dog check with another model cost one jackal in ten
(compare_dog_check.py), so the species model has to learn the difference itself. Jackal and peafowl are the
species it misses most, and elk are still called nilgai.

Adds, next to the older photos (which are not touched):
  data/dataset_v8/<golden_jackal | indian_peafowl | dog>/   dogs from iNaturalist, COCO train2017 and LILA camera traps
  data/negatives_v8/<cervus_canadensis | cervus_elaphus>/
  data/dataset_v8/coco_dog_boxes.json    COCO's own dog boxes, also for the COCO photos already in the older sets
Listed with licence in data/dataset/manifest_v8.csv.

Usage:
    python scripts/download_v8.py                      # can be stopped and started again
    python scripts/download_v8.py --camera dogs.csv    # rows "canis familiaris" of the LILA list, see download_v7.py
"""

import csv
import io
import json
import random
import sys
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import download_more as dm
import download_v4 as d4
import download_v7 as d7

ROOT = dm.ROOT
SPECIES = {"golden_jackal": 900, "indian_peafowl": 800}
LOOKALIKES = {"cervus_canadensis": 300, "cervus_elaphus": 150}
DOGS_INAT, DOGS_COCO = 700, 600
DOGS_CAMERA = 80                    # from each camera-trap collection
SIZE = (0.03, 0.60)                 # share of a COCO photo the biggest dog takes up
PETS = {"quality_grade": "casual"}  # iNaturalist never gives "research" to domestic animals


def rows_of(obs, group, folder, key):
    out = []
    for o in obs:
        p = o["photos"][0]
        url = p["url"].replace("square", "large")
        out.append((group, folder / f"{key}_{o['id']}.jpg", url,
                    [o["id"], url, p["license_code"], p["attribution"], o["uri"]]))
    return out


def coco_dogs():
    """Jobs for new dog photos; writes the dog boxes of every COCO photo in our sets."""
    boxes_file = ROOT / "dataset_v8" / "coco_dog_boxes.json"
    picked = ROOT / "dataset_v8" / "coco_picked.json"
    if not (boxes_file.exists() and picked.exists()):
        with urllib.request.urlopen(d4.COCO_ZIP, timeout=60) as r:
            data = r.read()
        used = {int(f.stem) for f in (ROOT / "negatives" / "coco128").glob("*.jpg")}
        used |= {int(f.stem.rsplit("_", 1)[1]) for f in (ROOT / "negatives_v5" / "coco_dark_person").glob("*.jpg")}
        boxes, new = {}, []
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for part in ("train2017", "val2017"):
                d = json.loads(z.read(f"annotations/instances_{part}.json"))
                dog = next(c["id"] for c in d["categories"] if c["name"] == "dog")
                images, lic = {i["id"]: i for i in d["images"]}, {x["id"]: x["name"] for x in d["licenses"]}
                found, crowd = {}, set()
                for a in d["annotations"]:
                    if a["category_id"] == dog:
                        found.setdefault(a["image_id"], []).append(a["bbox"])
                        if a["iscrowd"]:
                            crowd.add(a["image_id"])
                boxes |= {str(i): b for i, b in found.items()}
                if part == "train2017":
                    fits = [i for i in sorted(found) if i not in used and i not in crowd and SIZE[0] <= max(
                        w * h for _, _, w, h in found[i]) / (images[i]["width"] * images[i]["height"]) <= SIZE[1]]
                    for i in fits[::max(1, len(fits) // DOGS_COCO)][:DOGS_COCO]:
                        im = images[i]
                        new.append([i, im["coco_url"], lic[im["license"]], "Flickr photo via COCO train2017",
                                    im["flickr_url"]])
        boxes_file.write_text(json.dumps(boxes))
        picked.write_text(json.dumps(new))
    return [("coco", ROOT / "dataset_v8" / "dog" / f"dog_coco_{m[0]}.jpg", m[1], m) for m in json.loads(picked.read_text())]


def camera_jobs(path):
    by_set, rows = {}, []
    for (name, _, _), L in d7.read(path).items():
        by_set.setdefault(name, []).extend(L)
    for name, L in sorted(by_set.items()):
        rows += d7.pick(L, DOGS_CAMERA * (2 if name.startswith("WCS") else 1), random.Random(48))
    return [("species", ROOT / "dataset_v8" / "dog" / f"dog_ct_{i:05d}.jpg", r) for i, r in enumerate(rows)]


def main():
    dm.UA = {"User-Agent": "wildlife-dataset/1.0"}
    (ROOT / "dataset_v8").mkdir(exist_ok=True)
    manifest = ROOT / "dataset" / "manifest_v8.csv"
    rows = list(csv.DictReader(open(manifest, encoding="utf-8"))) if manifest.exists() else []

    def save(new):
        rows.extend(r for r in new if r)
        with open(manifest, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, d4.FIELDS)
            w.writeheader()
            w.writerows(rows)

    if "--camera" in sys.argv:
        have = {r["file"] for r in rows}
        jobs = [j for j in camera_jobs(sys.argv[sys.argv.index("--camera") + 1]) if j[1].name not in have]
        with ThreadPoolExecutor(max_workers=12) as pool:
            got = list(pool.map(d7.fetch, jobs))
        save(g for g in got if isinstance(g, dict))
        print(f"camera dogs: {sum(isinstance(g, dict) for g in got)} of {len(jobs)}\ndone, {len(rows)} photos in the manifest")
        return

    wanted = [("species", k, dm.TARGETS[k], n, {}) for k, n in SPECIES.items()]
    wanted += [("species", "dog", None, DOGS_INAT, PETS)]
    wanted += [("lookalike", k, None, n, {}) for k, n in LOOKALIKES.items()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for group, key, tid, n, extra in wanted:
            need = n - sum(r["file"].startswith(key + "_") and "inaturalist" in r["source_url"] for r in rows)
            if need <= 0:
                continue
            old = "canis_familiaris" if key == "dog" else key
            tid = tid or dm.taxon_id(old.replace("_", " "))
            skip, people = d4.known_ids(old, 8, rows), Counter()
            skip |= {int(r["observation_id"]) for r in rows if r["file"].startswith(key + "_")}
            obs = d4.listing(tid, need, skip, d4.ALIVE | extra, people)
            alive = len(obs)
            if alive < need:
                obs += d4.listing(tid, need - alive, skip, extra, people)
            jobs = rows_of(obs, group, ROOT / ("dataset_v8" if group == "species" else "negatives_v8") / key, key)
            print(f"{group} {key}: {len(jobs)} to fetch ({alive} tagged alive, {len(people)} photographers)", flush=True)
            for i in range(0, len(jobs), 100):
                save(pool.map(d4.fetch, jobs[i:i + 100]))
                print(f"  {key} {min(i + 100, len(jobs))}/{len(jobs)}", flush=True)
        have = {r["file"] for r in rows}
        jobs = [j for j in coco_dogs() if j[1].name not in have]
        for i in range(0, len(jobs), 100):
            save(pool.map(d4.fetch, jobs[i:i + 100]))
            print(f"  coco dogs {min(i + 100, len(jobs))}/{len(jobs)}", flush=True)
    print(f"done, {len(rows)} photos in the manifest", flush=True)


if __name__ == "__main__":
    main()
