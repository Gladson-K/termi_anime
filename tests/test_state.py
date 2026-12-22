import os
import time
from pathlib import Path

from termi_anime.core.state import PetState, apply_decay, apply_reaction, gain_xp, load_state, save_state


def test_save_load_roundtrip(tmp_path: Path):
    p = tmp_path / "state.json"
    s = PetState(name="Nyx", species="cat", mood="happy", xp=10, level=2)
    save_state(s, p)
    loaded = load_state(p)
    assert loaded.name == "Nyx"
    assert loaded.species == "cat"
    assert loaded.mood == "happy"
    assert loaded.xp == 10
    assert loaded.level == 2


def test_apply_reaction_ok_and_fail():
    s = PetState(name="T", species="dog")
    apply_reaction(s, "start", command="ls", now=1000.0)
    assert s.mood == "running"
    assert s.total_commands == 1
    apply_reaction(s, "ok", command="ls", now=1001.0)
    assert s.mood == "happy"
    assert s.streak == 1
    assert s.total_success == 1
    apply_reaction(s, "fail", exit_code=2, command="bad", now=1002.0)
    assert s.mood == "error"
    assert s.streak == 0
    assert s.last_exit == 2
    assert s.total_errors == 1


def test_xp_level_up():
    s = PetState(level=1, xp=0)
    events = gain_xp(s, 120)
    assert s.level == 2
    assert "level_up:2" in events


def test_decay():
    s = PetState(hunger=10, energy=100, happiness=100, last_update=0)
    apply_decay(s, now=3600 * 3)  # 3 hours
    assert s.hunger > 10
    assert s.energy < 100
