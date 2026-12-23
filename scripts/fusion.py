"""
Week 2 Day 5 - fusion layer: time-aligned late fusion of video tracks and audio events.

Video gives confirmed tracks (tracking.py), audio gives timed events (audio_branch.py). A track
and an event support each other if they overlap or are at most WINDOW seconds apart.

Alert levels:
  CRITICAL  person seen + threat sound (gunshot, chainsaw, vehicle ...)       possible poaching
  HIGH      person seen; or a priority species seen + threat sound
  MEDIUM    threat sound with nobody in view; or a priority species seen
  LOW       any other animal seen

What audio may do (decided on the Day 3-4 results):
  - raise the level of a visual alert, or raise a MEDIUM alert alone, for threats
  - confirm the species of a track (same species -> higher confidence)
  - add a hint ("call like ...") to an 'unknown_animal' alert. It does not name the animal: the
    first version did, and named a nilgai and a spotted hyena 'indian_peafowl' on the test clips
    and 78% of dog / pig / rooster sounds as a target species (week2_day5_fusion.py)
  - never overrule a species seen by the camera, and never raise a species or human alert alone
Missing sound, silence or music gives no events, and the result is then the video-only alert.

An alert is raised once per individual (or per threat sound) and again only if its level rises
or the camera names an animal that was unknown before.
"""

from dataclasses import dataclass

WINDOW = 5.0             # s, video and audio evidence at most this far apart support each other
THREAT_COOLDOWN = 30.0   # s, threat sounds closer than this are one incident
AUDIO_WEIGHT = 0.5       # audio species evidence counts half in the fused confidence
LEVELS = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
# Priority species for alerts. This is a project setting, not a legal list: check it against the
# current IUCN / Sindh wildlife schedules before a real deployment.
PRIORITY = {"leopard", "striped_hyena", "chinkara", "mugger"}


@dataclass
class Alert:
    t: float
    level: str
    type: str            # POACHING RISK | HUMAN INTRUSION | SPECIES AT RISK | PRIORITY SPECIES | WILDLIFE | THREAT SOUND
    label: str
    conf: float
    source: str          # video | audio | video+audio
    track_id: int | None = None
    audio: str = ""      # the sound that supported it
    update: bool = False  # True: raises the level / names the label of an earlier alert


@dataclass
class _Seen:
    label: str
    is_person: bool
    conf: float
    first: float
    last: float
    level: int = -1
    said: str = ""


def gap(a0, a1, b0, b1):
    """Seconds between two intervals, 0 if they overlap."""
    return max(0.0, max(a0, b0) - min(a1, b1))


class FusionEngine:
    """Feed it tracks and audio events in any order; both calls return the new alerts."""

    def __init__(self, window=WINDOW, priority=PRIORITY):
        self.window, self.priority = window, priority
        self.seen, self.events = {}, []
        self.last_threat = None      # end of the last threat sound that belongs to an alert

    def _near(self, s, kind):
        return [e for e in self.events if e.kind == kind and gap(s.first, s.last, e.start, e.end) <= self.window]

    def _judge(self, key, s, t):
        threat = max(self._near(s, "threat"), key=lambda e: e.conf, default=None)
        label, conf, support = s.label, s.conf, ""
        if s.is_person:
            human = max(self._near(s, "human"), key=lambda e: e.conf, default=None)
            if human:
                conf, support = 1 - (1 - conf) * (1 - AUDIO_WEIGHT * human.conf), human.label
            level, kind = (3, "POACHING RISK") if threat else (2, "HUMAN INTRUSION")
        else:
            named = [e for e in self._near(s, "animal") if e.species]
            if label == "unknown_animal" and named:
                best = max(named, key=lambda e: e.species_conf)
                support = f"call like {best.species}"
            else:
                same = [e for e in named if e.species == label]
                if same:
                    best = max(same, key=lambda e: e.species_conf)
                    conf = 1 - (1 - conf) * (1 - AUDIO_WEIGHT * best.species_conf)
                    support = f"call: {best.species}"
            if label in self.priority:
                level, kind = (2, "SPECIES AT RISK") if threat else (1, "PRIORITY SPECIES")
            else:
                level, kind = 0, "WILDLIFE"
        if threat and level >= 2:
            support = "; ".join(x for x in (threat.label, support) if x)
        if level <= s.level and not (s.said == "unknown_animal" and label != "unknown_animal"):
            return []
        update = s.level >= 0
        s.level, s.said = max(level, s.level), label
        return [Alert(t, LEVELS[level], kind, label, conf, "video+audio" if support else "video", key[1],
                      support, update)]

    def add_track(self, st, conf, t):
        """st: a tracking.TrackState. Call on every tracker update; unconfirmed tracks are ignored."""
        if not st.confirmed:
            return []
        key = ("p" if st.is_person else "a", st.tid)
        s = self.seen.get(key)
        if s is None:
            s = self.seen[key] = _Seen(st.label, st.is_person, conf, st.first_t, t)
        s.label, s.last, s.conf = st.label, t, max(s.conf, conf)
        return self._judge(key, s, t)

    def add_audio(self, ev, t=None):
        """ev: an audio_branch.AudioEvent. t: time of the decision (default: end of the event)."""
        t = ev.end if t is None else t
        self.events = [e for e in self.events if t - e.end <= 60] + [ev]
        alerts = []
        for key, s in self.seen.items():
            if gap(s.first, s.last, ev.start, ev.end) <= self.window:
                alerts += self._judge(key, s, t)
        if ev.kind == "threat":
            fresh = self.last_threat is None or ev.start - self.last_threat > THREAT_COOLDOWN
            explained = any(s.level >= 2 and gap(s.first, s.last, ev.start, ev.end) <= self.window
                            for s in self.seen.values())
            if fresh and not explained:
                alerts.append(Alert(t, "MEDIUM", "THREAT SOUND", ev.label, ev.conf, "audio", None, ev.label))
            self.last_threat = ev.end
        return alerts
