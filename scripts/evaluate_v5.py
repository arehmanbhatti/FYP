"""
v4 vs v5 species model, on photos neither was trained on. Same method as evaluate_v4.py, whose code is used here.

B holds the test parts of the photos added for v4 and for v5. Both models at the pipeline's confidence (0.40) and
at their best-F1 one from the v2 validation split.

Usage:
    python scripts/evaluate_v5.py
"""

import evaluate_v4 as base

base.NEW_SETS = base.NEW_SETS + [base.ROOT / "data" / "yolo_dataset_v5"]
base.MODELS = {v: base.ROOT / "runs" / f"species_{v}" / "weights" / "best.pt" for v in ("v4", "v5")}
base.OUT = base.ROOT / "data" / "results" / "v5_evaluation.md"
base.CONF = 0.40

if __name__ == "__main__":
    base.main()
