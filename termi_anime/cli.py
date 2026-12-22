from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from . import __version__
from .core.pets import get_pet, list_pets
from .core.state import (
    PetState,
    STATE_FILE,
    apply_reaction,
    load_config,
    load_state,
    save_config,
    save_state,
)
from .render.ansi import colorize, mood_color, supports_color
from .render.renderer import badge, frame_for, mood_from_event, render_block, render_demo, status_line
from .shell.hooks import install_hook, remove_hook
from .transport.socket_bus import EventServer, send_event, socket_path


def _c(enabled: bool):
    return enabled


def ensure_cli_shim() -> Path:
    """Create ~/.local/bin/termi-anime so shell hooks work without pip install."""
    root = Path(__file__).resolve().parent.parent
    shim_dir = Path.home() / ".local" / "bin"
    shim_dir.mkdir(parents=True, exist_ok=True)
    shim = shim_dir / "termi-anime"
    content = (
        "#!/usr/bin/env bash\n"
        f'export PYTHONPATH="{root}"${{PYTHONPATH:+:$PYTHONPATH}}\n'
        'exec python3 -m termi_anime "$@"\n'
    )
    if not shim.exists() or shim.read_text() != content:
        shim.write_text(content)
        shim.chmod(0o755)
    return shim


def cmd_init(args: argparse.Namespace) -> int:
    shell = args.shell
    if args.remove:
        path = remove_hook(shell)
        print(f"removed termi-anime hook from {path}")
        return 0
    shim = ensure_cli_shim()
    path = install_hook(shell)
    print(f"installed termi-anime hook in {path}")
    print(f"cli shim: {shim}")
    print(f"next: source {path}")
    return 0


def cmd_pet(args: argparse.Namespace) -> int:
    state = load_state()
    if args.pet_action == "list":
        for name in list_pets():
            p = get_pet(name)
            marker = "*" if state.species == name else " "
            print(f"{marker} {name:8} {p.emoji}  {p.personality}")
        return 0
    if args.pet_action == "set":
        name = args.name.lower().strip()
        if name not in list_pets():
            print(f"unknown pet: {name}. choices: {', '.join(list_pets())}", file=sys.stderr)
            return 2
        state.species = name
        if not args.keep_name:
            state.name = name.capitalize()
        state.mood = "happy"
        save_state(state)
        ensure_cli_shim()
        color = supports_color()
        pet = get_pet(name)
        print(colorize(f"\n✨ {pet.emoji}  {state.name} the {pet.label} has joined your terminal!", pet.color, bold=True, enabled=color))
        print(colorize(f"   personality: {pet.personality}", "gray", enabled=color))
        try:
            from .render.sprites import sprite_lines
            for line in sprite_lines(state.species, "happy", color=color):
                print("   " + line)
        except Exception:
            pass
        try:
            from .render.animate import animate_hop
            animate_hop(state, mood="happy", message=f"{pet.emoji} {state.name} is ready! Type commands and I'll hop along.", color=color, duration=0.8, direction=1)
            save_state(state)
        except Exception:
            print(render_block(state, mood="happy", color=color))
        print(colorize("Tip: run `termi-anime summon` to start a shell where I react to every command.", "gray", enabled=color))
        return 0
    print("use: termi-anime pet list|set <name>", file=sys.stderr)
    return 2


def cmd_status(args: argparse.Namespace) -> int:
    state = load_state()
    pet = get_pet(state.species)
    color = not args.no_color and supports_color()
    print(render_block(state, color=color))
    print(colorize(f"species: {pet.name}  level: {state.level}  xp: {state.xp}  streak: {state.streak}", "gray", enabled=color))
    print(colorize(f"hunger: {state.hunger}/100  energy: {state.energy}/100  happiness: {state.happiness}/100", "gray", enabled=color))
    print(colorize(f"commands: {state.total_commands}  ok: {state.total_success}  err: {state.total_errors}", "gray", enabled=color))
    if state.last_command:
        print(colorize(f"last: ({state.last_exit}) {state.last_command}", "gray", enabled=color))
    print(colorize(f"state: {STATE_FILE}", "gray", enabled=color))
    return 0


