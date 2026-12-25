"""
A local page that shows what training is and how the running one is going (http://localhost:8050).

  - live: round, progress inside the round, time left, errors and scores of every finished round
  - the four things that happen in a round, as a small animation
  - the same unseen photos through every version so far, with the real predictions

Only reads files the training writes (runs/<name>/results.csv, data/train_<v>.log). The example predictions are made
once, on the processor, and kept in data/results/training_view.json, so a running training is not disturbed.
The page is in Roman Urdu because it is an explanation for the project's owner.

Usage:
    python scripts/training_view.py                    # newest run
"""

import csv
import json
import re
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS, PAGE = ROOT / "runs", Path(__file__).with_name("training_view.html")
PHOTOS = ROOT / "data" / "yolo_dataset_v2" / "images" / "test"
CACHE = ROOT / "data" / "results" / "training_view.json"
PORT = 8050
# test photos no version was trained on, chosen because they show a change; the last one is still wrong
EXAMPLES = ["golden_jackal_22276773", "striped_hyena_46459148", "wild_boar_2462602", "nilgai_36559338",
            "leopard_1693416", "wild_boar_184662"]
STAGES = [("coco", "yolo11n.pt", 0.40, 640), ("v1", "species_v1", 0.30, 320), ("v2", "species_v2", 0.30, 320),
          ("v3", "species_v3", 0.30, 320), ("v4", "species_v4", 0.40, 320)]


def examples():
    if CACHE.exists():
        return
    from ultralytics import YOLO
    from day5_evaluate import load_gt
    credit = {}
    for name in ("attribution.csv", "manifest_v2.csv"):
        with open(ROOT / "data" / "dataset" / name, encoding="utf-8") as fh:
            credit |= {Path(r["file"]).stem: r["attribution"] for r in csv.DictReader(fh)}
    out = [{"id": s, "species": s.rsplit("_", 1)[0], "credit": credit.get(s, ""), "stages": {},
            "truth": [b for _, b in load_gt(PHOTOS.parents[1] / "labels" / "test" / f"{s}.txt")]} for s in EXAMPLES]
    for key, weights, conf, size in STAGES:
        model = YOLO(weights if weights.endswith(".pt") else str(RUNS / weights / "weights" / "best.pt"))
        for e in out:
            r = model.predict(str(PHOTOS / f"{e['id']}.jpg"), conf=conf, imgsz=size, device="cpu", verbose=False)[0]
            e["stages"][key] = [{"label": r.names[int(b.cls[0])], "conf": round(float(b.conf[0]), 2),
                                 "box": [round(v, 4) for v in b.xyxyn[0].tolist()]} for b in r.boxes]
    CACHE.write_text(json.dumps(out))


def versions():
    return sorted((d.name[8:] for d in RUNS.glob("species_v*") if (d / "results.csv").exists()),
                  key=lambda v: (RUNS / f"species_{v}" / "results.csv").stat().st_mtime)


def state(version):
    run = RUNS / f"species_{version}"
    with open(run / "results.csv", newline="") as fh:
        rows = [{k.strip(): v for k, v in r.items()} for r in csv.DictReader(fh)]
    rows = [{"round": int(r["epoch"]), "time": float(r["time"]), "train": float(r["train/cls_loss"]),
             "exam": float(r["val/cls_loss"]), "score": float(r["metrics/mAP50(B)"]),
             "found": float(r["metrics/recall(B)"])} for r in rows if r.get("metrics/recall(B)")]
    total = int(re.search(r"^epochs:\s*(\d+)", (run / "args.yaml").read_text(), re.M).group(1))
    out = {"version": version, "total": total, "rows": rows, "step": None}
    log = ROOT / "data" / f"train_{version}.log"
    if len(rows) < total and log.exists():
        with open(log, "rb") as fh:
            fh.seek(max(0, log.stat().st_size - 6000))
            tail = fh.read().decode("utf-8", "ignore")
        found = re.findall(r"(\d+)/%d\s.*?(\d+)%% .*?(\d+)/(\d+) " % total, tail)
        if found:
            out["step"] = dict(zip(("round", "percent", "done", "of"), map(int, found[-1])))
    return out


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path, known = self.path.split("?")[0], versions()
        m = re.fullmatch(r"/run/(v\d+)", path)
        photo = re.fullmatch(r"/photo/(\w+)\.jpg", path)
        batch = re.fullmatch(r"/batch/(v\d+)\.jpg", path)
        if path == "/":
            self.send("text/html; charset=utf-8", PAGE.read_bytes())
        elif path == "/examples":
            self.send("application/json", CACHE.read_bytes())
        elif path == "/versions":
            self.send("application/json", json.dumps(known).encode())
        elif m and m[1] in known:
            self.send("application/json", json.dumps(state(m[1])).encode())
        elif photo and photo[1] in EXAMPLES:
            self.send("image/jpeg", (PHOTOS / f"{photo[1]}.jpg").read_bytes())
        elif batch and batch[1] in known:
            self.send("image/jpeg", (RUNS / f"species_{batch[1]}" / "train_batch0.jpg").read_bytes())
        else:
            self.send_error(404)

    def send(self, kind, body):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    examples()
    print(f"http://localhost:{PORT}", flush=True)
    if "--no-browser" not in sys.argv:
        webbrowser.open(f"http://localhost:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
