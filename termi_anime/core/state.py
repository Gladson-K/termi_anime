from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .pets import DEFAULT_PET, list_pets

STATE_DIR = Path(os.environ.get("TERMI_ANIME_HOME", Path.home() / ".config" / "termi-anime"))
STATE_FILE = STATE_DIR / "state.json"
CONFIG_FILE = STATE_DIR / "config.json"


def _now() -> float:
    return time.time()


@dataclass
class PetState:
    name: str = "Nyx"
    species: str = DEFAULT_PET
    mood: str = "idle"
    level: int = 1
    xp: int = 0
    hunger: int = 20  # 0=full, 100=starving
    energy: int = 80  # 0=empty, 100=full
    happiness: int = 70  # 0=sad, 100=happy
    streak: int = 0
    last_direction: int = 1
    last_command: str = ""
    last_exit: int = 0
    last_elapsed: float = 0.0
    last_update: float = field(default_factory=_now)
    total_commands: int = 0
    total_success: int = 0
    total_errors: int = 0

    def clamp(self) -> None:
        self.hunger = max(0, min(100, int(self.hunger)))
        self.energy = max(0, min(100, int(self.energy)))
        self.happiness = max(0, min(100, int(self.happiness)))
        self.level = max(1, int(self.level))
        self.xp = max(0, int(self.xp))
        if self.species not in list_pets():
            self.species = DEFAULT_PET
        if not self.name:
            self.name = "Nyx"


def load_state(path: Path = STATE_FILE) -> PetState:
    if not path.exists():
        return PetState()
    try:
        data = json.loads(path.read_text())
        known = {f.name for f in PetState.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known}
        state = PetState(**filtered)
    except Exception:
        state = PetState()
    state.clamp()
    return state


def _write_json(path: Path, data: dict[str, Any]) -> None:
    """Atomic write that tolerates several shells saving at the same time."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    for attempt in range(5):
        try:
            tmp.replace(path)
            return
        except PermissionError:  # Windows: another process has the file open
            time.sleep(0.02 * (attempt + 1))
    tmp.unlink()


def save_state(state: PetState, path: Path = STATE_FILE) -> None:
    state.clamp()
    _write_json(path, asdict(state))


def apply_decay(state: PetState, now: float | None = None) -> PetState:
    now = _now() if now is None else now
    elapsed_hours = max(0.0, (now - float(state.last_update))) / 3600.0
    if elapsed_hours <= 0:
        return state
    # gentle decay based on real elapsed time
    decay = int(elapsed_hours * 5)
    if decay > 0:
        state.hunger = min(100, state.hunger + decay)
        state.energy = max(0, state.energy - decay)
        state.happiness = max(0, state.happiness - max(1, decay // 2))
    if state.hunger > 80 or state.energy < 20:
        state.mood = "sleep" if state.energy < 10 else "idle"
    state.last_update = now
    state.clamp()
    return state


def gain_xp(state: PetState, amount: int) -> list[str]:
    state.xp += max(0, amount)
    events = []
    while state.xp >= xp_for_next(state.level):
        state.xp -= xp_for_next(state.level)
        state.level += 1
        events.append(f"level_up:{state.level}")
    state.clamp()
    return events


def xp_for_next(level: int) -> int:
    return 100 + max(0, level - 1) * 50


def apply_reaction(state: PetState, event: str, exit_code: int = 0, command: str = "", elapsed: float = 0.0, now: float | None = None) -> dict[str, Any]:
    now = _now() if now is None else now
    state = apply_decay(state, now)
    cmd = (command or "").strip()
    if cmd:
        state.last_command = cmd[:200]
    state.last_elapsed = float(elapsed)
    result: dict[str, Any] = {"events": []}

    if event == "start":
        state.mood = "running"
        state.total_commands += 1
        state.energy = max(0, state.energy - 1)
        # tiny curiosity reward
        result["events"].extend(gain_xp(state, 1))
    elif event == "ok":
        state.mood = "happy"
        state.last_exit = 0
        state.streak += 1
        state.total_success += 1
        state.happiness = min(100, state.happiness + 3)
        state.hunger = min(100, state.hunger + 1)
        bonus = 10 + min(state.streak, 10)
        result["events"].extend(gain_xp(state, bonus))
        if state.streak in (5, 10, 25, 50):
            result["events"].append(f"streak:{state.streak}")
    elif event == "fail":
        state.mood = "error"
        state.last_exit = int(exit_code)
        state.streak = 0
        state.total_errors += 1
        state.happiness = max(0, state.happiness - 5)
        state.energy = max(0, state.energy - 2)
        result["events"].extend(gain_xp(state, 2))
    else:
        state.mood = "idle"

    state.last_update = now
    state.clamp()
    return result


def load_config() -> dict[str, Any]:
    if not CONFIG_FILE.exists():
        return {}
    try:
        return json.loads(CONFIG_FILE.read_text())
    except Exception:
        return {}


def save_config(cfg: dict[str, Any]) -> None:
    _write_json(CONFIG_FILE, cfg)
