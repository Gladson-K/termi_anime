from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from ..core.state import STATE_DIR

BASH_MARK_START = "# >>> termi-anime >>>"
BASH_MARK_END = "# <<< termi-anime <<<"

BASH_SNIPPET = r'''# >>> termi-anime >>>
# termi-anime shell hook (bash) - guarded, non-recursive, never blocks your prompt
if [[ $- == *i* ]]; then
  export TERMI_ANIME_ENABLED=1
  __termi_anime_bin() {
    if [ -n "${TERMI_ANIME_BIN:-}" ] && [ -x "$TERMI_ANIME_BIN" ]; then
      echo "$TERMI_ANIME_BIN"; return 0
    fi
    if command -v termi-anime >/dev/null 2>&1; then
      command -v termi-anime; return 0
    fi
    if [ -x "$HOME/.local/bin/termi-anime" ]; then
      echo "$HOME/.local/bin/termi-anime"; return 0
    fi
    echo ""
  }
  __termi_anime_animate() {
    local ev="$1" code="$2" elapsed="$3" cmd="$4"
    local bin
    bin="$(__termi_anime_bin)"
    [ -n "$bin" ] || return 0
    "$bin" animate "$ev" --code "$code" --elapsed "$elapsed" --cmd "$cmd" 2>/dev/null
  }
  __termi_anime_preexec() {
    local cmd="$1"
    [[ "$cmd" == __termi_anime_* ]] && return 0
    [[ "$cmd" == termi-anime* ]] && return 0
    __TERMI_ANIME_CMD="$cmd"
    __TERMI_ANIME_START=$SECONDS
    __TERMI_ANIME_RUNNING=1
    __TERMI_ANIME_IN_HOOK=1
    __termi_anime_animate start 0 0 "$cmd"
    __TERMI_ANIME_IN_HOOK=0
  }
  __termi_anime_precmd() {
    local ec=$?
    __TERMI_ANIME_ACTIVE=0
    __TERMI_ANIME_IN_HOOK=1
    if [ "${__TERMI_ANIME_RUNNING:-0}" = "1" ]; then
      local elapsed=$(( SECONDS - ${__TERMI_ANIME_START:-$SECONDS} ))
      if [ "$ec" -eq 0 ]; then
        __termi_anime_animate ok "$ec" "$elapsed" "${__TERMI_ANIME_CMD:-}"
      else
        __termi_anime_animate fail "$ec" "$elapsed" "${__TERMI_ANIME_CMD:-}"
      fi
      __TERMI_ANIME_RUNNING=0
    fi
    local bin badge
    bin="$(__termi_anime_bin)"
    if [ -n "$bin" ]; then
      badge="$("$bin" prompt --exit "$ec" 2>/dev/null)"
      if [ -n "$badge" ]; then
        if [ -z "${__TERMI_ANIME_ORIG_PS1+x}" ]; then
          __TERMI_ANIME_ORIG_PS1="$PS1"
        fi
        PS1="$badge ${__TERMI_ANIME_ORIG_PS1}"
      fi
    fi
    __TERMI_ANIME_IN_HOOK=0
  }
  # runs last in PROMPT_COMMAND, so other prompt commands are never animated
  __termi_anime_arm() { __TERMI_ANIME_ACTIVE=1; }
  __termi_anime_trap() {
    [ "${__TERMI_ANIME_ACTIVE:-0}" = "1" ] || return 0
    [ "${__TERMI_ANIME_IN_HOOK:-0}" = "1" ] && return 0
    [ "${__TERMI_ANIME_RUNNING:-0}" = "1" ] && return 0
    [[ -n "${COMP_LINE:-}" ]] && return 0
    case "$BASH_COMMAND" in
      __termi_anime_*|*PROMPT_COMMAND*|*TERMI_ANIME_ORIG_PS1*|*TERMI_ANIME_BIN*) return 0 ;;
    esac
    __TERMI_ANIME_IN_HOOK=1
    __termi_anime_preexec "$BASH_COMMAND"
    __TERMI_ANIME_IN_HOOK=0
  }
  # install once; use bash-preexec arrays if present, otherwise our own guarded trap
  if [[ -z "${__termi_anime_hooked:-}" ]]; then
    __termi_anime_hooked=1
    if declare -F __bp_preexec_invoke_exec >/dev/null 2>&1; then
      preexec_functions+=(__termi_anime_preexec)
      precmd_functions+=(__termi_anime_precmd)
    else
      trap '__termi_anime_trap' DEBUG
      if [[ "$(declare -p PROMPT_COMMAND 2>/dev/null)" == "declare -a"* ]]; then
        PROMPT_COMMAND=(__termi_anime_precmd "${PROMPT_COMMAND[@]}" __termi_anime_arm)
      else
        PROMPT_COMMAND="__termi_anime_precmd
${PROMPT_COMMAND:-:}
__termi_anime_arm"
      fi
    fi
  fi
fi
# <<< termi-anime <<<
'''

