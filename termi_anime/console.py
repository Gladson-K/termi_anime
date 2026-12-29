"""Terminal differences between Windows consoles and Unix ttys live here."""
from __future__ import annotations

import os
import sys
import unicodedata

IS_WINDOWS = os.name == "nt"

_UNIX_KEYS = {"[C": "next", "OC": "next", "[D": "prev", "OD": "prev"}
_WINDOWS_KEYS = {"M": "next", "K": "prev"}


def prepare_stdout() -> None:
    """UTF-8 output everywhere, plus ANSI escape support on Windows consoles."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    enable_vt()


def enable_vt() -> None:
    if not IS_WINDOWS:
        return
    import ctypes
    import msvcrt

    try:
        handle = ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdout.fileno()))
    except (OSError, ValueError):
        return
    mode = ctypes.c_uint32()
    kernel32 = ctypes.windll.kernel32
    if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        kernel32.SetConsoleMode(handle, mode.value | 0x0004)  # VIRTUAL_TERMINAL_PROCESSING


def open_terminal():
    """The controlling terminal, even while stdout is captured by a shell hook."""
    if IS_WINDOWS:
        return open("CONOUT$", "w", encoding="utf-8", errors="replace")
    return open("/dev/tty", "w", encoding="utf-8", errors="replace")


def terminal_size() -> tuple[int, int]:
    """(columns, rows) of the terminal sys.stdout currently writes to."""
    try:
        size = os.get_terminal_size(sys.stdout.fileno())
        if size.columns > 0 and size.lines > 0:
            return size.columns, size.lines
    except (OSError, ValueError, AttributeError):
        pass
    return 80, 24


def text_width(text: str) -> int:
    width = 0
    for ch in text:
        if unicodedata.combining(ch) or ch == "\ufe0f":
            continue
        width += 2 if unicodedata.east_asian_width(ch) in "WF" else 1
    return width


def fit(text: str, width: int) -> str:
    """Drop control characters, then cut or pad to exactly ``width`` cells."""
    out, used = [], 0
    for ch in text:
        if unicodedata.category(ch) == "Cc":
            ch = " "
        w = text_width(ch)
        if used + w > width:
            break
        out.append(ch)
        used += w
    return "".join(out) + " " * (width - used)


class Keyboard:
    """Non-blocking single key reads. Arrow keys are returned as next/prev."""

    def __enter__(self) -> "Keyboard":
        self._saved = None
        self._active = sys.stdin.isatty()
        if self._active and not IS_WINDOWS:
            import termios
            import tty

            fd = sys.stdin.fileno()
            self._saved = termios.tcgetattr(fd)
            tty.setcbreak(fd)
        return self

    def __exit__(self, *exc) -> None:
        if self._saved is not None:
            import termios

            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self._saved)

    def read(self) -> str | None:
        if not self._active:
            return None
        if IS_WINDOWS:
            import msvcrt

            if not msvcrt.kbhit():
                return None
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                return _WINDOWS_KEYS.get(msvcrt.getwch())
            return ch
        ch = self._byte()
        if ch == "\x1b":
            return _UNIX_KEYS.get((self._byte() or "") + (self._byte() or ""))
        return ch

    @staticmethod
    def _byte() -> str | None:
        import select

        fd = sys.stdin.fileno()
        if not select.select([fd], [], [], 0)[0]:
            return None
        return os.read(fd, 1).decode(errors="ignore") or None
