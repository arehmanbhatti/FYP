"""
Week 2 Day 1 - does tracking help? Week 1 (per-frame labels) vs ByteTrack + label voting.

Detections are computed once per clip (species_v2 + person + unknown-animal detector, every
3rd frame, exactly as video_pipeline.py) and both systems are scored on the same detections:

  boxes      boxes shown on screen with the correct label / a wrong species label
  flicker    times the label on the same tracked object changes between two detections
             (Week 1 = raw per-frame label, Week 2 = voted track label)
  alerts     correct / wrong / neutral (unknown_animal)
             Week 1: one per label per 10 s. Week 2: one per confirmed track.
  individuals  confirmed tracks per final label (Week 2 only)

A wrong label = one of the 8 species that is not the clip's species, or 'person' on a clip
without people. unknown_animal is neutral, as in Day 7.

Usage:
    python scripts/week2_tracking_eval.py
"""

import sys
from collections import Counter
from pathlib import Path

import cv2
from ultralytics import YOLO

sys.path.insert(0, str(Path(__file__).resolve().parent))
from day7_videos import EXPECT  # noqa: E402
from tracking import MultiTracker  # noqa: E402
from video_pipeline import COOLDOWN_SEC, PERSON_MODEL, SPECIES_MODEL, detect, load_generic  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent / "data"
OUT = ROOT / "results" / "week2_day1_tracking.md"
CONF, EVERY = 0.25, 3


def judge(label, exp):
    if label == exp:
        return "ok"
    if label == "unknown_animal":
        return "neutral"
    return "wrong"


def main():
    species, person, generic = YOLO(str(SPECIES_MODEL)), YOLO(PERSON_MODEL), load_generic()
    rows, tot = [], Counter()
    for f in sorted((ROOT / "sample_videos").glob("*.webm")):
        exp = EXPECT[f.stem]
        cap = cv2.VideoCapture(str(f))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not 1 <= fps <= 120:
            fps = 30
        tracker = MultiTracker(updates_per_sec=fps / EVERY)
        c = Counter()
        last_alert, last_raw, last_voted = {}, {}, {}
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % EVERY == 0:
                t = idx / fps
                raw = detect(species, person, frame, CONF, 320, generic)
                # Week 1: per-frame labels, one alert per label per COOLDOWN_SEC
                for label, conf, box, is_person in raw:
                    c[f"w1_box_{judge(label, exp)}"] += 1
                    if t - last_alert.get(label, -COOLDOWN_SEC) >= COOLDOWN_SEC:
                        last_alert[label] = t
                        c[f"w1_alert_{judge(label, exp)}"] += 1
                # Week 2: tracked, voted labels, one alert per confirmed track
                raw_by_box = {box: label for label, _, box, _ in raw}
                for st, conf, box in tracker.update(raw, t):
                    key = (st.is_person, st.tid)
                    label = st.label
                    c[f"w2_box_{judge(label, exp)}"] += 1
                    rl = raw_by_box[box]
                    c["w1_flicker"] += key in last_raw and last_raw[key] != rl
                    c["w2_flicker"] += key in last_voted and last_voted[key] != label
                    last_raw[key], last_voted[key] = rl, label
                    if st.should_alert():
                        st.alerted = label
                        c[f"w2_alert_{judge(label, exp)}"] += 1
            idx += 1
        cap.release()
        indiv = tracker.summary()
        tot.update(c)
        cell = lambda p, k: f"{c[f'{p}_{k}_ok']} / {c[f'{p}_{k}_wrong']}"
        rows.append(f"| {f.stem} | {exp or 'none'} | {cell('w1', 'box')} | {cell('w2', 'box')} | "
                    f"{c['w1_flicker']} | {c['w2_flicker']} | "
                    f"{cell('w1', 'alert')} ({c['w1_alert_neutral']}) | {cell('w2', 'alert')} ({c['w2_alert_neutral']}) | "
                    + (", ".join(f"{k} {v}" for k, v in sorted(indiv.items(), key=lambda kv: -kv[1])) or "-") + " |")
        print(rows[-1], flush=True)

    cell = lambda p, k: f"{tot[f'{p}_{k}_ok']} / {tot[f'{p}_{k}_wrong']}"
    lines = [f"## Week 2 Day 1: tracking vs per-frame labels (species_v2, conf {CONF}, every {EVERY}rd frame)\n",
             "boxes and alerts: correct / wrong label (alerts: unknown_animal in brackets). "
             "flicker: label changes on the same tracked object. "
             "individuals: confirmed tracks (>= 5 detections) per final label.\n",
             "| Clip | expected | boxes W1 | boxes W2 | flicker W1 | flicker W2 | alerts W1 | alerts W2 | individuals (W2) |",
             "|---|---|---|---|---|---|---|---|---|",
             *rows,
             f"| **total** | | {cell('w1', 'box')} | {cell('w2', 'box')} | {tot['w1_flicker']} | {tot['w2_flicker']} | "
             f"{cell('w1', 'alert')} ({tot['w1_alert_neutral']}) | {cell('w2', 'alert')} ({tot['w2_alert_neutral']}) | |"]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nSaved {OUT}")


if __name__ == "__main__":
    main()
