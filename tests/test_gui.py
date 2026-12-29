import re

import pytest

from termi_anime.console import fit, text_width
from termi_anime.core.pets import list_pets
from termi_anime.core.state import PetState
from termi_anime.gui import Scene, handle_key

ESCAPES = re.compile(r"\033\[[0-9;]*[A-Za-z]")


def plain(line: str) -> str:
    return ESCAPES.sub("", line)


@pytest.mark.parametrize("pet", list_pets())
@pytest.mark.parametrize("size", [(32, 17), (80, 24), (81, 25), (120, 40), (200, 60)])
@pytest.mark.parametrize("color", [True, False])
def test_frame_fits_the_terminal(pet, size, color):
    cols, rows = size
    scene = Scene(PetState(species=pet, name=pet, last_command="echo '日本' \033[31m"))
    scene.react({"event": "fail", "exit_code": 2, "command": "x" * 100})
    for _ in range(3):
        frame = scene.render(cols, rows, color, "truecolor")
        assert len(frame) == rows
        for line in frame:
            assert text_width(plain(line)) <= cols
        if color:
            assert all(text_width(plain(l)) == cols for l in frame[4:-2])


def test_tiny_terminal_shows_a_hint():
    frame = Scene(PetState()).render(20, 5, True, "truecolor")
    assert len(frame) == 5 and "enlarge" in frame[0]


def test_pet_turns_around_at_the_edges():
    scene = Scene(PetState(species="seal"))
    seen = set()
    for _ in range(300):
        scene.render(60, 24, True, "truecolor")
        seen.add(scene.direction)
        assert 0 <= int(scene.x) <= 60
    assert seen == {1, -1}


def test_keys():
    scene = Scene(PetState(species="cat", hunger=5, happiness=99))
    for i, pet in enumerate(list_pets(), 1):
        assert handle_key(scene, str(i))
        assert scene.state.species == pet
    handle_key(scene, "next")
    assert scene.state.species == list_pets()[0]
    handle_key(scene, "prev")
    assert scene.state.species == list_pets()[-1]
    handle_key(scene, "f")
    assert (scene.state.hunger, scene.state.happiness) == (0, 100)
    for key in ("9", "0", "²", "x"):
        assert handle_key(scene, key)
    assert not handle_key(scene, "q")


def test_fit():
    assert fit("🐱ab", 3) == "🐱a"
    assert fit("🐱", 1) == " "
    assert "\033" not in fit("\033[31mred", 10)
