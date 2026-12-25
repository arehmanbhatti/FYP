"""
v4 vs v6 (the blend of v4 and v5, scripts/blend_models.py), on photos neither was trained on.

Same method as evaluate_v4.py, whose code is used here. v4 at the confidence it is used with, v6 at the same one and
at the one chosen with the blend on the validation photos.

Usage:
    python scripts/evaluate_v6.py
"""

import evaluate_v4 as base

base.NEW_SETS = base.NEW_SETS + [base.ROOT / "data" / "yolo_dataset_v5"]
base.MODELS = {v: base.ROOT / "runs" / f"species_{v}" / "weights" / "best.pt" for v in ("v4", "v6")}
base.OUT = base.ROOT / "data" / "results" / "v6_evaluation.md"
base.CONF, base.CHOSEN = 0.40, {"v4": 0.40, "v6": 0.45}

if __name__ == "__main__":
    base.main()
