"""
A local page that shows what training is and how the running one is going (http://localhost:8050).

  - the whole job: download, boxes, training, comparison with the version in use
  - live: round, progress inside the round, time left, the graphics card, errors and scores of every finished round,
    score of every species, and the same few photos after every round (written by training_live.py)
  - the four things that happen in a round, as a small animation
  - the same unseen photos through every version so far, with the real predictions

Only reads files the job writes (runs/<name>/, data/*_<v>.log). The example predictions are made
once, on the processor, and kept in data/results/training_view.json, so a running training is not disturbed.

Usage:
    python scripts/training_view.py                    # newest run
    python scripts/training_view.py --job v7           # also show the steps before and after the training
"""

import csv
import json
import re
import subprocess
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS, PAGE = ROOT / "runs", Path(__file__).with_name("training_view.html")
PHOTOS = ROOT / "data" / "yolo_dataset_v2" / "images" / "test"
CACHE = ROOT / "data" / "results" / "training_view.json"
PORT = 8050
JOB = sys.argv[sys.argv.index("--job") + 1] if "--job" in sys.argv else None
WANTED = {"v8": 3850}           # photos a download is going to fetch, where its log does not say so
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


def read(path, last=None):
    if not path.exists():
        return ""
    with open(path, "rb") as fh:
        if last:
            fh.seek(max(0, path.stat().st_size - last))
        return fh.read().decode("utf-8", "ignore")


def job(v):
    """The steps of the whole job, from what each step prints."""
    data, res = ROOT / "data", ROOT / "data" / "results"
    log = read(data / f"download_{v}.log")
    got = re.findall(r"^(\d+)/(\d+) photos", log, re.M)
    end = re.search(r"^done, (\d+) photos", log, re.M)
    n, of = (int(end[1]), int(end[1])) if end else map(int, got[-1]) if got else (0, 0)
    if log and not end and not got:         # the log counts per species: take the list of what is there
        n = max(0, read(data / "dataset" / f"manifest_{v}.csv").count("\n") - 1)
        of = max(n, WANTED.get(v, 0))
    steps = [{"name": "Download photos", "done": bool(end), "begun": bool(log), "n": n, "of": of, "unit": "photos"}]

    log = read(data / f"build_{v}.log")
    parts = {k: (int(a), int(a)) for k, a in re.findall(r"^labelling (\w+): (\d+) new", log, re.M)}
    names = list(parts)
    counts = {k: 0 if k == names[-1] else parts[k][1] for k in names}
    for k, a, _ in re.findall(r"^(\w+) (\d+)/(\d+) photos labelled", log, re.M):
        counts[k] = max(counts.get(k, 0), int(a))
    built = f"Whole {v} set" in log
    of = max(sum(p[1] for p in parts.values()), species_photos(v))
    steps.append({"name": "Draw the boxes", "done": built, "begun": bool(log), "n": of if built else sum(counts.values()),
                  "of": of, "unit": "photos"})

    s = state(v) if v in versions() else {"rows": [], "total": 0}
    trained = bool(s["rows"]) and len(s["rows"]) >= s["total"]
    steps.append({"name": "Train the model", "done": trained, "begun": bool(read(data / f"train_{v}.log", 100)),
                  "n": len(s["rows"]), "of": s["total"], "unit": "rounds"})
    a, b = (res / f"{v}_evaluation.md").exists(), (res / f"{v}_pipeline_comparison.md").exists()
    steps.append({"name": "Compare with v4", "done": a and b,
                  "begun": (data / f"eval_{v}.log").exists(), "n": a + b, "of": 2, "unit": "tests"})
    return steps


def species_photos(v):
    path = ROOT / "data" / "dataset" / f"manifest_{v}.csv"
    return read(path).count("\nspecies,") if path.exists() else 0


_card = {"at": 0, "value": None}


def card():
    """Heat, power and load of the graphics card, asked at most every 3 seconds."""
    if time.time() - _card["at"] > 3:
        _card["at"] = time.time()
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,temperature.gpu,power.draw,power.limit,utilization.gpu,"
                                  "memory.used,memory.total", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=5,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
            name, *rest = [x.strip() for x in out.splitlines()[0].split(",")]
            _card["value"] = dict(zip(("temp", "watt", "limit", "load", "used", "memory"), map(float, rest)), name=name)
        except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
            _card["value"] = None
    return _card["value"]


