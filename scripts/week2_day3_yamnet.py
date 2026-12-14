"""
Week 2 Day 3 - pretrained YAMNet audio branch: map the 521 AudioSet classes to our categories
and measure how often each category fires on each group of the audio test set.

Categories (a category's score on a 0.96 s frame = max over its YAMNet classes):
  threat      gunshot, explosion, chainsaw, sawing, chopping, vehicles, engines, aircraft
  human       speech, shouting, footsteps, laughter, coughs, clapping ...
  animal      any animal sound (wild, domestic, birds, canids, pigs, cattle, frogs, insects)
  background  wind, rain, water, thunder, fire, noise
A file's category score = max over its frames (peak), because averaging over the file hid
short events in Day 2.

YAMNet scores and embeddings are cached per file in data/audio/cache/ (.npz) so Day 4
(species classifier on embeddings) does not rerun YAMNet.

Output: data/results/week2_day3_yamnet.md - for each test-set group, the share of files whose
peak score for each category is >= threshold, at several thresholds.

Usage:
    python scripts/week2_day3_yamnet.py
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import load_audio, load_yamnet, yamnet_frames  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
AUDIO = ROOT / "data" / "audio"
CACHE = AUDIO / "cache"
OUT = ROOT / "data" / "results" / "week2_day3_yamnet.md"
THRESHOLDS = [0.1, 0.2, 0.3, 0.5]

# YAMNet display names per category (exact names from yamnet_class_map.csv)
CATEGORIES = {
    "threat": ["Gunshot, gunfire", "Machine gun", "Explosion", "Cap gun", "Fusillade", "Artillery fire",
               "Chainsaw", "Sawing", "Chop", "Power tool", "Vehicle", "Motor vehicle (road)", "Car", "Truck",
               "Motorcycle", "Car passing by", "Traffic noise, roadway noise", "Engine", "Light engine (high frequency)",
               "Medium engine (mid frequency)", "Heavy engine (low frequency)", "Engine starting", "Idling",
               "Accelerating, revving, vroom", "Aircraft", "Helicopter", "Vehicle horn, car horn, honking"],
    "human": ["Speech", "Child speech, kid speaking", "Conversation", "Narration, monologue", "Shout", "Yell",
              "Children shouting", "Whispering", "Laughter", "Cough", "Sneeze", "Walk, footsteps", "Clapping",
              "Applause", "Hubbub, speech noise, speech babble", "Crowd", "Whistling", "Breathing"],
    "animal": ["Animal", "Wild animals", "Domestic animals, pets", "Dog", "Bark", "Yip", "Howl", "Growling",
               "Canidae, dogs, wolves", "Roaring cats (lions, tigers)", "Roar", "Cat", "Pig", "Oink",
               "Livestock, farm animals, working animals", "Cattle, bovinae", "Moo", "Goat", "Sheep", "Bleat",
               "Bird", "Bird vocalization, bird call, bird song", "Fowl", "Chicken, rooster",
               "Crowing, cock-a-doodle-doo", "Crow", "Frog", "Insect", "Cricket", "Snort", "Grunt"],
    "background": ["Wind", "Wind noise (microphone)", "Rustling leaves", "Rain", "Raindrop", "Rain on surface",
                   "Water", "Stream", "Thunderstorm", "Thunder", "Fire", "Crackle", "Noise", "Pink noise",
                   "White noise", "Environmental noise"],
}
EXPECTED = {"threat": "threat", "human": "human", "confuser": "animal", "species": "animal",
            "background": "background"}


def main():
    _, names = load_yamnet()
    idx = {n: i for i, n in enumerate(names)}
    missing = [n for c in CATEGORIES.values() for n in c if n not in idx]
    if missing:
        print("not in YAMNet (ignored):", missing)
    cat_idx = {c: [idx[n] for n in ns if n in idx] for c, ns in CATEGORIES.items()}

    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = list(csv.DictReader(f))
    peaks = defaultdict(list)       # group -> [{category: peak}]
    wind_threat = []
    for i, it in enumerate(items, 1):
        cache = CACHE / (it["file"] + ".npz")
        if cache.exists():
            scores = np.load(cache)["scores"]
        else:
            try:
                w = load_audio(AUDIO / it["file"])
            except Exception:  # noqa: BLE001  (one iNaturalist file does not decode)
                continue
            if len(w) == 0:
                continue
            scores, emb, _ = yamnet_frames(w)
            cache.parent.mkdir(parents=True, exist_ok=True)
            np.savez_compressed(cache, scores=scores.astype(np.float16), emb=emb.astype(np.float16))
        p = {c: float(scores[:, ix].max()) for c, ix in cat_idx.items()}
        peaks[it["group"]].append(p)
        if it["label"] == "wind":
            wind_threat.append(p["threat"])
        if i % 100 == 0:
            print(f"{i}/{len(items)}", flush=True)

    lines = ["## Week 2 Day 3: pretrained YAMNet mapped to our categories\n",
             "Share of files whose peak category score (max over 0.96 s frames) is >= threshold. "
             "Expected category in bold.\n"]
    for thr in THRESHOLDS:
        lines += [f"### threshold {thr}\n", "| group | files | " + " | ".join(CATEGORIES) + " |",
                  "|---|---|" + "---|" * len(CATEGORIES)]
        for g, ps in sorted(peaks.items()):
            cells = []
            for c in CATEGORIES:
                v = f"{np.mean([p[c] >= thr for p in ps]):.0%}"
                cells.append(f"**{v}**" if EXPECTED.get(g) == c else v)
            lines.append(f"| {g} | {len(ps)} | " + " | ".join(cells) + " |")
        lines.append("")
    lines.append("Wind clips with a threat peak >= 0.3 (false threat alarm): "
                 f"{sum(v >= 0.3 for v in wind_threat)} of {len(wind_threat)}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
