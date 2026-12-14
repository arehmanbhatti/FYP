"""
Week 2 Day 2 - build the audio test set for the audio branch.

Sources (Wikimedia Commons, used for the Week 1 videos, is blocked on the project network):
  1. iNaturalist research-grade observations with an open-licence sound (CC0 / CC BY /
     CC BY-NC), same source as the Week 1 photos. Only 4 of the 8 target species have any:
     peafowl, golden jackal, wild boar and leopard (chinkara, striped hyena, nilgai and
     mugger have no open-licence sound observation at all, checked 2026-12-14).
  2. ESC-50 (Piczak 2015, CC BY-NC 3.0, clips from Freesound): 5 s clips, 40 per class.
     Used for human activity, threats, confuser animals and background sound.

Gaps: no gunshot and no human speech in either source. ESC-50 'fireworks' is the closest
impulsive sound and is labelled as fireworks, not as gunshot.

Output:
  data/audio/inat/<species>/<obs id>_<sound id>.<ext>
  data/audio/esc50/<class>/<file>.wav
  data/audio/attribution.csv   file, source, group, label, licence, author, url
  data/audio/summary.md        counts per group / label

Usage:
    python scripts/download_audio.py
"""

import csv
import json
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "audio"
UA = {"User-Agent": "FYP-wildlife-research/1.0 (student final-year project)"}
OPEN = {"cc0", "cc-by", "cc-by-nc"}

# species -> (iNaturalist taxon id, max recordings). Taxon ids checked by exact scientific name.
INAT = {
    "indian_peafowl": (1204, 80),     # Pavo cristatus
    "golden_jackal":  (851014, 80),   # Canis aureus
    "wild_boar":      (42134, 80),    # Sus scrofa
    "leopard":        (41963, 80),    # Panthera pardus
}

ESC50_RAW = "https://raw.githubusercontent.com/karolpiczak/ESC-50/master"
ESC_PER_CLASS = 20
# group -> ESC-50 classes
ESC50 = {
    "threat":     ["chainsaw", "engine", "hand_saw", "car_horn", "helicopter", "fireworks"],
    "human":      ["footsteps", "laughing", "coughing", "sneezing", "clapping", "breathing"],
    "confuser":   ["dog", "pig", "cow", "sheep", "cat", "rooster", "hen", "crow", "frog"],
    "background": ["wind", "rain", "thunderstorm", "crickets", "insects", "chirping_birds",
                   "crackling_fire", "water_drops"],
}


def get_json(url):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception:
            time.sleep(3 + 2 * attempt)
    raise RuntimeError(f"failed: {url}")


def download(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                dest.write_bytes(r.read())
            return True
        except Exception:
            time.sleep(2 + 2 * attempt)
    print(f"  ! could not download {url}")
    return False


def inat_sounds(taxon_id, limit):
    """Open-licence sounds of research-grade observations, oldest observation id first (reproducible)."""
    out, id_above = [], 0
    while len(out) < limit:
        q = urllib.parse.urlencode(dict(taxon_id=taxon_id, sounds="true", quality_grade="research",
                                        sound_license="cc-by,cc-by-nc,cc0", order_by="id", order="asc",
                                        id_above=id_above, per_page=100))
        res = get_json(f"https://api.inaturalist.org/v1/observations?{q}")["results"]
        if not res:
            break
        for obs in res:
            id_above = obs["id"]
            for s in obs.get("sounds", []):
                if (s.get("license_code") or "").lower() in OPEN and s.get("file_url"):
                    out.append((obs, s))
                    break   # one sound per observation, so one animal does not dominate
            if len(out) >= limit:
                break
        time.sleep(1)
    return out


def ext_of(url, content_type):
    path = urllib.parse.urlparse(url).path
    suffix = Path(path).suffix.lower()
    if suffix in {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".mp4", ".webm"}:
        return suffix
    return {"audio/mpeg": ".mp3", "audio/x-wav": ".wav", "audio/wav": ".wav",
            "audio/mp4": ".m4a", "audio/x-m4a": ".m4a", "audio/ogg": ".ogg"}.get(content_type, ".mp3")


def main():
    rows = []
    for species, (taxon, limit) in INAT.items():
        sounds = inat_sounds(taxon, limit)
        for obs, s in sounds:
            url = s["file_url"]
            dest = OUT / "inat" / species / f"{obs['id']}_{s['id']}{ext_of(url, s.get('file_content_type', ''))}"
            if download(url, dest):
                place = (obs.get("place_guess") or "").replace("\n", " ")
                rows.append([dest.relative_to(OUT).as_posix(), "iNaturalist", "species", species,
                             s["license_code"], s.get("attribution", ""), f"https://www.inaturalist.org/observations/{obs['id']}",
                             place])
        print(f"iNat  {species:15s} {sum(r[3] == species for r in rows)} recordings", flush=True)

    meta_path = OUT / "esc50" / "esc50.csv"
    download(f"{ESC50_RAW}/meta/esc50.csv", meta_path)
    with open(meta_path, newline="", encoding="utf-8") as f:
        meta = list(csv.DictReader(f))
    for group, classes in ESC50.items():
        for cls in classes:
            files = sorted((m for m in meta if m["category"] == cls), key=lambda m: (int(m["fold"]), m["filename"]))
            # spread the picks over all 5 folds (ESC-50 folds keep clips from one source recording together)
            picks = [files[i * len(files) // ESC_PER_CLASS] for i in range(ESC_PER_CLASS)]
            for m in picks:
                dest = OUT / "esc50" / cls / m["filename"]
                if download(f"{ESC50_RAW}/audio/{m['filename']}", dest):
                    rows.append([dest.relative_to(OUT).as_posix(), "ESC-50", group, cls, "cc-by-nc-3.0",
                                 "Freesound user, see ESC-50 'src_file' " + m["src_file"],
                                 f"https://freesound.org/s/{m['src_file']}/", ""])
            print(f"ESC50 {group:10s} {cls:15s} {ESC_PER_CLASS}", flush=True)

    with open(OUT / "attribution.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "source", "group", "label", "license", "author", "url", "place"])
        w.writerows(rows)

    by = Counter((r[2], r[3]) for r in rows)
    lic = Counter(r[4] for r in rows)
    lines = ["## Week 2 audio test set (`scripts/download_audio.py`)\n",
             "| group | label | clips | source |", "|---|---|---|---|"]
    for (g, lab), n in sorted(by.items()):
        lines.append(f"| {g} | {lab} | {n} | {'iNaturalist' if g == 'species' else 'ESC-50'} |")
    lines += [f"| **total** | | **{len(rows)}** | |", "",
              "Licences: " + ", ".join(f"{k} {v}" for k, v in lic.most_common()), "",
              "No open-licence sound exists on iNaturalist for chinkara, striped hyena, nilgai or mugger. "
              "Neither source has gunshot or human speech."]
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{len(rows)} files. Attribution in {OUT / 'attribution.csv'}")


if __name__ == "__main__":
    main()
