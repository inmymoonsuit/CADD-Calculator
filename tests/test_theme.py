"""The colour scheme's Theme and its Fusion fallback (ADR-0025 §8).

Offscreen, Qt ignores a requested scheme, so these run the fallback path; the native path
runs through a stand-in for Qt's style hints.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import pytest

from caddcalc.gui.branding import GENERIC

if TYPE_CHECKING:
    from caddcalc.gui.icons import Scheme

pytestmark = [pytest.mark.gui, pytest.mark.usefixtures("qt")]

ROOT = Path(__file__).resolve().parents[1]


def settle() -> None:
    """Deliver the request and the theme's check of it, as the event loop would."""
    from PySide6.QtWidgets import QApplication

    for _turn in range(3):
        QApplication.processEvents()


@pytest.fixture
def theme() -> Iterator[Any]:
    """A theme for the test, leaving the app's style and palette as it found them."""
    from caddcalc.gui.theme import Theme

    made = Theme()
    yield made
    made.restore()
    settle()


def lightness(color: Any) -> int:
    return int(color.lightness())


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_fallback_palette_is_readable_and_reads_as_its_scheme(scheme: Scheme) -> None:
    """Every text role meets 4.5:1 on its surface, and the window differs from the fields."""
    from PySide6.QtGui import QPalette

    from caddcalc.gui.icons import DARK_BELOW
    from caddcalc.gui.style_tokens import contrast, luminance
    from caddcalc.gui.theme import fallback_palette

    palette, role = fallback_palette(scheme), QPalette.ColorRole
    pairs = [
        (role.Text, role.Base),
        (role.WindowText, role.Window),
        (role.ButtonText, role.Button),
        (role.HighlightedText, role.Highlight),
        (role.PlaceholderText, role.Base),
        (role.Link, role.Base),
        (role.ToolTipText, role.ToolTipBase),
    ]
    for text, surface in pairs:
        ratio = contrast(
            luminance(palette.color(text).name()), luminance(palette.color(surface).name())
        )
        assert ratio >= 4.5, (scheme, text.name, surface.name, round(ratio, 2))
    assert palette.color(role.Window) != palette.color(role.Base), "the fields stand out"
    dark = lightness(palette.color(role.Window)) < DARK_BELOW
    assert dark == (scheme == "dark"), "current_scheme() reads the palette"
    disabled = palette.color(QPalette.ColorGroup.Disabled, role.Text)
    assert disabled != palette.color(QPalette.ColorGroup.Active, role.Text)


def test_an_ignored_request_falls_back_and_match_system_leaves_it(theme: Any) -> None:
    from PySide6.QtWidgets import QApplication

    from caddcalc.gui.icons import current_scheme

    style = QApplication.style().name()
    shown: list[str] = []
    theme.changed.connect(shown.append)
    for choice, scheme in [("dark", "dark"), ("light", "light"), ("dark", "dark")]:
        theme.apply(choice)
        settle()
        assert (theme.fallback, theme.scheme, current_scheme()) == (True, scheme, scheme)
        assert QApplication.style().name() == "fusion"
    theme.apply("system")
    settle()
    assert not theme.fallback and theme.scheme == "light", "offscreen's own palette"
    assert QApplication.style().name() == style
    assert shown == ["dark", "light", "dark", "light"], "each change, once"


def test_leaving_the_fallback_restores_the_style_the_app_started_with() -> None:
    from PySide6.QtWidgets import QApplication

    from caddcalc.gui.theme import Theme

    app = QApplication.instance()
    assert isinstance(app, QApplication)
    original = app.style().name()
    app.setStyle("Windows")
    try:
        theme = Theme()
        theme.apply("dark")
        settle()
        assert app.style().name() == "fusion"
        theme.apply("system")
        settle()
        assert app.style().name() == "windows"
        assert app.palette().resolveMask() == 0, "the palette is the platform's again"
    finally:
        app.setStyle(original)


class Hints:
    """A stand-in for Qt's style hints, as a platform that honours the request.

    It draws a scheme by giving the app the fallback's palette, as a native style would,
    unless ``draws`` is False, as windowsvista reports Dark while drawing light.
    """

    def __init__(self, *, draws: bool = True, high_contrast: bool = False) -> None:
        from PySide6.QtCore import QObject, Qt, Signal

        class Signals(QObject):
            colorSchemeChanged = Signal(object)  # noqa: N815 (Qt's name)
            contrastPreferenceChanged = Signal(object)  # noqa: N815 (Qt's name)

        self.signals = Signals()
        self.colorSchemeChanged = self.signals.colorSchemeChanged
        self._scheme = Qt.ColorScheme.Unknown if high_contrast else Qt.ColorScheme.Light
        self.draws = draws
        self.high = high_contrast

    def colorScheme(self) -> Any:  # noqa: N802 (Qt's name)
        return self._scheme

    def setColorScheme(self, scheme: Any) -> None:  # noqa: N802 (Qt's name)
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication

        from caddcalc.gui.theme import fallback_palette

        if self.high:
            return
        self._scheme = scheme
        if self.draws:
            dark = scheme == Qt.ColorScheme.Dark
            QApplication.setPalette(fallback_palette("dark" if dark else "light"))
        self.colorSchemeChanged.emit(scheme)

    def unsetColorScheme(self) -> None:  # noqa: N802 (Qt's name)
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QPalette
        from PySide6.QtWidgets import QApplication

        if self.high:
            return
        QApplication.setPalette(QPalette())
        self._scheme = Qt.ColorScheme.Light
        self.colorSchemeChanged.emit(self._scheme)

    def accessibility(self) -> Any:
        from PySide6.QtCore import Qt

        hints = self

        class Accessibility:
            contrastPreferenceChanged = hints.signals.contrastPreferenceChanged  # noqa: N815

            def contrastPreference(self) -> Any:  # noqa: N802 (Qt's name)
                preference = Qt.ContrastPreference
                return preference.HighContrast if hints.high else preference.NoPreference

        return Accessibility()


