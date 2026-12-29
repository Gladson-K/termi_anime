from __future__ import annotations

import os
import sys
from functools import lru_cache

COLORS = {
    "reset": "\033[0m",
    "bold": "\033[1m",
    "dim": "\033[2m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "orange": "\033[38;5;208m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "gray": "\033[90m",
    "white": "\033[37m",
}

MOOD_COLOR = {
    "running": "orange",
    "ok": "green",
    "happy": "green",
    "fail": "red",
    "error": "red",
    "idle": "cyan",
    "sleep": "blue",
}

MOOD_LABEL = {
    "running": "running",
    "ok": "ok",
    "happy": "ok",
    "fail": "err",
    "error": "err",
    "idle": "idle",
    "sleep": "sleep",
}


def supports_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def colorize(text: str, color: str, bold: bool = False, enabled: bool | None = None) -> str:
    if enabled is None:
        enabled = supports_color()
    if not enabled:
        return text
    prefix = COLORS.get(color, "")
    if bold:
        prefix = COLORS["bold"] + prefix
    return f"{prefix}{text}{COLORS['reset']}"


def mood_color(mood: str) -> str:
    return MOOD_COLOR.get(mood, "white")


def mood_label(mood: str, exit_code: int = 0) -> str:
    label = MOOD_LABEL.get(mood, mood)
    if mood in ("fail", "error") and exit_code:
        return f"err {exit_code}"
    return label


def color_depth() -> str:
    """"truecolor" or "256". macOS Terminal.app without COLORTERM gets 256 colors."""
    forced = os.environ.get("TERMI_ANIME_COLOR", "").lower()
    if forced in ("truecolor", "256"):
        return forced
    if os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit"):
        return "truecolor"
    if os.environ.get("TERM_PROGRAM") == "Apple_Terminal":
        return "256"
    return "truecolor"


_CUBE = (0, 95, 135, 175, 215, 255)


@lru_cache(maxsize=4096)
def to_256(rgb: tuple[int, int, int]) -> int:
    """Nearest xterm-256 palette index (color cube or gray ramp)."""
    idx = [min(range(6), key=lambda i: abs(_CUBE[i] - v)) for v in rgb]
    cube = tuple(_CUBE[i] for i in idx)
    gray_i = max(0, min(23, round((sum(rgb) / 3 - 8) / 10)))
    gray = (8 + gray_i * 10,) * 3

    def dist(c: tuple[int, ...]) -> int:
        return sum((a - b) ** 2 for a, b in zip(c, rgb))

    if dist(gray) < dist(cube):
        return 232 + gray_i
    return 16 + 36 * idx[0] + 6 * idx[1] + idx[2]


def fg(rgb: tuple[int, int, int], depth: str = "truecolor") -> str:
    if depth == "256":
        return f"\033[38;5;{to_256(rgb)}m"
    return "\033[38;2;{};{};{}m".format(*rgb)


def bg(rgb: tuple[int, int, int], depth: str = "truecolor") -> str:
    if depth == "256":
        return f"\033[48;5;{to_256(rgb)}m"
    return "\033[48;2;{};{};{}m".format(*rgb)
