"""Storage for the dashboard: videos (jobs), alerts and individuals, in a local SQLite file.

The proposal names Firebase Firestore. Everything the API needs goes through this class, so a
Firestore version only has to provide the same methods.
"""

import json
import sqlite3
import threading
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, name TEXT, created TEXT, status TEXT, progress REAL, error TEXT, summary TEXT);
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, created TEXT, video_t REAL, level TEXT, type TEXT,
  label TEXT, conf REAL, source TEXT, audio TEXT, track_id INTEGER, is_update INTEGER, seen INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS individuals (
  job_id TEXT, track_id INTEGER, kind TEXT, label TEXT, hits INTEGER, first_s REAL, last_s REAL);
CREATE TABLE IF NOT EXISTS cameras (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, lat REAL, lon REAL);
CREATE INDEX IF NOT EXISTS alerts_job ON alerts(job_id);
"""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path):
        self.lock = threading.Lock()
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        with self.lock, self.db:
            self.db.executescript(SCHEMA)
            have = {r["name"] for r in self.db.execute("PRAGMA table_info(jobs)")}
            for col, kind in (("camera_id", "INTEGER"), ("recorded", "TEXT")):   # databases made before the map
                if col not in have:
                    self.db.execute(f"ALTER TABLE jobs ADD COLUMN {col} {kind}")
            # a job that was queued or running when the server stopped will never finish
            self.db.execute("UPDATE jobs SET status='failed', error='server restarted' "
                            "WHERE status IN ('queued', 'running')")

    def _all(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args)]

    def _run(self, sql, args=()):
        with self.lock, self.db:
            return self.db.execute(sql, args)

    def add_job(self, jid, name):
        self._run("INSERT INTO jobs (id, name, created, status, progress, error, summary) VALUES (?,?,?,?,?,?,?)", (jid, name, now(), "queued", 0.0, None, None))

    def set_job(self, jid, **kw):
        if "summary" in kw:
            kw["summary"] = json.dumps(kw["summary"])
        assert set(kw) <= {"status", "progress", "error", "summary", "camera_id", "recorded"}
        self._run(f"UPDATE jobs SET {', '.join(k + '=?' for k in kw)} WHERE id=?", (*kw.values(), jid))

    def jobs(self, jid=None):
        rows = self._all("SELECT * FROM jobs" + (" WHERE id=?" if jid else "") + " ORDER BY created DESC, rowid DESC",
                         (jid,) if jid else ())
        for r in rows:
            r["summary"] = json.loads(r["summary"]) if r["summary"] else None
        return rows

    def delete_job(self, jid):
        with self.lock, self.db:
            for table, col in (("alerts", "job_id"), ("individuals", "job_id"), ("jobs", "id")):
                self.db.execute(f"DELETE FROM {table} WHERE {col}=?", (jid,))

    def add_alert(self, jid, a):
        cur = self._run("INSERT INTO alerts (job_id, created, video_t, level, type, label, conf, source, audio, "
                        "track_id, is_update) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (jid, now(), a.t, a.level, a.type, a.label, a.conf, a.source, a.audio, a.track_id,
                         int(a.update)))
        return self._all("SELECT * FROM alerts WHERE id=?", (cur.lastrowid,))[0]

    def alerts(self, level=None, job_id=None, limit=200):
        cond, args = [], []
        if level:
            cond.append("level=?")
            args.append(level)
        if job_id:
            cond.append("job_id=?")
            args.append(job_id)
        where = " WHERE " + " AND ".join(cond) if cond else ""
        return self._all(f"SELECT * FROM alerts{where} ORDER BY id DESC LIMIT ?", (*args, limit))

    def mark_seen(self, alert_id):
        return self._run("UPDATE alerts SET seen=1 WHERE id=?", (alert_id,)).rowcount > 0

    def add_individuals(self, jid, tracks):
        with self.lock, self.db:
            self.db.executemany("INSERT INTO individuals VALUES (?,?,?,?,?,?,?)",
                                [(jid, t["track_id"], t["kind"], t["label"], t["hits"], t["first_s"], t["last_s"])
                                 for t in tracks])

    def individuals(self, jid):
        return self._all("SELECT * FROM individuals WHERE job_id=? ORDER BY first_s", (jid,))

    def cameras(self, cid=None):
        return self._all("SELECT * FROM cameras" + (" WHERE id=?" if cid is not None else "") + " ORDER BY name",
                         (cid,) if cid is not None else ())

    def add_camera(self, name, lat, lon):
        return self.cameras(self._run("INSERT INTO cameras (name, lat, lon) VALUES (?,?,?)",
                                      (name, lat, lon)).lastrowid)[0]

    def delete_camera(self, cid):
        """Its videos stay, without a camera."""
        with self.lock, self.db:
            self.db.execute("UPDATE jobs SET camera_id=NULL WHERE camera_id=?", (cid,))
            return self.db.execute("DELETE FROM cameras WHERE id=?", (cid,)).rowcount > 0

    def sightings(self):
        """Tracks per label for each video that has a camera, oldest recording first (unknown time last)."""
        return self._all("SELECT j.camera_id, j.id job_id, j.name video, j.recorded, i.label, COUNT(*) tracks "
                         "FROM jobs j JOIN individuals i ON i.job_id = j.id WHERE j.camera_id IS NOT NULL "
                         "GROUP BY j.id, i.label ORDER BY j.recorded IS NULL, j.recorded, j.id, i.label")

    def stats(self):
        count = lambda sql: {r["k"]: r["n"] for r in self._all(sql)}
        done = [j["summary"] for j in self.jobs() if j["summary"]]
        return {
            "totals": {k: sum(s.get(k, 0) for s in done) for k in ("seconds", "frames", "detections", "audio_events")},
            "videos": count("SELECT status k, COUNT(*) n FROM jobs GROUP BY status"),
            "alerts_by_level": count("SELECT level k, COUNT(*) n FROM alerts GROUP BY level"),
            "individuals_by_label": count("SELECT label k, COUNT(*) n FROM individuals GROUP BY label"),
            "alerts_by_day": count("SELECT substr(created, 1, 10) k, COUNT(*) n FROM alerts GROUP BY k ORDER BY k"),
            "unseen": self._all("SELECT COUNT(*) n FROM alerts WHERE seen=0")[0]["n"],
        }
