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
