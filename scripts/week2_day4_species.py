"""
Week 2 Day 4 - species from calls: a small classifier on cached YAMNet embeddings, compared with
the pretrained YAMNet class mapping.

Species: indian_peafowl, golden_jackal, wild_boar (leopard has 3 recordings, too few: left out).

Why only these three classes and no "other" class: every species recording is from iNaturalist
and every non-species clip (dog, pig, wind, chainsaw ...) is from ESC-50, so a species-vs-other
classifier could learn the recording source instead of the animal. Section 1 measures that. So:
  - the classifier is trained on the three species only (iNaturalist), and
  - confusers are handled as open-set rejection: the classifier, trained without any ESC-50 clip,
    is run on the ESC-50 clips and a species is claimed only if its probability >= a threshold.
    Section 5 tries two other ways to reject: the Day 3 categories (claim only if "animal" fires)
    and distance to the species in embedding space.

Features per file: YAMNet frame embeddings (1024-d) pooled over the file's non-silent frames
(frames whose top class is not "Silence"): mean, max, or both.
Classifier: standardised logistic regression, balanced class weights.
Evaluation: 5-fold cross-validation grouped by recordist (one jackal recordist has 18 files), so
no recordist is in both train and test.

Baseline: pretrained YAMNet mapping, species = argmax of the file-peak score over its classes:
  peafowl: Bird, Bird vocalization, Fowl, Turkey, Gobble, Chicken/rooster
  jackal:  Canidae, Dog, Howl, Yip, Bark, Bay, Whimper (dog)
  boar:    Pig, Oink, Grunt, Snort

Output: data/results/week2_day4_species.md

Usage:
    python scripts/week2_day4_species.py
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import load_yamnet  # noqa: E402
from week2_day3_yamnet import AUDIO, CACHE, CATEGORIES  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "results" / "week2_day4_species.md"
SPECIES = ["indian_peafowl", "golden_jackal", "wild_boar"]
SHORT = {"indian_peafowl": "peafowl", "golden_jackal": "jackal", "wild_boar": "boar"}
MAPPING = {
    "indian_peafowl": ["Bird", "Bird vocalization, bird call, bird song", "Fowl", "Turkey", "Gobble",
                       "Chicken, rooster"],
    "golden_jackal": ["Canidae, dogs, wolves", "Dog", "Howl", "Yip", "Bark", "Bay", "Whimper (dog)"],
    "wild_boar": ["Pig", "Oink", "Grunt", "Snort"],
}
POOLING = ["mean", "max", "mean+max"]
THRESHOLDS = [0.5, 0.7, 0.9]
SEED = 0


GATES = ["animal >= 0.3", "animal >= 0.3 and above human, threat", "animal >= 0.3, human and threat < 0.3"]


def centre_distance(x_train, y_train, x):
    """Distance of each row of x to the nearest species centre, in whitened PCA space of x_train."""
    sc = StandardScaler().fit(x_train)
    pca = PCA(32, whiten=True, random_state=SEED).fit(sc.transform(x_train))
    z = pca.transform(sc.transform(x_train))
    centres = np.array([z[y_train == i].mean(0) for i in range(len(SPECIES))])
    zx = pca.transform(sc.transform(x))
    return np.linalg.norm(zx[:, None] - centres[None], axis=2).min(1)


def pool(emb, scores, silence, how):
    keep = scores.argmax(1) != silence
    e = emb[keep] if keep.any() else emb
    parts = {"mean": [e.mean(0)], "max": [e.max(0)], "mean+max": [e.mean(0), e.max(0)]}[how]
    return np.concatenate(parts)


def model():
    return make_pipeline(StandardScaler(),
                         LogisticRegression(C=0.1, max_iter=2000, class_weight="balanced"))


def cv_proba(x, y, groups):
    """Out-of-fold class probabilities, grouped by recordist."""
    proba = np.zeros((len(y), len(set(y))))
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    for tr, te in folds.split(x, y, groups):
        proba[te] = model().fit(x[tr], y[tr]).predict_proba(x[te])
    return proba


def confusion(y, pred, labels):
    lines = ["| true \\ predicted | " + " | ".join(SHORT[s] for s in labels) + " | recall |",
             "|---|" + "---|" * (len(labels) + 1)]
    for i, s in enumerate(labels):
        row = [int(np.sum((y == i) & (pred == j))) for j in range(len(labels))]
        lines.append(f"| {SHORT[s]} ({int(np.sum(y == i))}) | " + " | ".join(map(str, row))
                     + f" | {row[i] / max(1, sum(row)):.0%} |")
    return lines


def main():
    _, names = load_yamnet()
    idx = {n: i for i, n in enumerate(names)}
    silence = idx["Silence"]
    map_idx = [[idx[n] for n in MAPPING[s] if n in idx] for s in SPECIES]

    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = list(csv.DictReader(f))
    files = []
    for it in items:
        cache = CACHE / (it["file"] + ".npz")
        if cache.exists():
            d = np.load(cache)
            files.append((it, d["scores"].astype(np.float32), d["emb"].astype(np.float32)))
    sp = [(it, s, e) for it, s, e in files if it["label"] in SPECIES]
    esc = [(it, s, e) for it, s, e in files if it["source"] == "ESC-50"]
    y = np.array([SPECIES.index(it["label"]) for it, _, _ in sp])
    groups = np.array([it["author"] for it, _, _ in sp])

    lines = ["## Week 2 Day 4: species from calls (YAMNet embeddings + logistic regression)\n",
             "Species recordings: " + ", ".join(f"{SHORT[s]} {int(np.sum(y == i))}" for i, s in enumerate(SPECIES))
             + f" (iNaturalist, {len(set(groups))} recordists). 5-fold cross-validation grouped by "
               "recordist.\n"]

    # 1. source confound: can embeddings tell iNaturalist from ESC-50?
    xs = np.array([pool(e, s, silence, "mean+max") for _, s, e in sp + esc])
    ys = np.array([0] * len(sp) + [1] * len(esc))
    gs = np.array([it["author"] for it, _, _ in sp] + [it["file"].split("/")[-1].split("-")[1] for it, _, _ in esc])
    src_acc = np.mean(cv_proba(xs, ys, gs).argmax(1) == ys)
    lines += ["### 1. Why there is no \"other\" class\n",
              f"A classifier on the same features tells an iNaturalist recording from an ESC-50 clip with "
              f"**{src_acc:.0%}** accuracy (grouped cross-validation). A species-vs-other class would "
              "mostly learn the recording source, so confusers are tested as open-set rejection "
              "instead (section 4).\n"]

    # 2. pretrained mapping baseline
    peak = np.array([[s[:, ix].max() for ix in map_idx] for _, s, _ in sp])
    base_pred = peak.argmax(1)
    lines += ["### 2. Baseline: pretrained YAMNet class mapping\n",
              f"Accuracy **{np.mean(base_pred == y):.0%}** (balanced: "
              f"{np.mean([np.mean(base_pred[y == i] == i) for i in range(3)]):.0%}).\n"]
    lines += confusion(y, base_pred, SPECIES) + [""]

    # 3. classifier, pooling compared
    lines += ["### 3. Classifier on YAMNet embeddings\n", "| pooling | accuracy | balanced accuracy |",
              "|---|---|---|"]
    best = None
    for how in POOLING:
        x = np.array([pool(e, s, silence, how) for _, s, e in sp])
        proba = cv_proba(x, y, groups)
        pred = proba.argmax(1)
        bal = np.mean([np.mean(pred[y == i] == i) for i in range(3)])
        lines.append(f"| {how} | {np.mean(pred == y):.0%} | {bal:.0%} |")
        if best is None or bal > best[1]:
            best = (how, bal, proba, x)
    how, _, proba, x = best
    pred = proba.argmax(1)
    lines += ["", f"Confusion matrix, {how} pooling:\n"] + confusion(y, pred, SPECIES) + [""]

    # 4. open-set: species claims on ESC-50 clips, model trained on all species recordings
    final = model().fit(x, y)
    pe = final.predict_proba(np.array([pool(e, s, silence, how) for _, s, e in esc]))
    by_label = defaultdict(list)
    for (it, _, _), p in zip(esc, pe):
        by_label[(it["group"], it["label"])].append(p)
    lines += ["### 4. Open-set rejection: species claims on sounds it was never trained on\n",
              "A species is claimed only if its probability >= threshold. First row: share of true "
              "species recordings still accepted (and correct), out-of-fold. Other rows: share of "
              "ESC-50 clips that get a species claim (false claims, lower is better), and which "
              "species is claimed most.\n",
              "| clips | n | " + " | ".join(f">= {t}" for t in THRESHOLDS) + " | most claimed (>= 0.7) |",
              "|---|---|" + "---|" * (len(THRESHOLDS) + 1)]
    conf, ok = proba.max(1), pred == y
    lines.append("| target species (correct) | " + f"{len(y)} | "
                 + " | ".join(f"{np.mean(ok & (conf >= t)):.0%}" for t in THRESHOLDS) + " | - |")
    order = ["confuser", "human", "background", "threat"]
    for (g, lab), ps in sorted(by_label.items(), key=lambda kv: (order.index(kv[0][0]), kv[0][1])):
        ps = np.array(ps)
        claim = ps.max(1)
        top = np.bincount(ps.argmax(1)[claim >= 0.7], minlength=3)
        most = f"{SHORT[SPECIES[int(top.argmax())]]} ({int(top.max())})" if top.sum() else "-"
        lines.append(f"| {g}: {lab} | {len(ps)} | " + " | ".join(f"{np.mean(claim >= t):.0%}" for t in THRESHOLDS)
                     + f" | {most} |")
    for g in order:
        ps = np.concatenate([np.array(v) for (gg, _), v in by_label.items() if gg == g])
        lines.append(f"| **all {g}** | {len(ps)} | " + " | ".join(f"{np.mean(ps.max(1) >= t):.0%}" for t in THRESHOLDS)
                     + " | |")

    # 5. other ways to reject: Day 3 category gate, and distance to the species in embedding space
    cat = {c: [idx[n] for n in ns if n in idx] for c, ns in CATEGORIES.items()}

    def gate(s, rule):
        p = {c: s[:, ix].max() for c, ix in cat.items()}
        if rule == GATES[0]:
            return p["animal"] >= 0.3
        if rule == GATES[1]:
            return p["animal"] >= 0.3 and p["animal"] >= max(p["human"], p["threat"])
        return p["animal"] >= 0.3 and p["human"] < 0.3 and p["threat"] < 0.3

    lines += ["", "### 5. Rejecting with the Day 3 categories or with embedding distance\n",
              "Species recordings: share kept by the rule and correctly named (out-of-fold). ESC-50 "
              "groups: share that would get a species claim (lower is better).\n",
              "| rule | species kept and correct | " + " | ".join(order) + " |",
              "|---|---|" + "---|" * len(order)]

    def claim_row(name, keep_sp, keep_esc):
        cells = [f"{np.mean([k for (it, _, _), k in zip(esc, keep_esc) if it['group'] == g]):.0%}" for g in order]
        return f"| {name} | {np.mean(ok & keep_sp):.0%} | " + " | ".join(cells) + " |"

    lines.append(claim_row("none (classifier alone)", np.ones(len(y), bool), np.ones(len(esc), bool)))
    for rule in GATES:
        lines.append(claim_row(rule, np.array([gate(s, rule) for _, s, _ in sp]),
                               np.array([gate(s, rule) for _, s, _ in esc])))
    # distance to the nearest species centre (standardised, 32-d whitened PCA), out-of-fold for species
    xe = np.array([pool(e, s, silence, how) for _, s, e in esc])
    dist = np.zeros(len(y))
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    for tr, te in folds.split(x, y, groups):
        dist[te] = centre_distance(x[tr], y[tr], x[te])
    dist_esc = centre_distance(x, y, xe)
    for q in [80, 95]:
        t = np.percentile(dist, q)
        lines.append(claim_row(f"distance <= {q}th percentile of species", dist <= t, dist_esc <= t))

    best_gate = np.array([gate(s, GATES[1]) for _, s, _ in esc])
    bg = defaultdict(list)
    for (it, _, _), k in zip(esc, best_gate):
        if it["group"] == "background":
            bg[it["label"]].append(k)
    lines += ["", f"Background clips claimed with \"{GATES[1]}\": "
              + ", ".join(f"{lab} {np.mean(v):.0%}" for lab, v in sorted(bg.items()))]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
