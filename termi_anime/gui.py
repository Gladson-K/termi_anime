"""Full-screen terminal GUI: a pixel-art scene with the active pet.

The scene is a framebuffer of square pixels (two per character cell). Pets are
drawn at 1x-3x depending on the window, and only changed rows are redrawn.
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

from . import __version__, sound
from .console import Keyboard, fit, terminal_size
from .core.pets import get_pet, list_pets
from .core.state import PetState, load_state, save_state, xp_for_next
from .render.animate import ACTION, DURATION, pose_at, sequence_for
from .render.ansi import bg, color_depth, colorize, fg, mood_color
from .render.sprites import CANVAS_H, half_block, palette, pixels, sprite_width
from .transport.socket_bus import EventServer

RGB = tuple[int, int, int]
HEADER_ROWS, FOOTER_ROWS = 4, 2
MIN_COLS, MIN_ROWS = 32, HEADER_ROWS + FOOTER_ROWS + CANVAS_H // 2 + 2
SPEED = {"seal": 2.0, "ant": 1.5, "rabbit": 1.5}

# sky bands (top to horizon), hills, ground surface, ground, speckle
_MEADOW = (((72, 132, 214), (104, 164, 232), (146, 198, 244), (196, 228, 250)),
           (104, 168, 116), (112, 196, 84), (84, 152, 70), (66, 128, 60))
THEMES: dict[str, tuple] = {
    "cat": (((52, 40, 92), (106, 62, 122), (186, 96, 126), (246, 160, 118)),
            (92, 62, 104), (120, 156, 86), (86, 118, 70), (70, 98, 60)),
    "dog": _MEADOW,
    "unicorn": (((56, 40, 116), (104, 70, 164), (164, 108, 200), (232, 164, 214)),
                (124, 88, 172), (150, 206, 190), (108, 160, 164), (90, 138, 148)),
    "seal": (((20, 44, 92), (34, 80, 134), (62, 130, 174), (134, 194, 214)),
             (190, 218, 234), (236, 246, 252), (178, 212, 232), (150, 190, 218)),
    "parrot": (((30, 120, 160), (56, 158, 178), (110, 196, 188), (190, 230, 200)),
               (36, 116, 84), (90, 180, 74), (58, 132, 62), (44, 106, 54)),
    "pigeon": (((70, 98, 136), (106, 138, 172), (152, 180, 204), (206, 218, 224)),
               (112, 118, 136), (176, 172, 168), (138, 134, 134), (118, 114, 118)),
    "ant": (((96, 172, 222), (138, 200, 232), (182, 222, 236), (232, 238, 214)),
            (150, 182, 96), (126, 186, 72), (142, 100, 62), (116, 78, 48)),
    "rabbit": (((104, 146, 220), (146, 184, 236), (194, 214, 244), (250, 224, 222)),
               (140, 190, 128), (134, 206, 104), (104, 168, 84), (84, 142, 72)),
}


def pet_scale(cols: int, scene_rows: int) -> int:
    height = scene_rows * 2
    for scale in (3, 2):
        if height >= CANVAS_H * scale + 8 and cols >= 28 * scale * 2:
            return scale
    return 1


def background(species: str, cols: int, height: int) -> tuple[list[list[RGB]], int]:
    """Static scenery and the y pixel of the ground surface."""
    sky, hill, grass, ground, speck = THEMES.get(species, _MEADOW)
    rng = random.Random(species)
    horizon = height - max(4, height // 7)
    px = [[sky[min(len(sky) - 1, y * len(sky) // horizon)]] * cols for y in range(horizon)]
    px += [[grass if y < 1 else ground] * cols for y in range(height - horizon)]

    def disc(cx: int, cy: int, r: float, c: RGB) -> None:
        for y in range(max(0, int(cy - r)), min(horizon, int(cy + r) + 1)):
            for x in range(max(0, int(cx - r)), min(cols, int(cx + r) + 1)):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    px[y][x] = c

    night = sum(sky[0]) < 240
    disc(cols * 5 // 6, height // 6 + 2, 3.4, (255, 244, 200) if night else (255, 226, 110))
    if night:
        for _ in range(cols // 4):
            px[rng.randrange(max(1, horizon // 2))][rng.randrange(cols)] = (240, 236, 255)
    else:
        for i in range(max(2, cols // 40)):
            cx, cy = rng.randrange(cols), rng.randrange(3, max(4, horizon // 3))
            for dx, r in ((-4, 1.5), (0, 2.5), (4, 1.8)):
                disc(cx + dx, cy, r, (246, 250, 255))
    for x in range(cols):
        if species == "pigeon":  # skyline
            block = random.Random(x // 7)
            top = block.randrange(3, max(4, horizon // 3)) if x % 7 != 6 else 0
        else:
            top = int(horizon / 8 * (1.4 + math.sin(x / 11) + 0.5 * math.sin(x / 5 + 2)))
        for y in range(max(0, horizon - top), horizon):
            lit = species == "pigeon" and (horizon - y) % 3 == 2 and x % 7 in (1, 4)
            px[y][x] = (250, 220, 130) if lit else hill
        if species not in ("seal", "pigeon") and rng.random() < 0.18:
            px[horizon - 1][x] = grass
    for y in range(horizon + 1, height):
        for x in range(cols):
            if rng.random() < 0.08:
                px[y][x] = speck
    return px, horizon


def draw_pet(px: list[list[RGB]], species: str, pose: str, x: int, foot: int, scale: int, flip: bool) -> None:
    """Draw the pet with its lowest pixel row just above ``foot``."""
    pal = palette(species)
    grid = pixels(species, pose, flip)
    top = foot - len(grid) * scale
    for gy, row in enumerate(grid):
        for sy in range(scale):
            y = top + gy * scale + sy
            if not 0 <= y < len(px):
                continue
            line = px[y]
            for gx, ch in enumerate(row):
                if ch == ".":
                    continue
                start = x + gx * scale
                for cx in range(max(0, start), min(len(line), start + scale)):
                    line[cx] = pal[ch]


def to_lines(px: list[list[RGB]], depth: str) -> list[str]:
    out = []
    for y in range(0, len(px) - 1, 2):
        cells: list[str] = []
        last = None
        for t, b in zip(px[y], px[y + 1]):
            ch, f, k = half_block(t, b)
            if (f, k) != last:
                cells.append(fg(f, depth) + (bg(k, depth) if k else "\033[49m"))
                last = (f, k)
            cells.append(ch)
        out.append("".join(cells) + "\033[0m")
    return out


def to_mono(species: str, pose: str, x: int, cols: int, rows: int, flip: bool) -> list[str]:
    """NO_COLOR scene: just the pet's silhouette on a ground line."""
    from .render.sprites import sprite_lines

    art = [fit(" " * x + line, cols) for line in sprite_lines(species, pose, color=False, flip=flip)]
    return [" " * cols] * (rows - len(art) - 1) + art + ["_" * cols]


