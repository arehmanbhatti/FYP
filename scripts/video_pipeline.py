"""
Day 6 - video detection pipeline (visual branch of the base paper).

Base paper (Velpula et al. 2026) architecture:
  input layer       camera / video file          (here: OpenCV)
  processing layer  YOLO visual detection + ByteTrack (here), YAMNet audio (audio_branch.py)
  fusion layer      time-aligned late fusion, alert levels (fusion.py)
  output layer      on-screen boxes, alerts, CSV detection log   (here)

Three detectors run on each processed frame, and a fourth one checks the first:
  - the fine-tuned species model (8 target species, from scripts/train.py)
  - a COCO model restricted to 'person', for the human-intrusion / poaching alert,
    since the species model has no human class
  - a small open-vocabulary model (YOLO-World, prompt "animal") that finds animals
    the species model does not know; these are reported as 'unknown_animal'
    instead of being forced into one of the 8 species (turn off with --no-unknown). The species model
    then looks at each of them once more, cut out and enlarged: far animals are too small for it in the
    whole frame. It must be surer than usual to give a name (scripts/second_look_eval.py)
  - MegaDetector (animal / person / vehicle, made for camera traps), only when the species model
    named something: a named "animal" that is really a person becomes a person. Hikers in dark
    clothes were called wild_boar by every version of the species model (scripts/compare_guard.py)

Week 2 Day 1: ByteTrack tracking (scripts/tracking.py). Each animal / person gets a track ID,
its label is a vote over the whole track (no more frame-to-frame label flicker), and alerts are
raised once per confirmed track (= per individual) instead of once per label every 10 s.
--no-track gives the Week 1 behaviour.

Week 2 Day 6: the sound of a video file goes through the audio branch, and the fusion layer
decides the alerts and their level (LOW / MEDIUM / HIGH / CRITICAL). --no-audio = video only
(same levels, no sound evidence). A webcam has no sound here, so it is always video only.
Times are the frames' own timestamps, so video and sound stay aligned.

Outputs in data/results/pipeline/:
  <video>_annotated.mp4   frames with boxes and labels, H.264 with the original sound
  <video>_detections.csv  every detection: time, frame, label, confidence, box
  <video>_alerts.csv      with tracking: the fusion layer's alerts (level, type, source, sound);
                          without: one alert per label per COOLDOWN_SEC of video
  <video>_tracks.csv      with tracking: one row per track (id, label, vote share, first / last seen)
  <video>_behaviour.csv   with tracking: when each track was moving or still (behaviour.py)
  <video>_audio.csv       timed audio events (threat / human / animal)

process() is the same pipeline as a function, for the backend (Week 3).

Usage:
    python scripts/video_pipeline.py --source data/sample_videos/leopard_india.webm
    python scripts/video_pipeline.py --source 0 --show      (webcam)
"""

import argparse
import csv
import itertools
from datetime import datetime
from fractions import Fraction
from pathlib import Path

import av
import cv2
from ultralytics import YOLO

from behaviour import Motion, spans
from fusion import Alert, FusionEngine
from tracking import MultiTracker

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "results" / "pipeline"
SPECIES_MODEL = ROOT / "runs" / "species_v4" / "weights" / "best.pt"
SPECIES_CONF = 0.40   # best F1 of v4 on the validation split (scripts/evaluate_v4.py)
PERSON_MODEL = "yolo11n.pt"  # COCO, class 0 = person
COOLDOWN_SEC = 10
BANNER_SEC = 3  # an alert stays on screen this long in the annotated video
LEVEL_COLORS = {"LOW": (0, 140, 0), "MEDIUM": (0, 140, 230), "HIGH": (0, 60, 220), "CRITICAL": (0, 0, 160)}
SPECIES_COLOR = (0, 200, 0)
PERSON_COLOR = (0, 0, 255)
UNKNOWN_COLOR = (0, 165, 255)
GENERIC_MODEL = ROOT / "models" / "yolov8s-worldv2.pt"
GENERIC_PROMPTS = ["animal", "bird", "reptile"]
UNKNOWN_CONF = 0.35   # open-vocab boxes are noisier, so a higher bar
PERSON_CONF = 0.40    # the COCO person model fired on crocodiles and nilgai at 0.25-0.4
# https://github.com/agentmorris/MegaDetector/releases/download/v1000.0/md_v1000.0.0-larch.pt
CHECK_MODEL = ROOT / "models" / "md_v1000.0.0-larch.pt"
CHECK_CONF = 0.20     # chosen on the validation photos, see scripts/compare_guard.py
CHECK_IOU = 0.30
LOOK_CONF = 0.80      # second look at an unknown animal, chosen on the validation photos (scripts/second_look_eval.py)
LOOK_MARGIN = 0.5     # border around the box, in box sizes on each side
OUT_WIDTH = 960  # annotated video is downscaled to keep files small
# When a species box and a person box cover the same object, the more confident one wins.
# (v1 always trusted a person box above 0.5, which turned crocodiles and nilgai into people;
# the v2 species model was trained with people as negatives, so it rarely fires on hikers.)
OVERLAP = 0.6       # intersection / smaller box area


