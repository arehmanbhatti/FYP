"""
Live view from a phone: the phone's browser sends camera frames, the PC detects and sends boxes back.

  phone  GET  /?k=KEY        camera page (phone.html)
         POST /frame?k=KEY   one JPEG -> {"w", "h", "found": [{"label", "conf", "box", "id"}]}

A browser only gives camera access to an https page, so this runs as its own server with a self-signed
certificate (backend/run.py). It is the only part the local network can reach, and only with the key
in the link; the dashboard itself stays on localhost. Frames are not saved.
"""

import secrets
import threading
import time
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse

MAX_FRAME = 3 * 1024 * 1024
IDLE = 3.0      # no frame for this long = the phone is gone


class Detector:
    """Same detectors and thresholds as video_pipeline.py, without sound and alerts."""

    def __init__(self):
        import video_pipeline as vp
        self.vp, self.models = vp, vp.load_models(audio=False)
        self(np.zeros((480, 640, 3), np.uint8))      # the first run is slow, do it before the phone connects

    def __call__(self, frame):
        m = self.models
        return self.vp.detect(m["species"], m["person"], frame, self.vp.SPECIES_CONF, 320, m["generic"], m["check"])


def state(speed):
    from behaviour import MOVING
    return None if speed is None else "moving" if speed >= MOVING else "still"


class Live:
    def __init__(self, load=Detector):
        self.load, self.detect, self.error = load, None, ""
        self.lock = threading.Lock()
        self.session, self.tracker, self.motion, self.last, self.found, self.frame = None, None, None, 0.0, [], None
        self.fps = 0.0

    def start(self):
        try:
            self.detect = self.load()
        except Exception as e:  # noqa: BLE001  (shown in the dashboard)
            self.error = f"{type(e).__name__}: {e}"[:300]

    def active(self):
        return time.monotonic() - self.last < IDLE and self.frame is not None

    def status(self):
        on = self.active()
        return {"ready": self.detect is not None, "error": self.error, "active": on, "found": self.found if on else [],
                "fps": round(self.fps, 1) if on else 0, "session": self.session if on else None}

    def submit(self, session, jpeg):
        if self.detect is None:
            raise HTTPException(503, self.error or "The model is still loading")
        with self.lock:
            now = time.monotonic()
            if session != self.session:
                if self.active():
                    raise HTTPException(409, "Another phone is connected")
                from behaviour import Motion
                from tracking import MultiTracker
                self.session, self.tracker = session, MultiTracker(updates_per_sec=5)
                self.motion = Motion()
            frame = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                raise HTTPException(400, "not an image")
            tracks = self.tracker.update(self.detect(frame), now)
            speed = self.motion.update(frame, now, {st.tid: box for st, _, box in tracks})
            self.motion.log.clear()     # only needed for videos
            self.found = [{"label": st.label, "conf": round(c, 2), "box": [int(v) for v in box], "id": st.tid,
                           "state": state(speed.get(st.tid))}
                          for st, c, box in tracks]
            from video_pipeline import draw
            h, w = frame.shape[:2]
            draw(frame, [(st.label, c, box, st.is_person, st.tid) for st, c, box in tracks])
            self.frame = cv2.imencode(".jpg", frame)[1].tobytes()
            done = time.monotonic()
            if self.last and done > self.last:      # smoothed over about ten frames
                rate = 1 / (done - self.last)
                self.fps = rate if not self.fps or done - self.last > IDLE else 0.9 * self.fps + 0.1 * rate
            self.last = done
            return {"w": w, "h": h, "found": self.found}


def create_phone_app(live, key):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    page = (Path(__file__).parent / "phone.html").read_text(encoding="utf-8")

    def check(k):
        if not secrets.compare_digest(k.encode(), key.encode()):
            raise HTTPException(403, "Scan the QR code on the dashboard again")

    @app.get("/")
    def index(k: str = ""):
        check(k)
        return HTMLResponse(page, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})

    @app.post("/frame")
    async def frame(request: Request, k: str = "", s: str = ""):
        check(k)
        body = b""
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_FRAME:
                raise HTTPException(413, "frame too large")
        return await run_in_threadpool(live.submit, s[:40], body)

    return app
