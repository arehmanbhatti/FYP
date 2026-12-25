"""
v3 vs v4 species model, on photos neither was trained on.

  A. the v2 test split (all 8 species + v2 negatives), the same yardstick as v1 - v3
  B. the test part of the photos added for v4: boar, jackal, chinkara, peafowl, look-alikes, dogs, backpacks
  C. the test part of the photos added for v3: nilgai must not get worse
  D. frames of the test clips, every 0.5 s, species model only

Both models at the pipeline's confidence (0.30) and at their best-F1 one from the v2 validation split.
Photographers of the test photos have no photo in the training part. Boxes are automatic, not hand-checked.

Usage:
    python scripts/evaluate_v4.py
"""

import json
from collections import Counter

from ultralytics import YOLO

import evaluate_v2 as e2
from day5_evaluate import load_gt, prf
from day7_videos import EXPECT
from evaluate_v2 import IMGSZ, THRESHOLDS, neg_group, totals
from evaluate_v3 import PIPELINE_CONF, V3, clip_frames

ROOT = e2.ROOT
NEW_SETS = [ROOT / "data" / "yolo_dataset_v4"]          # evaluate_v5.py sets its own, also the four below
OUT = ROOT / "data" / "results" / "v4_evaluation.md"
MODELS = {v: ROOT / "runs" / f"species_{v}" / "weights" / "best.pt" for v in ("v3", "v4")}
CONF = PIPELINE_CONF
CHOSEN = {}                     # {model: confidence already chosen elsewhere}, used instead of the best-F1 one


def gt(files):
    return {f.stem: load_gt(f.parents[2] / "labels" / f.parent.name / f"{f.stem}.txt") for f in files}


def test_groups(root):
    out = {}
    for stem, (group, split, *_) in json.loads((root / "new_photos.json").read_text()).items():
        if split == "test":
            out.setdefault(group, []).append(root / "images" / "test" / f"{stem}.jpg")
    return dict(sorted(out.items()))


def alarms(preds, t, only=None):
    return sum(any(s >= t and only in (None, c) for c, s, _ in x) for x in preds.values())


