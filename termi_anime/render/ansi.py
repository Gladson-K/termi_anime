from __future__ import annotations

import os
import sys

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
