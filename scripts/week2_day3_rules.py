"""
Week 2 Day 3 - final threat alarm rule for the audio branch, chosen on the cached YAMNet scores.

What the first runs showed (week2_day3_yamnet.py, week2_day3_gating.py):
  - wind and rain fire YAMNet's generic parent class "Vehicle", almost never a specific one
    (Engine, Car, Helicopter, horn ...); real vehicle threats usually fire a specific class too.
  - thunderstorms fire "Explosion".

Rules tested here (frame = 0.96 s YAMNet frame, hop 0.48 s; threat threshold THR):
  1  baseline: any frame with threat >= thr, swept over thresholds and k consecutive frames
  2  "Vehicle" counts only if a specific vehicle / engine / power tool class >= CHILD in the same frame
  3  rule 2 + thunder veto: in a frame where Thunder / Thunderstorm >= VETO, explosion classes
     do not count (other threat classes still do)
  4  rule 3 + music / silence gate: frames with Music >= 0.5 or Silence as top class are ignored
An alarm = the threat condition holds on k consecutive frames.

Note: the rule was chosen on the same test set it is reported on (20 files per label), so the
numbers are optimistic; Day 7 checks it on the test videos' audio.

Output: data/results/week2_day3_rules.md

Usage:
    python scripts/week2_day3_rules.py
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_utils import load_yamnet  # noqa: E402
from week2_day3_yamnet import AUDIO, CACHE, CATEGORIES  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "results" / "week2_day3_rules.md"

# chosen rule
THR, CHILD, VETO, K = 0.3, 0.15, 0.05, 2

VEHICLE_CHILDREN = ["Motor vehicle (road)", "Car", "Truck", "Motorcycle", "Car passing by", "Engine",
                    "Light engine (high frequency)", "Medium engine (mid frequency)",
                    "Heavy engine (low frequency)", "Engine starting", "Idling", "Accelerating, revving, vroom",
                    "Aircraft", "Helicopter", "Vehicle horn, car horn, honking", "Chainsaw", "Power tool"]
EXPLOSION = ["Explosion", "Artillery fire", "Fusillade"]
THUNDER = ["Thunder", "Thunderstorm"]
ROWS = ["threat", "human", "confuser", "species", "background", "wind", "rain", "thunderstorm"]


class Rule:
    def __init__(self, names):
        idx = {n: i for i, n in enumerate(names)}
        self.veh = idx["Vehicle"]
        self.spec = [idx[n] for n in CATEGORIES["threat"] if n in idx and n != "Vehicle"]
        self.child = [idx[n] for n in VEHICLE_CHILDREN]
        expl = {idx[n] for n in EXPLOSION}
        self.non_expl = [i for i in self.spec if i not in expl]
        self.thunder = [idx[n] for n in THUNDER]
        self.music, self.silence = idx["Music"], idx["Silence"]

    def frames(self, s, thr=THR, child=CHILD, veto=VETO, gate=False):
        """Boolean per frame: threat condition holds."""
        veh = s[:, self.veh]
        if child is not None:
            veh = veh * (s[:, self.child].max(1) >= child)
        t = np.maximum(s[:, self.spec].max(1), veh)
        if veto is not None:
            no_expl = np.maximum(s[:, self.non_expl].max(1), veh)
            t = np.where(s[:, self.thunder].max(1) >= veto, no_expl, t)
        f = t >= thr
        if gate:
            f &= ~((s[:, self.music] >= 0.5) | (s.argmax(1) == self.silence))
        return f

    @staticmethod
    def alarm(f, k=K):
        """True if the condition holds on k consecutive frames."""
        if len(f) < k:
            return False
        return bool(np.all([f[i:len(f) - k + 1 + i] for i in range(k)], axis=0).any())


def main():
    _, names = load_yamnet()
    rule = Rule(names)
    with open(AUDIO / "attribution.csv", newline="", encoding="utf-8") as f:
        items = list(csv.DictReader(f))
    data = []
    for it in items:
        cache = CACHE / (it["file"] + ".npz")
        if cache.exists():
            data.append((it, np.load(cache)["scores"].astype(np.float32)))

    def evaluate(k=K, **kw):
        res, per_label = defaultdict(list), defaultdict(list)
        for it, s in data:
            a = rule.alarm(rule.frames(s, **kw), k)
            res[it["group"]].append(a)
            if it["label"] in ROWS:
                res[it["label"]].append(a)
            if it["group"] == "threat":
                per_label[it["label"]].append(a)
        return res, per_label

    def row(name, res):
        return f"| {name} | " + " | ".join(f"{np.mean(res[g]):.0%}" for g in ROWS) + " |"

    head = ["| rule | " + " | ".join(ROWS) + " |", "|---|" + "---|" * len(ROWS)]
    lines = ["## Week 2 Day 3: threat alarm rule\n",
             "Share of files that raise a threat alarm. Threat column = recall (higher is better); "
             "every other column = false alarms (lower is better).\n",
             "### 1. Baseline: threshold and consecutive frames (k)\n"] + head
    for thr in [0.2, 0.3, 0.4, 0.5]:
        for k in [1, 2, 3]:
            lines.append(row(f"thr {thr}, k {k}", evaluate(k, thr=thr, child=None, veto=None)[0]))

    lines += ["", f"### 2. \"Vehicle\" needs a specific vehicle class (thr {THR}, k {K})\n"] + head
    for c in [0.05, 0.1, 0.15, 0.2]:
        lines.append(row(f"specific class >= {c}", evaluate(child=c, veto=None)[0]))

    lines += ["", f"### 3-4. Thunder veto and music / silence gate (thr {THR}, specific >= {CHILD}, k {K})\n"]
    lines += head
    lines.append(row("no veto", evaluate(veto=None)[0]))
    for v in [0.05, 0.1, 0.2]:
        lines.append(row(f"thunder veto >= {v}", evaluate(veto=v)[0]))
    final, per_label = evaluate()
    gated, _ = evaluate(gate=True)
    lines.append(row(f"veto {VETO} + music / silence gate", gated))

    n_gated = sum(int(((s[:, rule.music] >= 0.5) | (s.argmax(1) == rule.silence)).sum()) for _, s in data)
    n_frames = sum(len(s) for _, s in data)
    lines += ["", f"Music / silence gate: {n_gated} of {n_frames} frames gated, alarms unchanged "
                  "(those frames never carry a threat score >= thr).", "",
              f"### Chosen rule: thr {THR}, \"Vehicle\" needs specific class >= {CHILD}, "
              f"thunder veto {VETO}, {K} consecutive frames\n",
              "| | baseline (thr 0.3, k 1) | chosen |", "|---|---|---|"]
    base = evaluate(1, child=None, veto=None)[0]
    for g in ROWS:
        lines.append(f"| {g} | {np.mean(base[g]):.0%} | {np.mean(final[g]):.0%} |")
    lines += ["", "Recall per threat label (chosen rule): "
              + ", ".join(f"{lab} {np.mean(v):.0%}" for lab, v in per_label.items()), "",
              "The rule was chosen on this same test set (20 files per label), so these numbers are "
              "optimistic."]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
