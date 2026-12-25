"""
Is a tracked animal or person moving or staying in place?

A box that moves in the picture says little: the camera may be turning. So between two analysed frames
  1. points of the background (outside all boxes) are followed with optical flow: that is the camera's motion;
  2. points inside each box are followed too, and the camera's motion is taken off;
  3. what is left, added up over about a second and divided by the size of the box, is the speed in body sizes per second.
A box that only changes shape (a head going down) does not count as moving, because the points on the body stay.

On a dark animal, or one behind grass, most points in the box belong to the background. So the box is used as a second
sign: its left and right side (or top and bottom) must both have gone the same way within that second, again without the
camera's motion. The higher of the two speeds counts. Where the background cannot be followed (open water), there is no
answer instead of a guess.

"still" covers standing, lying, eating and looking around: these are not told apart, there is no labelled data for it.
"""

from collections import defaultdict, deque

import cv2
import numpy as np

WIDTH = 480          # frames are made this small for the optical flow
WINDOW = 1.0         # seconds over which the motion is added up
MOVING = 0.15        # body sizes per second, chosen on the tuning clips of scripts/behaviour_eval.py
MIN_POINTS = 6
SHORTEST = 1.0       # a state shorter than this is joined to its neighbours


def fit(a, b):
    """Shift + zoom + turn that carries points a to b, or None."""
    if len(a) < MIN_POINTS:
        return None
    m, ok = cv2.estimateAffinePartial2D(a, b, method=cv2.RANSAC, ransacReprojThreshold=1.5)
    return None if m is None or ok.sum() < max(MIN_POINTS, 0.3 * len(a)) else m


class Motion:
    def __init__(self):
        self.last = None                    # (time, small grey frame, {key: box})
        self.steps = defaultdict(lambda: deque(maxlen=200))     # key -> (from, to, dx, dy, growth) in body sizes
        self.log = defaultdict(list)        # key -> [(time, speed)]
        self.world = np.eye(3)              # carries a point of the current frame to where it was in the first one
        self.places = defaultdict(lambda: deque(maxlen=200))    # key -> (time, box, world at that time)

    def update(self, frame, t, boxes):
        """boxes: {track key: (x1, y1, x2, y2)} of this frame. Returns {key: speed or None if not known yet}."""
        k = WIDTH / frame.shape[1]
        grey = cv2.cvtColor(cv2.resize(frame, (WIDTH, round(frame.shape[0] * k)), interpolation=cv2.INTER_AREA),
                            cv2.COLOR_BGR2GRAY)
        boxes = {i: [v * k for v in b] for i, b in boxes.items()}
        if self.last is not None and 0 < t - self.last[0] <= 1.0 and self.last[1].shape == grey.shape:
            self._compare(grey, t, boxes)
        elif self.last is not None:
            self.places.clear()
        self.last = (t, grey, boxes)
        for i, b in boxes.items():
            self.places[i].append((t, b, self.world))
        out = {}
        for i in boxes:
            out[i] = self._speed(i, t)
            if out[i] is not None:
                self.log[i].append((t, out[i]))
        return out

    def _compare(self, grey, t, boxes):
        t0, old, before = self.last
        both = [i for i in boxes if i in before]
        mask = np.full(old.shape, 255, np.uint8)
        for x1, y1, x2, y2 in before.values():
            mask[max(0, int(y1) - 4):int(y2) + 4, max(0, int(x1) - 4):int(x2) + 4] = 0
        camera = self._follow(old, grey, mask, 200)
        if camera is None:
            self.places.clear()             # the older places can no longer be compared with the new ones
            return
        self.world = self.world @ np.linalg.inv(np.vstack([camera, [0, 0, 1]]))
        for i in both:
            x1, y1, x2, y2 = before[i]
            w, h = x2 - x1, y2 - y1
            inner = np.zeros(old.shape, np.uint8)       # the edge of a box is mostly background
            inner[max(0, int(y1 + .1 * h)):int(y2 - .1 * h) + 1, max(0, int(x1 + .1 * w)):int(x2 - .1 * w) + 1] = 255
            body = self._follow(old, grey, inner, 80)
            if body is None:
                continue
            c = np.array([(x1 + x2) / 2, (y1 + y2) / 2, 1.0])
            d = (body @ c - camera @ c) / max(1.0, np.sqrt(w * h))
            grow = np.log(np.hypot(*body[:, 0]) / np.hypot(*camera[:, 0]))
            self.steps[i].append((t0, t, d[0], d[1], grow))

    @staticmethod
    def _follow(old, new, mask, n):
        p = cv2.goodFeaturesToTrack(old, n, 0.01, 5, mask=mask)
        if p is None:
            return None
        q, ok, _ = cv2.calcOpticalFlowPyrLK(old, new, p, None, winSize=(21, 21), maxLevel=4)
        back, ok2, _ = cv2.calcOpticalFlowPyrLK(new, old, q, None, winSize=(21, 21), maxLevel=4)
        good = (ok & ok2).ravel().astype(bool) & (np.abs(p - back).max(axis=(1, 2)) < 1.0)
        return fit(p[good], q[good])

    def _speed(self, i, t):
        found = [v for v in (self._flow_speed(i, t), self._box_speed(i, t)) if v is not None]
        return max(found) if found else None

    def _flow_speed(self, i, t):
        steps = [s for s in self.steps[i] if s[1] > t - WINDOW]
        seen = sum(b - a for a, b, *_ in steps)
        if seen < WINDOW / 2:
            return None
        dx, dy, grow = (sum(s[j] for s in steps) for j in (2, 3, 4))
        return float((np.hypot(dx, dy) + abs(grow)) / seen)

    def _box_speed(self, i, t):
        old = [p for p in self.places[i] if WINDOW / 2 <= t - p[0] <= 2 * WINDOW]
        if not old:
            return None
        t0, b0, w0 = min(old, key=lambda p: abs(t - p[0] - WINDOW))
        _, b1, w1 = self.places[i][-1]
        back = np.linalg.inv(w1) @ w0       # from the old frame to this one
        x1, y1, x2, y2 = b0
        (ax1, ay1, _), (ax2, ay2, _) = back @ [x1, y1, 1], back @ [x2, y2, 1]
        shift = [min(abs(p), abs(q)) if p * q > 0 else 0.0
                 for p, q in ((b1[0] - ax1, b1[2] - ax2), (b1[1] - ay1, b1[3] - ay2))]
        size = np.sqrt((b1[2] - b1[0]) * (b1[3] - b1[1]))
        return float(np.hypot(*shift) / max(1.0, size) / (t - t0))


def spans(log, moving=None):
    """[(time, speed)] -> [[start, end, 'moving' | 'still']], short states joined to the one before."""
    moving = MOVING if moving is None else moving
    out = []
    for t, v in log:
        state = "moving" if v >= moving else "still"
        if out and out[-1][2] == state:
            out[-1][1] = t
        else:
            if out:
                out[-1][1] = t
            out.append([t, t, state])
    joined = []
    for s in out:
        if joined and (s[1] - s[0] < SHORTEST or joined[-1][2] == s[2]):
            joined[-1][1] = s[1]
        elif joined and joined[-1][1] - joined[-1][0] < SHORTEST and len(joined) == 1:
            joined[-1][1:] = s[1:]
        else:
            joined.append(list(s))
    return joined
