"""Keep tests away from the developer's real pet, shell files and speakers."""
import os
import tempfile

_home = tempfile.mkdtemp(prefix="termi-anime-test-")
os.environ["TERMI_ANIME_HOME"] = os.path.join(_home, "state")
os.environ["HOME"] = os.environ["USERPROFILE"] = _home
os.environ.pop("ZDOTDIR", None)
os.environ["TERMI_ANIME_SOUND"] = "off"
