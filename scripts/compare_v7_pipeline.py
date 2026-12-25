"""
v4 vs v7 species model inside the real video pipeline. Same method as compare_v3_pipeline.py.

Usage:
    python scripts/compare_v7_pipeline.py              (3 clips at a time; --workers 1 on a small machine)
"""

import re

import compare_v3_pipeline as base
import evaluate_v7 as e7

# the confidence evaluate_v7.py chose for v7 on the validation photos (not on these clips)
found = re.findall(r"^\| v7 \| (0\.\d+) \|", e7.base.OUT.read_text(encoding="utf-8"), re.M)

# set at import time, so the worker processes get the same values
base.MODELS = e7.base.MODELS
base.RAW = base.RES / "cache" / "v7_raw"
base.OUT = base.RES / "v7_pipeline_comparison.md"
base.TITLE = "v4 vs v7"
base.NOTE = f"{found[-1]} was chosen for v7 on the validation photos, not on these clips."
base.RUNS = [("v4", 0.40)] + [("v7", c) for c in dict.fromkeys((0.40, float(found[-1])))]

if __name__ == "__main__":
    base.main()