def native_theme(hints: Hints) -> Any:
    from PySide6.QtGui import QStyleHints

    from caddcalc.gui.theme import Theme

    return Theme(hints=cast("QStyleHints", hints))


def test_where_the_platform_honours_the_request_the_theme_stays_native() -> None:
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QApplication

    theme = native_theme(Hints())
    try:
        theme.apply("dark")
        settle()
        assert (theme.fallback, theme.scheme) == (False, "dark")
        theme.apply("system")
        settle()
        assert (theme.fallback, theme.scheme) == (False, "light")
    finally:
        QApplication.setPalette(QPalette())


def test_a_hint_the_palette_contradicts_counts_as_ignored() -> None:
    """Some styles report Dark while drawing light, as windowsvista and gtk3 do (§8)."""
    theme = native_theme(Hints(draws=False))
    try:
        theme.apply("dark")
        settle()
        assert (theme.fallback, theme.scheme) == (True, "dark")
    finally:
        theme.restore()
        settle()


def test_high_contrast_beats_the_choice_with_no_fallback() -> None:
    from caddcalc.gui.preferences import AppearancePage

    theme = native_theme(Hints(high_contrast=True))
    theme.apply("dark")
    settle()
    assert theme.high_contrast and not theme.fallback
    assert theme.scheme == "light", "the system's, whatever the choice"
    page = AppearancePage(theme)
    assert not page.contrast_note.isHidden(), "the page says why"
    page.deleteLater()


def test_a_choice_must_be_a_colour_scheme(theme: Any) -> None:
    from caddcalc.core.errors import UsageError

    with pytest.raises(UsageError, match="isn't a colour scheme"):
        theme.apply("sepia")


def test_switching_leaves_no_colour_of_the_other_scheme_anywhere(theme: Any) -> None:
    """Light, Dark, System and back, over the window, an open welcome card and the dialog.

    Every widget's surfaces read as the scheme shown, so no explicit palette is stuck in
    the other scheme, and no style sheet keeps the other scheme's secondary text.
    """
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QApplication

    from caddcalc.gui.actions import AppActions
    from caddcalc.gui.icons import DARK_BELOW
    from caddcalc.gui.preference_keys import REGISTRY
    from caddcalc.gui.preferences import PreferenceSession
    from caddcalc.gui.ui_style import secondary_text
    from caddcalc.gui.welcome import WelcomeScreen
    from caddcalc.gui.window import MainWindow
    from caddcalc.preferences import PreferenceStore

    session = PreferenceSession(PreferenceStore(None, REGISTRY), theme)
    actions = AppActions(GENERIC, preferences=session)
    window = MainWindow(actions=actions)
    window.show()
    welcome = WelcomeScreen(GENERIC, actions, window)
    welcome.show()
    dialog = actions.show_preferences()
    role = QPalette.ColorRole
    for choice, scheme in [
        ("light", "light"),
        ("dark", "dark"),
        ("system", "light"),
        ("dark", "dark"),
    ]:
        theme.apply(choice)
        settle()
        assert theme.scheme == scheme
        other = secondary_text("light" if scheme == "dark" else "dark")
        for widget in QApplication.allWidgets():
            palette = widget.palette()
            for surface in (role.Window, role.Base):
                dark = lightness(palette.color(surface)) < DARK_BELOW
                where = (choice, surface.name, type(widget).__name__, widget.objectName())
                assert dark == (scheme == "dark"), where
            assert other.casefold() not in widget.styleSheet().casefold(), type(widget).__name__
    dialog.close()
    welcome.close()
    window.close()


def test_only_the_theme_asks_qt_for_a_scheme() -> None:
    """One writer of the scheme: nothing else requests it or listens to Qt's hint."""
    calls = ("setColorScheme", "unsetColorScheme", "colorSchemeChanged")
    found = [
        path.name
        for path in (ROOT / "src" / "caddcalc").rglob("*.py")
        if any(call in path.read_text(encoding="utf-8") for call in calls)
    ]
    assert found == ["theme.py"]
