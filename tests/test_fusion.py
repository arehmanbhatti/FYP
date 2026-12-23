"""Rules of the fusion layer, on hand-made tracks and sounds (no models needed)."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from fusion import FusionEngine  # noqa: E402


def track(label, tid=1, first=0.0, confirmed=True):
    return NS(label=label, tid=tid, is_person=label == "person", first_t=first, confirmed=confirmed)


def sound(kind, start, end, species=None, conf=0.8, label="Chainsaw"):
    return NS(kind=kind, start=start, end=end, label=label, conf=conf, species=species, species_conf=0.9 if species else 0)


def test_video_only_levels():
    for label, level in [("person", "HIGH"), ("leopard", "MEDIUM"), ("nilgai", "LOW"), ("unknown_animal", "LOW")]:
        a, = FusionEngine().add_track(track(label), 0.7, 1.0)
        assert (a.level, a.source, a.update) == (level, "video", False)


def test_one_alert_per_track_and_unconfirmed_ignored():
    e = FusionEngine()
    assert e.add_track(track("nilgai", confirmed=False), 0.7, 0.5) == []
    assert len(e.add_track(track("nilgai"), 0.7, 1.0)) == 1
    assert e.add_track(track("nilgai"), 0.9, 2.0) == []


def test_person_and_threat_is_critical_in_either_order():
    e = FusionEngine()
    e.add_track(track("person"), 0.7, 1.0)
    a, = e.add_audio(sound("threat", 3, 5))
    assert (a.level, a.type, a.update, a.source) == ("CRITICAL", "POACHING RISK", True, "video+audio")
    e = FusionEngine()
    a, = e.add_audio(sound("threat", 0, 2))
    assert (a.level, a.type) == ("MEDIUM", "THREAT SOUND")
    a, = e.add_track(track("person", first=4), 0.7, 5.0)
    assert a.level == "CRITICAL"


def test_far_apart_evidence_is_not_fused():
    e = FusionEngine()
    e.add_track(track("person"), 0.7, 1.0)
    a, = e.add_audio(sound("threat", 20, 22))
    assert (a.level, a.source) == ("MEDIUM", "audio")


def test_threat_cooldown():
    e = FusionEngine()
    assert len(e.add_audio(sound("threat", 0, 2))) == 1
    assert e.add_audio(sound("threat", 10, 12)) == []
    assert len(e.add_audio(sound("threat", 60, 62))) == 1


def test_priority_species_and_threat():
    e = FusionEngine()
    e.add_track(track("leopard"), 0.7, 1.0)
    a, = e.add_audio(sound("threat", 2, 4))
    assert (a.level, a.type) == ("HIGH", "SPECIES AT RISK")


def test_call_is_only_a_hint_and_never_overrules_camera():
    e = FusionEngine()
    e.add_audio(sound("animal", 0, 1, "golden_jackal"))
    a, = e.add_track(track("unknown_animal"), 0.5, 1.0)
    assert (a.label, a.conf, a.audio) == ("unknown_animal", 0.5, "call like golden_jackal")
    a, = e.add_track(track("nilgai"), 0.6, 2.0)      # the camera can still name it later
    assert (a.label, a.update) == ("nilgai", True)
    e = FusionEngine()
    e.add_track(track("nilgai"), 0.5, 1.0)
    assert e.add_audio(sound("animal", 1, 2, "golden_jackal")) == []


def test_call_confirms_species():
    e = FusionEngine()
    e.add_audio(sound("animal", 0, 1, "golden_jackal"))
    a, = e.add_track(track("golden_jackal"), 0.6, 1.0)
    assert a.conf > 0.6 and a.source == "video+audio"


def test_animal_and_human_sounds_alone_raise_nothing():
    e = FusionEngine()
    assert e.add_audio(sound("animal", 0, 1, "wild_boar")) == []
    assert e.add_audio(sound("human", 0, 2)) == []
