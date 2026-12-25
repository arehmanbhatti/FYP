"""
Blend two versions of the species model: every weight is a mix of both.

v5 was fine-tuned from v4, so the two are close and a mix can keep the strong sides of both without a new training.
The share of v5 and the confidence are chosen on the VALIDATION photos of the v5 set, by the best F1. Photos without
our species are part of it, so false alarms count. The test photos and clips are not used here.

Writes runs/species_v6/weights/best.pt and data/results/v6_blend.md. Then: evaluate_v6.py, compare_v6_pipeline.py.

Usage:
    python scripts/blend_models.py
"""

import copy

import torch
from ultralytics import YOLO

import evaluate_v2 as e2
from day5_evaluate import load_gt, prf

ROOT = e2.ROOT
DATA = ROOT / "data" / "yolo_dataset_v5"
SHARES = [0.0, 0.25, 0.5, 0.75, 1.0]
THRESHOLDS = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60]
OUT = ROOT / "runs" / "species_v6" / "weights"


def blend(a, b, share):
    """Checkpoint with (1 - share) of a and share of b."""
    out = copy.deepcopy(a)
    x, y = a["model"].float().state_dict(), b["model"].float().state_dict()
    out["model"] = out["model"].float()
    out["model"].load_state_dict({k: torch.lerp(v, y[k], share) if v.is_floating_point() else v for k, v in x.items()})
    out["model"].half()
    out["ema"] = None
    return out


def main():
    a, b = (torch.load(ROOT / "runs" / f"species_{v}" / "weights" / "best.pt", map_location="cpu", weights_only=False)
            for v in ("v4", "v5"))
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted((DATA / "images" / "val").glob("*.jpg"))
    gts = {f.stem: load_gt(DATA / "labels" / "val" / f"{f.stem}.txt") for f in files}
    empty = [s for s, g in gts.items() if not g]
    lines = ["## Blending v4 and v5\n", f"{len(files)} validation photos, {len(empty)} of them without our species.\n",
             "| Share of v5 | best conf | F1 | precision | recall | false alarms |", "|---|---|---|---|---|---|"]
    best = None
    for share in SHARES:
        path = OUT / f"blend_{share:.2f}.pt"
        torch.save(blend(a, b, share), path)
        preds = e2.predict(YOLO(str(path)), files)
        p, r, f1, t = max((( *prf(*(sum(d.values()) for d in e2.totals(preds, gts, t))), t) for t in THRESHOLDS),
                          key=lambda x: x[2])
        alarms = sum(any(c >= t for _, c, _ in preds[s]) for s in empty)
        lines.append(f"| {share:.2f} | {t:.2f} | {f1:.3f} | {p:.2f} | {r:.2f} | {alarms} / {len(empty)} |")
        print(lines[-1], flush=True)
        if best is None or f1 > best[0]:
            best = (f1, share, t, path)
    lines.append(f"\nChosen: share {best[1]:.2f} at conf {best[2]:.2f}.")
    best[3].replace(OUT / "best.pt")
    for f in OUT.glob("blend_*.pt"):
        f.unlink()
    (ROOT / "data" / "results" / "v6_blend.md").write_text("\n".join(lines) + "\n")
    print(lines[-1])


if __name__ == "__main__":
    main()
