"""Pet sounds: synthesized locally, cached as WAV, played in the background.

No audio files are shipped or downloaded. Playback never blocks the prompt and
never raises: without an audio player the terminal bell is used instead.
"""
from __future__ import annotations

import array
import math
import os
import random
import shlex
import shutil
import subprocess
import sys
import wave
from pathlib import Path


from .core.state import STATE_DIR, load_config

RATE = 22050
KINDS = ("ok", "fail")
_CACHE_VERSION = "v1"  # bump when a voice changes

_PLAYERS = (
    ("afplay",),                                  # macOS
    ("pw-play",), ("paplay",), ("aplay", "-q"),   # Linux / WSLg
    ("ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"),
    ("play", "-q"),                               # sox
)

# One syllable: seconds, pitch points (Hz) glided through evenly, harmonic
# levels, noise 0..1, tremolo (Hz, depth), silence afterwards in seconds
_Syl = tuple[float, tuple[float, ...], tuple[float, ...], float, tuple[float, float], float]

_VOICES: dict[str, list[_Syl]] = {
    # me-ooow: rises, then falls
    "cat": [(0.48, (520, 820, 760, 430), (1, .7, .45, .25, .1), .02, (6, .1), 0)],
    # woof woof: short, noisy, falling fast
    "dog": [(0.13, (420, 520, 190), (1, .8, .6, .4, .3), .25, (0, 0), .09),
            (0.16, (400, 480, 160), (1, .8, .6, .4, .3), .25, (0, 0), 0)],
    # whinny with a magic chime at the end
    "unicorn": [(0.36, (1150, 1300, 800, 620), (1, .5, .3), .05, (17, .7), .02),
                (0.07, (1568,), (1, 0, .2), 0, (0, 0), 0),
                (0.07, (2093,), (1, 0, .2), 0, (0, 0), 0),
                (0.20, (2637,), (1, 0, .2), 0, (0, 0), 0)],
    # arf arf arf: hoarse barks
    "seal": [(0.15, (330, 400, 300), (1, .9, .8, .6, .5, .4), .15, (45, .5), .06),
             (0.15, (340, 410, 300), (1, .9, .8, .6, .5, .4), .15, (45, .5), .06),
             (0.20, (330, 390, 250), (1, .9, .8, .6, .5, .4), .15, (45, .5), 0)],
    # SQUAWK-awk: loud, rough, high
    "parrot": [(0.22, (1100, 1750, 1300), (1, .8, .6, .4), .2, (70, .7), .04),
               (0.16, (1500, 1050, 800), (1, .8, .6, .4), .2, (70, .7), 0)],
    # coo-ROO-coo: soft and round with a throaty roll
    "pigeon": [(0.14, (380, 420), (1, .12), .02, (22, .4), .04),
               (0.30, (430, 520, 440), (1, .12), .02, (24, .6), .04),
               (0.18, (410, 360), (1, .12), .02, (22, .4), 0)],
    # tik-tik-tik: tiny high clicks
    "ant": [(0.022, (3100, 2500), (1, .4), .3, (0, 0), .045)] * 5,
    # squeak squeak ... thump
    "rabbit": [(0.07, (1900, 2500), (1, .3), .03, (0, 0), .04),
               (0.08, (2000, 2700), (1, .3), .03, (0, 0), .07),
               (0.12, (150, 70), (1, .4), .1, (0, 0), 0)],
}


def synthesize(species: str, kind: str = "ok") -> array.array:
    """16-bit mono samples. "fail" is the same voice, lower, slower and sagging."""
    voice = _VOICES.get(species, _VOICES["cat"])
    rng = random.Random(f"{species}-{kind}")  # same noise every time
    fail = kind == "fail"
    samples: list[float] = []
    for seconds, pitch, harmonics, noise, (trem_hz, trem_depth), gap in voice:
        n = int(seconds * (1.3 if fail else 1.0) * RATE)
        norm = sum(harmonics) + noise
        phase = 0.0
        for i in range(n):
            t = i / n
            pos = t * (len(pitch) - 1)
            k = min(int(pos), max(0, len(pitch) - 2))
            nxt = pitch[min(k + 1, len(pitch) - 1)]
            hz = pitch[k] + (nxt - pitch[k]) * (pos - k)
            if fail:
                hz *= 0.72 - 0.17 * t
            phase += 2 * math.pi * hz / RATE
            v = sum(a * math.sin(phase * (h + 1)) for h, a in enumerate(harmonics) if a)
            v += noise * rng.uniform(-1, 1)
            envelope = min(1.0, t / 0.08, (1 - t) / 0.35)
            if trem_hz:
                envelope *= 1 - trem_depth * (0.5 + 0.5 * math.sin(2 * math.pi * trem_hz * i / RATE))
            samples.append(v / norm * envelope)
        samples.extend([0.0] * int(gap * RATE))
    peak = max(map(abs, samples)) or 1.0
    return array.array("h", (int(s / peak * 26000) for s in samples))


def _setting(value: object, default: bool) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or value == "":
        return default
    return str(value).lower() not in ("0", "off", "false", "no")


def enabled() -> bool:
    env = os.environ.get("TERMI_ANIME_SOUND")
    if env:
        return _setting(env, True)
    return _setting(load_config().get("sound"), True)


def volume() -> int:
    try:
        return max(0, min(100, int(load_config().get("volume", 50))))
    except (TypeError, ValueError):
        return 50


def sound_file(species: str, kind: str = "ok") -> Path:
    """Path of the cached WAV, creating it on first use."""
    species = species if species in _VOICES else "cat"
    vol = volume()
    path = STATE_DIR / "sounds" / _CACHE_VERSION / f"{species}-{kind}-{vol}.wav"
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = array.array("h", (s * vol // 100 for s in synthesize(species, kind)))
    if sys.byteorder == "big":
        pcm.byteswap()
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    tmp.replace(path)
    return path


def player_command() -> list[str] | None:
    """Command that plays a WAV given as its last argument, or None."""
    custom = os.environ.get("TERMI_ANIME_PLAYER")
    if custom:
        return shlex.split(custom, posix=os.name != "nt")
    if os.name == "nt":
        return [sys.executable, "-c",
                "import sys, winsound; winsound.PlaySound(sys.argv[1], winsound.SND_FILENAME)"]
    for player in _PLAYERS:
        found = shutil.which(player[0])
        if found:
            return [found, *player[1:]]
    return None


def play(species: str, kind: str = "ok", wait: bool = False) -> str:
    """Play a pet sound. Returns "off", "bell", "failed" or the player's name."""
    try:
        if not enabled() or volume() == 0:
            return "off"
        command = player_command()
        if command is None:
            if sys.stdout.isatty():
                sys.stdout.write("\a")
                sys.stdout.flush()
            return "bell"
        options: dict = {"start_new_session": True}
        if os.name == "nt":
            options = {"creationflags": subprocess.CREATE_NO_WINDOW}
        proc = subprocess.Popen(
            [*command, str(sound_file(species, kind))],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            **options,
        )
        if wait and proc.wait(timeout=15) != 0:
            return "failed"
        return "winsound" if os.name == "nt" and len(command) == 3 else Path(command[0]).name
    except Exception:
        return "failed"  # a sound must never break the user's shell


