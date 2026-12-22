from termi_anime.render.sprites import PALETTES, SPRITES, inline_line, inline_lines, sprite_lines
from termi_anime.render.animate import DURATION, SEQUENCES, sequence_for


def test_all_sprites_valid():
    assert set(SPRITES) == {"cat", "dog", "unicorn", "seal"}
    assert set(PALETTES) == set(SPRITES)
    for species, poses in SPRITES.items():
        for pose, grid in poses.items():
            assert grid and len(grid) >= 6
            w = len(grid[0])
            assert all(len(row) == w for row in grid), (species, pose)
            lines = sprite_lines(species, pose, color=False)
            assert len(lines) == len(grid)
            assert len(inline_line(species, pose, color=False)) == w
            compact = inline_lines(species, pose, color=False)
            assert 4 <= len(compact) <= 5
            assert all(len(l) == w for l in compact)


def test_natural_locomotion():
    # Unicorn is the only pet that flies
    assert any("fly" in p for p, _, _ in SEQUENCES["unicorn"])
    assert any(lift > 0 for _, _, lift in SEQUENCES["unicorn"])
    for other in ("cat", "dog", "seal"):
        assert not any("fly" in p for p, _, _ in SEQUENCES[other])
    # Cat leaps, dog jumps, seal slides fast
    assert any("leap" in p for p, _, _ in SEQUENCES["cat"])
    assert any("jump" in p for p, _, _ in SEQUENCES["dog"])
    assert any("fast" in p for p, _, _ in SEQUENCES["seal"])
    assert DURATION["seal"] < DURATION["cat"] < DURATION["unicorn"]
    assert sequence_for("unicorn", "error")[-1][0] == "error"