_photos = {}


def photos(v):
    """What the training photos are: counted once per version from the label files."""
    if v in _photos:
        return _photos[v]
    root = ROOT / "data" / f"yolo_dataset_{v}"
    if not (root / "new_photos.json").exists():
        return None
    names = dict(re.findall(r"^\s+(\d+): (\w+)", (root / "data.yaml").read_text(), re.M))
    new = json.loads((root / "new_photos.json").read_text())
    out = {n: {"photos": 0, "copies": 0, "new": 0, "night": 0} for n in [*names.values(), "none"]}
    for f in (root / "labels" / "train").glob("*.txt"):
        first = f.read_text().split(maxsplit=1)
        row = out[names[first[0]] if first else "none"]
        row["copies" if f.stem.endswith("_ir") else "photos"] += 1
        if f.stem in new:
            row["new"] += 1
            row["night"] += new[f.stem][2]
    _photos[v] = {"rows": out, "train": sum(r["photos"] + r["copies"] for r in out.values()),
                  "check": len(list((root / "images" / "val").iterdir())),
                  "test": len(list((root / "images" / "test").iterdir()))}
    return _photos[v]


def versions():
    """Trained versions, the newest last (args.yaml is written when a training starts)."""
    return sorted((d.name[8:] for d in RUNS.glob("species_v*") if (d / "args.yaml").exists()),
                  key=lambda v: (RUNS / f"species_{v}" / "args.yaml").stat().st_mtime)


def state(version):
    run = RUNS / f"species_{version}"
    rows = []
    if (run / "results.csv").exists():
        with open(run / "results.csv", newline="") as fh:
            rows = [{k.strip(): v for k, v in r.items()} for r in csv.DictReader(fh)]
    rows = [{"round": int(r["epoch"]), "time": float(r["time"]), "train": float(r["train/cls_loss"]),
             "exam": float(r["val/cls_loss"]), "score": float(r["metrics/mAP50(B)"]),
             "strict": float(r["metrics/mAP50-95(B)"]), "right": float(r["metrics/precision(B)"]),
             "place": float(r["val/box_loss"]), "edge": float(r["val/dfl_loss"]),
             "found": float(r["metrics/recall(B)"])} for r in rows if r.get("val/dfl_loss")]
    total = int(re.search(r"^epochs:\s*(\d+)", (run / "args.yaml").read_text(), re.M).group(1))
    out = {"version": version, "total": total, "rows": rows, "step": None, "species": {}, "photos": photos(version)}
    if (run / "live.json").exists():
        out["species"] = json.loads((run / "live.json").read_text())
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
        look = re.fullmatch(r"/preview/(v\d+)", path)
        shot = re.fullmatch(r"/shot/(v\d+)/(\w+)\.jpg", path)
        batch = re.fullmatch(r"/batch/(v\d+)\.jpg", path)
        if path == "/":
            self.send("text/html; charset=utf-8", PAGE.read_bytes())
        elif path == "/examples":
            self.send("application/json", CACHE.read_bytes())
        elif path == "/versions":
            self.send("application/json", json.dumps(known).encode())
        elif m and m[1] in known:
            self.send("application/json", json.dumps(state(m[1])).encode())
        elif path == "/job":
            self.send("application/json", json.dumps({"version": JOB, "steps": job(JOB) if JOB else [],
                                                      "card": card()}).encode())
        elif look and look[1] in known:
            self.send("application/json", (read(RUNS / f"species_{look[1]}" / "preview.json") or "{}").encode())
        elif shot and shot[1] in known and (ROOT / "data" / f"yolo_dataset_{shot[1]}" / "images" / "test"
                                            / f"{shot[2]}.jpg").exists():
            self.send("image/jpeg", (ROOT / "data" / f"yolo_dataset_{shot[1]}" / "images" / "test"
                                     / f"{shot[2]}.jpg").read_bytes())
        elif photo and photo[1] in EXAMPLES:
            self.send("image/jpeg", (PHOTOS / f"{photo[1]}.jpg").read_bytes())
        elif batch and batch[1] in known and (RUNS / f"species_{batch[1]}" / "train_batch0.jpg").exists():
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
