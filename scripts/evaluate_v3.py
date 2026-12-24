"""
v2 vs v3 species model, on photos neither was trained on.

  A. the v2 test split (all 8 species + v2 negatives): v3 must not get worse here
  B. the test part of the photos added for v3: wild nilgai, captive nilgai, look-alikes
     (elk, deer, antelopes, horse)
  C. frames of the test clips, every 0.5 s, species model only

The confidence is the pipeline's own (0.30) for both models, plus the best-F1 one from the v2
validation split. Boxes are automatic (two detectors), not hand-checked.

Usage:
    python scripts/evaluate_v3.py
"""

import json
from collections import Counter

import cv2
from ultralytics import YOLO

from day5_evaluate import load_gt, prf
from day7_videos import EXPECT
from evaluate_v2 import FLOOR, IMGSZ, THRESHOLDS, neg_group, totals

import evaluate_v2 as e2

ROOT = e2.ROOT
V3 = ROOT / "data" / "yolo_dataset_v3"
OUT = ROOT / "data" / "results" / "v3_evaluation.md"
MODELS = {"v2": ROOT / "runs" / "species_v2" / "weights" / "best.pt",
          "v3": ROOT / "runs" / "species_v3" / "weights" / "best.pt"}
PIPELINE_CONF = 0.30


def clip_frames():
    out = {}
    for f in sorted((ROOT / "data" / "sample_videos").glob("*.webm")):
        cap, frames, nxt = cv2.VideoCapture(str(f)), [], 0.0
        while cap.grab():
            t = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000
            if t >= nxt:
                ok, fr = cap.retrieve()
                if ok and fr.mean() > 3:
                    frames.append(fr)
                nxt = t + 0.5
        out[f.stem] = frames
    return out


def main():
    groups = json.loads((V3 / "new_photos.json").read_text())
    new = {g: [V3 / "images" / "test" / f"{s}.jpg" for s, (gg, sp) in groups.items() if gg == g and sp == "test"]
           for g in sorted({g for g, _ in groups.values()})}
    old = sorted((e2.DATA / "images" / "test").glob("*.jpg"))
    pos, neg = [f for f in old if not f.stem.startswith("neg_")], [f for f in old if f.stem.startswith("neg_")]
    val = sorted((e2.DATA / "images" / "val").glob("*.jpg"))
    gt = lambda files, root, split: {f.stem: load_gt(root / "labels" / split / f"{f.stem}.txt") for f in files}
    gt_val, gt_pos = gt(val, e2.DATA, "val"), gt(pos, e2.DATA, "test")
    clips = clip_frames()

    lines = ["## Species model v2 vs v3\n", "### A. v2 test split\n",
             f"{len(pos)} animal photos, {len(neg)} negatives. Same split for both models.\n",
             "| Model | conf | mAP@50 | mAP@50-95 | precision | recall | false alarm on negatives |",
             "|---|---|---|---|---|---|---|"]
    per_sp, b_rows, c_rows, neg_rows = {}, {}, {}, {}
    for name, path in MODELS.items():
        model = YOLO(str(path))
        m = model.val(data=str(e2.DATA / "data_local.yaml"), split="test", imgsz=IMGSZ, verbose=False, plots=False,
                      workers=2)
        pv, pp, pn = (e2.predict(model, x) for x in (val, pos, neg))
        f1 = {t: prf(*(sum(d.values()) for d in totals(pv, gt_val, t)))[2] for t in THRESHOLDS}
        best = max(f1, key=f1.get)
        for t in dict.fromkeys((PIPELINE_CONF, best)):
            tp, fp, fn = totals(pp, gt_pos, t)
            p, r, _ = prf(sum(tp.values()), sum(fp.values()), sum(fn.values()))
            fa = [s for s in pn if any(c >= t for _, c, _ in pn[s])]
            lines.append(f"| {name} | {t:.2f} | {m.box.map50:.3f} | {m.box.map:.3f} | {p:.2f} | {r:.2f} | "
                         f"{len(fa)} / {len(neg)} |")
            if t == PIPELINE_CONF:
                per_sp[name] = {k: prf(tp[k], fp[k], fn[k])[:2] for k in model.names}
                hit, n = Counter(map(neg_group, fa)), Counter(neg_group(f.stem) for f in neg)
                neg_rows[name] = {g: f"{hit[g]} / {n[g]}" for g in n}
        nil = next(k for k, v in model.names.items() if v == "nilgai")
        for g, files in new.items():
            p = e2.predict(model, files)
            as_nil = sum(any(c == nil and s >= PIPELINE_CONF for c, s, _ in x) for x in p.values())
            other = sum(any(c != nil and s >= PIPELINE_CONF for c, s, _ in x) for x in p.values())
            b_rows[g, name] = f"{as_nil} / {other} of {len(files)}"
            if g == "look-alikes":
                taxon = lambda s: s[4:].rsplit("_", 1)[0]
                n = Counter(taxon(f.stem) for f in files)
                h = Counter(taxon(s) for s, x in p.items() if any(c == nil and y >= PIPELINE_CONF for c, y, _ in x))
                for k in n:
                    b_rows["- " + k.replace("_", " "), name] = f"{h[k]} of {n[k]}"
        for clip, frames in clips.items():
            c = Counter()
            for fr in frames:
                got = {model.names[int(b.cls[0])] for b in
                       model.predict(fr, conf=PIPELINE_CONF, imgsz=IMGSZ, verbose=False)[0].boxes}
                c["ok"] += EXPECT[clip] in got
                c["wrong"] += bool(got - {EXPECT[clip]})
            c_rows[clip, name] = f"{c['ok']} / {c['wrong']} of {len(frames)}"
        names = model.names
    both = list(MODELS)
    head = lambda first: [f"| {first} | " + " | ".join(both) + " |", "|---|" + "---|" * len(both)]
    lines += [f"\nPrecision / recall per species at conf {PIPELINE_CONF:.2f}:\n", *head("Species")]
    lines += [f"| {sp} | " + " | ".join(f"{per_sp[m][k][0]:.2f} / {per_sp[m][k][1]:.2f}" for m in both) + " |"
              for k, sp in names.items()]
    lines += [f"\nNegatives with any species box at conf {PIPELINE_CONF:.2f}:\n", *head("Negative type")]
    lines += [f"| {g} | " + " | ".join(neg_rows[m][g] for m in both) + " |" for g in neg_rows["v2"]]
    lines += ["\n### B. New photos (test part): images called nilgai / called another species\n", *head("Group")]
    lines += [f"| {g} | " + " | ".join(b_rows[g, m] for m in both) + " |" for g in dict.fromkeys(g for g, _ in b_rows)]
    lines += ["\nFor nilgai the first number should be high; for look-alikes both should be 0. "
              "Lines with a dash: called nilgai, per look-alike.",
              "\n### C. Test clips: frames with the right species / with a wrong species\n",
              "Species model only: no person model, unknown-animal detector or tracking.\n",
              "| Clip | expected | " + " | ".join(both) + " |", "|---|---|" + "---|" * len(both)]
    lines += [f"| {c} | {EXPECT[c] or 'none'} | " + " | ".join(c_rows[c, m] for m in both) + " |" for c in clips]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
