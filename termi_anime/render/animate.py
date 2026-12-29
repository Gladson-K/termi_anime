from __future__ import annotations

import sys
import time

from ..console import fit, terminal_size
from ..core.pets import get_pet
from ..core.state import PetState
from .ansi import colorize
from .sprites import CANVAS_H, sprite_lines, sprite_width

# Natural locomotion sequences: (pose, progress 0..1, vertical lift in rows)
# Unicorn, parrot and pigeon fly (wings + ascent at the end).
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
    "parrot": [
        ("walk1", 0.00, 0),
        ("walk2", 0.12, 0),
        ("fly1", 0.24, 1),
        ("fly2", 0.38, 2),
        ("fly1", 0.52, 3),
        ("fly2", 0.66, 2),
        ("fly1", 0.80, 1),
        ("happy", 1.00, 0),
    ],
    "pigeon": [
        ("walk1", 0.00, 0),
        ("walk2", 0.14, 0),
        ("walk1", 0.28, 0),
        ("fly1", 0.42, 1),
        ("fly2", 0.56, 2),
        ("fly1", 0.70, 2),
        ("fly2", 0.86, 1),
        ("happy", 1.00, 0),
    ],
    "ant": [
        ("walk1", 0.00, 0),
        ("walk2", 0.12, 0),
        ("run1", 0.25, 0),
        ("run2", 0.38, 0),
        ("run1", 0.50, 0),
        ("run2", 0.62, 0),
        ("run1", 0.75, 0),
        ("run2", 0.88, 0),
        ("happy", 1.00, 0),
    ],
    "rabbit": [
        ("run2", 0.00, 0),
        ("leap", 0.14, 1),
        ("run2", 0.30, 0),
        ("leap", 0.44, 2),
        ("run2", 0.62, 0),
        ("leap", 0.76, 2),
        ("happy", 1.00, 0),
    ],
}

# What each pet does at full speed, for captions
ACTION: dict[str, str] = {
    "unicorn": "flying!", "seal": "sliding!", "parrot": "flying!", "pigeon": "flapping!",
    "ant": "marching!", "rabbit": "hopping!", "cat": "leaping!", "dog": "jumping!",
}

DURATION: dict[str, float] = {
    "unicorn": 0.75,
    "cat": 0.62,
    "dog": 0.58,
    "seal": 0.38,  # seal moves fast and faster
    "parrot": 0.66,
    "pigeon": 0.70,
    "ant": 0.60,
    "rabbit": 0.52,
}


def sequence_for(species: str, mood: str = "happy") -> list[tuple[str, float, int]]:
    seq = list(SEQUENCES.get(species, SEQUENCES["cat"]))
    if mood == "error":
        seq[-1] = ("error", seq[-1][1], 0)
    return seq


def pose_at(seq: list[tuple[str, float, int]], t: float) -> tuple[str, int]:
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
    """Play the pet's locomotion in the current terminal, with a caption below.

    With ``keep_visible`` the pet stays above the prompt; otherwise the area is
    erased so the command's own output starts right where the pet was.
    Only uses relative cursor movement (WSL / tmux / Terminal.app / conhost safe).
    """
    pet = get_pet(state.species)
    state.last_direction = 1 if direction >= 0 else -1
    text = (message or mood).strip()
    if not sys.stdout.isatty():
        print(colorize(f"{pet.emoji} {state.name}: {text}", "white", bold=True, enabled=color))
        return

    columns, rows = terminal_size()
    cols = columns - 1  # never touch the last column: it would wrap
    caption = fit(text, cols).rstrip()
    headroom = 0 if keep_visible else 1  # spare row for jumps while moving
    n = CANVAS_H // 2 + headroom + 1
    width = sprite_width(state.species)
    if cols < width or rows < n + 2:
        if keep_visible:
            print(colorize(caption, "gray", enabled=color))  # too small for pixel art
        return

    seq = sequence_for(state.species, mood)
    total = duration if duration is not None else DURATION.get(state.species, 0.55)
    steps = max(9, int(total / 0.04))
    max_x = cols - width
    flip = direction < 0
    up = f"\033[{n - 1}A"

    def emit(pose: str, x: int, lift: int) -> None:
        art = sprite_lines(state.species, pose, color=color, flip=flip)
        if headroom:
            art = art + [""] if lift else [""] + art
        lines = [" " * x + line if line else "" for line in art]
        lines.append(colorize(caption, "gray", enabled=color))
        sys.stdout.write(up + "\n".join("\r\033[2K" + line for line in lines))
        sys.stdout.flush()

    sys.stdout.write("\033[?25l" + "\n" * (n - 1))
    try:
        for i in range(steps):
            t = i / (steps - 1)
            ease = t * t * (3 - 2 * t)
            x = int(max_x * ease)
            pose, lift = pose_at(seq, t)
            emit(pose, max_x - x if flip else x, lift)
            time.sleep(max(0.015, total / steps))
    finally:
        if keep_visible:
            sys.stdout.write("\r\n")
        else:
            sys.stdout.write(up + "\r\033[J")
        sys.stdout.write("\033[?25h")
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
    who = f"{pet.emoji} {state.name}"
    cmd_short = " ".join((command or "").split())
    if len(cmd_short) > 34:
        cmd_short = cmd_short[:31] + "..."
    if event == "start":
        animate_hop(state, mood="running", message=f"{who}: {ACTION[pet.name]}  {cmd_short}",
                    color=color, direction=state.last_direction, keep_visible=False)
    elif event == "ok":
        msg = f"{who}: nice!  {cmd_short}" + (f"  ({elapsed:.1f}s)" if elapsed else "")
        animate_hop(state, mood="happy", message=msg, color=color, direction=-state.last_direction)
    elif event == "fail":
        msg = f"{who}: oops, tripped — still with you!  {cmd_short}  [exit {exit_code}]"
        animate_hop(state, mood="error", message=msg, color=color, direction=-state.last_direction)
    else:
        animate_hop(state, mood="idle", message=f"{who} is here.", color=color, direction=state.last_direction)
