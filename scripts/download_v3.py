"""
v3 data - more nilgai and more nilgai look-alikes.

Why: v2 called an elk (camtrap_general) and an impala (gazelle_hluhluwe) "nilgai", and missed the real
nilgai in nilgai_zoo. It had never seen elk / deer / horses as negatives and had only wild nilgai photos.

Adds, next to the v2 photos (which are not touched):
  data/dataset_v3/nilgai/     new wild nilgai photos + captive (zoo / park) ones
  data/negatives_v3/<taxon>/  look-alikes: big deer, antelopes, horse
Every photo is listed with licence and attribution in data/dataset/manifest_v3.csv.

Usage:
    python scripts/download_v3.py
"""

import csv
from concurrent.futures import ThreadPoolExecutor

import download_more as dm

ROOT = dm.ROOT
NILGAI = 42426
WILD, CAPTIVE, PER_LOOKALIKE = 300, 220, 100
LOOKALIKES = ["Cervus canadensis", "Cervus elaphus", "Rusa unicolor", "Aepyceros melampus", "Odocoileus virginianus",
              "Odocoileus hemionus", "Equus caballus", "Taurotragus oryx", "Tragelaphus strepsiceros", "Axis axis",
              "Kobus ellipsiprymnus"]


def main():
    dm.UA = {"User-Agent": "wildlife-dataset/1.0"}
    jobs = [("wild", "nilgai", NILGAI, WILD, "false", "research"),
            ("captive", "nilgai", NILGAI, CAPTIVE, "true", "casual,needs_id,research")]
    jobs += [("lookalike", n.lower().replace(" ", "_"), None, PER_LOOKALIKE, None, "research") for n in LOOKALIKES]
    manifest = ROOT / "dataset" / "manifest_v3.csv"
    rows = list(csv.reader(open(manifest, encoding="utf-8")))[1:] if manifest.exists() else []
    for group, key, tid, want, captive, quality in jobs:
        folder = ROOT / ("negatives_v3" if group == "lookalike" else "dataset_v3") / key
        old = ROOT / ("negatives" if group == "lookalike" else "dataset") / key
        folder.mkdir(parents=True, exist_ok=True)
        need = want - sum(r[0] == group and r[1].startswith(key + "_") for r in rows)
        if need <= 0:
            print(f"{group} {key}: complete", flush=True)
            continue
        skip = dm.existing_ids(folder) | (dm.existing_ids(old) if old.exists() else set())
        obs = list(dm.observations(tid or dm.taxon_id(key.replace("_", " ")), need, skip, captive, quality))
        with ThreadPoolExecutor(max_workers=6) as pool:
            recs = list(pool.map(lambda o: dm.download(o, folder / f"{key}_{o['id']}.jpg"), obs))
        new = [[group, f"{key}_{o['id']}.jpg", *r] for o, r in zip(obs, recs) if r]
        rows += new
        print(f"{group} {key}: +{len(new)}", flush=True)
        with open(manifest, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["group", "file", "observation_id", "url", "license", "attribution", "source_url"])
            w.writerows(rows)


if __name__ == "__main__":
    main()