def cmd_react(args: argparse.Namespace) -> int:
    state = load_state()
    event = args.event
    result = apply_reaction(state, event=event, exit_code=args.code, command=args.cmd or "", elapsed=args.elapsed)
    save_state(state)
    # emit to live companion (v3) - never fail
    payload = {
        "type": "react",
        "event": event,
        "mood": state.mood,
        "species": state.species,
        "name": state.name,
        "exit_code": args.code,
        "command": (args.cmd or "")[:200],
        "elapsed": args.elapsed,
        "events": result.get("events", []),
        "ts": time.time(),
    }
    send_event(payload)

    if not args.silent:
        color = not args.no_color and supports_color()
        print(status_line(state, mood=state.mood, exit_code=args.code, color=color))
        for e in result.get("events", []):
            if e.startswith("level_up:"):
                lvl = e.split(":", 1)[1]
                print(colorize(f"✨ {state.name} leveled up to {lvl}!", "yellow", bold=True, enabled=color))
            elif e.startswith("streak:"):
                s = e.split(":", 1)[1]
                print(colorize(f"🔥 streak {s}!", "orange", bold=True, enabled=color))
    return 0


def cmd_animate(args: argparse.Namespace) -> int:
    from .render.animate import animate_reaction
    state = load_state()
    event = args.event
    # update state for start/fail/ok so prompt/status stay in sync
    result = apply_reaction(state, event=event, exit_code=args.code, command=args.cmd or "", elapsed=args.elapsed)
    save_state(state)
    payload = {
        "type": "react",
        "event": event,
        "mood": state.mood,
        "species": state.species,
        "name": state.name,
        "exit_code": args.code,
        "command": (args.cmd or "")[:200],
        "elapsed": args.elapsed,
        "events": result.get("events", []),
        "ts": time.time(),
    }
    send_event(payload)
    color = not args.no_color and supports_color()
    try:
        animate_reaction(state, event=event, command=args.cmd or "", exit_code=args.code, elapsed=args.elapsed, color=color)
        save_state(state)
    except Exception:
        # never break the user's shell
        print(status_line(state, mood=state.mood, exit_code=args.code, color=color))
    for e in result.get("events", []):
        if e.startswith("level_up:"):
            lvl = e.split(":", 1)[1]
            print(colorize(f"✨ {state.name} leveled up to {lvl}!", "yellow", bold=True, enabled=color))
        elif e.startswith("streak:"):
            s = e.split(":", 1)[1]
            print(colorize(f"🔥 streak {s}!", "orange", bold=True, enabled=color))
    return 0


def cmd_prompt(args: argparse.Namespace) -> int:
    # used by shell hook to build PS1 badge
    state = load_state()
    # do not mutate state here except optional decay-safe read; keep prompt fast
    color = supports_color() and not args.no_color
    mood = state.mood or "idle"
    # if last command failed, show error mood
    if args.exit not in (None, 0) and mood not in ("running",):
        mood = "error"
        exit_code = args.exit
    elif mood == "running":
        exit_code = 0
    else:
        exit_code = args.exit if args.exit is not None else state.last_exit
        if mood not in ("running", "error"):
            mood = "ok" if exit_code == 0 else "error"
    print(badge(state, mood=mood, exit_code=exit_code, color=color), end="")
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    color = not args.no_color and supports_color()
    print(colorize("termi-anime demo", "cyan", bold=True, enabled=color))
    print()
    pets = list_pets()
    moods = ["running", "happy", "error", "idle"]
    for p in pets:
        st = PetState(name=p.capitalize(), species=p, mood="idle")
        print(colorize(f"== {p.upper()} ==", get_pet(p).color, bold=True, enabled=color))
        for m in moods:
            st.mood = m
            st.last_exit = 42 if m == "error" else 0
            print(render_block(st, mood=m, tick=0 if m != "running" else 1, color=color))
            print()
    print(colorize("Tip: run `termi-anime init bash && source ~/.bashrc` for live command reactions.", "gray", enabled=color))
    return 0


