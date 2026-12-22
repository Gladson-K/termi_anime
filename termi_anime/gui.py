"""Full-screen terminal GUI for termi-anime pets.

Renders colorful half-block pixel art with natural locomotion:
  cat/dog: walk -> run -> leap/jump
  seal: waddle -> fast slide
  unicorn: walk -> gallop -> FLY (wings + ascent)
"""
from __future__ import annotations

import os
import random
import select
import shutil
import signal
import sys
import termios
import time
import tty

from .core.pets import get_pet, list_pets
from .core.state import PetState, apply_reaction, save_state
from .render.ansi import colorize, mood_color
from .render.animate import DURATION, sequence_for
from .render.sprites import SPRITES, sprite_lines
from .transport.socket_bus import EventServer, send_event


def _size() -> tuple[int, int]:
    s = shutil.get_terminal_size((80, 24))
    return s.columns, s.lines


def _hide() -> None:
    sys.stdout.write("\033[?1049h\033[?25l\033[2J")  # alternate screen, hide cursor, clear
    sys.stdout.flush()


def _show() -> None:
    sys.stdout.write("\033[?25h\033[?1049l")  # restore cursor + main screen
    sys.stdout.flush()


def _at(row: int, col: int, text: str) -> None:
    sys.stdout.write(f"\033[{row};{col + 1}H" + text)


def _read_key(fd: int) -> str | None:
    r, _, _ = select.select([fd], [], [], 0)
    if not r:
        return None
    try:
        return os.read(fd, 1).decode(errors="ignore")
    except Exception:
        return None


def _read_events(srv: EventServer | None) -> dict | None:
    if not srv:
        return None
    try:
        return srv.recv()
    except Exception:
        return None


