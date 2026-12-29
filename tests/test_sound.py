import sys
import wave

import pytest

from termi_anime import sound
from termi_anime.core.pets import list_pets


@pytest.fixture(autouse=True)
def sound_on(monkeypatch, tmp_path):
    monkeypatch.setenv("TERMI_ANIME_SOUND", "on")
    monkeypatch.setattr(sound, "STATE_DIR", tmp_path)


def test_every_pet_has_its_own_voice():
    assert set(sound._VOICES) == set(list_pets())
    clips = {(p, k): bytes(sound.synthesize(p, k)) for p in list_pets() for k in sound.KINDS}
    assert len(set(clips.values())) == len(clips)


@pytest.mark.parametrize("pet", list_pets())
def test_wav_is_short_audible_and_not_clipped(pet):
    for kind in sound.KINDS:
        with wave.open(str(sound.sound_file(pet, kind))) as w:
            assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, sound.RATE)
            assert 0.2 < w.getnframes() / sound.RATE < 1.2
        samples = sound.synthesize(pet, kind)
        assert 20000 < max(map(abs, samples)) < 32767


def test_play_runs_player_with_the_right_file(tmp_path, monkeypatch):
    log = tmp_path / "log.txt"
    script = tmp_path / "player.py"
    script.write_text(f"import sys; open({str(log)!r}, 'a').write(sys.argv[1])")
    monkeypatch.setenv("TERMI_ANIME_PLAYER", f"{sys.executable} {script}")
    assert sound.play("parrot", "fail", wait=True) not in ("off", "failed", "bell")
    assert "parrot-fail" in log.read_text()


def test_mute_and_missing_player(monkeypatch):
    monkeypatch.setattr(sound, "player_command", lambda: None)
    assert sound.play("cat") == "bell"
    monkeypatch.setenv("TERMI_ANIME_PLAYER", "definitely-not-a-player")
    monkeypatch.setattr(sound, "player_command", lambda: ["definitely-not-a-player"])
    assert sound.play("cat") == "failed"  # reported, never raised
    monkeypatch.setenv("TERMI_ANIME_SOUND", "0")
    assert sound.play("cat") == "off"


@pytest.mark.parametrize("value,expected", [("off", False), (False, False), ("on", True), (None, True)])
def test_config_values(monkeypatch, value, expected):
    monkeypatch.delenv("TERMI_ANIME_SOUND")
    monkeypatch.setattr(sound, "load_config", lambda: {} if value is None else {"sound": value})
    assert sound.enabled() is expected