ZSH_MARK_START = "# >>> termi-anime >>>"
ZSH_MARK_END = "# <<< termi-anime <<<"

ZSH_SNIPPET = r'''# >>> termi-anime >>>
# termi-anime shell hook (zsh)
if [[ -o interactive ]]; then
  export TERMI_ANIME_ENABLED=1
  __termi_anime_bin() {
    if [ -n "${TERMI_ANIME_BIN:-}" ] && [ -x "$TERMI_ANIME_BIN" ]; then
      echo "$TERMI_ANIME_BIN"; return 0
    fi
    if command -v termi-anime >/dev/null 2>&1; then
      command -v termi-anime; return 0
    fi
    if [ -x "$HOME/.local/bin/termi-anime" ]; then
      echo "$HOME/.local/bin/termi-anime"; return 0
    fi
    echo ""
  }
  __termi_anime_animate() {
    local ev="$1" code="$2" elapsed="$3" cmd="$4"
    local bin
    bin="$(__termi_anime_bin)"
    [ -n "$bin" ] || return 0
    "$bin" animate "$ev" --code "$code" --elapsed "$elapsed" --cmd "$cmd" 2>/dev/null
  }
  __termi_anime_preexec() {
    local cmd="$1"
    [[ "$cmd" == termi-anime* ]] && return 0
    __TERMI_ANIME_CMD="$cmd"
    __TERMI_ANIME_START=$SECONDS
    __TERMI_ANIME_RUNNING=1
    __TERMI_ANIME_IN_HOOK=1
    __termi_anime_animate start 0 0 "$cmd"
    __TERMI_ANIME_IN_HOOK=0
  }
  __termi_anime_precmd() {
    local ec=$?
    __TERMI_ANIME_IN_HOOK=1
    if [ "${__TERMI_ANIME_RUNNING:-0}" = "1" ]; then
      local elapsed=$(( SECONDS - ${__TERMI_ANIME_START:-$SECONDS} ))
      if [ "$ec" -eq 0 ]; then
        __termi_anime_animate ok "$ec" "$elapsed" "${__TERMI_ANIME_CMD:-}"
      else
        __termi_anime_animate fail "$ec" "$elapsed" "${__TERMI_ANIME_CMD:-}"
      fi
      __TERMI_ANIME_RUNNING=0
    fi
    local bin badge
    bin="$(__termi_anime_bin)"
    if [ -n "$bin" ]; then
      badge="$("$bin" prompt --exit "$ec" 2>/dev/null)"
      if [ -n "$badge" ]; then
        if [ -z "${__TERMI_ANIME_ORIG_PROMPT+x}" ]; then
          __TERMI_ANIME_ORIG_PROMPT="$PROMPT"
        fi
        PROMPT="$badge ${__TERMI_ANIME_ORIG_PROMPT:-%n@%m:%~%# }"
      fi
    fi
    __TERMI_ANIME_IN_HOOK=0
  }
  autoload -Uz add-zsh-hook
  add-zsh-hook preexec __termi_anime_preexec
  add-zsh-hook precmd __termi_anime_precmd
fi
# <<< termi-anime <<<
'''


POWERSHELL_MARK_START = "# >>> termi-anime >>>"
POWERSHELL_MARK_END = "# <<< termi-anime <<<"

