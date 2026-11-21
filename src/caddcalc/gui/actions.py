"""The app's shared commands, one ``QAction`` each (ADR-0015 §5).

The main window's menu bar and the welcome screen's top bar use the same objects, so a
command is defined, enabled, and tested once. Each carries its Qt menu role, so on macOS
Qt moves About, Preferences, and Quit to the application menu, as that platform expects.
"""

from __future__ import annotations

from html import escape

import PySide6
from PySide6.QtCore import QObject, QSize, qVersion
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QApplication, QMenuBar, QMessageBox, QWidget

from caddcalc import __version__
from caddcalc.core.formatting import DISCLAIMER
from caddcalc.core.i18n import _
from caddcalc.gui.branding import GENERIC, PRODUCT_NAME, Branding
from caddcalc.gui.preference_keys import REGISTRY
from caddcalc.gui.preferences import PreferencesDialog, PreferenceSession
from caddcalc.gui.theme import Theme
from caddcalc.preferences import PreferenceStore

PREFERENCES_KEYS = (QKeySequence("Ctrl+,"),)
"""Preferences' keys where the platform has none, as on Windows (ADR-0025 §9)."""
GENERIC_ABOUT = "<p>Open-source calculators for computer-aided drafting and design.</p>"
"""The public build's description in About; a branding pack may replace it."""
ABOUT_ICON = 64
"""The app icon's size in About, in logical pixels: a dialog icon's usual size."""


def about_html(branding: Branding) -> str:
    """Return the About text: the name and version, the description, and the terms.

    A branding pack replaces the description. The version, the license, the disclaimer,
    the link to the source code, and the third-party credits are always shown.
    """
    return (
        f"<h3>{escape(PRODUCT_NAME)} {escape(__version__)}</h3>"
        + (branding.about_html if branding.about_html is not None else GENERIC_ABOUT)
        + "<p>Licensed under the Apache License, Version 2.0. See LICENSE.md. The name "
        "and logo are trademarks: see TRADEMARKS.md. Welcome art © inmymoonsuit, not "
        "under that license: see ART-LICENSE.md.</p>"
        f"<p>{escape(_(DISCLAIMER))}</p>"
        '<p><a href="https://github.com/inmymoonsuit/CADD-Calculator">'
        "github.com/inmymoonsuit/CADD-Calculator</a></p>"
        '<p>Icons: <a href="https://tabler.io/icons">Tabler Icons</a>, MIT License. '
        'Display typeface: <a href="https://github.com/phoikoi/VT323">VT323</a> by Peter '
        "Hull, SIL Open Font License 1.1. "
        "Third-party notices are in THIRD_PARTY_NOTICES.md.</p>" + qt_credit()
    )


def qt_credit() -> str:
    """Return About's line for Qt and PySide6, at the versions the app runs on.

    LGPL-3.0 §4(c): an app that shows copyright notices while it runs shows the library's,
    with where its license is (THIRD_PARTY_NOTICES.md, "Qt and Qt for Python").
    """
    return (
        f"<p>Built with Qt {escape(qVersion())} and Qt for Python (PySide6) "
        f"{escape(PySide6.__version__)}, © The Qt Company Ltd. and other "
        "contributors, under the GNU LGPL v3. The license texts are in the licenses folder, "
        "and how to replace or rebuild them is in THIRD_PARTY_NOTICES.md.</p>"
    )


class AppActions(QObject):
    """The app-wide commands, shared by every window that shows them.

    About, Preferences and Quit are handled here, because they concern the whole app;
    About and Preferences open over whichever window is active. The main window connects
    Welcome Screen, which it owns. The commands carry the session's preferences and its
    theme, so every window reaches them here.
    """

    def __init__(
        self,
        branding: Branding = GENERIC,
        parent: QObject | None = None,
        *,
        preferences: PreferenceSession | None = None,
    ) -> None:
        """Create the commands for an app shown as ``branding``.

        Args:
            branding: The edition shown.
            parent: The owning object.
            preferences: The session's preferences; without them, defaults held in memory,
                with a theme that follows the system.
        """
        super().__init__(parent)
        self.branding = branding
        self.session = (
            preferences
            if preferences is not None
            else PreferenceSession(PreferenceStore(None, REGISTRY), Theme(self), self)
        )
        self.theme = self.session.theme
        self.about = QAction(f"&About {PRODUCT_NAME}", self)
        self.about.setMenuRole(QAction.MenuRole.AboutRole)
        self.about.triggered.connect(self.show_about)
        self.quit = QAction("E&xit", self)
        self.quit.setMenuRole(QAction.MenuRole.QuitRole)
        self.quit.setShortcuts(QKeySequence.StandardKey.Quit)
        self.quit.triggered.connect(QApplication.closeAllWindows)
        self.welcome = QAction("&Welcome Screen", self)
        self.welcome.setMenuRole(QAction.MenuRole.NoRole)
        self.preferences = QAction("&Preferences…", self)
        self.preferences.setMenuRole(QAction.MenuRole.PreferencesRole)
        keys = QKeySequence.keyBindings(QKeySequence.StandardKey.Preferences)
        self.preferences.setShortcuts(keys or list(PREFERENCES_KEYS))
        self.preferences.triggered.connect(self.show_preferences)
        self._dialog: PreferencesDialog | None = None

    def menus(self) -> tuple[tuple[str, tuple[QAction, ...]], ...]:
        """Return the menus in order, File then Help."""
        return (("&File", (self.preferences, self.quit)), ("&Help", (self.welcome, self.about)))

    def fill(self, bar: QMenuBar) -> None:
        """Add the menus to ``bar``."""
        for title, actions in self.menus():
            menu = bar.addMenu(title)
            for action in actions:
                menu.addAction(action)

    def about_box(self, parent: QWidget | None) -> QMessageBox:
        """Return About: the version, the license, and the terms, beside the app icon."""
        box = QMessageBox(parent)
        box.setWindowTitle(f"About {PRODUCT_NAME}")
        box.setText(about_html(self.branding))
        icon = QApplication.windowIcon()
        ratio = parent.devicePixelRatioF() if parent is not None else 1.0
        box.setIconPixmap(icon.pixmap(QSize(ABOUT_ICON, ABOUT_ICON), ratio))
        box.setStandardButtons(QMessageBox.StandardButton.Ok)
        return box

    def show_about(self) -> None:
        """Show About over the active window."""
        self.about_box(QApplication.activeWindow()).exec()

    def show_preferences(self) -> PreferencesDialog:
        """Show Preferences over the active window, or raise it if it's open already."""
        if self._dialog is None:
            self._dialog = PreferencesDialog(self.session, QApplication.activeWindow())
            self._dialog.destroyed.connect(self._forget_dialog)
        self._dialog.show()
        self._dialog.raise_()
        self._dialog.activateWindow()
        return self._dialog

    def _forget_dialog(self) -> None:
        self._dialog = None
