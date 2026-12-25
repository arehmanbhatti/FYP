"""
v4 data - more photos of the four species v3 misses most, and more of what it wrongly calls wild boar.

Why: on unseen photos v3 found only 55 % of golden jackals, 56 % of wild boar, 63 % of chinkara and 64 % of
peafowl. About half of the wild boar photos of v2 were tracks, skulls and carcasses and had to be dropped, so
boar was trained on 100 photos. v3 also called a black dog and a hiker's backpack "wild boar".

Adds, next to the v2 / v3 photos (which are not touched):
  data/dataset_v4/<species>/   new photos; those tagged "alive" on iNaturalist come first
  data/negatives_v4/<name>/    look-alikes of boar, jackal and peafowl, plus COCO photos of dogs and backpacks
At most PER_PERSON photos of one species from one photographer, so a few people do not dominate the set.
Every photo is listed with licence and attribution in data/dataset/manifest_v4.csv.

Usage:
    python scripts/download_v4.py            # can be stopped and started again
"""

import csv
import io
import json
import time
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import download_more as dm

ROOT = dm.ROOT
SPECIES = {"wild_boar": 800, "golden_jackal": 600, "chinkara": 450, "indian_peafowl": 450}
LOOKALIKES = {"Phacochoerus africanus": 80, "Ursus americanus": 80, "Dicotyles tajacu": 80, "Canis latrans": 120,
              "Vulpes vulpes": 120, "Canis lupus": 60, "Canis familiaris": 150, "Meleagris gallopavo": 80,
              "Numida meleagris": 50}
COCO = {"backpack": 200, "dog": 150}
PER_PERSON = 5
ALIVE = {"term_id": 17, "term_value_id": 18}
# v2 of the API sends only the fields asked for: 0.1 MB a page, v1 sends 40 MB
API = "https://api.inaturalist.org/v2/observations?fields=" + urllib.parse.quote(
    "(id:!t,uri:!t,user:(id:!t),photos:(url:!t,license_code:!t,attribution:!t))") + "&"
COCO_ZIP = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
FIELDS = ["group", "file", "observation_id", "url", "license", "attribution", "source_url"]


def listing(tid, want, skip, extra, per_person):
    """Up to `want` new observations, oldest first, at most PER_PERSON per photographer."""
    out, id_above = [], 0
    while len(out) < want:
        q = {"taxon_id": tid, "quality_grade": "research", "photo_license": dm.LICENSES, "photos": "true",
             "per_page": 200, "order_by": "id", "order": "asc", "id_above": id_above, **extra}
        res = dm.get_json(API + urllib.parse.urlencode(q))["results"]
        time.sleep(1.0)
        if not res:
            break
        for o in res:
            id_above = o["id"]
            who = o["user"]["id"]
            if o["id"] in skip or not o.get("photos") or not o["photos"][0].get("license_code"):
                continue
            if per_person[who] >= PER_PERSON or len(out) >= want:
                continue
            per_person[who] += 1
            skip.add(o["id"])
            out.append(o)
    return out


def known_ids(key, version, rows):
    """Photos of older versions, and those of this one already in its manifest (a file alone may be from a stopped run)."""
    found = {int(r["observation_id"]) for r in rows if r["file"].startswith(key + "_")}
    for d in ["dataset", "negatives"] + [f"{k}_v{v}" for k in ("dataset", "negatives") for v in range(3, version)]:
        if (ROOT / d / key).exists():
            found |= dm.existing_ids(ROOT / d / key)
    return found


def coco_jobs(have):
    """COCO val2017 photos with a backpack / a dog (COCO holds none of the 8 species)."""
    folder = ROOT / "negatives_v4"
    if all(sum(r["file"].startswith(f"coco_{k}_") for r in have) >= n for k, n in COCO.items()):
        return []
    cache = folder / "instances_val2017.json"
    if not cache.exists():
        with urllib.request.urlopen(COCO_ZIP, timeout=60) as r:
            data = r.read()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            cache.write_bytes(z.read("annotations/instances_val2017.json"))
    d = json.loads(cache.read_text())
    cat = {c["name"]: c["id"] for c in d["categories"]}
    lic = {x["id"]: x["name"] for x in d["licenses"]}
    images = {i["id"]: i for i in d["images"]}
    done = {r["file"] for r in have}
    jobs, used = [], set()
    for name, n in COCO.items():
        # biggest objects first: a backpack of a few pixels teaches nothing
        area = Counter()
        for a in d["annotations"]:
            if a["category_id"] == cat[name] and not a["iscrowd"]:
                area[a["image_id"]] = max(area[a["image_id"]], a["area"])
        picked = [i for i, _ in area.most_common() if i not in used][:n]
        used.update(picked)
        for i in picked:
            im, f = images[i], f"coco_{name}_{i}.jpg"
            if f not in done:
                jobs.append(("coco", folder / f"coco_{name}" / f, im["coco_url"],
                             [i, im["coco_url"], lic[im["license"]], "Flickr photo via COCO val2017", im["flickr_url"]]))
    return jobs


def fetch(job):
    group, dest, url, meta = job
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            if not dest.exists():
                req = urllib.request.Request(url, headers=dm.UA)
                with urllib.request.urlopen(req, timeout=40) as r:
                    data = r.read()
                dest.write_bytes(data)
            return dict(zip(FIELDS, [group, dest.name, *meta]))
        except Exception as e:
            print(f"  {dest.name} error ({e})", flush=True)
            time.sleep(3)
    return None


def main():
    dm.UA = {"User-Agent": "wildlife-dataset/1.0"}
    (ROOT / "negatives_v4").mkdir(exist_ok=True)
    manifest = ROOT / "dataset" / "manifest_v4.csv"
    rows = list(csv.DictReader(open(manifest, encoding="utf-8"))) if manifest.exists() else []

    def save(new):
        rows.extend(r for r in new if r)
        with open(manifest, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS)
            w.writeheader()
            w.writerows(rows)

    wanted = [("species", k, dm.TARGETS[k], n) for k, n in SPECIES.items()]
    wanted += [("lookalike", k.lower().replace(" ", "_"), None, n) for k, n in LOOKALIKES.items()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        for group, key, tid, n in wanted:
            need = n - sum(r["file"].startswith(key + "_") for r in rows)
            if need <= 0:
                continue
            tid = tid or dm.taxon_id(key.replace("_", " "))
            skip, people = known_ids(key, 4, rows), Counter()
            obs = listing(tid, need, skip, ALIVE, people)
            alive = len(obs)
            if alive < need:
                obs += listing(tid, need - alive, skip, {}, people)
            folder = ROOT / ("dataset_v4" if group == "species" else "negatives_v4") / key
            jobs = []
            for o in obs:
                p = o["photos"][0]
                url = p["url"].replace("square", "large")
                jobs.append((group, folder / f"{key}_{o['id']}.jpg", url,
                             [o["id"], url, p["license_code"], p["attribution"], o["uri"]]))
            save(pool.map(fetch, jobs))
            print(f"{group} {key}: +{len(jobs)} ({alive} tagged alive, {len(people)} photographers)", flush=True)
        jobs = coco_jobs(rows)
        save(pool.map(fetch, jobs))
        print(f"coco: +{len(jobs)}\ndone, {len(rows)} photos in the manifest", flush=True)


if __name__ == "__main__":
    main()
