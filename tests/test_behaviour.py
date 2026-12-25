"""Moving or in place, on made-up pictures: a textured square on a textured background, with a turning camera."""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from behaviour import MOVING, Motion, spans  # noqa: E402

rng = np.random.default_rng(0)
WORLD = cv2.GaussianBlur(rng.integers(0, 255, (360, 1200, 3), np.uint8), (0, 0), 2)
BODY = cv2.GaussianBlur(rng.integers(0, 255, (80, 80, 3), np.uint8), (0, 0), 2)


def speeds(camera, animal, seconds=3, seen=lambda i: True):
    """camera, animal: pixels per second. The animal starts at 300, the picture is 480 wide."""
    m, out = Motion(), []
    for i in range(int(seconds * 10)):
        t = i / 10
        left, x = round(camera * t), round(300 + animal * t)
        world = WORLD.copy()
        world[150:230, x:x + 80] = BODY
        boxes = {1: (x - left, 150, x - left + 80, 230)} if seen(i) else {}
        out.append(m.update(world[:, left:left + 480], t, boxes).get(1))
    return [v for v in out if v is not None]


def test_animal_in_place_while_the_camera_turns():
    v = speeds(camera=60, animal=0)
    assert v and max(v) < MOVING


def test_animal_kept_in_the_middle_by_the_camera_is_moving():
    v = speeds(camera=60, animal=60)
    assert v and abs(np.median(v) - 60 / 80) < 0.1


def test_gaps_between_detections_still_give_an_answer():
    v = speeds(camera=0, animal=40, seen=lambda i: i % 4 == 0)
    assert v and min(v) > MOVING


def test_no_background_to_follow_gives_no_answer():
    m = Motion()
    for i in range(20):
        frame = np.full((360, 480, 3), 120, np.uint8)
        frame[150:230, 100 + i:180 + i] = BODY
        assert m.update(frame, i / 10, {1: (100 + i, 150, 180 + i, 230)})[1] is None


def test_short_states_are_joined():
    log = [(i / 10, 1.0 if 10 <= i < 13 or i >= 40 else 0.0) for i in range(80)]
    assert spans(log) == [[0.0, 4.0, "still"], [4.0, 7.9, "moving"]]
