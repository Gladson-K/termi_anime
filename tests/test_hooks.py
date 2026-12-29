from pathlib import Path
from termi_anime.shell.hooks import install_hook, remove_hook, BASH_MARK_START, BASH_MARK_END


def test_install_and_remove_hook(tmp_path: Path):
    rc = tmp_path / ".bashrc"
    rc.write_text("export FOO=1\n")
    install_hook("bash", rc_path=rc)
    content = rc.read_text()
    assert BASH_MARK_START in content
    assert BASH_MARK_END in content
    assert "export FOO=1" in content
    # idempotent-ish reinstall
    install_hook("bash", rc_path=rc)
    content2 = rc.read_text()
    assert content2.count(BASH_MARK_START) == 1
    remove_hook("bash", rc_path=rc)
    content3 = rc.read_text()
    assert BASH_MARK_START not in content3
    assert "export FOO=1" in content3


def test_powershell_hook_keeps_profile_encoding(tmp_path: Path):
    for encoding in ("utf-8-sig", "utf-16"):
        rc = tmp_path / f"{encoding}.ps1"
        rc.write_bytes("$name = 'Jörg'\r\n".encode(encoding))
        install_hook("powershell", rc_path=rc)
        install_hook("powershell", rc_path=rc)
        text = rc.read_bytes().decode(encoding)
        assert text.startswith("$name = 'Jörg'")
        assert text.count(BASH_MARK_START) == 1
        assert "@PYTHON@" not in text and "@LAUNCHER@" not in text
        assert "\n" not in text.replace("\r\n", "")
        remove_hook("powershell", rc_path=rc)
        assert rc.read_bytes().decode(encoding).strip() == "$name = 'Jörg'"


def test_powershell_snippet_is_ascii():
    # Windows PowerShell 5.1 misreads anything else in a profile without a BOM
    from termi_anime.shell.hooks import POWERSHELL_SNIPPET
    assert POWERSHELL_SNIPPET.isascii()


def test_macos_bash_uses_login_file(tmp_path: Path, monkeypatch):
    from termi_anime.shell import hooks
    monkeypatch.setattr(hooks.sys, "platform", "darwin")
    monkeypatch.setattr(hooks.Path, "home", classmethod(lambda cls: tmp_path))
    assert hooks.rc_paths_for("bash") == [tmp_path / ".bash_profile"]
    (tmp_path / ".profile").write_text("")
    assert hooks.rc_paths_for("bash") == [tmp_path / ".profile"]  # must not be shadowed


def test_zsh_hook_does_not_replace_user_functions():
    from termi_anime.shell.hooks import ZSH_SNIPPET
    assert "\n  preexec() {" not in ZSH_SNIPPET
    assert "add-zsh-hook precmd __termi_anime_precmd" in ZSH_SNIPPET