def run_gui(replay_on_start: bool = True, speed: float = 1.0) -> int:
    from .core.state import load_state

    state = load_state()
    color = not os.environ.get("NO_COLOR") and sys.stdout.isatty()
    srv: EventServer | None = None
    try:
        srv = EventServer()
        srv.start()
    except Exception:
        srv = None

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd) if os.isatty(fd) else None
    if old:
        tty.setcbreak(fd)
    _hide()

    tick = 0
    x = 2
    direction = 1
    mood = "idle"
    message = f"{get_pet(state.species).emoji} {state.name} is roaming. Press r for a run, 1-4 to switch pet."
    # active sequence playback: list of (pose, progress, lift)
    seq: list[tuple[str, float, int]] | None = sequence_for(state.species, "happy") if replay_on_start else None
    seq_start = time.time()
    seq_duration = DURATION.get(state.species, 0.6) / max(0.2, speed)
    seq_mood = "happy"

    def trigger(event: str, command: str = "", exit_code: int = 0, elapsed: float = 0.0) -> None:
        nonlocal seq, seq_start, seq_duration, seq_mood, mood, message
        apply_reaction(state, event=event, exit_code=exit_code, command=command, elapsed=elapsed)
        save_state(state)
        mood = {"start": "running", "ok": "happy", "fail": "error"}.get(event, "idle")
        seq_mood = mood
        seq = sequence_for(state.species, seq_mood)
        seq_start = time.time()
        seq_duration = DURATION.get(state.species, 0.6) / max(0.2, speed)
        pet = get_pet(state.species)
        if event == "start":
            destination = "FLYING ✨" if state.species == "unicorn" else ("SLIDING!" if state.species == "seal" else "LEAPING!")
            message = f"{pet.emoji} walk -> run -> {destination}   $ {command[:40]}"
        elif event == "ok":
            phrase = random.choice(pet.catchphrases.get("happy", ["nice!"]))
            message = f"{pet.emoji} {phrase}   (exit 0, {elapsed:.1f}s)"
        elif event == "fail":
            message = f"{pet.emoji} {pet.name} tripped, but is okay!  [exit {exit_code}]  '{command[:36]}'"

    try:
        while True:
            cols, lines = _size()
            ground_y = max(6, lines - 4)
            top_y = 3

            ev = _read_events(srv)
            if ev and ev.get("type") == "react":
                trigger(ev.get("event", "idle"), ev.get("command", ""), int(ev.get("exit_code", 0)), float(ev.get("elapsed", 0)))

            key = _read_key(fd) if old else None
            if key:
                if key in ("q", "Q", "\x03"):
                    break
                if key in ("1", "2", "3", "4"):
                    pets = list_pets()
                    state.species = pets[int(key) - 1]
                    state.name = state.species.capitalize()
                    state.mood = "happy"
                    save_state(state)
                    seq = sequence_for(state.species, "happy")
                    seq_start = time.time()
                    seq_duration = DURATION.get(state.species, 0.6)
                    seq_mood = "happy"
                    mood = "happy"
                    message = f"{get_pet(state.species).emoji} switched to {state.species}!"
                if key in ("r", "R"):
                    seq = sequence_for(state.species, "happy")
                    seq_start = time.time()
                    seq_duration = DURATION.get(state.species, 0.6)
                    seq_mood = "happy"
                    mood = "running"
                if key in ("f", "F"):
                    state.hunger = max(0, state.hunger - 10)
                    state.happiness = min(100, state.happiness + 5)
                    save_state(state)
                    message = f"{get_pet(state.species).emoji} nom nom! snacks for {state.name}."
                if key in ("p", "P"):
                    state.happiness = min(100, state.happiness + 8)
                    save_state(state)
                    message = random.choice(get_pet(state.species).catchphrases.get("happy", ["<3"]))
                if key in ("s", "S"):
                    mood = "sleep"
                    seq = None
                    message = f"{get_pet(state.species).emoji} zzz..."

            # choose pose + position
            lift = 0
            if seq:
                t = (time.time() - seq_start) / seq_duration
                if t >= 1.0:
                    seq = None
                    mood = "happy" if seq_mood != "error" else "error"
                else:
                    pose, _, lift = seq[0]
                    for sp, prog, lf in seq:
                        if t >= prog:
                            pose, lift = sp, lf
                    x = int((cols - 20) * min(1.0, t))
                    mood = seq_mood
            else:
                tick += 1
                x += direction * (2 if state.species == "seal" else 1)
                max_x = max(2, cols - 20)
                if x >= max_x:
                    x, direction = max_x, -1
                if x <= 2:
                    x, direction = 2, 1
                pose = "walk1" if tick % 4 < 2 else "walk2"
                if mood == "error":
                    pose = "error"
                elif mood == "happy":
                    pose = "happy"
                elif mood == "sleep":
                    pose = "sleep"

            grid = SPRITES.get(state.species, SPRITES["cat"])
            lines_art = sprite_lines(state.species, pose, color=color)
            art_h = len(lines_art)
            art_w = max(len(r) for r in grid)
            x = max(0, min(x, cols - art_w - 1))
            y = max(top_y, ground_y - art_h - lift)

            # clear scene area
            scene_h = ground_y - top_y + 1
            blank = " " * cols
            for r in range(top_y, ground_y + 1):
                _at(r, 0, blank)

            # subtle sky sparkles for unicorn flying
            if state.species == "unicorn" and lift > 0:
                for k in range(3):
                    sx = min(cols - 1, max(0, x - 3 + k * 6))
                    _at(max(top_y, y - 1), sx, colorize("✦", "yellow", enabled=color))

            # ground
            g = {
                "unicorn": "* ~ * ~ * ~ * ~ * ~ * ~ * ~ * ~ * ~ * ~ * ~ *",
                "cat": "_ . ~ _ . ~ _ . ~ _ . ~ _ . ~ _ . ~ _ . ~ _ . ~",
                "dog": "_ - ^ _ - ^ _ - ^ _ - ^ _ - ^ _ - ^ _ - ^ _ - ^",
                "seal": "~ - . _ ~ - . _ ~ - . _ ~ - . _ ~ - . _ ~ - . _",
            }.get(state.species, "_" * cols)
            _at(ground_y, 0, colorize((g * (cols // len(g) + 2))[:cols], "blue" if state.species == "seal" else "gray", enabled=color))

            # draw sprite at (x, y)
            mc = mood_color(mood)
            for i, line in enumerate(lines_art):
                _at(y + i, x, line)

            # HUD
            pet = get_pet(state.species)
            title = f" {pet.emoji} termi-anime GUI  |  [1] cat  [2] dog  [3] unicorn  [4] seal  |  q quit "
            _at(0, 0, colorize(title[:cols].ljust(cols), "cyan", bold=True, enabled=color))
            hud = (f" {state.name} the {pet.label}  ·  Lv{state.level}  XP {state.xp}  "
                   f"streak {state.streak}  ·  mood: {mood}  ·  last: {state.last_command[:24]}")
            _at(1, 0, colorize(hud[:cols].ljust(cols), mc, bold=True, enabled=color))
            _at(2, 0, colorize(("─" * cols), "gray", enabled=color))

            # message + controls
            _at(lines - 2, 0, colorize(message[:cols].ljust(cols), mc, bold=True, enabled=color))
            ctrl = " keys: r replay run/fly · 1-4 switch pet · f feed · p pet · s sleep · q quit"
            _at(lines - 1, 0, colorize(ctrl[:cols].ljust(cols), "gray", enabled=color))
            sys.stdout.flush()
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        if old:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        _show()
        if srv:
            srv.close()
        save_state(state)
    return 0


if __name__ == "__main__":
    raise SystemExit(run_gui())
