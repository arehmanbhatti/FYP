"""
v4 vs v6 species model inside the real video pipeline. Same method as compare_v3_pipeline.py.

Usage:
    python scripts/compare_v6_pipeline.py              (3 clips at a time; --workers 1 on a small machine)
"""

import compare_v3_pipeline as base
import evaluate_v6 as e6

# set at import time, so the worker processes get the same values
base.MODELS = e6.base.MODELS
base.RAW = base.RES / "cache" / "v6_raw"
base.OUT = base.RES / "v6_pipeline_comparison.md"
base.TITLE = "v4 vs v6"
base.NOTE = "0.45 was chosen for v6 on the validation photos, not on these clips."
base.RUNS = [("v4", 0.40), ("v6", 0.40), ("v6", 0.45)]

if __name__ == "__main__":
    base.main()