class Scene:
    """Pet position, mood and running animation. No terminal I/O in here."""

    def __init__(self, state: PetState, speed: float = 1.0) -> None:
        self.state = state
        self.speed = max(0.2, speed)
        self.mood = "idle"
        self.message = ""
        self.x = 2.0
        self.direction = 1
        self.tick = 0
        self.seq: list[tuple[str, float, int]] | None = None
        self.seq_mood = "happy"
        self.seq_start = self.seq_x = 0.0
        self._bg_key: tuple | None = None
        self._bg: tuple[list[list[RGB]], int] | None = None

    def play(self, mood: str) -> None:
        self.mood = self.seq_mood = mood
        self.seq = sequence_for(self.state.species, mood)
        self.seq_start = time.monotonic()
        self.seq_x = self.x

    def switch(self, species: str) -> None:
        self.state.species = species
        self.state.name = species.capitalize()
        self.message = f"{get_pet(species).emoji} {self.state.name} is here!"
        self.play("happy")

    def react(self, event: dict) -> None:
        """A shell hook ran a command; the hook already saved the new state."""
        kind = event.get("event")
        pet = get_pet(self.state.species)
        command = str(event.get("command", ""))[:40]
        if kind == "start":
            self.message = f"{pet.emoji} {ACTION[pet.name]}   $ {command}"
        elif kind == "ok":
            phrase = random.choice(pet.catchphrases["happy"])
            self.message = f"{pet.emoji} {phrase}   (exit 0)   $ {command}"
        elif kind == "fail":
            self.message = f"{pet.emoji} {pet.label} tripped, but is okay!  [exit {event.get('exit_code', 1)}]  $ {command}"
        else:
            return
        self.play({"start": "running", "ok": "happy", "fail": "error"}[kind])

    def step(self, max_x: int) -> tuple[str, int]:
        """Advance one frame; returns (pose, lift)."""
        self.tick += 1
        species = self.state.species
        if self.seq:
            t = (time.monotonic() - self.seq_start) * self.speed / (DURATION.get(species, 0.6) * 2)
            if t < 1:
                target = max_x if self.direction > 0 else 0
                self.x = self.seq_x + (target - self.seq_x) * t
                return pose_at(self.seq, t)
            self.seq = None
            self.mood = "error" if self.seq_mood == "error" else "happy"
            self.tick = 0
        if self.mood in ("sleep", "error", "happy"):
            if self.mood != "sleep" and self.tick > 50:  # rest a moment, then wander on
                self.mood = "idle"
            return self.mood, 0
        self.x += self.direction * SPEED.get(species, 1.0) * self.speed
        if self.x >= max_x:
            self.direction = -1
        elif self.x <= 0:
            self.direction = 1
        return ("walk1" if self.tick % 8 < 4 else "walk2"), 0

    def render(self, cols: int, rows: int, color: bool, depth: str) -> list[str]:
        """All terminal rows of the next frame."""
        if cols < MIN_COLS or rows < MIN_ROWS:
            note = fit(f"Please enlarge the terminal to {MIN_COLS}x{MIN_ROWS} (q quits)", cols)
            return [note] + [" " * cols] * (rows - 1)
        species = self.state.species
        scene_rows = rows - HEADER_ROWS - FOOTER_ROWS
        scale = pet_scale(cols, scene_rows) if color else 1
        max_x = cols - sprite_width(species) * scale
        self.x = max(0.0, min(self.x, float(max_x)))
        pose, lift = self.step(max_x)
        x = int(max(0, min(self.x, max_x)))
        flip = self.direction < 0
        if color:
            key = (species, cols, scene_rows)
            if self._bg_key != key:
                self._bg_key, self._bg = key, background(species, cols, scene_rows * 2)
            base, horizon = self._bg
            px = [row[:] for row in base]
            height = 5 if pose.startswith("fly") else 2
            foot = horizon + 2 - lift * height * scale
            if lift and species == "unicorn":
                for i in range(6):
                    sx = x + random.randrange(sprite_width(species) * scale)
                    sy = foot - random.randrange(CANVAS_H * scale)
                    if 0 <= sy < horizon and sx < cols:
                        px[sy][sx] = (255, 240, 140)
            draw_pet(px, species, pose, x, foot, scale, flip)
            scene = to_lines(px, depth)
        else:
            scene = to_mono(species, pose, x, cols, scene_rows, flip)
        return self._header(cols, color) + scene + self._footer(cols, color)

    def _header(self, cols: int, color: bool) -> list[str]:
        s = self.state
        pet = get_pet(s.species)
        title = f" {pet.emoji} termi-anime {__version__}  {s.name} the {pet.label}  Lv{s.level}  streak {s.streak}"
        wide = cols >= 72
        tabs, used = [], 0
        for i, name in enumerate(list_pets(), 1):
            tab = f" {i} {name.capitalize()} " if wide else (f"[{i}]" if name == s.species else f" {i} ")
            if used + len(tab) > cols:
                break
            used += len(tab)
            if color:
                tab = f"\033[1;30;46m{tab}\033[0m" if name == s.species else f"\033[90m{tab}\033[0m"
            elif wide and name == s.species:
                tab = f"[{tab[1:-1]}]"
            tabs.append(tab)

        bar_w = 6 if cols >= 80 else 3
        stats, used = [], 0
        for label, value, tint in (("joy", s.happiness, "magenta"), ("energy", s.energy, "yellow"),
                                   ("food", 100 - s.hunger, "green"),
                                   ("xp", 100 * s.xp // xp_for_next(s.level), "cyan")):
            full = round(value * bar_w / 100)
            plain = f" {label} " + "█" * full + "░" * (bar_w - full)
            if used + len(plain) > cols:
                break
            used += len(plain)
            stats.append(colorize(plain, tint, enabled=color))
        return [
            colorize(fit(title, cols), "cyan", bold=True, enabled=color),
            "".join(tabs) + "\033[K",
            "".join(stats) + "\033[K",
            colorize(fit(" " + self.message, cols), mood_color(self.mood), bold=True, enabled=color),
        ]

    def _footer(self, cols: int, color: bool) -> list[str]:
        muted = "off" if not sound.enabled() else "on"
        last = f" mood: {self.mood}   last: {self.state.last_command or '-'}"
        keys = f" 1-8/arrows pet  r run  f feed  p pet  s sleep  m sound:{muted}  q quit"
        return [colorize(fit(line, cols), "gray", enabled=color) for line in (last, keys)]


def handle_key(scene: Scene, key: str) -> bool:
    """Apply a key press. Returns False when the GUI should close."""
    state = scene.state
    pet = get_pet(state.species)
    pets = list_pets()
    key = key.lower() if len(key) == 1 else key
    if key in ("q", "\x03"):
        return False
    numbers = [str(i) for i in range(1, len(pets) + 1)]
    if key in ("next", "prev") or key in numbers:
        if key in numbers:
            species = pets[numbers.index(key)]
        else:
            species = pets[(pets.index(state.species) + (1 if key == "next" else -1)) % len(pets)]
        scene.switch(species)
        sound.play(species, "ok")
    elif key == "r":
        scene.play("running")
        scene.message = f"{pet.emoji} {ACTION[pet.name]}"
        sound.play(state.species, "ok")
    elif key == "f":
        state.hunger -= 10
        state.happiness += 5
        scene.message = f"{pet.emoji} nom nom! snacks for {state.name}."
        scene.play("happy")
    elif key == "p":
        state.happiness += 8
        scene.message = f"{pet.emoji} {random.choice(pet.catchphrases['happy'])}"
        scene.play("happy")
        sound.play(state.species, "ok")
    elif key == "s":
        scene.seq, scene.mood = None, "sleep"
        scene.message = f"{pet.emoji} zzz..."
    elif key == "m":
        on = not sound.enabled()
        os.environ["TERMI_ANIME_SOUND"] = "1" if on else "0"  # this GUI only
        scene.message = f"{pet.emoji} sound {'on' if on else 'off'}"
        sound.play(state.species, "ok")
    else:
        return True
    save_state(state)
    return True


def run_gui(replay_on_start: bool = True, speed: float = 1.0) -> int:
    if not sys.stdout.isatty():
        print("termi-anime gui needs an interactive terminal", file=sys.stderr)
        return 2
    color = not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb"
    depth = color_depth()
    scene = Scene(load_state(), speed)
    scene.message = f"{get_pet(scene.state.species).emoji} {scene.state.name} says hi!"
    if replay_on_start:
        scene.play("happy")
    server: EventServer | None = EventServer()
    try:
        server.start()
    except OSError:
        server = None  # the GUI still works without live shell events

    shown: list[str] = []
    size = (0, 0)
    with Keyboard() as keyboard:
        sys.stdout.write("\033[?1049h\033[?25l\033[2J")
        try:
            sound.play(scene.state.species, "ok")
            running = True
            while running:
                began = time.monotonic()
                event = server.recv() if server else None
                if event and event.get("type") == "react":
                    scene.state = load_state()
                    scene.react(event)
                while (key := keyboard.read()) is not None:
                    running = running and handle_key(scene, key)
                new_size = terminal_size()
                if new_size != size:
                    size, shown = new_size, []
                    sys.stdout.write("\033[0m\033[2J")
                frame = scene.render(*size, color=color, depth=depth)
                out = [f"\033[{i + 1};1H{line}" for i, line in enumerate(frame)
                       if i >= len(shown) or shown[i] != line]
                sys.stdout.write("".join(out))
                sys.stdout.flush()
                shown = frame
                time.sleep(max(0.005, 0.05 - (time.monotonic() - began)))
        except KeyboardInterrupt:
            pass
        finally:
            sys.stdout.write("\033[0m\033[?25h\033[?1049l")
            sys.stdout.flush()
            if server:
                server.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(run_gui())
