# termi-anime

A playful terminal pet companion for Ubuntu/Bash (and Zsh) that reacts to your commands with colorful pixel-art animals.

- **Orange / loading** while a command runs
- **Green / success** when a command exits 0
- **Red / error** when a command fails (gentle "tripped, but is okay" reaction)
- **Visible in-terminal animation** after pressing Enter: the pet runs left → right and **stays visible above the prompt**
- **Full-screen terminal GUI** (`termi-anime gui`) with pixel-art sprites, keyboard controls, and live event reactions

Pets: `cat`, `dog`, `unicorn`, `seal` — each has a distinct RGB pixel-art palette, 10 animation poses, and its own natural locomotion:

| Pet | Motion |
| --- | --- |
| 🦄 Unicorn | walk → gallop → **fly** (wings + ascent) |
| 🐱 Cat | walk → run → leap |
| 🐶 Dog | walk → run → jump |
| 🦭 Seal | waddle → **fast slide** (fastest) |

> Local-only, no telemetry, no network egress. State is stored under `~/.config/termi-anime/`.

## Quick start

```bash
cd termi_anime
python3 -m pip install -e .
# or run without install: python3 -m termi_anime --help (auto-creates ~/.local/bin/termi-anime)

# enable Bash hook (adds a guarded snippet to ~/.bashrc)
termi-anime init bash
source ~/.bashrc

# summon a pet in THIS terminal and run commands normally
termi-anime pet set unicorn
termi-anime summon
echo hi
false
exit

# or open the full-screen GUI
termi-anime gui
```

## Commands

```bash
termi-anime init bash|zsh [--remove]   # install/remove shell hook
termi-anime pet set <cat|dog|unicorn|seal>
termi-anime pet list
termi-anime status                      # show pet + stats
termi-anime react start|ok|fail [--code N] [--cmd TEXT] [--elapsed S]
termi-anime animate <start|ok|fail>     # play locomotion animation for an event
termi-anime summon                      # summon pet into THIS terminal (all commands run here)
termi-anime gui | wander                # full-screen pet GUI (q to quit)
termi-anime session                     # start a bash session with hooks loaded
termi-anime demo                        # show all moods/colors
```

## How it works

`termi-anime init bash` appends a guarded, re-entrancy-safe snippet to `~/.bashrc` that uses a `DEBUG` trap + `PROMPT_COMMAND` (or `bash-preexec` arrays if present) to emit `start/ok/fail` events. Events are fire-and-forget and never block your prompt. The prompt badge shows the active pet and last command mood:

```
[🦄 Unicorn idle] user@host:~$
[🦄 Unicorn ok] user@host:~$
[🦄 Unicorn err 1] user@host:~$
```

`termi-anime summon` starts an interactive Bash session in the **same terminal** with the hook active. After you press Enter on any command, the pet plays its species' walk → run → finish sequence as colorful 24-bit cell art (`█`), clearly sliding left → right across the terminal with a fixed caption below, and stays visible above the prompt (using `\r` + `\033[2K` and a small cursor-up — safe in WSL, tmux, GNOME Terminal). Type `exit` to return to your original shell.

`termi-anime gui` opens a full-screen alternate-screen view with a live HUD, ground texture, sky sparkles while the unicorn flies, and keyboard controls: `r` replay run/fly, `1-4` switch pet, `f` feed, `p` pet, `s` sleep, `q` quit.

## Versioned features

- **v1**: inline prompt feedback, cat/dog, colored moods, bash hook, demo/status
- **v2**: all 4 pets, XP/level/mood decay by real elapsed time
- **v3**: local socket event feed + `summon`/`session` for live companion reactions
- **v4**: config/themes, zsh hook, catchphrases/quests, packaging polish
- **v5**: RGB half-block pixel-art sprites, full-screen GUI, species-specific walk/run/fly/leap/jump/slide locomotion

## Safety / privacy

- No secrets, no telemetry, no network calls.
- State: `~/.config/termi-anime/state.json` (local only).
- Hook install is opt-in and reversible with `termi-anime init bash --remove`.

## Development

```bash
python3 -m pytest -q
python3 -m termi_anime demo
```

## License

MIT

## Troubleshooting (WSL / Ubuntu)

- **No badge or animation after `python3 -m termi_anime summon`:** the shell hook needs a callable `termi-anime` command. Running any `termi-anime` command automatically creates `~/.local/bin/termi-anime` pointing at this checkout, so no `pip install` is required. If you installed an older hook, refresh it with `python3 -m termi_anime init bash` and `source ~/.bashrc`.
- **"Disconnected" / weird terminal after summoning:** older versions used multi-line cursor-up redraws and an unguarded Bash `DEBUG` trap, which could conflict with Ubuntu's `.bashrc` or `bash-preexec`. This version uses a single-line carriage-return redraw (`\r` + `\033[2K`) and a re-entrancy guard, and prevents nested `summon` sessions. If your terminal looks odd, type `reset` and start a fresh `summon`.
- **Colors look like `#` blocks:** your environment has `NO_COLOR=1` set; unset it (`unset NO_COLOR`) for RGB pixel art.
