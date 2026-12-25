"""
Is v7 only less strict than v4? Both at 0.40 are not equally strict, so this gives v7 the confidence at which it
raises no more false alarms than v4 does at 0.40 - chosen on the VALIDATION negatives - and then reads the test parts.

Usage:
    python scripts/threshold_v7.py
"""

from ultralytics import YOLO

import evaluate_v2 as e2
import evaluate_v4 as base
import evaluate_v7 as e7
from day5_evaluate import prf

OUT = base.ROOT / "data" / "results" / "v7_threshold.md"


def main():
    val = sorted((e7.V7 / "images" / "val").glob("neg_*.jpg"))
    old = sorted((e2.DATA / "images" / "test").glob("*.jpg"))
    sets = {"v2 test": ([f for f in old if not f.stem.startswith("neg_")], [f for f in old if f.stem.startswith("neg_")])}
    ct = sorted((e7.V7 / "images" / "test").glob("*_ct_*.jpg")) or [
        f for f in sorted((e7.V7 / "images" / "test").glob("*.jpg")) if "_ct" in f.stem]
    sets["camera trap test"] = ([f for f in ct if not f.stem.startswith("neg_")], [f for f in ct if f.stem.startswith("neg_")])
    models = {v: YOLO(str(p)) for v, p in base.MODELS.items()}
    on_val = {v: e2.predict(m, val) for v, m in models.items()}
    limit = base.alarms(on_val["v4"], 0.40)
    equal = next(t / 100 for t in range(40, 96) if base.alarms(on_val["v7"], t / 100) <= limit)
    lines = ["## v7 made as strict as v4\n",
             f"On {len(val)} validation negatives v4 at 0.40 raises {limit} false alarms, v7 at 0.40 "
             f"{base.alarms(on_val['v7'], 0.40)}. v7 needs {equal:.2f} to raise no more than v4.\n",
             "| Photos | Model | conf | precision | recall | false alarms |", "|---|---|---|---|---|---|"]
    for name, (pos, neg) in sets.items():
        for v, t in dict.fromkeys((("v4", 0.40), ("v7", 0.40), ("v7", equal))):
            tp, fp, fn = e2.totals(e2.predict(models[v], pos), base.gt(pos), t)
            p, r, _ = prf(sum(tp.values()), sum(fp.values()), sum(fn.values()))
            lines.append(f"| {name} ({len(pos)} + {len(neg)}) | {v} | {t:.2f} | {p:.2f} | {r:.2f} | "
                         f"{base.alarms(e2.predict(models[v], neg), t)} / {len(neg)} |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
