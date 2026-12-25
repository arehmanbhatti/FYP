"""
Extra files a running training writes for the live page (scripts/training_view.py), used by train.py.

  runs/<name>/live.json      after every round: score, precision and recall of every species on the check photos
  runs/<name>/preview.json   after every round: what the model says about a few fixed photos it never learns from

The photos are listed in data/results/<version>_preview.txt (file stems, one per line, from the test split).
A problem in here is printed and never stops the training.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF = 0.40


def attach(model, name, start):
    """start: the weights the training begins with, shown as round 0."""
    run = ROOT / "runs" / name
    live, preview = run / "live.json", run / "preview.json"
    stems = ROOT / "data" / "results" / f"{name.replace('species_', '')}_preview.txt"

    def load(path):
        return json.loads(path.read_text()) if path.exists() else {}

    def store(path, data):
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        tmp.replace(path)               # the page never sees half a file

    def safe(f):
        def g(trainer):
            try:
                f(trainer)
            except Exception as e:
                print(f"\nlive page: {type(e).__name__}: {e}", flush=True)
        return g

    def look(trainer, weights, n):
        if not stems.exists():
            return
        from ultralytics import YOLO
        folder = Path(trainer.data["test"])
        photos = [folder / f"{s}.jpg" for s in stems.read_text().split()]
        m = YOLO(str(weights))
        out = load(preview) if n else {}
        out[str(n)] = {p.stem: [{"label": r.names[int(b.cls[0])], "conf": round(float(b.conf[0]), 2),
                                 "box": [round(v, 4) for v in b.xyxyn[0].tolist()]} for b in r.boxes]
                       for p in photos
                       for r in m.predict(str(p), conf=CONF, imgsz=trainer.args.imgsz, device=0, verbose=False)}
        store(preview, out)

    def started(trainer):
        if trainer.start_epoch == 0:
            live.unlink(missing_ok=True)
            look(trainer, start, 0)

    def scored(trainer):
        n = str(trainer.epoch + 1)
        out = load(live)
        if n in out:                    # called once more for the final check of the best weights
            return
        box = trainer.validator.metrics.box
        out[n] = {trainer.data["names"][int(c)]: [round(float(v), 4) for v in (box.ap50[i], box.p[i], box.r[i])]
                  for i, c in enumerate(box.ap_class_index)}
        store(live, out)

    model.add_callback("on_train_start", safe(started))
    model.add_callback("on_fit_epoch_end", safe(scored))
    model.add_callback("on_model_save", safe(lambda t: look(t, t.last, t.epoch + 1)))
