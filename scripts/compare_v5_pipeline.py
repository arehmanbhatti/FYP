"""
v4 vs v5 species model inside the real video pipeline. Same method as compare_v3_pipeline.py.

Usage (after evaluate_v5.py):
    python scripts/compare_v5_pipeline.py              (3 clips at a time; --workers 1 on a small machine)
"""

import compare_v3_pipeline as base
import evaluate_v5 as e5
from make_dashboard_data import num, tables

# set at import time, so the worker processes get the same values
base.MODELS = e5.base.MODELS
base.RAW = base.RES / "cache" / "v5_raw"
base.OUT = base.RES / "v5_pipeline_comparison.md"
base.TITLE = "v4 vs v5"
base.NOTE = "0.40 is the pipeline's threshold. Another one is the model's best-F1 one on the v2 validation split."
base.RUNS = sorted({(r["Model"], num(r["conf"])) for r in tables(e5.base.OUT)[0]}) if e5.base.OUT.exists() else []

if __name__ == "__main__":
    base.main()