def main():
    old = sorted((e2.DATA / "images" / "test").glob("*.jpg"))
    pos, neg = [f for f in old if not f.stem.startswith("neg_")], [f for f in old if f.stem.startswith("neg_")]
    val = sorted((e2.DATA / "images" / "val").glob("*.jpg"))
    gt_val, gt_pos = gt(val), gt(pos)
    nilgai, new = test_groups(V3), {}
    for root in NEW_SETS:
        new |= test_groups(root)
    clips = clip_frames()

    lines = [f"## Species model {' vs '.join(MODELS)}\n", "### A. v2 test split\n",
             f"{len(pos)} animal photos, {len(neg)} negatives. Same split for both models.\n",
             "| Model | conf | mAP@50 | mAP@50-95 | precision | recall | false alarm on negatives |",
             "|---|---|---|---|---|---|---|"]
    per_sp, neg_rows, b_sp, b_neg, c_rows, d_rows, best = ({} for _ in range(7))
    for name, path in MODELS.items():
        model = YOLO(str(path))
        names = model.names
        cid = {v: k for k, v in names.items()}
        m = model.val(data=str(e2.DATA / "data_local.yaml"), split="test", imgsz=IMGSZ, verbose=False, plots=False,
                      workers=2)
        pv, pp, pn = (e2.predict(model, x) for x in (val, pos, neg))
        f1 = {t: prf(*(sum(d.values()) for d in totals(pv, gt_val, t)))[2] for t in THRESHOLDS}
        best[name] = CHOSEN.get(name) or max(f1, key=f1.get)
        for t in dict.fromkeys((CONF, best[name])):
            tp, fp, fn = totals(pp, gt_pos, t)
            p, r, _ = prf(sum(tp.values()), sum(fp.values()), sum(fn.values()))
            lines.append(f"| {name} | {t:.2f} | {m.box.map50:.3f} | {m.box.map:.3f} | {p:.2f} | {r:.2f} | "
                         f"{alarms(pn, t)} / {len(neg)} |")
            per_sp[name, t] = {k: prf(tp[k], fp[k], fn[k])[:2] for k in names}
            n = Counter(neg_group(f.stem) for f in neg)
            hit = Counter(neg_group(s) for s, x in pn.items() if any(c >= t for _, c, _ in x))
            neg_rows[name, t] = {g: f"{hit[g]} / {n[g]}" for g in n}
        for g, files in new.items():
            preds = e2.predict(model, files)
            for t in (CONF, best[name]):
                if g.startswith("neg "):
                    b_neg[g, name, t] = f"{alarms(preds, t)} / {alarms(preds, t, cid['wild_boar'])} of {len(files)}"
                else:
                    tp, fp, fn = totals(preds, gt(files), t)
                    p, r, _ = prf(sum(tp.values()), sum(fp.values()), sum(fn.values()))
                    b_sp[g, name, t] = f"{p:.2f} / {r:.2f}"
        for g, files in nilgai.items():
            preds = e2.predict(model, files)
            for t in (CONF, best[name]):
                other = sum(any(c != cid["nilgai"] and s >= t for c, s, _ in x) for x in preds.values())
                c_rows[g, name, t] = f"{alarms(preds, t, cid['nilgai'])} / {other} of {len(files)}"
        for clip, frames in clips.items():
            found = [[(names[int(b.cls[0])], float(b.conf[0])) for b in
                      model.predict(fr, conf=min(CONF, best[name]), imgsz=IMGSZ, verbose=False,
                                    agnostic_nms="dog" in cid)[0].boxes if names[int(b.cls[0])] != "dog"]
                     for fr in frames]
            for t in (CONF, best[name]):
                got = [{sp for sp, c in x if c >= t} for x in found]
                d_rows[clip, name, t] = (f"{sum(EXPECT[clip] in g for g in got)} / "
                                         f"{sum(bool(g - {EXPECT[clip]}) for g in got)} of {len(frames)}")

    runs = [(m, t) for m in MODELS for t in dict.fromkeys((CONF, best[m]))]
    head = lambda first: [f"| {first} | " + " | ".join(f"{m} @ {t:.2f}" for m, t in runs) + " |",
                          "|---|" + "---|" * len(runs)]
    row = lambda first, cell: f"| {first} | " + " | ".join(cell(r) for r in runs) + " |"
    lines += ["\nPrecision / recall per species:\n", *head("Species")]
    lines += [row(sp, lambda r: f"{per_sp[r][k][0]:.2f} / {per_sp[r][k][1]:.2f}") for k, sp in names.items()
              if all(k in per_sp[r] for r in runs)]         # v8 has one name more
    lines += ["\nNegatives with any species box:\n", *head("Negative type")]
    lines += [row(g, lambda r: neg_rows[r][g]) for g in neg_rows[runs[0]]]
    lines += ["\n### B. New photos (test part)\n", "Precision / recall:\n", *head("Species")]
    lines += [row(f"{g} ({len(f)} photos)", lambda r: b_sp[g, *r]) for g, f in new.items() if not g.startswith("neg ")]
    lines += ["\nPhotos without any of the 8 species: called any species / called wild boar:\n", *head("Photos")]
    lines += [row(g[4:].replace("_", " "), lambda r: b_neg[g, *r]) for g in new if g.startswith("neg ")]
    lines += ["\n### C. Nilgai photos of v3 (test part): images called nilgai / called another species\n",
              *head("Group")]
    lines += [row(g, lambda r: c_rows[g, *r]) for g in nilgai]
    lines += ["\n### D. Test clips: frames with the right species / with a wrong species\n",
              "Species model only: no person model, unknown-animal detector or tracking.\n", *head("Clip")]
    lines += [row(f"{c} ({EXPECT[c] or 'none'})", lambda r: d_rows[c, *r]) for c in clips]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
