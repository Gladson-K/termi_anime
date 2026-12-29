"""End-to-end check: real shells, real pty, real hooks, recorded sounds.

There is no sound card in a container, so TERMI_ANIME_PLAYER points at a stub
that validates the WAV it was given and logs its name.
"""
import fcntl
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PETS = ["cat", "dog", "unicorn", "seal", "parrot", "pigeon", "ant", "rabbit"]
EXPECT_256 = os.environ.get("TERM_PROGRAM") == "Apple_Terminal"
COLOR_CODE = "38;5;" if EXPECT_256 else "38;2;"
ANSI = re.compile(r"\x1b(\[[0-9;?]*[A-Za-z]|\][^\x07]*\x07|[=>])")
failures = 0


def check(name, ok, detail=""):
    global failures
    failures += not ok
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else f"\n{detail}"))


class Terminal:
    def __init__(self, argv, env, cols=100, rows=40):
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.chdir(env["HOME"])
            os.execvpe(argv[0], argv, env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        self.text = ""

    def pump(self, seconds):
        if not select.select([self.fd], [], [], seconds)[0]:
            return False
        try:
            data = os.read(self.fd, 65536)
        except OSError:
            return False
        if b"\x1b[6n" in data:  # PSReadLine asks where the cursor is
            os.write(self.fd, b"\x1b[1;1R")
        self.text += data.decode("utf-8", "replace")
        return True

    def until(self, pattern, start=0, timeout=40):
        end = time.time() + timeout
        while time.time() < end:
            if re.search(pattern, ANSI.sub("", self.text[start:])):
                quiet = time.time() + 0.6  # let the prompt settle
                while time.time() < quiet:
                    self.pump(0.1)
                return True
            self.pump(0.2)
        return False

    def send(self, line, pattern, timeout=40):
        start = len(self.text)
        os.write(self.fd, line.encode())
        found = self.until(pattern, start, timeout)
        return found, self.text[start:]

    def close(self):
        try:
            os.kill(self.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        os.waitpid(self.pid, 0)
        os.close(self.fd)


def make_env():
    home = Path(tempfile.mkdtemp(prefix="e2e-"))
    log = home / "sounds.log"
    player = home / "player.py"
    player.write_text(
        "import sys, wave\n"
        "w = wave.open(sys.argv[1]); assert w.getnframes() > 1000\n"
        f"open({str(log)!r}, 'a').write(sys.argv[1].rsplit('/', 1)[1] + '\\n')\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith("TERMI_ANIME")}
    env.pop("XDG_RUNTIME_DIR", None)  # sockets go to this home: scenarios run in parallel
    env.update(HOME=str(home), TERM="xterm-256color", PYTHONPATH=str(ROOT),
               TERMI_ANIME_PLAYER=f"{sys.executable} {player}")
    return env, home, log


def cli(env, *args):
    return subprocess.run([sys.executable, "-m", "termi_anime", *args], env=env, capture_output=True, text=True)


def shell_test(shell, argv, summon):
    print(f"{shell} via {'summon' if summon else 'init'}")
    env, home, log = make_env()
    env["SHELL"] = shutil.which(shell)
    if shell == "bash":
        # a user prompt command must neither break nor be animated as a command
        (home / ".bashrc").write_text("PS1='$ '\nPROMPT_COMMAND='true;'\n")
    if shell == "zsh":
        (home / ".zshrc").write_text("PROMPT='$ '\nprecmd() { USER_PRECMD=kept }\n")
    cli({**env, "TERMI_ANIME_SOUND": "off"}, "pet", "set", "parrot")
    if summon:
        argv = [sys.executable, "-m", "termi_anime", "summon"]
    else:
        r = cli(env, "init", shell)
        check("init", r.returncode == 0, r.stderr)
    ready = {"bash": r"\$ $", "zsh": r"\$ ", "pwsh": r"PS [^>]*> "}[shell]
    term = Terminal(argv, env)
    try:
        check("shell starts", term.until(ready), term.text)
        found, out = term.send("echo he''llo-pet\r", r"\[🦜 Parrot ok\]")
        check("success badge", found, repr(out[-1500:]))
        check("pixel art in the right color depth", COLOR_CODE in out and "▀" in out, repr(out[-800:]))
        check("command output kept", "hello-pet" in ANSI.sub("", out), repr(out[-800:]))
        check("one start and one finish animation", out.count("\x1b[?25l") >= 2
              and ANSI.sub("", out).count("nice!") > 0, repr(out[-800:]))
        fail = "sh -c 'exit 7'"
        found, out = term.send(fail + "\r", r"\[🦜 Parrot err 7\]")
        check("failure badge has the exit code", found, repr(out[-1500:]))
        found, out = term.send("\r", ready)
        check("empty line plays nothing", "▀" not in out, repr(out[-500:]))
        if shell == "zsh":
            found, out = term.send("echo $USER_PRECMD\r", r"kept[\s\S]*Parrot ok")
            check("user's own precmd still runs", found, repr(out[-500:]))
        if shell == "pwsh":
            found, out = term.send('echo "a & b" | Out-Null; Get-Item /nope\r', r"\[🦜 Parrot err 1\]")
            check("cmdlet error is exit 1", found, repr(out[-1500:]))
            found, out = term.send('"code=$LASTEXITCODE"\r', r"code=7[\s\S]*Parrot ok")
            check("$LASTEXITCODE is preserved", found, repr(out[-800:]))
        time.sleep(0.5)
        played = log.read_text().split() if log.exists() else []
        kinds = [p.rsplit("-", 1)[0] for p in played]
        kinds = kinds[1:] if summon else kinds  # greeting
        want = ["parrot-ok", "parrot-fail"] + {"zsh": ["parrot-ok"], "pwsh": ["parrot-fail", "parrot-ok"]}.get(shell, [])
        check("one pet sound per command", kinds == want, f"{kinds} != {want}")
    finally:
        term.close()
    if not summon:
        cli(env, "init", shell, "--remove")
        left = [p for p in home.rglob("*") if p.is_file() and p.suffix != ".log" and ">>> termi-anime >>>" in p.read_text(errors="replace")]
        check("init --remove", not left, str(left))
    shutil.rmtree(home, ignore_errors=True)


def gui_test():
    print("gui")
    env, home, log = make_env()
    term = Terminal([sys.executable, "-m", "termi_anime", "gui"], env)
    try:
        check("starts", term.until("the Cat"), repr(term.text[-500:]))
        check("pixel art", COLOR_CODE in term.text and "▀" in term.text)
        for i, pet in enumerate(PETS, 1):
            found, out = term.send(str(i), f"the {pet.capitalize()}")
            check(f"key {i} shows {pet}", found or pet == "cat", repr(out[-300:]))
        found, _ = term.send("\x1b[D", "the Ant")
        check("left arrow", found)
        cli(env, "react", "fail", "--code", "3", "--cmd", "make")
        check("live shell event", term.until(r"exit 3"), "")
        found, _ = term.send("m", "sound:off")
        check("mute key", found)
        term.send("q", "$^", timeout=1.5)
        check("quits and restores the screen", term.text.rstrip().endswith("\x1b[?1049l"), repr(term.text[-100:]))
        played = {p.rsplit("-", 2)[0] for p in log.read_text().split()}
        check("all 8 voices played", played == set(PETS), str(played))
    finally:
        term.close()
    shutil.rmtree(home, ignore_errors=True)


SHELL_ARGS = {"bash": ["bash", "-i"], "zsh": ["zsh", "-i"], "pwsh": ["pwsh", "-NoLogo"]}


def main():
    if len(sys.argv) > 1:  # one scenario, e.g. "bash summon"
        if sys.argv[1] == "gui":
            gui_test()
        else:
            shell_test(sys.argv[1], SHELL_ARGS[sys.argv[1]], summon=sys.argv[2] == "summon")
        return bool(failures)
    version = subprocess.run(["bash", "--version"], capture_output=True, text=True).stdout.splitlines()[0]
    print(version, "| 256 colors" if EXPECT_256 else "| truecolor")
    scenarios = [["gui"]]
    for name in SHELL_ARGS:
        if shutil.which(name):
            scenarios += [[name, "init"], [name, "summon"]]
        else:
            print(f"{name}: not in this image, skipped")
    running = [subprocess.Popen([sys.executable, __file__, *s], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True) for s in scenarios]
    failed = False
    for proc in running:
        print(proc.communicate()[0], end="")
        failed = failed or proc.returncode != 0
    print("FAILED" if failed else "ALL PASSED")
    return failed


if __name__ == "__main__":
    sys.exit(main())
