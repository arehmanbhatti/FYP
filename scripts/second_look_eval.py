"""
Does the second look at unknown animals (second_look in video_pipeline.py) give more right names than wrong ones?

LOOK_CONF and LOOK_MARGIN were chosen on the validation photos of data/yolo_dataset_v7 (the pair with the best share
of right names there). `test` reads the test photos with that choice; the 14 clips run through the real detect().

Usage:
    python scripts/second_look_eval.py val | test       (4 processes)
    python scripts/second_look_eval.py clips            (with and without the second look)
"""

import sys
from collections import Counter
from multiprocessing import Pool

import cv2
from ultralytics import YOLO

import video_pipeline as vp
from day7_videos import EXPECT
from tracking import MultiTracker

SET = vp.ROOT / "data" / "yolo_dataset_v7"
NETS = {}


def load():
    NETS.update(species=YOLO(str(vp.SPECIES_MODEL)), person=YOLO(vp.PERSON_MODEL), generic=vp.load_generic(),
                check=vp.load_check())


def truth(split, stem, w, h):
    for line in (SET / "labels" / split / f"{stem}.txt").read_text().splitlines():
        if line.strip():
            c, x, y, a, b = map(float, line.split())
            yield NETS["species"].names[int(c)], ((x - a / 2) * w, (y - b / 2) * h, (x + a / 2) * w, (y + b / 2) * h)


def photo(job):
    split, stem = job
    frame = cv2.imread(str(SET / "images" / split / f"{stem}.jpg"))
    real, out = list(truth(split, stem, frame.shape[1], frame.shape[0])), Counter()
    first = [tuple(int(v) for v in b.xyxy[0].tolist())
             for b in NETS["species"].predict(frame, conf=vp.SPECIES_CONF, imgsz=320, verbose=False)[0].boxes]
    out["first look: photo without the 8 species, named"] = int(not real and bool(first))
    late = False
    for b in NETS["generic"].predict(frame, conf=vp.UNKNOWN_CONF, verbose=False)[0].boxes:
        box = tuple(int(v) for v in b.xyxy[0].tolist())
        if any(vp.overlap(box, f) >= 0.3 for f in first):
            continue
        out["unknown boxes"] += 1
        named = vp.second_look(NETS["species"], frame, box)
        if named:
            there = [n for n, q in real if vp.iou(q, box) >= 0.4]
            late |= not real
            out["right" if named[0] in there else "wrong" if there or not real else "unclear"] += 1
    out["second look: photo without the 8 species, newly named"] = int(late and not first)
    out["photos without the 8 species"] = int(not real)
    return out


def clip(job):
    name, look = job
    if not look:
        vp.LOOK_CONF = 1.0          # nothing is ever that sure
    cap, i = cv2.VideoCapture(str(vp.ROOT / "data" / "sample_videos" / f"{name}.webm")), 0
    fps, last = cap.get(cv2.CAP_PROP_FPS), 0.0
    tracker = MultiTracker(updates_per_sec=(fps if 1 <= fps <= 120 else 30) / 3)
    while cap.grab():
        last = max(last, cap.get(cv2.CAP_PROP_POS_MSEC) / 1000)
        if i % 3 == 0:
            found = vp.detect(NETS["species"], NETS["person"], cap.retrieve()[1], vp.SPECIES_CONF, 320, NETS["generic"],
                              NETS["check"])
            tracker.update(found, last)
        i += 1
    vp.LOOK_CONF = LOOK
    return name, look, tracker.summary()


LOOK = vp.LOOK_CONF

if __name__ == "__main__":
    what = sys.argv[1]
    with Pool(4 if what != "clips" else 3, initializer=load) as pool:
        if what == "clips":
            got = {(n, k): c for n, k, c in pool.imap_unordered(clip, [(n, k) for n in EXPECT for k in (False, True)])}
            for look in (False, True):
                found = sum(e is not None and e in got[n, look] for n, e in EXPECT.items())
                wrong = sum(v for n, e in EXPECT.items() for lab, v in got[n, look].items()
                            if lab not in (e, "person", "unknown_animal"))
                print("second look" if look else "without", f"found {found} / 10, wrong tracks {wrong}")
            for n in sorted(EXPECT):
                if got[n, False] != got[n, True]:
                    print(" ", n, got[n, False], "->", got[n, True])
        else:
            stems = sorted(f.stem for f in (SET / "images" / what).glob("*.jpg"))
            print(what, dict(sum(pool.imap_unordered(photo, [(what, s) for s in stems], chunksize=20), Counter())))
