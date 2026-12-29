from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import __version__, sound
from .console import IS_WINDOWS, enable_vt, open_terminal, prepare_stdout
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
from .render.ansi import colorize, supports_color
from .render.renderer import badge, render_block, status_line
from .shell.hooks import (
    BASH_SNIPPET, SHELLS, ZSH_SNIPPET, ensure_launcher, install_hook,
    powershell_snippet, rc_paths_for, remove_hook,
)
from .transport.socket_bus import send_event


def ensure_cli_shim() -> Path:
    """Create ~/.local/bin/termi-anime so shell hooks work without pip install."""
    launcher = ensure_launcher()
    shim_dir = Path.home() / ".local" / "bin"
    shim_dir.mkdir(parents=True, exist_ok=True)
    if IS_WINDOWS:
        shim = shim_dir / "termi-anime.cmd"
        content = f'@"{sys.executable}" "{launcher}" %*\n'
    else:
        shim = shim_dir / "termi-anime"
        content = f'#!/bin/sh\nexec {shlex.quote(sys.executable)} {shlex.quote(str(launcher))} "$@"\n'
    if not shim.exists() or shim.read_text(encoding="utf-8", errors="replace") != content:
        shim.write_text(content, encoding="utf-8")
        shim.chmod(0o755)
    return shim


def _policy_blocks_profiles(shell: str) -> bool:
    exe = shutil.which(shell)
    if not IS_WINDOWS or not exe:
        return False
    result = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command", "Get-ExecutionPolicy"],
                            capture_output=True, text=True)
    return result.stdout.strip() in ("Restricted", "AllSigned")


def cmd_init(args: argparse.Namespace) -> int:
    shell = args.shell
    try:
        paths = rc_paths_for(shell)
    except RuntimeError as exc:
        print(f"termi-anime: {exc}", file=sys.stderr)
        return 1
    if args.remove:
        for path in paths:
            remove_hook(shell, path)
            print(f"removed termi-anime hook from {path}")
        return 0
    shim = ensure_cli_shim()
    for path in paths:
        install_hook(shell, path)
        print(f"installed termi-anime hook in {path}")
    print(f"cli shim: {shim}")
    if shell in ("powershell", "pwsh"):
        print("next: open a new PowerShell window")
        if _policy_blocks_profiles(shell):
            print("note: your execution policy blocks profile scripts. To allow local ones, run:\n"
                  "      Set-ExecutionPolicy -Scope CurrentUser RemoteSigned")
    else:
        print(f"next: source {paths[0]}")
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
        sound.play(name, "ok")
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

    event = args.event
    command = args.cmd or os.environ.get("TERMI_ANIME_CMD", "")
    state = load_state()
    result = apply_reaction(state, event=event, exit_code=args.code, command=command, elapsed=args.elapsed)
    save_state(state)
    send_event({
        "type": "react",
        "event": event,
        "mood": state.mood,
        "species": state.species,
        "name": state.name,
        "exit_code": args.code,
        "command": command[:200],
        "elapsed": args.elapsed,
        "events": result.get("events", []),
        "ts": time.time(),
    })
    captured = sys.stdout
    if args.tty:
        try:
            sys.stdout = open_terminal()
            enable_vt()
        except OSError:
            sys.stdout = captured
    on_terminal = sys.stdout is not captured or not args.tty
    try:
        if on_terminal:
            color = not args.no_color and supports_color()
            if event != "start":  # one sound per command, when its result is known
                sound.play(state.species, event)
            animate_reaction(state, event=event, command=command, exit_code=args.code, elapsed=args.elapsed, color=color)
            save_state(state)
            for e in result.get("events", []):
                kind, _, value = e.partition(":")
                if kind == "level_up":
                    print(colorize(f"✨ {state.name} leveled up to {value}!", "yellow", bold=True, enabled=color))
                elif kind == "streak":
                    print(colorize(f"🔥 streak {value}!", "orange", bold=True, enabled=color))
    finally:
        if sys.stdout is not captured:
            sys.stdout.close()
            sys.stdout = captured
    if args.badge:
        print(badge(state, exit_code=args.code, color=False), end="")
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


def cmd_wander(args: argparse.Namespace) -> int:
    """Full-screen pet GUI (also available as `termi-anime gui`)."""
    from .gui import run_gui
    return run_gui(replay_on_start=True, speed=args.speed)


def cmd_gui(args: argparse.Namespace) -> int:
    from .gui import run_gui
    return run_gui(replay_on_start=True, speed=args.speed)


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
    sound.play(state.species, "ok")
    try:
        from .render.animate import animate_hop
        animate_hop(state, mood="happy", message=f"{pet.emoji} {state.name} is here! Let's go.", color=color, duration=0.7, direction=1)
    except Exception:
        pass
    return cmd_session(args)


