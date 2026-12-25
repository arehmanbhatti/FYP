"""
Week 3 - backend: upload a video, the pipeline analyses it, the dashboard gets alerts live.

  POST /api/videos              upload (multipart field "file") -> job
  GET  /api/videos              all jobs            GET /api/videos/{id}   job + alerts + individuals + sounds
  GET  /api/videos/{id}/media   annotated video (H.264, with sound)
  GET  /api/videos/{id}/poster.jpg, /tracks/{track}.jpg, /detections.csv      photo of the video / of one track, log
  DELETE /api/videos/{id}       the video and everything found in it
  GET  /api/activity            every track and sound of every video, newest video first
  GET  /api/alerts?level=HIGH   newest first        POST /api/alerts/{id}/seen
  GET  /api/stats               numbers for the charts
  POST /api/videos/{id}/place   {"camera_id", "recorded"}: where and when it was filmed
  GET, POST /api/cameras        DELETE /api/cameras/{id}
  GET  /api/map                 cameras + sightings (tracks per label, per video with a camera)
  WS   /ws                      {"event": "alert" | "job", ...} as they happen

  GET  /api/live, /api/live.jpg phone camera: link, QR code, what it sees now, last frame with boxes

FULL = False is the simple mode: the dashboard shows the live camera and videos, no alerts and no camera map.
Alerts are still stored. Set DASHBOARD_FULL=1 to get everything back.

One worker thread runs one video at a time: the models need most of a 6 GB GPU's comfort zone
and all of a small PC's RAM. There is no login, so keep it on localhost.

Usage:
    venv\\Scripts\\python.exe -m uvicorn backend.app:app --port 8000
"""

import asyncio
import os
import queue
import shutil
import sys
import threading
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, NaiveDatetime

from . import evidence
from .store import Store

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
FULL = os.environ.get("DASHBOARD_FULL") == "1"
VIDEO_EXT = {".mp4", ".webm", ".mov", ".avi", ".mkv", ".m4v"}
MAX_BYTES = 500 * 1024 * 1024