def overlap(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    smaller = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return ix * iy / smaller if smaller > 0 else 0.0


def resolve(species, persons):
    """Drop the losing box wherever a species box and a person box cover the same object."""
    drop_s, drop_p = set(), set()
    for i, s in enumerate(species):
        for j, p in enumerate(persons):
            if overlap(s[2], p[2]) >= OVERLAP:
                if p[1] > s[1]:
                    drop_s.add(i)
                else:
                    drop_p.add(j)
    return ([s for i, s in enumerate(species) if i not in drop_s]
            + [p for j, p in enumerate(persons) if j not in drop_p])


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    both = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iy
    return ix * iy / both if both > 0 else 0.0


def check_people(species, persons, seen):
    """A species box on which MegaDetector sees a person, more surely than an animal, becomes a person.
    seen: [(kind, conf, box)]. Returns the new (species, persons)."""
    keep, persons = [], list(persons)
    for s in species:
        animal = max((c for k, c, b in seen if k == "animal" and iou(b, s[2]) >= CHECK_IOU), default=0.0)
        c, box = max(((c, tuple(b)) for k, c, b in seen if k == "person" and iou(b, s[2]) >= CHECK_IOU),
                     default=(0.0, None))
        if c < CHECK_CONF or c <= animal:
            keep.append(s)
        elif all(iou(box, p[2]) < 0.5 for p in persons):    # not twice if the person model has this person too
            persons.append(("person", c, box, True))
    return keep, persons


def second_look(species_model, frame, box, imgsz=320):
    """The species model on the enlarged surroundings of an unknown animal. (label, conf, box, False) or None."""
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = box
    half = max(x2 - x1, y2 - y1) * (0.5 + LOOK_MARGIN)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    left, top = int(max(0, cx - half)), int(max(0, cy - half))
    crop = frame[top:int(min(h, cy + half)), left:int(min(w, cx + half))]
    if not crop.size:
        return None
    best = None
    r = species_model.predict(crop, conf=LOOK_CONF, imgsz=imgsz, verbose=False)[0]
    for b in r.boxes:
        a = b.xyxy[0].tolist()
        if iou((a[0] + left, a[1] + top, a[2] + left, a[3] + top), box) >= 0.4 and (not best or float(b.conf[0]) > best[1]):
            best = (species_model.names[int(b.cls[0])], float(b.conf[0]), box, False)
    return best


def load_check():
    if CHECK_MODEL.exists():
        return YOLO(str(CHECK_MODEL))
    print(f"No {CHECK_MODEL.name} in models/: people are not checked before an animal is named (see README)")
    return None


def load_generic():
    m = YOLO(str(GENERIC_MODEL))
    m.set_classes(GENERIC_PROMPTS)
    return m


def detect(species_model, person_model, frame, conf, species_imgsz, generic_model=None, check_model=None):
    """Return [(label, conf, (x1, y1, x2, y2), is_person), ...] for one frame.
    conf is for the species model only, the other detectors have their own."""
    species, persons = [], []
    # a model that also knows dogs: one name per animal, the surest one
    one_name = "dog" in species_model.names.values()
    r = species_model.predict(frame, conf=conf, imgsz=species_imgsz, agnostic_nms=one_name, verbose=False)[0]
    for b in r.boxes:
        species.append((species_model.names[int(b.cls[0])], float(b.conf[0]),
                        tuple(int(v) for v in b.xyxy[0].tolist()), False))
    r = person_model.predict(frame, conf=PERSON_CONF, classes=[0], verbose=False)[0]
    for b in r.boxes:
        persons.append(("person", float(b.conf[0]), tuple(int(v) for v in b.xyxy[0].tolist()), True))
    seen = None

    def check(named, people):
        nonlocal seen
        if check_model is None or not named:
            return named, people
        if seen is None:        # at most once a frame
            r = check_model.predict(frame, conf=CHECK_CONF, imgsz=640, verbose=False)[0]
            seen = [(r.names[int(b.cls[0])], float(b.conf[0]), tuple(int(v) for v in b.xyxy[0].tolist()))
                    for b in r.boxes]
        return check_people(named, people, seen)

    species, persons = check(species, persons)
    found = resolve(species, persons)
    if generic_model is not None:
        r = generic_model.predict(frame, conf=UNKNOWN_CONF, verbose=False)[0]
        for b in r.boxes:
            box = tuple(int(v) for v in b.xyxy[0].tolist())
            if all(overlap(box, f[2]) < 0.3 for f in found):
                named = second_look(species_model, frame, box, species_imgsz)
                if named:
                    animal, person = check([named], [])
                    named = (animal or person)[0]
                found.append(named or ("unknown_animal", float(b.conf[0]), box, False))
    return found


def draw(frame, found):
    """found: [(label, conf, box, is_person)] or, with tracking, [(label, conf, box, is_person, track_id)]."""
    for label, c, (x1, y1, x2, y2), is_person, *tid in found:
        color = PERSON_COLOR if is_person else UNKNOWN_COLOR if label == "unknown_animal" else SPECIES_COLOR
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        text = f"{label} #{tid[0]} {c:.2f}" if tid else f"{label} {c:.2f}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.rectangle(frame, (x1, max(0, y1 - th - 8)), (x1 + tw + 6, y1), color, -1)
        cv2.putText(frame, text, (x1 + 3, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


def draw_alerts(frame, recent, t):
    """Banner at the top of the frame for alerts raised in the last BANNER_SEC seconds."""
    y = 8
    for a in recent:
        if t - a.t > BANNER_SEC:
            continue
        text = f"{a.level}  {a.type}: {a.label} ({a.conf:.2f})  at {a.t:.1f}s"
        if a.source == "video+audio":
            text += f"  + sound: {a.audio}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.rectangle(frame, (8, y), (8 + tw + 16, y + th + 16), LEVEL_COLORS[a.level], -1)
        cv2.putText(frame, text, (16, y + th + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        y += th + 22


class VideoOut:
    """H.264 file that keeps the source's frame times (OpenCV's mp4v does not play in browsers)."""

    def __init__(self, path, size, fps):
        self.box = av.open(str(path), "w")
        self.size = (size[0] // 2 * 2, size[1] // 2 * 2)     # yuv420p needs even sizes
        self.v = self.box.add_stream("libx264", rate=Fraction(fps).limit_denominator(1001))
        self.v.codec_context.width, self.v.codec_context.height = self.size
        self.v.codec_context.pix_fmt = "yuv420p"
        self.v.codec_context.options = {"crf": "26", "preset": "veryfast"}
        self.v.codec_context.time_base = Fraction(1, 1000)
        self.a = None
        self.last = -1

    def add_sound(self, source):
        """Must be called before the first frame. The sound is written by close()."""
        with av.open(str(source)) as src:
            if any(s.type == "audio" for s in src.streams):
                self.a, self.source = self.box.add_stream("aac", rate=44100), source

    def write(self, frame, t):
        ms = max(self.last + 1, round(t * 1000))
        self.last = ms
        f = av.VideoFrame.from_ndarray(cv2.resize(frame, self.size), format="bgr24")
        f.pts, f.time_base = ms, Fraction(1, 1000)
        self.box.mux(self.v.encode(f))

    def close(self):
        try:
            self.box.mux(self.v.encode())
            if self.a is not None:
                self._sound()
        finally:
            self.box.close()        # also after an error, or the file stays locked on Windows

    def _sound(self):
        """Some files (Vorbis in WebM) have audio times that step back a few ms, which MP4 refuses. So the
        samples are counted, and the file's own time is only used for a real gap."""
        rate, at = 44100, None
        with av.open(str(self.source)) as src:
            res = av.AudioResampler(format="fltp", layout="stereo", rate=rate)
            for f in itertools.chain(src.decode(audio=0), [None]):
                for g in res.resample(f):
                    own = at if g.pts is None else round(g.pts * g.time_base * rate)
                    if at is None or own - at > rate // 10:
                        at = max(0, own or 0)
                    g.pts, g.time_base = at, Fraction(1, rate)
                    at += g.samples
                    self.box.mux(self.a.encode(g))
        self.box.mux(self.a.encode())


def load_models(species_model=SPECIES_MODEL, unknown=True, audio=True):
    """Everything process() needs, loaded once."""
    branch = None
    if audio:
        from audio_branch import AudioBranch  # TensorFlow is only loaded when it is needed
        branch = AudioBranch()
    return {"species": YOLO(str(species_model)), "person": YOLO(PERSON_MODEL),
            "generic": load_generic() if unknown else None, "check": load_check(), "audio": branch}


def process(source, out, models, conf=SPECIES_CONF, every=3, imgsz=320, track=True, show=False,
            on_alert=None, on_progress=None, stop=None, banner=True):
    """Run the pipeline on a file or webcam index. Returns a summary dict.
    banner=False leaves the alert texts out of the annotated video.
    on_alert(Alert), on_progress(video time in s, share done or None), stop() -> True to end early."""
    out = Path(out)
    source = str(source)
    is_cam = source.isdigit()
    cap = cv2.VideoCapture(int(source) if is_cam else source)
    if not cap.isOpened():
        raise OSError(f"Cannot open {source}")
    out.mkdir(parents=True, exist_ok=True)
    stem = f"webcam{source}" if is_cam else Path(source).stem

    # sound: whole file first, then each event is given to the fusion layer when the video gets there
    events = [] if is_cam or models["audio"] is None else models["audio"].analyse(source)
    with open(out / f"{stem}_audio.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["start_s", "end_s", "kind", "sound", "conf", "species", "species_conf"])
        for e in events:
            w.writerow([f"{e.start:.2f}", f"{e.end:.2f}", e.kind, e.label, f"{e.conf:.3f}", e.species or "",
                        f"{e.species_conf:.3f}" if e.species else ""])
    todo = sorted(events, key=lambda e: e.end)

    fps = cap.get(cv2.CAP_PROP_FPS)
    if not 1 <= fps <= 120:  # broken metadata (boar_berlin says 1000): measure it from the timestamps
        fps = 30
        if not is_cam:
            probe, last = cv2.VideoCapture(source), 0.0
            n = 0
            while n < 60 and probe.grab():
                n, last = n + 1, probe.get(cv2.CAP_PROP_POS_MSEC)
            probe.release()
            if n > 1 and last > 0:
                fps = min(120.0, (n - 1) * 1000 / last)
    duration = 0.0
    if not is_cam:
        with av.open(source) as c:
            duration = (c.duration or 0) / 1e6
    width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = min(1.0, OUT_WIDTH / width)
    out_size = (round(width * scale), round(height * scale))
    writer = VideoOut(out / f"{stem}_annotated.mp4", out_size, fps)
    if not is_cam:
        writer.add_sound(source)

    det_file = open(out / f"{stem}_detections.csv", "w", newline="", encoding="utf-8")
    alert_file = open(out / f"{stem}_alerts.csv", "w", newline="", encoding="utf-8")
    det_log, alert_log = csv.writer(det_file), csv.writer(alert_file)
    det_log.writerow(["timestamp", "video_time_s", "frame", "label", "conf", "x1", "y1", "x2", "y2",
                      "track_id", "track_label"])
    alert_log.writerow(["timestamp", "video_time_s", "level", "type", "label", "conf", "source", "sound",
                        "track_id", "update"])
    tracker = MultiTracker(updates_per_sec=fps / every) if track else None
    engine, motion = FusionEngine(), Motion()
    alerts, last_alert, recent, found, idx, n_det, t = [], {}, [], [], 0, 0, 0.0

    def raise_alerts(new):
        for a in new:
            alerts.append(a)
            recent[:] = [r for r in recent if a.t - r.t <= BANNER_SEC] + [a]
            alert_log.writerow([datetime.now().isoformat(timespec="seconds"), f"{a.t:.2f}", a.level, a.type, a.label,
                                f"{a.conf:.3f}", a.source, a.audio, "" if a.track_id is None else a.track_id,
                                int(a.update)])
            if on_alert:
                on_alert(a)

    try:
        while not (stop and stop()):
            ok, frame = cap.read()
            if not ok:
                break
            t = max(t, cap.get(cv2.CAP_PROP_POS_MSEC) / 1000) if not is_cam else idx / fps
            while todo and todo[0].end <= t and tracker is not None:
                raise_alerts(engine.add_audio(todo.pop(0)))
            if idx % every == 0:
                raw = detect(models["species"], models["person"], frame, conf, imgsz, models["generic"],
                             models["check"])
                now = datetime.now().isoformat(timespec="seconds")
                if tracker is None:
                    found = raw
                    for label, c, box, is_person in found:
                        det_log.writerow([now, f"{t:.2f}", idx, label, f"{c:.3f}", *box, "", ""])
                        n_det += 1
                        if t - last_alert.get(label, -COOLDOWN_SEC) >= COOLDOWN_SEC:
                            last_alert[label] = t
                            raise_alerts([Alert(t, "HIGH" if is_person else "LOW",
                                                "HUMAN INTRUSION" if is_person else "WILDLIFE", label, c, "video")])
                else:
                    found, tracked = [], tracker.update(raw, t)
                    motion.update(frame, t, {st.tid: box for st, _, box in tracked})
                    for st, c, box in tracked:
                        found.append((st.label, c, box, st.is_person, st.tid))
                        det_log.writerow([now, f"{t:.2f}", idx, st.label, f"{c:.3f}", *box, st.tid, st.label])
                        n_det += 1
                        raise_alerts(engine.add_track(st, c, t))
            draw(frame, found)
            frame = cv2.resize(frame, out_size) if scale < 1 else frame
            if banner:
                draw_alerts(frame, recent, t)
            writer.write(frame, t)
            if show:
                cv2.imshow("wildlife monitor", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            if on_progress and idx % 15 == 0:
                on_progress(t, min(1.0, t / duration) if duration else None)
            idx += 1
        if tracker is not None and not (stop and stop()):
            for e in todo:       # sounds that end with the clip
                raise_alerts(engine.add_audio(e))
    finally:
        cap.release()
        writer.close()
        det_file.close()
        alert_file.close()
        if show:
            cv2.destroyAllWindows()

    tracks = []
    if tracker is not None:
        with open(out / f"{stem}_tracks.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["track_id", "kind", "label", "vote_share", "hits", "confirmed", "first_s", "last_s", "votes"])
            for (kind, _), st in sorted(tracker.tracks.items()):
                votes = "; ".join(f"{k}={v:.2f}" for k, v in sorted(st.votes.items(), key=lambda kv: -kv[1]))
                row = [st.tid, "person" if kind == "p" else "animal", st.label, f"{st.share():.2f}", st.hits,
                       st.confirmed, f"{st.first_t:.2f}", f"{st.last_t:.2f}"]
                w.writerow([*row, votes])
                if st.confirmed:
                    tracks.append({"track_id": st.tid, "kind": row[1], "label": st.label, "hits": st.hits,
                                   "first_s": round(st.first_t, 2), "last_s": round(st.last_t, 2)})
        with open(out / f"{stem}_behaviour.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["track_id", "start_s", "end_s", "state"])
            for tr in tracks:
                w.writerows([tr["track_id"], f"{a:.2f}", f"{b:.2f}", s] for a, b, s in
                            spans(motion.log.get(tr["track_id"], [])))
    return {"stem": stem, "frames": idx, "detections": n_det, "seconds": round(t, 2), "alerts": alerts,
            "tracks": tracks, "individuals": tracker.summary() if tracker else {}, "events": events,
            "annotated": str(out / f"{stem}_annotated.mp4")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="video file, or a webcam index such as 0")
    parser.add_argument("--species-model", default=str(SPECIES_MODEL))
    parser.add_argument("--species-imgsz", type=int, default=320, help="size the species model was trained at")
    parser.add_argument("--conf", type=float, default=SPECIES_CONF, help="species model only")
    parser.add_argument("--every", type=int, default=3, help="run detection every N frames, reuse boxes between")
    parser.add_argument("--show", action="store_true", help="show a live window (press q to stop)")
    parser.add_argument("--no-unknown", action="store_true", help="skip the unknown-animal detector")
    parser.add_argument("--no-audio", action="store_true", help="ignore the sound: video-only alerts")
    parser.add_argument("--out", default=str(OUT), help="output folder")
    parser.add_argument("--no-track", action="store_true",
                        help="Week 1 behaviour: no tracking, no fusion, per-label alerts")
    args = parser.parse_args()

    audio = not (args.no_audio or args.no_track or args.source.isdigit())
    models = load_models(args.species_model, not args.no_unknown, audio)

    def say(a):
        print(f"[{a.level} {a.t:6.1f}s] {a.type}: {a.label} ({a.conf:.2f}) {a.source}"
              + (f" [{a.audio}]" if a.audio else "") + (f" track #{a.track_id}" if a.track_id is not None else ""))

    res = process(args.source, args.out, models, args.conf, args.every, args.species_imgsz, not args.no_track,
                  args.show, on_alert=say)
    print("Audio events:", len(res["events"]))
    print("Individuals (confirmed tracks):", res["individuals"] or "none")
    print(f"\n{res['frames']} frames, {res['detections']} detections logged. Outputs in {args.out}")


if __name__ == "__main__":
    main()
