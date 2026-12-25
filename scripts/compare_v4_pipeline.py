"""
v3 vs v4 species model inside the real video pipeline (person model, unknown-animal detector, tracking).

Same method as compare_v3_pipeline.py, whose functions are used here. Each model is scored at the pipeline's
0.30 and at its own best threshold, which evaluate_v4.py chose on the v2 validation split (not on these clips).

Usage (after evaluate_v4.py):
    python scripts/compare_v4_pipeline.py              (3 clips at a time; --workers 1 on a small machine)
"""

import compare_v3_pipeline as base
from evaluate_v4 import MODELS, OUT, PIPELINE_CONF
from make_dashboard_data import num, tables

# set at import time, so the worker processes get the same values
base.MODELS = MODELS
base.RAW = base.RES / "cache" / "v4_raw"
base.OUT = base.RES / "v4_pipeline_comparison.md"
base.TITLE = "v3 vs v4"
base.NOTE = "The other threshold of each model is its best-F1 one on the v2 validation split."
base.RUNS = sorted({(r["Model"], num(r["conf"])) for r in tables(OUT)[0]} | {(m, PIPELINE_CONF) for m in MODELS}) \
    if OUT.exists() else [(m, PIPELINE_CONF) for m in MODELS]

if __name__ == "__main__":
    base.main()
