"""The API with a fake analyser (no models), in a temporary folder."""
import sqlite3
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from backend.app import create_app  # noqa: E402
from backend.live import Live, create_phone_app  # noqa: E402
from fusion import Alert  # noqa: E402


def fake(source, out, on_alert, on_progress, stop):
    if source.read_bytes() == b"bad":
        raise OSError("Cannot open")
    on_progress(1.0, 0.5)
    on_alert(Alert(1.0, "HIGH", "HUMAN INTRUSION", "person", 0.8, "video", 1))
    (out / "input_annotated.mp4").write_bytes(b"0123456789")
    (out / "input_audio.csv").write_text("start_s,end_s,kind,sound,conf,species,species_conf\n"
                                         "8.16,10.56,threat,Chainsaw,0.772,,\n")
    return {"tracks": [{"track_id": 1, "kind": "person", "label": "person", "hits": 9, "first_s": 0.1, "last_s": 2}],
            "frames": 10, "seconds": 2.0, "detections": 9, "individuals": {"person": 1}, "events": []}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path, fake)) as c:
        yield c


def finish(c, jid):
    for _ in range(100):
        v = c.get(f"/api/videos/{jid}").json()
        if v["status"] in ("done", "failed"):
            return v
        time.sleep(0.02)
    raise AssertionError("job did not finish")


def test_upload_to_alert(client):
    with client.websocket_connect("/ws") as ws:
        r = client.post("/api/videos", files={"file": ("a.mp4", b"ok")})
        assert r.status_code == 201
        v = finish(client, r.json()["id"])
        events = [ws.receive_json()["event"] for _ in range(4)]
    assert "alert" in events and "job" in events
    assert v["status"] == "done" and v["alerts"][0]["level"] == "HIGH" and v["tracks"][0]["label"] == "person"
    assert v["sounds"] == [{"start_s": 8.16, "end_s": 10.56, "kind": "threat", "sound": "Chainsaw", "conf": 0.772}]
    s = client.get("/api/stats").json()
    assert s["alerts_by_level"] == {"HIGH": 1} and s["unseen"] == 1
    assert client.post(f"/api/alerts/{v['alerts'][0]['id']}/seen").status_code == 200
    assert client.get("/api/stats").json()["unseen"] == 0
    part = client.get(f"/api/videos/{v['id']}/media", headers={"Range": "bytes=2-4"})
    assert part.status_code == 206 and part.content == b"234"      # the browser can seek


def test_bad_video_fails_and_worker_survives(client):
    bad = client.post("/api/videos", files={"file": ("b.mp4", b"bad")}).json()["id"]
    good = client.post("/api/videos", files={"file": ("c.mp4", b"ok")}).json()["id"]
    assert finish(client, bad)["status"] == "failed"
    assert finish(client, good)["status"] == "done"
    assert client.get(f"/api/videos/{bad}/media").status_code == 404


def test_rejects(client):
    assert client.post("/api/videos", files={"file": ("x.exe", b"ok")}).status_code == 415
    assert client.get("/api/videos/nope").status_code == 404
    assert client.post("/api/alerts/99/seen").status_code == 404


def test_map(client):
    cam = client.post("/api/cameras", json={"name": "North", "lat": 25.1, "lon": 67.2}).json()
    jid = client.post("/api/videos", files={"file": ("a.mp4", b"ok")}).json()["id"]
    finish(client, jid)
    assert client.get("/api/map").json()["sightings"] == []        # no camera yet
    place = {"camera_id": cam["id"], "recorded": "2026-12-01T18:30"}
    assert client.post(f"/api/videos/{jid}/place", json=place).json()["recorded"] == "2026-12-01T18:30"
    assert client.get("/api/map").json()["sightings"] == [
        {"camera_id": cam["id"], "job_id": jid, "video": "a.mp4", "recorded": "2026-12-01T18:30",
         "label": "person", "tracks": 1}]
    assert client.post(f"/api/videos/{jid}/place", json={"camera_id": 99}).status_code == 404
    assert client.post("/api/cameras", json={"name": "x", "lat": 91, "lon": 0}).status_code == 422
    assert client.delete(f"/api/cameras/{cam['id']}").status_code == 200
    assert client.get("/api/map").json() == {"cameras": [], "sightings": []}
    assert client.get(f"/api/videos/{jid}").json()["camera_id"] is None


def test_old_database_gets_new_columns(tmp_path):
    db = sqlite3.connect(tmp_path / "app.db")
    db.execute("CREATE TABLE jobs (id TEXT PRIMARY KEY, name TEXT, created TEXT, status TEXT, progress REAL, "
               "error TEXT, summary TEXT)")
    db.execute("INSERT INTO jobs VALUES ('old', 'a.mp4', '2026-12-01', 'done', 1.0, NULL, NULL)")
    db.commit()
    db.close()
    for _ in range(2):      # the second start must not add them again
        with TestClient(create_app(tmp_path, fake)) as c:
            v = c.get("/api/videos/old").json()
            assert v["name"] == "a.mp4" and v["camera_id"] is None and v["recorded"] is None


def test_phone_camera(tmp_path):
    live = Live(lambda: lambda frame: [("nilgai", 0.9, (10, 10, 60, 60), False)])
    jpeg = cv2.imencode(".jpg", np.zeros((100, 200, 3), np.uint8))[1].tobytes()
    phone = TestClient(create_phone_app(live, "key"))
    with TestClient(create_app(tmp_path, fake, live, {"url": "u", "qr": "q"})) as c:
        assert phone.post("/frame?k=key&s=a", content=jpeg).status_code == 503      # still loading
        live.start()
        assert c.get("/api/live").json()["active"] is False and c.get("/api/live.jpg").status_code == 404
        assert phone.get("/").status_code == 403 and phone.post("/frame?k=no", content=jpeg).status_code == 403
        assert phone.get("/?k=key").status_code == 200
        r = phone.post("/frame?k=key&s=a", content=jpeg).json()
        assert (r["w"], r["h"]) == (200, 100) and r["found"][0]["label"] == "nilgai"
        assert phone.post("/frame?k=key&s=b", content=jpeg).status_code == 409      # one phone at a time
        assert phone.post("/frame?k=key&s=a", content=b"x").status_code == 400
        assert c.get("/api/live").json()["found"][0]["label"] == "nilgai"
        assert c.get("/api/live.jpg").content[:2] == b"\xff\xd8"
        assert phone.get("/api/videos?k=key").status_code == 404                    # no dashboard on the network


def test_level_filter(client):
    finish(client, client.post("/api/videos", files={"file": ("a.mp4", b"ok")}).json()["id"])
    assert len(client.get("/api/alerts?level=HIGH").json()) == 1
    assert client.get("/api/alerts?level=LOW").json() == []
