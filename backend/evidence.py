"""
What is behind a result: for each track its votes, confidence, the times it was in view and a photo of it.

Everything comes from the files the pipeline leaves in the video's folder (input_tracks.csv,
input_detections.csv, input_behaviour.csv, input_audio.csv and the video itself). A missing file gives less detail, not an error.
"""

import csv
import threading

import cv2

GAP = 1.0       # s without a detection before a track counts as out of view
_lock = threading.Lock()


def rows(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def sounds(folder):
    """What the audio branch heard. None = not analysed yet."""
    path = folder / "input_audio.csv"
    if not path.exists():
        return None
    return [{"start_s": float(r["start_s"]), "end_s": float(r["end_s"]), "kind": r["kind"], "sound": r["sound"],
             "conf": float(r["conf"])} for r in rows(path)]


def _by_track(folder):
    """{track id: its detections}. Animal and person trackers share one ID counter, so an ID is enough."""
    out = {}
    for r in rows(folder / "input_detections.csv"):
        if r["track_id"]:
            out.setdefault(int(r["track_id"]), []).append(r)
    return out


def details(folder):
    """{track id: {"share", "votes", "conf_max", "conf_mean", "spans", "behaviour"}}
    behaviour: [[start, end, "moving" | "still"]], only the times in view; absent for videos analysed before it existed."""
    out = {}
    for r in rows(folder / "input_tracks.csv"):
        votes = [v.rsplit("=", 1) for v in r["votes"].split("; ") if v]
        total = sum(float(n) for _, n in votes) or 1
        out[int(r["track_id"])] = {"share": float(r["vote_share"]),
                                   "votes": [{"label": k, "share": round(float(n) / total, 3)} for k, n in votes]}
    for tid, dets in _by_track(folder).items():
        conf, spans = [float(d["conf"]) for d in dets], []
        for t in (float(d["video_time_s"]) for d in dets):
            if spans and t - spans[-1][1] <= GAP:
                spans[-1][1] = t
            else:
                spans.append([t, t])
        out.setdefault(tid, {}).update(conf_max=max(conf), conf_mean=round(sum(conf) / len(conf), 3), spans=spans)
    for r in rows(folder / "input_behaviour.csv"):
        t = out.get(int(r["track_id"]), {})
        for a, b in t.get("spans", []):
            a, b = max(a, float(r["start_s"])), min(b, float(r["end_s"]))
            if b > a:
                t.setdefault("behaviour", []).append([a, b, r["state"]])
    return out


def _small(img, width):
    k = width / img.shape[1]
    return cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else img


def snapshots(folder):
    """poster.jpg for the video and track_<id>.jpg for each track, from its most confident frame. Made once."""
    with _lock:
        if (folder / "poster.jpg").exists():
            return
        source = next(folder.glob("input.*"), None)
        cap = cv2.VideoCapture(str(source)) if source else None
        if cap is None or not cap.isOpened():
            return
        best = {tid: max(d, key=lambda r: float(r["conf"])) for tid, d in _by_track(folder).items()}
        top = max(best.values(), key=lambda r: float(r["conf"]), default=None)
        want, poster_at = {}, int(top["frame"]) if top else 0
        for tid, r in best.items():
            want.setdefault(int(r["frame"]), []).append((tid, [int(r[k]) for k in ("x1", "y1", "x2", "y2")]))
        poster, idx, last = None, 0, max([poster_at, *want])
        while idx <= last and cap.grab():
            if idx in want or idx == poster_at:
                ok, frame = cap.retrieve()
                if ok:
                    h, w = frame.shape[:2]
                    for tid, (x1, y1, x2, y2) in want.get(idx, []):
                        mx, my = int((x2 - x1) * 0.12), int((y2 - y1) * 0.12)
                        crop = frame[max(0, y1 - my):min(h, y2 + my), max(0, x1 - mx):min(w, x2 + mx)]
                        if crop.size:
                            cv2.imwrite(str(folder / f"track_{tid}.jpg"), _small(crop, 320))
                    if idx == poster_at:
                        poster = _small(frame, 640)
            idx += 1
        cap.release()
        if poster is not None:        # written last: it marks the set as complete
            cv2.imwrite(str(folder / "poster.jpg"), poster)
