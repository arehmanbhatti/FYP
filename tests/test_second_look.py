"""The second look cuts out the right part of the frame and only takes a name for the animal it was asked about."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from video_pipeline import second_look  # noqa: E402

FRAME = np.zeros((400, 600, 3), np.uint8)
BOX = (500, 200, 540, 240)


class Model:
    names = {0: "nilgai"}

    def __init__(self, box):
        self.box = np.array([box], float)

    def predict(self, crop, **kw):
        self.shape = crop.shape[:2]
        return [SimpleNamespace(boxes=[SimpleNamespace(cls=[0], conf=[0.9], xyxy=self.box)])]


def test_name_for_the_animal_in_the_box():
    m = Model((20, 20, 60, 60))         # in the cut-out picture, which starts at 480, 180
    assert second_look(m, FRAME, BOX) == ("nilgai", 0.9, BOX, False) and m.shape == (80, 80)


def test_a_neighbour_in_the_picture_does_not_count():
    assert second_look(Model((0, 0, 18, 18)), FRAME, BOX) is None


def test_box_at_the_edge_of_the_frame():
    m, box = Model((20, 0, 60, 40)), (560, 0, 600, 40)
    assert second_look(m, FRAME, box) == ("nilgai", 0.9, box, False) and m.shape == (60, 60)