# ASCII only: Windows PowerShell 5.1 reads profiles without a BOM as ANSI.
# The typed command travels in an environment variable, never on a command line,
# so quotes and shell metacharacters in it cannot be re-interpreted.
POWERSHELL_SNIPPET = r"""# >>> termi-anime >>>
# termi-anime shell hook (Windows PowerShell 5.1 and PowerShell 7+)
if (-not $global:__TermiAnime) {
  $global:__TermiAnime = @{
    Python = '@PYTHON@'; Launcher = '@LAUNCHER@'
    Prompt = $function:prompt; ReadLine = $null
    Running = $false; Line = ''; LastId = -1; LastError = $null; Badge = ''
  }
  $env:TERMI_ANIME_ENABLED = '1'
  function global:termi-anime { & $global:__TermiAnime.Python $global:__TermiAnime.Launcher @args }
  function global:__TermiAnimeRun([string]$Kind, [int]$Code, [double]$Elapsed) {
    $t = $global:__TermiAnime
    if (-not (Test-Path -LiteralPath $t.Launcher)) { return }
    $savedCode = $global:LASTEXITCODE
    $savedEncoding = [Console]::OutputEncoding
    try {
      [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
      $env:TERMI_ANIME_CMD = $t.Line
      $seconds = $Elapsed.ToString('0.00', [Globalization.CultureInfo]::InvariantCulture)
      $out = & $t.Python $t.Launcher animate $Kind --code $Code --elapsed $seconds --tty --badge
      if ($Kind -ne 'start') { $t.Badge = -join $out }
    } catch { } finally {
      Remove-Item Env:TERMI_ANIME_CMD -ErrorAction SilentlyContinue
      [Console]::OutputEncoding = $savedEncoding
      $global:LASTEXITCODE = $savedCode
    }
  }
  # PSReadLine may load after this hook, so the first prompt tries again
  function global:__TermiAnimeAttach {
    if ($global:__TermiAnime.ReadLine -or -not $function:PSConsoleHostReadLine) { return }
    $global:__TermiAnime.ReadLine = $function:PSConsoleHostReadLine
    function global:PSConsoleHostReadLine {
      $t = $global:__TermiAnime
      $line = & $t.ReadLine
      if ("$line".Trim() -and "$line" -notmatch '^\s*(termi-anime|exit)\b') {
        $t.Line = "$line"; $t.Running = $true
        $t.LastError = if ($global:Error.Count) { $global:Error[0] } else { $null }
        __TermiAnimeRun 'start' 0 0
      }
      $line
    }
  }
  __TermiAnimeAttach
  function global:prompt {
    $ok = $?
    $t = $global:__TermiAnime
    $last = Get-History -Count 1
    $isNew = $last -and $last.Id -ne $t.LastId
    if ($last) { $t.LastId = $last.Id }
    if (-not $t.ReadLine -and $isNew -and $last.CommandLine -notmatch '^\s*termi-anime\b') {
      $t.Line = $last.CommandLine; $t.Running = $true
    }
    if ($t.Running) {
      $t.Running = $false
      $elapsed = 0
      if ($isNew) { $elapsed = ($last.EndExecutionTime - $last.StartExecutionTime).TotalSeconds }
      if ($ok) { __TermiAnimeRun 'ok' 0 $elapsed }
      else {
        # a new error record means a cmdlet failed; otherwise a program returned non-zero
        $newError = $global:Error.Count -and -not [object]::ReferenceEquals($global:Error[0], $t.LastError)
        $code = if (-not $newError -and $global:LASTEXITCODE) { $global:LASTEXITCODE } else { 1 }
        __TermiAnimeRun 'fail' $code $elapsed
      }
    }
    __TermiAnimeAttach
    $base = & $t.Prompt
    if ($t.Badge) { "$($t.Badge) $base" } else { "$base" }
  }
}
# <<< termi-anime <<<
"""

SHELLS = ("bash", "zsh", "powershell", "pwsh")
LAUNCHER = STATE_DIR / "launch.py"


def ensure_launcher() -> Path:
    """Small script that runs this checkout; used where no shim is on PATH."""
    root = Path(__file__).resolve().parent.parent.parent
    content = (
        "import sys\n"
        f"sys.path.insert(0, {str(root)!a})\n"
        "from termi_anime.cli import main\n"
        "raise SystemExit(main())\n"
    )
    if not LAUNCHER.exists() or LAUNCHER.read_text(encoding="utf-8") != content:
        LAUNCHER.parent.mkdir(parents=True, exist_ok=True)
        LAUNCHER.write_text(content, encoding="utf-8")
    return LAUNCHER


