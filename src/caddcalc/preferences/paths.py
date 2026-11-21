"""Where the preferences file is (ADR-0025 §4).

Pure: the caller passes the platform, the environment and the home folder, so every
branch can be tested from every platform, and the test suite can't reach a real profile.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from caddcalc.core.i18n import _
from caddcalc.preferences.model import PreferenceProblem

FILE_NAME = "preferences.json"
ENV_VAR = "CADDCALC_CONFIG_DIR"
"""An absolute folder that overrides the platform's: the portable mode, and the tests'."""


@dataclass(frozen=True)
class FolderNames:
    """The app's folder name on each platform, from the product's name."""

    windows_macos: str
    linux: str


def config_dir(
    platform: str, env: Mapping[str, str], home: Path | None, names: FolderNames
) -> tuple[Path | None, PreferenceProblem | None]:
    """Return the preferences' folder, or None and why there's none.

    Args:
        platform: ``sys.platform``.
        env: The environment.
        home: The home folder, or None if there's none.
        names: The folder's names.

    A variable that's set must hold an absolute path. An override that can't be used
    never falls back to the platform's folder.
    """
    override = env.get(ENV_VAR, "")
    if override:
        return _absolute(Path(override))
    if platform == "win32":
        appdata = env.get("APPDATA", "")
        return _absolute(Path(appdata) / names.windows_macos) if appdata else _none()
    if home is None or not home.is_absolute():
        return _none()
    if platform == "darwin":
        return home / "Library" / "Application Support" / names.windows_macos, None
    xdg = env.get("XDG_CONFIG_HOME", "")
    if xdg and Path(xdg).is_absolute():
        return Path(xdg) / names.linux, None
    return home / ".config" / names.linux, None


def _absolute(folder: Path) -> tuple[Path | None, PreferenceProblem | None]:
    return (folder, None) if folder.is_absolute() else _none()


def _none() -> tuple[None, PreferenceProblem]:
    message = _(
        "There's no folder to save your preferences in, so changes this session won't be saved."
    )
    return None, PreferenceProblem("no_folder", None, message)
