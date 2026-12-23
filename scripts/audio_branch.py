"""
Week 2 Day 5 - audio branch as a module: YAMNet frames -> timed audio events for the fusion layer.

Event kinds:
  threat  Day 3 rule (threat >= 0.3, "Vehicle" needs a specific class, thunder veto), on
          2 consecutive frames
  human   human category >= 0.3 on 2 consecutive frames
  animal  Day 3 gate (animal >= 0.3 and above human and threat); the Day 4 classifier names the
          species if its probability is >= 0.7, otherwise species is None
Frames where Music >= 0.5 give no human or animal event: a soundtrack is not evidence.

The Day 4 classifier is trained once on all cached species recordings and saved in
weights/audio_species.joblib.
"""

import csv
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import FRAME_HOP_S, FRAME_LEN_S, SR, load_audio, load_yamnet, yamnet_frames  # noqa: E402
from week2_day3_rules import Rule  # noqa: E402
from week2_day3_yamnet import AUDIO, CACHE, CATEGORIES  # noqa: E402
from week2_day4_species import SPECIES, model, pool  # noqa: E402

CLF_PATH = Path(__file__).resolve().parent.parent / "weights" / "audio_species.joblib"
CAT_THR = 0.3
CLAIM = 0.7
MUSIC = 0.5
MIN_FRAMES = 2


@dataclass
class AudioEvent:
    kind: str            # threat | human | animal
    start: float         # seconds
    end: float
    label: str           # YAMNet class that scored highest within the event
    conf: float
    species: str | None = None
    species_conf: float = 0.0


def runs(mask, min_len):
    """[(first, last)] of the True runs in `mask` at least `min_len` long."""
    edges = np.flatnonzero(np.diff(np.concatenate([[0], np.asarray(mask, int), [0]])))
    return [(a, b - 1) for a, b in zip(edges[::2], edges[1::2]) if b - a >= min_len]


def species_training_set(silence):
    """Pooled embeddings, labels and recordists of the cached species recordings."""
    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = [it for it in csv.DictReader(f) if it["label"] in SPECIES]
    x, y, groups, files = [], [], [], []
    for it in items:
        cache = CACHE / (it["file"] + ".npz")
        if cache.exists():
            d = np.load(cache)
            x.append(pool(d["emb"].astype(np.float32), d["scores"].astype(np.float32), silence, "max"))
            y.append(SPECIES.index(it["label"]))
            groups.append(it["author"])
            files.append(it["file"])
    return np.array(x), np.array(y), np.array(groups), files


def load_classifier(silence):
    import joblib
    if CLF_PATH.exists():
        return joblib.load(CLF_PATH)
    x, y, _, _ = species_training_set(silence)
    if not len(x):
        raise SystemExit("no cached embeddings: run week2_day3_yamnet.py first")
    clf = model().fit(x, y)
    CLF_PATH.parent.mkdir(exist_ok=True)
    joblib.dump(clf, CLF_PATH)
    return clf


class AudioBranch:
    def __init__(self, clf=None):
        _, self.names = load_yamnet()
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.rule = Rule(self.names)
        self.cat = {c: [self.idx[n] for n in ns if n in self.idx] for c, ns in CATEGORIES.items()}
        self.silence, self.music = self.idx["Silence"], self.idx["Music"]
        self.clf = clf if clf is not None else load_classifier(self.silence)

    def events(self, scores, emb, t0=0.0, clf=None):
        """Audio events in a block of YAMNet frames whose first frame starts at t0."""
        scores, emb = scores.astype(np.float32), emb.astype(np.float32)
        p = {c: scores[:, ix].max(1) for c, ix in self.cat.items()}
        music = scores[:, self.music] >= MUSIC
        masks = {
            "threat": self.rule.frames(scores),
            "human": (p["human"] >= CAT_THR) & ~music,
            "animal": (p["animal"] >= CAT_THR) & (p["animal"] >= np.maximum(p["human"], p["threat"])) & ~music,
        }
        out = []
        for kind, mask in masks.items():
            for a, b in runs(mask, 1 if kind == "animal" else MIN_FRAMES):
                s = scores[a:b + 1]
                peak = s[:, self.cat[kind]].max(0)
                j = int(peak.argmax())
                ev = AudioEvent(kind, t0 + a * FRAME_HOP_S, t0 + b * FRAME_HOP_S + FRAME_LEN_S,
                                self.names[self.cat[kind][j]], float(peak[j]))
                if kind == "animal":
                    prob = (clf or self.clf).predict_proba(pool(emb[a:b + 1], s, self.silence, "max")[None])[0]
                    if prob.max() >= CLAIM:
                        ev.species, ev.species_conf = SPECIES[int(prob.argmax())], float(prob.max())
                out.append(ev)
        return sorted(out, key=lambda e: e.start)

    def analyse(self, path):
        """Events of a whole audio / video file ([] if it has no sound)."""
        w = load_audio(path)
        if len(w) < SR * FRAME_LEN_S / 2:
            return []
        scores, emb, _ = yamnet_frames(w)
        return self.events(scores, emb)
