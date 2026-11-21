"""Finding Qt's own folders when Qt can't (KI-034).

Qt reads its plugin and translation folders from PySide6's configuration, which cuts a
path off at its first comma. A checkout or install under a folder whose name has a comma
then finds no platform plugin, and the app can't start, nor any Qt catalog.
"""

from __future__ import annotations

from pathlib import Path


def _bundled(name: str) -> Path | None:
    """Return PySide6's own ``name`` folder, or ``None`` if it has none.

    PySide6's wheels put it at ``PySide6/name`` on Windows and ``PySide6/Qt/name`` on
    Linux and macOS.
    """
    import PySide6

    package = Path(PySide6.__file__).parent
    return next((f for f in (package / name, package / "Qt" / name) if f.is_dir()), None)


def missing_plugin_folder() -> Path | None:
    """Return PySide6's own plugin folder when Qt's configured one doesn't exist.

    ``None`` when Qt's folder exists, or PySide6 has no plugin folder of its own (a
    packaged build, which places its plugins itself).
    """
    from PySide6.QtCore import QLibraryInfo

    configured = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
    return None if configured.is_dir() else _bundled("plugins")


def add_missing_plugin_folder() -> None:
    """Point Qt at PySide6's plugins if it can't find them; call before QApplication."""
    from PySide6.QtCore import QCoreApplication

    folder = missing_plugin_folder()
    if folder is not None:
        QCoreApplication.addLibraryPath(str(folder))


def translations_folder() -> Path:
    """Return Qt's translations folder, PySide6's own when Qt's configured one is missing."""
    from PySide6.QtCore import QLibraryInfo

    configured = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath))
    if configured.is_dir():
        return configured
    return _bundled("translations") or configured
