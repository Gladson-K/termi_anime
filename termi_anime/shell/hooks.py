from __future__ import annotations

import os
from pathlib import Path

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
    __TERMI_ANIME_ACTIVE=1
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
      PROMPT_COMMAND="__termi_anime_precmd${PROMPT_COMMAND:+; $PROMPT_COMMAND}"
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
  preexec() {
    local cmd="$1"
    [[ "$cmd" == termi-anime* ]] && return 0
    __TERMI_ANIME_CMD="$cmd"
    __TERMI_ANIME_START=$SECONDS
    __TERMI_ANIME_RUNNING=1
    __TERMI_ANIME_IN_HOOK=1
    __termi_anime_animate start 0 0 "$cmd"
    __TERMI_ANIME_IN_HOOK=0
  }
  precmd() {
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
fi
# <<< termi-anime <<<
'''


def _snippet_for(shell: str) -> tuple[str, str, str]:
    if shell == "bash":
        return BASH_SNIPPET, BASH_MARK_START, BASH_MARK_END
    if shell == "zsh":
        return ZSH_SNIPPET, ZSH_MARK_START, ZSH_MARK_END
    raise ValueError(f"unsupported shell: {shell}")


def rc_path_for(shell: str) -> Path:
    home = Path.home()
    if shell == "bash":
        return home / ".bashrc"
    if shell == "zsh":
        return home / ".zshrc"
    raise ValueError(f"unsupported shell: {shell}")


def install_hook(shell: str, rc_path: Path | None = None) -> Path:
    snippet, start, end = _snippet_for(shell)
    path = rc_path or rc_path_for(shell)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = path.read_text() if path.exists() else ""
    if start in content and end in content:
        before = content.split(start)[0]
        after = content.split(end)[1]
        content = before.rstrip() + "\n\n" + snippet + after.lstrip("\n")
    else:
        content = content.rstrip() + "\n\n" + snippet
    path.write_text(content)
    return path


def remove_hook(shell: str, rc_path: Path | None = None) -> Path:
    _, start, end = _snippet_for(shell)
    path = rc_path or rc_path_for(shell)
    if not path.exists():
        return path
    content = path.read_text()
    if start in content and end in content:
        before = content.split(start)[0]
        after = content.split(end)[1]
        path.write_text((before.rstrip() + "\n" + after.lstrip("\n")).rstrip() + "\n")
    return path
