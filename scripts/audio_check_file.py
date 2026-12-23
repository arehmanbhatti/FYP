"""
Run the audio branch on one video or audio file and print what it hears, second by second.

Uses the Week 2 Day 3 threat alarm rule (week2_day3_rules.py) and the Day 4 species classifier
(week2_day4_species.py, trained here on the cached embeddings of the audio test set, takes a
few seconds). For a quick demo or a manual check; the scripts it uses hold the evaluation.

Per 2 s segment it shows the top YAMNet classes, the Day 3 categories that fire (score >= 0.3),
whether a threat alarm is active, and the species guess on that segment. A species is claimed
only if the Day 3 gate passes (animal >= 0.3 and above human and threat) and the classifier's
probability is >= 0.7. At the end: threat alarm times and a species guess for the whole file.

Usage:
    python scripts/audio_check_file.py --source data/sample_videos/jackals.webm
    python scripts/audio_check_file.py --source my_recording.mp3 --seg 1
"""

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import FRAME_HOP_S, load_audio, load_yamnet, yamnet_frames  # noqa: E402
from week2_day3_rules import Rule  # noqa: E402
from week2_day3_yamnet import AUDIO, CACHE, CATEGORIES  # noqa: E402
from week2_day4_species import SHORT, SPECIES, model, pool  # noqa: E402

CAT_THR = 0.3
CLAIM = 0.7
SILENT = 0.05                      # every class score below this: no usable sound
SKIP_TOP = {"Silence", "Animal"}   # too generic to be worth printing


def train_species(silence):
    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = [it for it in csv.DictReader(f) if it["label"] in SPECIES]
    x, y = [], []
    for it in items:
        cache = CACHE / (it["file"] + ".npz")
        if cache.exists():
            d = np.load(cache)
            x.append(pool(d["emb"].astype(np.float32), d["scores"].astype(np.float32), silence, "max"))
            y.append(SPECIES.index(it["label"]))
    if not x:
        sys.exit("no cached embeddings: run week2_day3_yamnet.py first")
    return model().fit(np.array(x), np.array(y))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="video or audio file")
    ap.add_argument("--seg", type=float, default=2.0, help="segment length in seconds for the timeline")
    args = ap.parse_args()

    _, names = load_yamnet()
    idx = {n: i for i, n in enumerate(names)}
    silence = idx["Silence"]
    rule = Rule(names)
    cat = {c: [idx[n] for n in ns if n in idx] for c, ns in CATEGORIES.items()}
    clf = train_species(silence)

    w = load_audio(args.source)
    if len(w) == 0:
        sys.exit(f"{args.source}: no audio stream")
    scores, emb, times = yamnet_frames(w)
    scores, emb = scores.astype(np.float32), emb.astype(np.float32)

    # threat alarm per frame: frame is in a run of >= K consecutive threat frames
    f = rule.frames(scores)
    alarm = np.zeros(len(f), bool)
    run = 0
    for i, v in enumerate(f):
        run = run + 1 if v else 0
        if run >= 2:
            alarm[i - run + 1:i + 1] = True

    def species(s, e):
        if s.max() < SILENT:
            return "- (silent)"
        p = {c: s[:, ix].max() for c, ix in cat.items()}
        gate = p["animal"] >= CAT_THR and p["animal"] >= max(p["human"], p["threat"])
        prob = clf.predict_proba(pool(e, s, silence, "max")[None])[0]
        j = int(prob.argmax())
        guess = f"{SHORT[SPECIES[j]]} {prob[j]:.2f}"
        if not gate:
            return f"- (gate: no animal) [{guess}]"
        return f"{SHORT[SPECIES[j]].upper()} {prob[j]:.2f}" if prob[j] >= CLAIM else f"- (unsure) [{guess}]"

    dur = len(w) / 16000
    print(f"\n{args.source}: {dur:.1f} s of audio, {len(scores)} YAMNet frames")
    if scores.max() < SILENT:
        print("  the audio track is silent (no class scores above 0.05)")
    print()
    print(f"{'time':>11s}  {'top YAMNet classes (peak score)':57s} {'categories':17s} {'THREAT':7s} species")
    per = max(1, int(round(args.seg / FRAME_HOP_S)))
    for a in range(0, len(scores), per):
        s, e = scores[a:a + per], emb[a:a + per]
        m = s.max(0)
        top = [n for n in (names[i] for i in np.argsort(-m)[:6]) if n not in SKIP_TOP][:3]
        top_txt = "(silent)" if m.max() < SILENT else ", ".join(f"{n.split(',')[0][:13]} {m[idx[n]]:.2f}" for n in top)
        cats = ",".join(c for c, ix in cat.items() if s[:, ix].max() >= CAT_THR) or "-"
        t0, t1 = times[a], min(dur, times[a] + per * FRAME_HOP_S)
        print(f"{t0:5.1f}-{t1:4.1f}s  {top_txt:57s} {cats:17s} {'ALARM' if alarm[a:a + per].any() else '-':7s} "
              f"{species(s, e)}")

    print("\nSummary")
    if alarm.any():
        starts = [i for i in range(len(alarm)) if alarm[i] and (i == 0 or not alarm[i - 1])]
        spans = []
        for st in starts:
            en = st
            while en + 1 < len(alarm) and alarm[en + 1]:
                en += 1
            spans.append(f"{times[st]:.1f}-{times[en] + 0.96:.1f}s")
        print("  threat alarm:", ", ".join(spans))
    else:
        print("  threat alarm: none")
    print("  species (whole file):", species(scores, emb))


if __name__ == "__main__":
    main()
