"""A person that the species model took for an animal becomes a person; real animals keep their name."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from video_pipeline import check_people  # noqa: E402

BOAR = ("wild_boar", 0.6, (100, 100, 200, 300), False)


def test_person_called_boar_becomes_a_person():
    species, persons = check_people([BOAR], [], [("person", 0.9, (102, 98, 201, 305))])
    assert species == [] and persons == [("person", 0.9, (102, 98, 201, 305), True)]


def test_person_is_not_counted_twice():
    known = ("person", 0.5, (100, 100, 205, 300), True)
    assert check_people([BOAR], [known], [("person", 0.9, (102, 98, 201, 305))]) == ([], [known])


def test_animal_keeps_its_name():
    for seen in ([], [("animal", 0.8, BOAR[2]), ("person", 0.5, BOAR[2])], [("person", 0.1, BOAR[2])],
                 [("person", 0.9, (400, 100, 500, 300))]):
        assert check_people([BOAR], [], seen) == ([BOAR], [])
