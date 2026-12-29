import re

import pytest

from termi_anime.core.pets import list_pets
from termi_anime.render import ansi
from termi_anime.render.animate import ACTION, DURATION, SEQUENCES, sequence_for
from termi_anime.render.sprites import CANVAS_H, PALETTES, POSES, SPRITES, pixels, sprite_lines, sprite_width

ALL = {"cat", "dog", "unicorn", "seal", "parrot", "pigeon", "ant", "rabbit"}


def test_every_pet_is_complete():
    for table in (list_pets(), SPRITES, PALETTES, SEQUENCES, DURATION, ACTION):
        assert set(table) == ALL


def test_all_sprites_valid():
    for species, poses in SPRITES.items():
        assert set(poses) == set(POSES)
        for pose, grid in poses.items():
            assert len(grid) == CANVAS_H
            assert {len(row) for row in grid} == {sprite_width(species)}
            assert set("".join(grid)) - {"."} <= set(PALETTES[species]), (species, pose)
            lines = sprite_lines(species, pose, color=False)
            assert len(lines) == CANVAS_H // 2
            assert all(len(line) == sprite_width(species) for line in lines)


def test_poses_differ():
    for species, poses in SPRITES.items():
        for a, b in (("walk1", "walk2"), ("run1", "run2"), ("idle", "happy"), ("idle", "error"), ("idle", "sleep")):
            assert poses[a] != poses[b], (species, a, b)
        for pose, _, _ in SEQUENCES[species]:
            assert pose in poses


def test_flip_mirrors():
    assert pixels("cat", "idle", flip=True) == [row[::-1] for row in pixels("cat", "idle")]


def test_color_depths(monkeypatch):
    monkeypatch.delenv("COLORTERM", raising=False)
    monkeypatch.delenv("TERMI_ANIME_COLOR", raising=False)
    monkeypatch.setenv("TERM_PROGRAM", "Apple_Terminal")
    text = "".join(sprite_lines("parrot", "idle"))
    assert "38;5;" in text and "38;2;" not in text
    monkeypatch.setenv("COLORTERM", "truecolor")
    text = "".join(sprite_lines("parrot", "idle"))
    assert "38;2;" in text and "38;5;" not in text


@pytest.mark.parametrize("rgb,index", [((0, 0, 0), 16), ((255, 0, 0), 196), ((255, 255, 255), 231), ((128, 128, 128), 244)])
def test_to_256(rgb, index):
    assert ansi.to_256(rgb) == index


def test_natural_locomotion():
    def poses(name):
        return [p for p, _, _ in SEQUENCES[name]]

    for name in ALL:
        flies = any(p.startswith("fly") for p in poses(name))
        assert flies == (name in {"unicorn", "parrot", "pigeon"})
    assert "leap" in poses("cat") and "leap" in poses("rabbit")
    assert "jump" in poses("dog")
    assert "fast" in poses("seal")
    assert DURATION["seal"] == min(DURATION.values())
    for name in ALL:
        assert sequence_for(name, "error")[-1][0] == "error"
