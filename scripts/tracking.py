"""
Week 2 Day 1 - multi-object tracking with ByteTrack, and per-track label voting.

Why: in Week 1 the pipeline labelled every frame on its own. The same jackal could be
'golden_jackal' in one frame and 'striped_hyena' in the next (label flicker), one animal
walking past raised a new alert every 10 s, and there was no way to count individuals.

What this adds:
  - ByteTrack (Ultralytics implementation) gives each animal / person a track ID that stays
    the same across frames.
  - Animals (species + unknown_animal) are tracked class-agnostically, so a label flip on
    the same animal does not break its track. People get their own tracker, so a person
    track can never be voted into an animal or the other way round.
  - Each track's label is a confidence-weighted vote over its history. unknown_animal
    votes count half, so one confident species frame is not outvoted by a vague
    'animal' box, but an animal only ever seen as unknown stays unknown.
  - A track is 'confirmed' after MIN_HITS detections. Alerts are raised per confirmed
    track (= per individual), not per frame, which removes one-frame false alarms.
"""

from collections import defaultdict
from types import SimpleNamespace

import numpy as np
from ultralytics.trackers.byte_tracker import BYTETracker

# Same values as ultralytics/cfg/trackers/bytetrack.yaml, except track_buffer, which ByteTrack
# counts in tracker updates. We update only on processed frames (every 3rd), so the buffer is set
# from LOST_SEC: a track survives LOST_SEC seconds without a detection, whatever the frame rate.
TRACKER_ARGS = dict(track_high_thresh=0.25, track_low_thresh=0.1, new_track_thresh=0.25,
                    match_thresh=0.8, fuse_score=True)
LOST_SEC = 3.0
MIN_HITS = 5          # detections before a track is confirmed and may raise an alert
UNKNOWN_WEIGHT = 0.5  # vote weight of an unknown_animal box relative to a species box


class Dets:
    """Minimal NumPy stand-in for ultralytics Boxes: conf, cls, xywh, boolean indexing."""

    def __init__(self, xyxy, conf, cls):
        self.xyxy = np.asarray(xyxy, dtype=np.float32).reshape(-1, 4)
        self.conf = np.asarray(conf, dtype=np.float32)
        self.cls = np.asarray(cls, dtype=np.float32)

    @property
    def xywh(self):
        x1, y1, x2, y2 = self.xyxy.T
        return np.stack([(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1], axis=1)

    def __len__(self):
        return len(self.conf)

    def __getitem__(self, mask):
        return Dets(self.xyxy[mask], self.conf[mask], self.cls[mask])


class TrackState:
    def __init__(self, tid, is_person):
        self.tid = tid
        self.is_person = is_person
        self.votes = defaultdict(float)
        self.hits = 0
        self.first_t = None
        self.last_t = None
        self.alerted = None    # label the track alerted with, None = no alert yet

    @property
    def label(self):
        if self.is_person:
            return "person"
        return max(self.votes, key=self.votes.get)

    @property
    def confirmed(self):
        return self.hits >= MIN_HITS

    def should_alert(self):
        """One alert per individual: when the track is confirmed, and once more only if an
        unknown_animal track later turns out to be one of the 8 species."""
        if not self.confirmed:
            return False
        if self.alerted is None:
            return True
        return self.alerted == "unknown_animal" and self.label != "unknown_animal"

    def share(self):
        """Fraction of the vote held by the winning label (1.0 = never disagreed)."""
        total = sum(self.votes.values())
        return self.votes[self.label] / total if total else 1.0


class MultiTracker:
    """Track detections from video_pipeline.detect() and keep a voted label per track."""

    def __init__(self, updates_per_sec=10.0):
        args = SimpleNamespace(**TRACKER_ARGS, track_buffer=max(10, round(LOST_SEC * updates_per_sec)))
        self.animal = BYTETracker(args)
        self.person = BYTETracker(args)
        self.tracks = {}   # key ('a'|'p', id) -> TrackState

    def _run(self, tracker, kind, items, t):
        """items: [(label, conf, box, is_person)]. Returns [(TrackState, conf, box)]."""
        dets = Dets([f[2] for f in items] or np.zeros((0, 4)), [f[1] for f in items], [0] * len(items))
        out = []
        for row in tracker.update(dets):
            x1, y1, x2, y2, tid, score, _cls, idx = row
            label, conf, box, is_person = items[int(idx)]
            st = self.tracks.setdefault((kind, int(tid)), TrackState(int(tid), is_person))
            st.votes[label] += conf * (UNKNOWN_WEIGHT if label == "unknown_animal" else 1.0)
            st.hits += 1
            st.first_t = t if st.first_t is None else st.first_t
            st.last_t = t
            out.append((st, conf, box))   # keep the detector's box, not the Kalman box
        return out

    def update(self, found, t):
        animals = [f for f in found if not f[3]]
        persons = [f for f in found if f[3]]
        return self._run(self.animal, "a", animals, t) + self._run(self.person, "p", persons, t)

    def summary(self):
        """Confirmed tracks per final label: {label: count}."""
        counts = defaultdict(int)
        for st in self.tracks.values():
            if st.confirmed:
                counts[st.label] += 1
        return dict(counts)
