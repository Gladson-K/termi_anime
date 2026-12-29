# termi-anime

A playful terminal pet companion for Linux, macOS and Windows (Bash, Zsh and PowerShell) that reacts to your commands with colorful pixel-art animals.

- **Orange / loading** while a command runs
- **Green / success** when a command exits 0
- **Red / error** when a command fails (gentle "tripped, but is okay" reaction)
- **Visible in-terminal animation** after pressing Enter: the pet runs across the terminal and **stays visible above the prompt**
- **Pet sounds**: every pet has its own voice, played once when a command finishes (lower and sadder on errors)
- **Full-screen terminal GUI** (`termi-anime gui`) with pixel-art sprites, keyboard controls, and live event reactions

Pets: `cat`, `dog`, `unicorn`, `seal`, `parrot`, `pigeon`, `ant`, `rabbit` — each has its own palette, 13 poses drawn at two pixels per character cell, and its own locomotion and sound:

| Pet | Motion | Sound |
| --- | --- | --- |
| 🐱 Cat | walk → run → leap | meow |
| 🐶 Dog | walk → run → jump | woof woof |
| 🦄 Unicorn | walk → gallop → **fly** | whinny + chime |
| 🦭 Seal | waddle → **fast slide** (fastest) | arf arf arf |
| 🦜 Parrot | walk → **fly** | squawk |
| 🐦 Pigeon | strut → **flap** | coo-roo-coo |
| 🐜 Ant | march | tik-tik-tik |
| 🐰 Rabbit | hop hop hop | squeak + thump |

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

**Windows PowerShell** (5.1 or 7, needs Python 3.9+):

```powershell
py -m termi_anime init powershell   # from this folder; adds the hook to your profile(s)
# open a new PowerShell window, then:
termi-anime pet set parrot
termi-anime gui
```

**macOS** (Terminal.app or iTerm2): use `init zsh` (the default shell) or `init bash`.

## Commands

```bash
termi-anime init bash|zsh|powershell|pwsh [--remove]   # install/remove shell hook
termi-anime pet set <cat|dog|unicorn|seal|parrot|pigeon|ant|rabbit>
termi-anime pet list
termi-anime status                      # show pet + stats
termi-anime react start|ok|fail [--code N] [--cmd TEXT] [--elapsed S]
termi-anime animate <start|ok|fail>     # play locomotion animation for an event
termi-anime summon                      # summon pet into THIS terminal (all commands run here)
termi-anime gui | wander                # full-screen pet GUI (q to quit)
termi-anime session [--shell NAME]      # start a shell with hooks loaded (summon takes --shell too)
termi-anime sound [on|off|volume N|test [PET]]
termi-anime demo                        # show all moods/colors
```

## How it works

`termi-anime init bash` appends a guarded, re-entrancy-safe snippet to `~/.bashrc` that uses a `DEBUG` trap + `PROMPT_COMMAND` (or `bash-preexec` arrays if present) to emit `start/ok/fail` events. Events are fire-and-forget and never block your prompt. The prompt badge shows the active pet and last command mood:

```
[🦄 Unicorn idle] user@host:~$
[🦄 Unicorn ok] user@host:~$
[🦄 Unicorn err 1] user@host:~$
```

`termi-anime summon` starts your shell in the **same terminal** with the hook active. When you press Enter the pet runs across the terminal, then makes room for the command's output. When the command finishes it runs back with its result, plays its sound, and stays above the prompt. Type `exit` to return. Terminals that are too small for the art get a one-line caption instead.

`termi-anime gui` opens a full-screen pixel scene with a habitat per pet. Pets are drawn at 1x, 2x or 3x depending on the window size. Keys: `1`-`8` or arrows switch pet, `r` run, `f` feed, `p` pet, `s` sleep, `m` sound on/off, `q` quit.

Sounds are synthesized locally on first use (no downloads) and played in the background with `winsound` on Windows, `afplay` on macOS, and `pw-play`, `paplay`, `aplay`, `ffplay` or `play` on Linux. Without a player the terminal bell is used.

| Environment variable | Effect |
| --- | --- |
| `TERMI_ANIME_SOUND=off` | mute (overrides `termi-anime sound on`) |
| `TERMI_ANIME_PLAYER="cmd args"` | custom player; receives the WAV path as last argument |
| `TERMI_ANIME_COLOR=256` / `truecolor` | force the color depth |

## Versioned features

- **v1**: inline prompt feedback, cat/dog, colored moods, bash hook, demo/status
- **v2**: all 4 pets, XP/level/mood decay by real elapsed time
- **v3**: local socket event feed + `summon`/`session` for live companion reactions
- **v4**: config/themes, zsh hook, catchphrases/quests, packaging polish
- **v5**: RGB half-block pixel-art sprites, full-screen GUI, species-specific walk/run/fly/leap/jump/slide locomotion

- **v6** (0.5.0): two-pixels-per-cell art, new GUI scenes, parrot/pigeon/ant/rabbit, pet sounds, PowerShell and native Windows support, macOS fixes

## Safety / privacy

- No secrets, no telemetry, no network calls. On Windows the hook reaches a running GUI over loopback UDP (127.0.0.1) with a random token.
- State: `~/.config/termi-anime/state.json` (local only).
- Hook install is opt-in and reversible with `termi-anime init bash --remove`.

## Development

```bash
python3 -m pytest -q
python3 -m termi_anime demo
tests/docker/run.sh   # real bash 5, bash 3.2, zsh and PowerShell 7 sessions in Docker
```

Docker covers Linux shells plus bash 3.2 (the macOS version) with 256 colors. It cannot run macOS or Windows, and has no speakers: sounds are checked by a stub player that validates each WAV.

## License

MIT

## Troubleshooting (WSL / Ubuntu)

- **No badge or animation after `python3 -m termi_anime summon`:** the shell hook needs a callable `termi-anime` command. Running any `termi-anime` command automatically creates `~/.local/bin/termi-anime` pointing at this checkout, so no `pip install` is required. If you installed an older hook, refresh it with `python3 -m termi_anime init bash` and `source ~/.bashrc`.
- **Colors look wrong in macOS Terminal.app:** it gets 256 colors unless it sets `COLORTERM`. Force either mode with `TERMI_ANIME_COLOR`.
- **PowerShell shows no pet:** if `Get-ExecutionPolicy` says `Restricted`, profile scripts are blocked. `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` allows local ones.
- **No sound:** run `termi-anime sound test`; it prints the player used for each pet.
- **Pets have no colors:** your environment has `NO_COLOR=1` set; unset it (`unset NO_COLOR`) for RGB pixel art.
