"""KI-034: Qt is pointed at PySide6's own folders only when it can't find them itself."""

from __future__ import annotations

from pathlib import Path

import pytest

from caddcalc.gui import qt_paths

pytestmark = pytest.mark.gui


def test_qt_finds_a_platform_plugin_wherever_the_checkout_is() -> None:
    from PySide6.QtCore import QCoreApplication

    folders = [Path(p) for p in QCoreApplication.libraryPaths()]
    assert any((folder / "platforms").is_dir() for folder in folders)


def test_nothing_is_added_when_qt_s_own_folder_exists(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from PySide6.QtCore import QLibraryInfo

    monkeypatch.setattr(QLibraryInfo, "path", lambda _which: str(tmp_path))
    assert qt_paths.missing_plugin_folder() is None
    assert qt_paths.translations_folder() == tmp_path


def test_pyside6_s_folder_is_used_when_qt_s_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import PySide6
    from PySide6.QtCore import QLibraryInfo

    monkeypatch.setattr(QLibraryInfo, "path", lambda _which: str(tmp_path / "H:" / "nowhere"))
    plugins = qt_paths.missing_plugin_folder()
    assert plugins is not None
    assert plugins.is_relative_to(Path(PySide6.__file__).parent)
    assert (plugins / "platforms").is_dir()
    translations = qt_paths.translations_folder()
    assert translations.is_relative_to(Path(PySide6.__file__).parent)
    assert any(translations.glob("qtbase_*.qm"))
