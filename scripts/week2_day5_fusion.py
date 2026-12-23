"""
Week 2 Day 5 - what does fusion change? Two tests, both on cached detections and sounds.

1. The 14 test clips with their own sound: alerts from video only vs video + audio.
2. Controlled test. Most clips have no useful sound (Day 2), so four clips (person / priority
   species / other species / unknown animal only) are each replayed with every recording of the
   audio test set as their sound track. The highest alert level reached is counted.
   Species recordings are classified by a model that never heard their recordist
   (5-fold, grouped), otherwise the result would be optimistic.

Needs data/results/cache/ (cache_detections.py) and data/audio/cache/ (week2_day3_yamnet.py).
Output: data/results/week2_day5_fusion.md

Usage:
    python scripts/week2_day5_fusion.py
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_branch import AudioBranch, species_training_set  # noqa: E402
from day7_videos import EXPECT  # noqa: E402
from fusion import LEVELS, WINDOW, FusionEngine  # noqa: E402
from tracking import MultiTracker  # noqa: E402
from week2_day3_yamnet import AUDIO, CACHE as AUDIO_CACHE  # noqa: E402
from week2_day4_species import SEED, SPECIES, model  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "data"
DET = ROOT / "results" / "cache"
OUT = ROOT / "results" / "week2_day5_fusion.md"
REPLAY = [("human_hiking", "person"), ("leopard_india", "priority species"),
          ("jackals", "other species"), ("nilgai_zoo", "unknown animal")]
NONE = SimpleNamespace(species=None)
GROUPS = ["threat", "human", "confuser", "background", "indian_peafowl", "golden_jackal", "wild_boar"]


def load_updates(stem):
    """Tracker output of a cached clip as [(t, [(track snapshot, conf), ...]), ...]."""
    d = json.loads((DET / f"{stem}.json").read_text(encoding="utf-8"))
    ts = [f["t"] for f in d["frames"]]
    rate = (len(ts) - 1) / max(1e-6, ts[-1] - ts[0])
    tracker, out = MultiTracker(updates_per_sec=rate), []
    for f in d["frames"]:
        found = [(lab, c, tuple(box), p) for lab, c, box, p in f["found"]]
        out.append((f["t"], [(SimpleNamespace(label=st.label, tid=st.tid, is_person=st.is_person,
                                              first_t=st.first_t, confirmed=st.confirmed), c)
                             for st, c, _ in tracker.update(found, f["t"])]))
    return out


def replay(updates, events):
    """Run the fusion engine in time order, as the live pipeline does."""
    engine, alerts, todo = FusionEngine(), [], sorted(events, key=lambda e: e.end)
    for t, tracks in updates:
        while todo and todo[0].end <= t:
            alerts += engine.add_audio(todo.pop(0))
        for st, conf in tracks:
            alerts += engine.add_track(st, conf, t)
    for e in todo:
        alerts += engine.add_audio(e)
    return alerts


def show(alerts):
    c = Counter(f"{a.level} {a.label if a.source != 'audio' else 'sound: ' + a.label}" for a in alerts)
    return ", ".join(f"{k}" + (f" x{n}" if n > 1 else "") for k, n in c.items()) or "-"


def main():
    branch = AudioBranch()
    clips = {s: load_updates(s) for s in sorted(EXPECT)}

    lines = ["## Week 2 Day 5: fusion of video tracks and audio events\n",
             f"Evidence window {WINDOW:.0f} s. Levels: {' < '.join(LEVELS)}.\n",
             "### 1. The test clips with their own sound\n",
             "| clip | expected | sounds heard | video only | video + audio |", "|---|---|---|---|---|"]
    for stem, updates in clips.items():
        events = branch.analyse(ROOT / "sample_videos" / f"{stem}.webm")
        heard = Counter(f"{e.kind}" + (f" ({e.species})" if e.species else f" ({e.label})" if e.kind == "threat" else "")
                        for e in events)
        lines.append(f"| {stem} | {EXPECT[stem] or 'none'} | "
                     f"{', '.join(f'{k} x{n}' for k, n in heard.items()) or '-'} | {show(replay(updates, []))} | "
                     f"{show(replay(updates, events))} |")
        print(lines[-1], flush=True)

    # out-of-fold classifiers for the species recordings
    x, y, groups, files = species_training_set(branch.silence)
    fold_clf = {}
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=SEED).split(x, y, groups):
        clf = model().fit(x[tr], y[tr])
        fold_clf.update({files[i]: clf for i in te})
    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = [(it, AUDIO_CACHE / (it["file"] + ".npz")) for it in csv.DictReader(f)]
    sounds = defaultdict(list)
    for it, cache in items:
        g = it["label"] if it["label"] in SPECIES else it["group"]
        if g in GROUPS and cache.exists():
            d = np.load(cache)
            sounds[g].append(branch.events(d["scores"], d["emb"], clf=fold_clf.get(it["file"])))

    lines += ["", "### 2. Controlled test: the same clip with different sound tracks\n",
              "Share of recordings for which the clip's highest alert reaches each level "
              "(L / M / H / C = low / medium / high / critical).\n",
              "| sound track | n | " + " | ".join(f"{s} ({k})" for s, k in REPLAY) + " |",
              "|---|---|" + "---|" * len(REPLAY)]

    def dist(tops):
        c = Counter(tops)
        return " / ".join(f"{c[i] / len(tops):.0%}" for i in range(4))

    named, confirmed = {}, {}
    top = lambda al: max(LEVELS.index(a.level) for a in al)
    lines.append("| none (video only) | 1 | " + " | ".join(dist([top(replay(clips[s], []))]) for s, _ in REPLAY) + " |")
    for g in GROUPS:
        cells = []
        for s, _ in REPLAY:
            res = [replay(clips[s], ev) for ev in sounds[g]]
            cells.append(dist([top(r) for r in res]))
            if s == "nilgai_zoo":
                named[g] = Counter(max((e for e in ev if e.species), key=lambda e: e.species_conf, default=NONE).species
                                   for ev in sounds[g])
            if s == "jackals":
                confirmed[g] = np.mean([any("call: golden_jackal" in a.audio for a in r) for r in res])
        lines.append(f"| {g} | {len(sounds[g])} | " + " | ".join(cells) + " |")
        print(lines[-1], flush=True)
    lines += ["", "Most confident species claim in each recording, by sound track. This is what the first version used as the animal's name; the final rule only shows it as a hint:\n",
              "| sound track | " + " | ".join(SPECIES) + " | no hint |", "|---|---|---|---|---|"]
    for g in GROUPS:
        n = sum(named[g].values())
        lines.append(f"| {g} | " + " | ".join(f"{named[g][k] / n:.0%}" for k in [*SPECIES, None]) + " |")
    lines += ["", "Jackals clip: share of recordings that confirm the jackal by its call at the moment of an "
                  "alert: " + ", ".join(f"{g} {v:.0%}" for g, v in confirmed.items())]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved {OUT}")


if __name__ == "__main__":
    main()
