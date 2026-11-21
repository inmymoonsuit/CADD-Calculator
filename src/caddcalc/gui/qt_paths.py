"""Finding Qt's plugins when Qt can't (KI-034).

Qt reads its plugin folder from PySide6's configuration, which cuts a path off at its
first comma. A checkout or install under a folder whose name has a comma then finds no
platform plugin, and the app can't start.
"""

from __future__ import annotations

from pathlib import Path


def missing_plugin_folder() -> Path | None:
    """Return PySide6's own plugin folder when Qt's configured one doesn't exist.

    ``None`` when Qt's folder exists, or PySide6 has no plugin folder of its own (a
    packaged build, which places its plugins itself).
    """
    import PySide6
    from PySide6.QtCore import QLibraryInfo

    configured = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
    bundled = Path(PySide6.__file__).parent / "plugins"
    if configured.is_dir() or not bundled.is_dir():
        return None
    return bundled


def add_missing_plugin_folder() -> None:
    """Point Qt at PySide6's plugins if it can't find them; call before QApplication."""
    from PySide6.QtCore import QCoreApplication

    folder = missing_plugin_folder()
    if folder is not None:
        QCoreApplication.addLibraryPath(str(folder))
