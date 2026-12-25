"""
Test of behaviour.py on the clips: moving or still, compared with what I saw in the pictures of each clip.

TRUTH holds the time spans that were clear by eye, written down before any speed was computed. Unclear moments
(slow steps, turning round) are left out. The limit is chosen on the tuning clips and then read on the other ones.
Needs the cached boxes of compare_guard.py. Usage: python scripts/behaviour_eval.py
"""

import json
from multiprocessing import Pool

import cv2
import numpy as np

import behaviour
from compare_guard import CACHE, CHECK_CONF, EVERY, RAW, ROOT, MultiTracker, check_people, overlap, resolve

M, S = "moving", "still"
TRUTH = {   # clip: {track: [(from, to, state)]}, a = animal track, p = person track
    "camtrap_general": {"a1": [(0, 3, S), (4.2, 8, M)], "a2": [(0, 6.3, S), (7.4, 9.9, M)], "a3": [(0, 1.5, S)],
                        "a4": [(5, 8, S)]},
    "jackals": {"a2": [(0, 6.5, S)], "a3": [(0, 6.5, S), (9, 12, S)], "a11": [(9, 15, S)], "a12": [(9, 16, S)]},
    "human_hiking": {"p2": [(1.7, 8, M), (10, 14.5, S), (16, 23, M)], "p3": [(5, 10, S), (12.5, 20.5, M)]},
    "leopard_tree": {"a2": [(0, 6.6, S)], "a4": [(5.3, 8.2, S)]},
    "leopard_india": {"a1": [(0, 15.4, M)]},
    "hyena_spotted": {"a1": [(0, 3.1, M)]},
    "nilgai_zoo": {"a1": [(0, 15, M)]},
    "gazelle_hluhluwe": {"a1": [(0, 22.6, S)], "a6": [(4.3, 19.4, S)]},
    "camtrap_jaguarundi": {"a1": [(0, 3.6, M)], "a4": [(9.1, 14.1, S)]},
    "boar_bulgaria": {"a1": [(0, 10, S)]},
    "crocodile_nile": {"p1": [(13, 14.5, S)], "p2": [(17, 20.6, S)]},
    "peafowl_walking": {"a1": [(0, 3, S), (8, 12.5, M), (13.5, 15.3, S)]},
}
TUNING = ("camtrap_general", "jackals", "human_hiking", "leopard_tree")


def run(clip):
    raw, md = (json.loads(f.read_text()) for f in (RAW / f"{clip}.json", CACHE / f"clip_{clip}.json"))
    tracker, motion = MultiTracker(updates_per_sec=raw["fps"] / EVERY), behaviour.Motion()
    cap, i, spent = cv2.VideoCapture(str(ROOT / "data" / "sample_videos" / f"{clip}.webm")), 0, 0
    while cap.grab() and i // EVERY < len(raw["frames"]):
        if i % EVERY == 0:
            frame, (t, d) = cap.retrieve()[1], raw["frames"][i // EVERY]
            species, persons = check_people([b for b in d["v4"] if b[1] >= 0.40], d["person"],
                                            [x for x in md[i // EVERY] if x[1] >= CHECK_CONF])
            found = resolve(species, persons)
            for g in d["generic"]:
                if all(overlap(g[2], f[2]) < 0.3 for f in found):
                    found.append(g)
            tick = cv2.getTickCount()
            motion.update(frame, t, {("p" if s.is_person else "a") + str(s.tid): b
                                     for s, _, b in tracker.update(found, t)})
            spent += (cv2.getTickCount() - tick) / cv2.getTickFrequency()
        i += 1
    return clip, {k: v for k, v in motion.log.items() if k in TRUTH[clip]}, 1000 * spent / len(raw["frames"])


def score(logs, clips, limit):
    """{state: [right, all]} in analysed frames, after joining short states."""
    out = {M: [0, 0], S: [0, 0]}
    for c in clips:
        for track, truth in TRUTH[c].items():
            got = behaviour.spans(logs[c].get(track, []), limit)
            for t, _ in logs[c].get(track, []):
                want = next((s for a, b, s in truth if a <= t <= b), None)
                if want:
                    out[want][1] += 1
                    out[want][0] += next(s for a, b, s in got if a <= t <= b) == want
    return out


def balanced(s):
    return np.mean([r / n for r, n in s.values() if n])


if __name__ == "__main__":
    with Pool(5) as pool:
        res = pool.map(run, sorted(TRUTH), chunksize=1)
    logs, others = {c: log for c, log, _ in res}, [c for c in TRUTH if c not in TUNING]
    print("ms a frame:", {c: round(ms) for c, _, ms in res})
    for c in TRUTH:
        for track, truth in TRUTH[c].items():
            log = logs[c].get(track, [])
            cells = [f"{s} {a}-{b}: " + (f"{np.median(v):.2f} ({np.percentile(v, 10):.2f}-{np.percentile(v, 90):.2f})"
                                        if (v := [x for t, x in log if a <= t <= b]) else "no speed") for a, b, s in truth]
            print(f"{'tuning' if c in TUNING else 'test':6} {c} {track}:", " | ".join(cells))
    for lim in (0.05, 0.08, 0.1, 0.12, 0.15, 0.2, 0.25, 0.3, 0.4):
        print(lim, "tuning", round(balanced(score(logs, TUNING, lim)), 3))
    print("in use:", behaviour.MOVING, "| tuning", score(logs, TUNING, None), "| test", score(logs, others, None))
