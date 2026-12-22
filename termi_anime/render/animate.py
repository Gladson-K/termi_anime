from __future__ import annotations

import shutil
import sys
import time

from ..core.pets import get_pet
from ..core.state import PetState
from .ansi import colorize
from .sprites import inline_lines

# Natural locomotion sequences: (pose, progress 0..1, vertical lift in rows)
# Unicorn is the ONLY pet that flies (wings + ascent at the end).
SEQUENCES: dict[str, list[tuple[str, float, int]]] = {
    "unicorn": [
        ("walk1", 0.00, 0),
        ("walk2", 0.14, 0),
        ("run1", 0.32, 0),
        ("run2", 0.50, 0),
        ("fly1", 0.72, 1),
        ("fly2", 0.88, 2),
        ("fly1", 1.00, 3),
    ],
    "cat": [
        ("walk1", 0.00, 0),
        ("walk2", 0.16, 0),
        ("run1", 0.34, 0),
        ("run2", 0.56, 0),
        ("leap", 0.78, 1),
        ("happy", 1.00, 0),
    ],
    "dog": [
        ("walk1", 0.00, 0),
        ("walk2", 0.16, 0),
        ("run1", 0.34, 0),
        ("run2", 0.56, 0),
        ("jump", 0.78, 1),
        ("happy", 1.00, 0),
    ],
    "seal": [
        ("walk1", 0.00, 0),
        ("walk2", 0.18, 0),
        ("run1", 0.42, 0),
        ("run2", 0.66, 0),
        ("fast", 0.84, 0),
        ("fast", 1.00, 0),
    ],
}

DURATION: dict[str, float] = {
    "unicorn": 0.75,
    "cat": 0.62,
    "dog": 0.58,
    "seal": 0.38,  # seal moves fast and faster
}


def _width(default: int = 80) -> int:
    try:
        return max(default, shutil.get_terminal_size((default, 24)).columns)
    except Exception:
        return default


def sequence_for(species: str, mood: str = "happy") -> list[tuple[str, float, int]]:
    seq = list(SEQUENCES.get(species, SEQUENCES["cat"]))
    if mood == "error":
        seq[-1] = ("error", seq[-1][1], 0)
    return seq


def _pose_at(seq: list[tuple[str, float, int]], t: float) -> tuple[str, int]:
    pose, lift = seq[0][0], seq[0][2]
    for sp, prog, lf in seq:
        if t >= prog:
            pose, lift = sp, lf
    return pose, lift


def animate_hop(
    state: PetState,
    mood: str = "running",
    message: str = "",
    color: bool = True,
    duration: float | None = None,
    direction: int = 1,
    keep_visible: bool = True,
) -> None:
    """Play walk -> run -> (fly/leap/jump/slide) in the current terminal.

    Slides a compact, recognizable cell-art portrait left -> right across the
    terminal, with a fixed caption below it, then STAYS VISIBLE above the prompt.
    Uses \\r + \\033[2K and cursor-up of at most 6 lines (WSL / tmux / GNOME safe).
    """
    pet = get_pet(state.species)
    state.last_direction = 1 if direction >= 0 else -1
    if not sys.stdout.isatty():
        print(colorize(f"{pet.emoji} {state.name}: {message or mood}", "white", bold=True, enabled=color))
        return

    cols = max(30, _width() - 1)
    msg = (message or "").strip()[:cols]
    seq = sequence_for(state.species, mood)
    total = duration if duration is not None else DURATION.get(state.species, 0.55)
    steps = max(9, int(total / 0.04))
    sample = inline_lines(state.species, seq[0][0], color=False)
    n = len(sample) + 1  # portrait lines + fixed caption line
    sprite_w = max(len(l.rstrip()) for l in sample)
    max_x = max(0, cols - sprite_w - 2)
    up = f"\033[{n - 1}A"

    def paint(pose: str, x: int, lift: int) -> list[str]:
        art = inline_lines(state.species, pose, color=color)
        lines = [(" " * x) + line for line in art]
        mark = colorize("↑" * min(3, lift), "gray", enabled=color)
        if mark:
            lines[0] = mark + lines[0]
        lines.append(colorize(msg, "gray", enabled=color))
        return lines

    def emit(lines: list[str]) -> None:
        sys.stdout.write(up)
        for i, line in enumerate(lines):
            sys.stdout.write("\r\033[2K" + line + ("\n" if i < n - 1 else ""))
        sys.stdout.flush()

    sys.stdout.write("\n" * n)
    sys.stdout.flush()
    try:
        for i in range(steps):
            t = i / max(1, steps - 1)
            ease = t * t * (3 - 2 * t)
            x = int(max_x * ease)
            if direction < 0:
                x = max_x - x
            pose, lift = _pose_at(seq, t)
            emit(paint(pose, x, lift))
            time.sleep(max(0.015, total / steps))

        final_pose = seq[-1][0]
        final_x = max_x if direction >= 0 else 0
        emit(paint(final_pose, final_x, 0))
        time.sleep(0.05)
    finally:
        if keep_visible:
            # cursor is on the caption line; start a fresh line below it
            sys.stdout.write("\r\n")
        else:
            sys.stdout.write(up)
            for _ in range(n):
                sys.stdout.write("\r\033[2K\n")
            sys.stdout.write(up + "\r\n")
        sys.stdout.flush()


def animate_reaction(
    state: PetState,
    event: str,
    command: str = "",
    exit_code: int = 0,
    elapsed: float = 0.0,
    color: bool = True,
) -> None:
    pet = get_pet(state.species)
    cmd_short = (command or "").strip()
    if len(cmd_short) > 34:
        cmd_short = cmd_short[:31] + "..."
    if event == "start":
        landing = "flying!" if state.species == "unicorn" else ("sliding!" if state.species == "seal" else "leaping!")
        msg = f"{pet.emoji} {state.name}: walk → run → {landing}  {cmd_short}"
        animate_hop(state, mood="running", message=msg, color=color, direction=state.last_direction)
    elif event == "ok":
        msg = f"{pet.emoji} {state.name}: nice!  {cmd_short}" + (f"  ({elapsed:.1f}s)" if elapsed else "")
        animate_hop(state, mood="happy", message=msg, color=color, direction=-state.last_direction)
    elif event == "fail":
        msg = f"{pet.emoji} {state.name}: oops, tripped — still with you!  {cmd_short}  [exit {exit_code}]"
        animate_hop(state, mood="error", message=msg, color=color, direction=-state.last_direction)
    else:
        msg = f"{pet.emoji} {state.name} is here."
        animate_hop(state, mood="idle", message=msg, color=color, direction=state.last_direction)