def detect_shell() -> str:
    if IS_WINDOWS:
        # PowerShell 7 puts its own module folder first in PSModulePath
        first = os.environ.get("PSModulePath", "").split(os.pathsep)[0].lower()
        if first.endswith("\\documents\\powershell\\modules") and shutil.which("pwsh"):
            return "pwsh"
        return "powershell" if shutil.which("powershell") else "pwsh"
    name = Path(os.environ.get("SHELL", "bash")).name
    return name if name in ("bash", "zsh", "pwsh") else "bash"


def cmd_session(args: argparse.Namespace) -> int:
    """Start a shell with the hook loaded for this session only."""
    shell = getattr(args, "shell", None) or detect_shell()
    exe = shutil.which(shell)
    if not exe:
        print(f"termi-anime: {shell} was not found on PATH", file=sys.stderr)
        return 1
    env = os.environ.copy()
    env["TERMI_ANIME_BIN"] = str(ensure_cli_shim())
    env["TERMI_ANIME_SESSION"] = "1"
    print(f"starting termi-anime session ({shell}). exit to return.")
    if shell in ("powershell", "pwsh"):
        # the profile loads as usual; the hook itself comes from the environment
        env["TERMI_ANIME_HOOK"] = powershell_snippet()
        return subprocess.call(
            [exe, "-NoLogo", "-NoExit", "-Command", "Invoke-Expression $env:TERMI_ANIME_HOOK"], env=env)
    with tempfile.TemporaryDirectory(prefix="termi-anime-") as tmp:
        if shell == "zsh":
            # zsh has no --rcfile: point ZDOTDIR at files that load the user's own
            user_dir = env.get("ZDOTDIR") or str(Path.home())
            src = shlex.quote(user_dir)
            (Path(tmp) / ".zshenv").write_text(
                f"[[ -f {src}/.zshenv ]] && source {src}/.zshenv\nZDOTDIR={shlex.quote(tmp)}\n", encoding="utf-8")
            (Path(tmp) / ".zshrc").write_text(
                f"ZDOTDIR={src}\n"
                f"[[ ${{HISTFILE:-}} == {shlex.quote(tmp)}/* ]] && HISTFILE={src}/.zsh_history\n"
                f"[[ -f {src}/.zshrc ]] && source {src}/.zshrc\n" + ZSH_SNIPPET, encoding="utf-8")
            env["ZDOTDIR"] = tmp
            return subprocess.call([exe, "-i"], env=env)
        rc = Path(tmp) / "bashrc"
        user_rc = shlex.quote(str(rc_paths_for("bash")[0]))
        rc.write_text(f"[ -f {user_rc} ] && source {user_rc}\n" + BASH_SNIPPET, encoding="utf-8")
        return subprocess.call([exe, "--rcfile", str(rc), "-i"], env=env)


def cmd_sound(args: argparse.Namespace) -> int:
    cfg = load_config()
    if args.action in ("on", "off"):
        cfg["sound"] = args.action == "on"
        save_config(cfg)
    elif args.action == "volume":
        if args.value is None or not args.value.isdigit() or int(args.value) > 100:
            print("use: termi-anime sound volume <0-100>", file=sys.stderr)
            return 2
        cfg["volume"] = int(args.value)
        save_config(cfg)
    elif args.action == "test":
        if args.value and args.value not in list_pets():
            print(f"unknown pet: {args.value}. choices: {', '.join(list_pets())}", file=sys.stderr)
            return 2
        failed = False
        for name in [args.value] if args.value else list_pets():
            for kind in sound.KINDS:
                result = sound.play(name, kind, wait=True)
                failed = failed or result == "failed"
                print(f"{get_pet(name).emoji} {name:8} {kind:5} {result}")
        return 1 if failed else 0
    player = sound.player_command()
    print(f"sound: {'on' if sound.enabled() else 'off'}  volume: {sound.volume()}  "
          f"player: {'winsound' if IS_WINDOWS else player[0] if player else 'terminal bell'}")
    return 0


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
    pi.add_argument("shell", choices=SHELLS)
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
    pa.add_argument("--tty", action="store_true", help="draw on the terminal even if stdout is captured")
    pa.add_argument("--badge", action="store_true", help="print the prompt badge to stdout afterwards")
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

    psu = sub.add_parser("summon", help="start a shell here with the pet reacting to every command")
    psu.add_argument("--shell", choices=SHELLS)
    psu.set_defaults(func=cmd_summon)

    pse = sub.add_parser("session", help="start a shell with the termi-anime hook loaded")
    pse.add_argument("--shell", choices=SHELLS)
    pse.set_defaults(func=cmd_session)

    psn = sub.add_parser("sound", help="pet sounds: on, off, volume, test")
    psn.add_argument("action", nargs="?", default="status", choices=["status", "on", "off", "volume", "test"])
    psn.add_argument("value", nargs="?", help="volume 0-100, or a pet name for test")
    psn.set_defaults(func=cmd_sound)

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
    prepare_stdout()
    ensure_cli_shim()  # keep it fresh so hooks work without pip install
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
