from termi_anime.core.state import PetState
from termi_anime.render.renderer import badge, frame_for, mood_from_event, render_block
from termi_anime.core.pets import get_pet


def test_mood_from_event():
    assert mood_from_event("start") == "running"
    assert mood_from_event("ok") == "happy"
    assert mood_from_event("fail") == "error"


def test_frame_for_all_pets():
    for name in ["cat", "dog", "unicorn", "seal"]:
        pet = get_pet(name)
        for mood in ["idle", "running", "happy", "error", "sleep"]:
            lines = frame_for(pet, mood, tick=0)
            assert isinstance(lines, list)
            assert len(lines) >= 2
            assert all(isinstance(l, str) for l in lines)


def test_badge_and_block():
    s = PetState(name="Nyx", species="cat", mood="happy")
    b = badge(s, mood="happy", exit_code=0, color=False)
    assert "Nyx" in b
    assert "ok" in b
    block = render_block(s, mood="error", color=False)
    assert "err" in block
    assert "Nyx" in block


def test_pet_frames_include_motion():
    for name in ["cat", "dog", "unicorn", "seal"]:
        f = get_pet(name).frames
        for key in ("idle", "walk1", "walk2", "run1", "run2", "happy", "error", "sleep"):
            assert key in f
            assert all(isinstance(l, str) for l in f[key])
