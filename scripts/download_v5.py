"""
v5 data - muggers, leopards, elk and people in dark clothes.

Why: v4 finds more boar and jackal than v3 but misses more muggers (recall 0.88 -> 0.74) and a few more leopards.
It still calls an elk "nilgai", and hikers in dark clothes "wild boar".

Adds, next to the older photos (which are not touched):
  data/dataset_v5/<species>/            new photos, those tagged "alive" on iNaturalist first
  data/negatives_v5/cervus_canadensis/  elk
  data/negatives_v5/coco_dark_person/   COCO train2017 photos of people with a backpack, the ones in dark clothes
None of these come from the test clips. Listed with licence in data/dataset/manifest_v5.csv.

Usage:
    python scripts/download_v5.py            # can be stopped and started again
"""

import csv
import io
import json
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import cv2

import download_more as dm
import download_v4 as d4

ROOT = dm.ROOT
SPECIES = {"mugger": 600, "leopard": 250}
LOOKALIKES = {"cervus_canadensis": 200}
PEOPLE, CANDIDATES = 600, 1500
DARK = 75                    # median brightness (0-255) of the upper body
SIZE = (0.02, 0.60)          # share of the photo the person takes up


def dark_people():
    """[(file, coco image, licence name)]: candidates are downloaded, the darkest-dressed ones kept."""
    folder = ROOT / "negatives_v5"
    picked = folder / "coco_people.json"
    if not picked.exists():
        with urllib.request.urlopen(d4.COCO_ZIP, timeout=60) as r:
            data = r.read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            d = json.loads(z.read("annotations/instances_train2017.json"))
        cat = {c["name"]: c["id"] for c in d["categories"]}
        lic = {x["id"]: x["name"] for x in d["licenses"]}
        images = {i["id"]: i for i in d["images"]}
        bags, person = set(), {}
        for a in d["annotations"]:
            i = a["image_id"]
            if a["category_id"] == cat["backpack"]:
                bags.add(i)
            elif a["category_id"] == cat["person"] and not a["iscrowd"]:
                if a["area"] > person.get(i, {"area": 0})["area"]:
                    person[i] = {"area": a["area"], "bbox": a["bbox"]}
        seen = {int(f.stem) for f in (ROOT / "negatives" / "coco128").glob("*.jpg")}     # partly in the test split
        out = []
        for i in sorted((bags & set(person)) - seen):
            im = images[i]
            if SIZE[0] <= person[i]["area"] / (im["width"] * im["height"]) <= SIZE[1]:
                out.append({"id": i, "url": im["coco_url"], "page": im["flickr_url"], "licence": lic[im["license"]],
                            "bbox": person[i]["bbox"]})
        picked.write_text(json.dumps(out))
    people = json.loads(picked.read_text())
    people = people[::max(1, len(people) // CANDIDATES)][:CANDIDATES]
    jobs = [("coco", folder / "coco_candidates" / f"coco_dark_person_{p['id']}.jpg", p["url"],
             [p["id"], p["url"], p["licence"], "Flickr photo via COCO train2017", p["page"]]) for p in people]
    return people, jobs


def darkness(path, bbox):
    im = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if im is None:
        return 255
    x, y, w, h = bbox
    body = im[int(y + 0.2 * h):int(y + 0.55 * h) + 1, int(x + 0.25 * w):int(x + 0.75 * w) + 1]
    return float(cv2.mean(body)[0]) if body.size else 255


def main():
    dm.UA = {"User-Agent": "wildlife-dataset/1.0"}
    (ROOT / "negatives_v5").mkdir(exist_ok=True)
    manifest = ROOT / "dataset" / "manifest_v5.csv"
    rows = list(csv.DictReader(open(manifest, encoding="utf-8"))) if manifest.exists() else []

    def save(new):
        rows.extend(r for r in new if r)
        with open(manifest, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, d4.FIELDS)
            w.writeheader()
            w.writerows(rows)

    wanted = [("species", k, dm.TARGETS[k], n) for k, n in SPECIES.items()]
    wanted += [("lookalike", k, None, n) for k, n in LOOKALIKES.items()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for group, key, tid, n in wanted:
            need = n - sum(r["file"].startswith(key + "_") for r in rows)
            if need <= 0:
                continue
            tid = tid or dm.taxon_id(key.replace("_", " "))
            folder = ROOT / ("dataset_v5" if group == "species" else "negatives_v5") / key
            skip, people = d4.known_ids(key, 5, rows), Counter()
            obs = d4.listing(tid, need, skip, d4.ALIVE, people)
            alive = len(obs)
            if alive < need:
                obs += d4.listing(tid, need - alive, skip, {}, people)
            jobs = []
            for o in obs:
                p = o["photos"][0]
                url = p["url"].replace("square", "large")
                jobs.append((group, folder / f"{key}_{o['id']}.jpg", url,
                             [o["id"], url, p["license_code"], p["attribution"], o["uri"]]))
            save(pool.map(d4.fetch, jobs))
            print(f"{group} {key}: +{len(jobs)} ({alive} tagged alive, {len(people)} photographers)", flush=True)
        if not any(r["group"] == "coco" for r in rows):
            people, jobs = dark_people()
            got = list(pool.map(d4.fetch, jobs))
            ranked = sorted((darkness(j[1], p["bbox"]), k) for k, (p, j) in enumerate(zip(people, jobs)) if got[k])
            keep = [k for v, k in ranked if v < DARK][:PEOPLE]
            folder = ROOT / "negatives_v5" / "coco_dark_person"
            folder.mkdir(exist_ok=True)
            for k in keep:
                jobs[k][1].replace(folder / jobs[k][1].name)
            save(got[k] for k in keep)
            print(f"coco: {len(keep)} people in dark clothes out of {len(ranked)}", flush=True)
    print(f"done, {len(rows)} photos in the manifest", flush=True)


if __name__ == "__main__":
    main()