class Camera(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


class Place(BaseModel):
    camera_id: int | None = None
    recorded: NaiveDatetime | None = None     # local time at the camera


class Analyser:
    """The real pipeline. Models load on the first video, so the server itself starts at once."""

    def __init__(self):
        self.models = None

    def __call__(self, source, out, on_alert, on_progress, stop):
        import video_pipeline as vp
        if self.models is None:
            self.models = vp.load_models()
        return vp.process(source, out, self.models, on_alert=on_alert, on_progress=on_progress, stop=stop,
                          banner=FULL)


class Hub:
    """Sends messages from the worker thread to every open WebSocket."""

    def __init__(self):
        self.clients, self.loop = set(), None

    def send(self, msg):
        if self.loop and not self.loop.is_closed():
            asyncio.run_coroutine_threadsafe(self._send(msg), self.loop)

    async def _send(self, msg):
        for ws in list(self.clients):
            try:
                await ws.send_json(msg)
            except Exception:  # noqa: BLE001  (client went away)
                self.clients.discard(ws)


def create_app(data_dir=ROOT / "data" / "app", analyse=None, live=None, phone=None):
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    store, hub, jobs, closing = Store(data_dir / "app.db"), Hub(), queue.Queue(), threading.Event()
    analyse = analyse or Analyser()

    def job_changed(jid):
        hub.send({"event": "job", "job": store.jobs(jid)[0]})

    def work():
        while (jid := jobs.get()) is not None:
            if closing.is_set():
                break
            folder = data_dir / "videos" / jid
            store.set_job(jid, status="running")
            job_changed(jid)

            def on_alert(a):
                hub.send({"event": "alert", "alert": store.add_alert(jid, a)})

            def on_progress(t, share):
                store.set_job(jid, progress=share or 0.0)
                job_changed(jid)

            try:
                res = analyse(next(folder.glob("input.*")), folder, on_alert, on_progress, closing.is_set)
                evidence.snapshots(folder)
                store.add_individuals(jid, res["tracks"])
                store.set_job(jid, status="done", progress=1.0,
                              summary={k: res[k] for k in ("frames", "seconds", "detections", "individuals")}
                              | {"audio_events": len(res["events"])})
            except Exception as e:  # noqa: BLE001  (a bad video must not stop the worker)
                store.set_job(jid, status="failed", error=f"{type(e).__name__}: {e}"[:300])
            job_changed(jid)

    @asynccontextmanager
    async def lifespan(_app):
        hub.loop = asyncio.get_running_loop()
        worker = threading.Thread(target=work, daemon=True)
        worker.start()
        yield
        closing.set()
        jobs.put(None)

    app = FastAPI(title="Biodiversity monitor", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                       allow_methods=["*"], allow_headers=["*"])

    def folder_of(jid):
        return data_dir / "videos" / get_job(jid)["id"]

    def photo(jid, name):
        """The photos are made after the analysis; for videos analysed before that existed, on the first request."""
        folder = folder_of(jid)
        if get_job(jid)["status"] == "done":
            evidence.snapshots(folder)
        if not (folder / name).exists():
            raise HTTPException(404, "no photo")
        return FileResponse(folder / name, media_type="image/jpeg")

    def get_job(jid):
        found = store.jobs(jid)
        if not found:
            raise HTTPException(404, "no such video")
        return found[0]

    @app.post("/api/videos", status_code=201)
    def upload(file: UploadFile):
        name = Path(file.filename or "video").name
        ext = Path(name).suffix.lower()
        if ext not in VIDEO_EXT:
            raise HTTPException(415, f"not a video file ({', '.join(sorted(VIDEO_EXT))})")
        if file.size and file.size > MAX_BYTES:
            raise HTTPException(413, "video is larger than 500 MB")
        jid = uuid.uuid4().hex[:12]
        folder = data_dir / "videos" / jid
        folder.mkdir(parents=True)
        with open(folder / f"input{ext}", "wb") as fh:
            shutil.copyfileobj(file.file, fh)
        store.add_job(jid, name)
        jobs.put(jid)
        return get_job(jid)

    @app.get("/api/videos")
    def videos():
        return store.jobs()

    @app.get("/api/videos/{jid}")
    def video(jid: str):
        folder = folder_of(jid)
        more = evidence.details(folder)
        return get_job(jid) | {"alerts": store.alerts(job_id=jid), "sounds": evidence.sounds(folder),
                               "tracks": [t | more.get(t["track_id"], {}) for t in store.individuals(jid)]}

    @app.delete("/api/videos/{jid}")
    def delete_video(jid: str):
        folder = folder_of(jid)
        if get_job(jid)["status"] in ("queued", "running"):
            raise HTTPException(409, "this video is still being analysed")
        if folder.exists():
            gone = folder.with_name(f"deleted_{jid}")
            try:
                folder.rename(gone)         # all or nothing: fails while a file is open
            except OSError:
                raise HTTPException(409, "the video is open in a player, close it and try again") from None
            shutil.rmtree(gone, ignore_errors=True)
        store.delete_job(jid)
        return {"ok": True}

    @app.get("/api/videos/{jid}/poster.jpg")
    def poster(jid: str):
        return photo(jid, "poster.jpg")

    @app.get("/api/videos/{jid}/tracks/{tid}.jpg")
    def track_photo(jid: str, tid: int):
        return photo(jid, f"track_{tid}.jpg")

    @app.get("/api/videos/{jid}/detections.csv")
    def detections(jid: str):
        path = folder_of(jid) / "input_detections.csv"
        if not path.exists():
            raise HTTPException(404, "not analysed yet")
        return FileResponse(path, media_type="text/csv", filename=f"{Path(get_job(jid)['name']).stem}_detections.csv")

    @app.get("/api/activity")
    def activity():
        out = []
        for j in store.jobs():
            if j["status"] != "done":
                continue
            folder = data_dir / "videos" / j["id"]
            more, job = evidence.details(folder), {"job_id": j["id"], "video": j["name"], "created": j["created"]}
            out += [job | {"source": "video", "kind": t["kind"], "label": t["label"], "track_id": t["track_id"],
                           "start_s": t["first_s"], "end_s": t["last_s"],
                           "conf": more.get(t["track_id"], {}).get("conf_max")} for t in store.individuals(j["id"])]
            out += [job | {"source": "sound", "kind": s["kind"], "label": s["sound"], "track_id": None,
                           "start_s": s["start_s"], "end_s": s["end_s"], "conf": s["conf"]}
                    for s in evidence.sounds(folder) or []]
        return out

    @app.get("/api/videos/{jid}/media")
    def media(jid: str):
        path = folder_of(jid) / "input_annotated.mp4"
        if get_job(jid)["status"] != "done" or not path.exists():
            raise HTTPException(404, "not analysed yet")
        return FileResponse(path, media_type="video/mp4")

    @app.post("/api/videos/{jid}/place")
    def place(jid: str, p: Place):
        get_job(jid)
        if p.camera_id is not None and not store.cameras(p.camera_id):
            raise HTTPException(404, "no such camera")
        store.set_job(jid, camera_id=p.camera_id,
                      recorded=p.recorded.isoformat(timespec="minutes") if p.recorded else None)
        return get_job(jid)

    @app.get("/api/cameras")
    def cameras():
        return store.cameras()

    @app.post("/api/cameras", status_code=201)
    def add_camera(c: Camera):
        return store.add_camera(c.name, c.lat, c.lon)

    @app.delete("/api/cameras/{cid}")
    def delete_camera(cid: int):
        if not store.delete_camera(cid):
            raise HTTPException(404, "no such camera")
        return {"ok": True}

    @app.get("/api/map")
    def camera_map():
        return {"cameras": store.cameras(), "sightings": store.sightings()}

    @app.get("/api/alerts")
    def alerts(level: str | None = None, limit: int = 200):
        return store.alerts(level, limit=max(1, min(limit, 1000)))

    @app.post("/api/alerts/{alert_id}/seen")
    def seen(alert_id: int):
        if not store.mark_seen(alert_id):
            raise HTTPException(404, "no such alert")
        return {"ok": True}

    @app.get("/api/stats")
    def stats():
        return store.stats()

    @app.get("/api/live")
    def live_status():
        return {"full": FULL, "phone": phone} | (live.status() if live else {})

    @app.get("/api/live.jpg")
    def live_frame():
        if not live or not live.active():
            raise HTTPException(404, "no phone connected")
        return Response(live.frame, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.websocket("/ws")
    async def ws(sock: WebSocket):
        # browsers do not apply CORS to WebSockets, so check the origin here
        origin = sock.headers.get("origin")
        if origin and origin.split("://")[-1].split(":")[0] not in ("localhost", "127.0.0.1"):
            await sock.close(1008)
            return
        await sock.accept()
        hub.clients.add(sock)
        try:
            while True:
                await sock.receive_text()
        except WebSocketDisconnect:
            hub.clients.discard(sock)

    dist = ROOT / "frontend" / "dist"
    if dist.exists():       # the built dashboard, so one server is enough
        app.mount("/", StaticFiles(directory=dist, html=True))
    return app


app = create_app()
