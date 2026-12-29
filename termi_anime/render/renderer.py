from __future__ import annotations

import random
from typing import Iterable

from ..core.pets import PetDef, get_pet
from ..core.state import PetState
from .ansi import colorize, mood_color, mood_label
from .sprites import sprite_lines


def mood_from_event(event: str) -> str:
    return {"start": "running", "ok": "happy", "fail": "error"}.get(event, "idle")


def frame_for(pet: PetDef, mood: str, tick: int = 0) -> list[str]:
    if mood == "running":
        # alternate walk frames for motion feel
        key = "walk1" if tick % 2 == 0 else "walk2"
        return pet.frames.get(key) or pet.frames.get("running") or pet.frames["idle"]
    if mood == "idle":
        key = "walk1" if tick % 2 == 0 else "idle"
        return pet.frames.get(key, pet.frames["idle"])
    return pet.frames.get(mood) or pet.frames["idle"]


def badge(state: PetState, mood: str | None = None, exit_code: int | None = None, color: bool = True) -> str:
    pet = get_pet(state.species)
    m = mood or state.mood
    code = state.last_exit if exit_code is None else exit_code
    label = mood_label(m, code)
    c = mood_color(m)
    text = f"[{pet.emoji} {state.name} {label}]"
    return colorize(text, c, bold=True, enabled=color)


def status_line(state: PetState, mood: str | None = None, exit_code: int | None = None, color: bool = True) -> str:
    pet = get_pet(state.species)
    m = mood or state.mood
    code = state.last_exit if exit_code is None else exit_code
    msg = random_phrase(pet, m)
    b = badge(state, m, code, color=color)
    tail = f" {msg}" if msg else ""
    return f"{b}{tail}"


def random_phrase(pet: PetDef, mood: str) -> str:
    key = {
        "running": "running",
        "happy": "happy",
        "ok": "happy",
        "error": "error",
        "fail": "error",
        "idle": "idle",
        "sleep": "idle",
    }.get(mood, "idle")
    options = pet.catchphrases.get(key, [])
    if not options:
        return ""
    # deterministic-ish by mood/len not required; random is fine for fun
    return random.choice(options)


def render_block(state: PetState, mood: str | None = None, tick: int = 0, color: bool = True, width: int | None = None) -> str:
    pet = get_pet(state.species)
    m = mood or state.mood
    if color:
        pose = {"running": "run1", "ok": "happy", "fail": "error"}.get(m, m)
        return "\n".join([status_line(state, m, color=True), *sprite_lines(state.species, pose)])
    lines = frame_for(pet, m, tick)
    c = mood_color(m)
    rendered = [colorize(line, c, bold=(m in ("happy", "error", "running")), enabled=color) for line in lines]
    header = status_line(state, m, color=color)
    return "\n".join([header, *rendered])


def render_demo(states: Iterable[tuple[str, str]], color: bool = True) -> str:
    # states: (species, mood)
    out = []
    from ..core.state import PetState

    for species, mood in states:
        st = PetState(name=species.capitalize(), species=species, mood=mood)
        out.append(render_block(st, mood=mood, color=color))
    return "\n\n".join(out)