def powershell_snippet() -> str:
    def quoted(path: object) -> str:
        return str(path).replace("'", "''")

    return (POWERSHELL_SNIPPET
            .replace("@PYTHON@", quoted(sys.executable))
            .replace("@LAUNCHER@", quoted(LAUNCHER)))


def _snippet_for(shell: str) -> tuple[str, str, str]:
    if shell == "bash":
        return BASH_SNIPPET, BASH_MARK_START, BASH_MARK_END
    if shell == "zsh":
        return ZSH_SNIPPET, ZSH_MARK_START, ZSH_MARK_END
    if shell in ("powershell", "pwsh"):
        return powershell_snippet(), POWERSHELL_MARK_START, POWERSHELL_MARK_END
    raise ValueError(f"unsupported shell: {shell}")


def _powershell_profile(exe: str) -> Path | None:
    """Ask PowerShell itself: Documents may be redirected (e.g. OneDrive)."""
    found = shutil.which(exe)
    if not found:
        return None
    command = "[Console]::OutputEncoding = [Text.Encoding]::UTF8; $PROFILE.CurrentUserCurrentHost"
    result = subprocess.run([found, "-NoProfile", "-NonInteractive", "-Command", command],
                            capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    text = result.stdout.strip().lstrip("\ufeff")
    return Path(text) if text else None


def rc_paths_for(shell: str) -> list[Path]:
    """Startup files to edit. "powershell" covers every installed PowerShell."""
    home = Path.home()
    if shell == "bash":
        if sys.platform == "darwin":
            # Terminal.app and iTerm2 open login shells, which skip ~/.bashrc
            logins = [home / n for n in (".bash_profile", ".bash_login", ".profile")]
            return [next((p for p in logins if p.exists()), logins[0])]
        return [home / ".bashrc"]
    if shell == "zsh":
        return [Path(os.environ.get("ZDOTDIR") or home) / ".zshrc"]
    if shell in ("powershell", "pwsh"):
        exes = ("pwsh",) if shell == "pwsh" else ("powershell", "pwsh")
        profiles = [p for p in map(_powershell_profile, exes) if p]
        if not profiles:
            raise RuntimeError("no PowerShell found on PATH")
        return profiles
    raise ValueError(f"unsupported shell: {shell}")


def _read_rc(path: Path) -> tuple[str, str]:
    """(text, encoding), so an existing profile keeps its encoding."""
    raw = path.read_bytes() if path.exists() else b""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16"), "utf-16"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-sig"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("latin-1"), "latin-1"


def _write_rc(path: Path, text: str, encoding: str, crlf: bool) -> None:
    if crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    path.write_bytes(text.encode(encoding))


def install_hook(shell: str, rc_path: Path | None = None) -> Path:
    snippet, start, end = _snippet_for(shell)
    path = rc_path or rc_paths_for(shell)[0]
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists()
    content, encoding = _read_rc(path)
    crlf = "\r\n" in content
    if is_new and shell in ("powershell", "pwsh"):
        encoding = "utf-8-sig"  # python path may contain non-ASCII characters
    if start in content and end in content:
        before = content.split(start)[0]
        after = content.split(end)[1]
        content = before.rstrip() + "\n\n" + snippet + after.lstrip("\r\n")
    else:
        content = content.rstrip() + "\n\n" + snippet
    _write_rc(path, content.lstrip("\r\n"), encoding, crlf)
    return path


def remove_hook(shell: str, rc_path: Path | None = None) -> Path:
    # only the markers matter here, so this also works for hooks from old versions
    start, end = BASH_MARK_START, BASH_MARK_END
    path = rc_path or rc_paths_for(shell)[0]
    if not path.exists():
        return path
    content, encoding = _read_rc(path)
    if start in content and end in content:
        before = content.split(start)[0]
        after = content.split(end)[1]
        _write_rc(path, (before.rstrip() + "\n" + after.lstrip("\r\n")).strip() + "\n", encoding, "\r\n" in content)
    return path