def _term_size() -> tuple[int, int]:
    sz = shutil.get_terminal_size((80, 24))
    return sz.columns, sz.lines


def _clear() -> None:
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def _hide_cursor() -> None:
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()


def _show_cursor() -> None:
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()


def cmd_wander(args: argparse.Namespace) -> int:
    """Full-screen pet GUI (also available as `termi-anime gui`)."""
    from .gui import run_gui
    return run_gui(replay_on_start=True, speed=args.speed)


def cmd_gui(args: argparse.Namespace) -> int:
    from .gui import run_gui
    return run_gui(replay_on_start=True, speed=args.speed)


def _mirror(line: str) -> str:
    # simple mirror for cute effect; not perfect but readable
    table = str.maketrans({"/": "\\", "\\": "/", "(": ")", ")": "(", "<": ">", ">": "<", "{": "}", "}": "{"})
    return line.translate(table)[::-1]


def _read_key(fd: int) -> str | None:
    import select
    r, _, _ = select.select([fd], [], [], 0)
    if not r:
        return None
    try:
        return os.read(fd, 1).decode(errors="ignore")
    except Exception:
        return None


_SOCKET_SERVER: EventServer | None = None


def _poll_socket_nonblocking() -> dict | None:
    global _SOCKET_SERVER
    if _SOCKET_SERVER is None:
        try:
            _SOCKET_SERVER = EventServer()
            _SOCKET_SERVER.start()
        except Exception:
            _SOCKET_SERVER = False  # type: ignore
            return None
    if _SOCKET_SERVER is False:
        return None
    return _SOCKET_SERVER.recv()  # type: ignore


def _close_socket_server() -> None:
    global _SOCKET_SERVER
    if _SOCKET_SERVER and _SOCKET_SERVER is not False:
        try:
            _SOCKET_SERVER.close()
        except Exception:
            pass
    _SOCKET_SERVER = None


def cmd_summon(args: argparse.Namespace) -> int:
    # v4: summon = start an interactive bash session in THIS terminal with pet reactions on every command.
    # (wander remains the separate always-animating view)
    if os.environ.get("TERMI_ANIME_SESSION") == "1":
        state = load_state()
        pet = get_pet(state.species)
        print(colorize(f"{pet.emoji} {state.name} is already active in this terminal. Just type commands!", pet.color, bold=True, enabled=supports_color()))
        return 0
    ensure_cli_shim()
    state = load_state()
    color = supports_color()
    pet = get_pet(state.species)
    print(colorize(f"\n{pet.emoji}  Summoning {state.name} the {pet.label} into this terminal...", pet.color, bold=True, enabled=color))
    print(colorize("   I'll hop on every command you run. Type `exit` to return.\n", "gray", enabled=color))
    try:
        from .render.animate import animate_hop
        animate_hop(state, mood="happy", message=f"{pet.emoji} {state.name} is here! Let's go.", color=color, duration=0.7, direction=1)
    except Exception:
        pass
    return cmd_session(argparse.Namespace())


def cmd_session(args: argparse.Namespace) -> int:
    # start a bash session with hook loaded for this session only
    shell = os.environ.get("SHELL", "/bin/bash")
    wrapper = Path(f"/tmp/termi-anime-session-{os.getpid()}.bashrc")
    user_rc = Path.home() / ".bashrc"
    content = ""
    if user_rc.exists():
        content += f"[ -f {user_rc} ] && source {user_rc}\n"
    # append snippet directly (guard against double hook if user_rc already installed it)
    from .shell.hooks import BASH_SNIPPET
    content += "\n" + BASH_SNIPPET + "\n"
    wrapper.write_text(content)
    env = os.environ.copy()
    env["TERMI_ANIME_BIN"] = str(ensure_cli_shim())
    env["TERMI_ANIME_SESSION"] = "1"
    print("starting termi-anime session (bash). exit to return.")
    try:
        return subprocess.call([shell, "--rcfile", str(wrapper), "-i"], env=env)
    finally:
        try:
            wrapper.unlink()
        except Exception:
            pass


def cmd_config(args: argparse.Namespace) -> int:
    cfg = load_config()
    if args.config_action == "show":
        print(json.dumps(cfg, indent=2))
        return 0
    if args.config_action == "set":
        cfg[args.key] = args.value
        save_config(cfg)
        print(f"set {args.key}={args.value}")
        return 0
    if args.config_action == "path":
        from .core.state import CONFIG_FILE
        print(CONFIG_FILE)
        return 0
    print("use: termi-anime config show|set <key> <value>|path", file=sys.stderr)
    return 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="termi-anime", description="Terminal pet companion with animated command reactions")
    p.add_argument("--version", action="version", version=f"termi-anime {__version__}")
    sub = p.add_subparsers(dest="cmd")

    pi = sub.add_parser("init", help="install/remove shell hook")
    pi.add_argument("shell", choices=["bash", "zsh"])
    pi.add_argument("--remove", action="store_true")
    pi.set_defaults(func=cmd_init)

    pp = sub.add_parser("pet", help="pet management")
    psub = pp.add_subparsers(dest="pet_action")
    psub.add_parser("list", help="list pets")
    ps = psub.add_parser("set", help="set active pet")
    ps.add_argument("name")
    ps.add_argument("--keep-name", action="store_true")
    pp.set_defaults(func=cmd_pet)

    pst = sub.add_parser("status", help="show pet status")
    pst.add_argument("--no-color", action="store_true")
    pst.set_defaults(func=cmd_status)

    pr = sub.add_parser("react", help="record a command reaction event")
    pr.add_argument("event", choices=["start", "ok", "fail"])
    pr.add_argument("--code", type=int, default=0)
    pr.add_argument("--cmd", default="")
    pr.add_argument("--elapsed", type=float, default=0.0)
    pr.add_argument("--silent", action="store_true")
    pr.add_argument("--no-color", action="store_true")
    pr.set_defaults(func=cmd_react)

    pa = sub.add_parser("animate", help="play a pet reaction animation (used by shell hook)")
    pa.add_argument("event", choices=["start", "ok", "fail"])
    pa.add_argument("--code", type=int, default=0)
    pa.add_argument("--cmd", default="")
    pa.add_argument("--elapsed", type=float, default=0.0)
    pa.add_argument("--no-color", action="store_true")
    pa.set_defaults(func=cmd_animate)

    ppr = sub.add_parser("prompt", help="print prompt badge (used by shell hook)")
    ppr.add_argument("--exit", type=int, default=0)
    ppr.add_argument("--no-color", action="store_true")
    ppr.set_defaults(func=cmd_prompt)

    pd = sub.add_parser("demo", help="show demo of pets and moods")
    pd.add_argument("--no-color", action="store_true")
    pd.set_defaults(func=cmd_demo)

    pg = sub.add_parser("gui", help="full-screen pet GUI (pixel art, walk/run/fly)")
    pg.add_argument("--speed", type=float, default=1.0)
    pg.set_defaults(func=cmd_gui)

    pw = sub.add_parser("wander", help="alias for gui")
    pw.add_argument("--speed", type=float, default=1.0)
    pw.add_argument("--no-color", action="store_true")
    pw.add_argument("--listen", action="store_true")
    pw.set_defaults(func=cmd_wander)

    psu = sub.add_parser("summon", help="open companion pane (tmux preferred)")
    psu.set_defaults(func=cmd_summon)

    pse = sub.add_parser("session", help="start a bash session with termi-anime hook loaded")
    pse.set_defaults(func=cmd_session)

    pc = sub.add_parser("config", help="show/set config")
    csub = pc.add_subparsers(dest="config_action")
    csub.add_parser("show")
    csub.add_parser("path")
    cs = csub.add_parser("set")
    cs.add_argument("key")
    cs.add_argument("value")
    pc.set_defaults(func=cmd_config)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    try:
        # keep ~/.local/bin/termi-anime fresh so hooks work without pip install
        ensure_cli_shim()
        return int(args.func(args))
    finally:
        _close_socket_server()


if __name__ == "__main__":
    raise SystemExit(main())
