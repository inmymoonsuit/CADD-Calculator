"""The app's colour scheme: the user's choice, applied natively or by a fallback.

ADR-0025 §8. The ``Theme`` alone asks Qt for a scheme. Where the platform ignores an
explicit Light or Dark, it switches to Fusion with a palette built from the UI palette,
so the choice still works, without the native look (M5). Everything else reads the
scheme from the app's palette (``icons.current_scheme``) and listens to ``changed``.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QGuiApplication, QPalette, QStyleHints
from PySide6.QtWidgets import QApplication

from caddcalc.core.errors import UsageError
from caddcalc.gui.icons import Scheme, current_scheme
from caddcalc.gui.preference_keys import COLOR_SCHEME
from caddcalc.gui.style_tokens import blend, palette_color
from caddcalc.gui.ui_style import secondary_text

FALLBACK_STYLE = "Fusion"
"""The style that draws a palette as given on every platform."""
WINDOW_TINT = 0.06
"""The text role's opacity over the background for the fallback's window and buttons.

So the window and the fields differ, in dark too (ADR-0016's role-plus-opacity pattern).
"""
ALTERNATE_TINT = 0.03
"""The text role's opacity over the background for alternate rows."""
_REQUESTS = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}


def fallback_colors(scheme: Scheme) -> dict[QPalette.ColorRole, str]:
    """Return the fallback's colour for each palette role in ``scheme``, from the UI palette.

    A role not listed is derived by ``QPalette`` from the button and window colours.
    """
    role = QPalette.ColorRole
    text, surface = palette_color("text", scheme), palette_color("background", scheme)
    window = blend(text, surface, WINDOW_TINT)
    selection, on_selection = palette_color("primary", scheme), palette_color("on_primary", scheme)
    link = palette_color("link", scheme)
    return {
        role.Window: window,
        role.WindowText: text,
        role.Button: window,
        role.ButtonText: text,
        role.Base: surface,
        role.AlternateBase: blend(text, surface, ALTERNATE_TINT),
        role.Text: text,
        role.PlaceholderText: secondary_text(scheme),
        role.ToolTipBase: surface,
        role.ToolTipText: text,
        role.Highlight: selection,
        role.HighlightedText: on_selection,
        role.Accent: selection,
        role.BrightText: on_selection,
        role.Link: link,
        role.LinkVisited: link,
    }


DISABLED_ROLES = (
    QPalette.ColorRole.WindowText,
    QPalette.ColorRole.Text,
    QPalette.ColorRole.ButtonText,
)
"""The roles drawn in the muted colour when disabled, as the palette's rules give it."""


def fallback_palette(scheme: Scheme) -> QPalette:
    """Return the fallback's full palette for ``scheme``, the disabled group included."""
    colors = fallback_colors(scheme)
    role = QPalette.ColorRole
    palette = QPalette(QColor(colors[role.Button]), QColor(colors[role.Window]))
    for color_role, color in colors.items():
        palette.setColor(color_role, QColor(color))
    muted = QColor(palette_color("muted", scheme))
    for color_role in DISABLED_ROLES:
        palette.setColor(QPalette.ColorGroup.Disabled, color_role, muted)
    return palette


class Theme(QObject):
    """The colour scheme the user chose, and the one the app shows.

    ``apply`` takes a choice from the colour-scheme preference's ids. Match system follows
    the OS live and is always native. Light or Dark is asked of Qt; once the request is
    delivered, if the palette disagrees with it, or the hint stays Unknown, the platform
    ignored it, and the Theme falls back to Fusion with ``fallback_palette``. It leaves
    the fallback when the choice returns to Match system, when high contrast is on, or
    when the platform later reports the requested scheme.

    Attributes:
        changed: Emitted with the scheme shown, ``"light"`` or ``"dark"``, when it changes.
    """

    changed = Signal(str)

    def __init__(self, parent: QObject | None = None, *, hints: QStyleHints | None = None) -> None:
        """Follow the system until ``apply`` is called.

        Args:
            parent: The owning object.
            hints: Qt's style hints; a test passes a stand-in for the platform.
        """
        super().__init__(parent)
        self._hints = hints if hints is not None else QGuiApplication.styleHints()
        self._choice: str = COLOR_SCHEME.default
        self._native_style = _app().style().name()
        self._fallback = False
        self._scheme = current_scheme()
        self._hints.colorSchemeChanged.connect(self._on_hint_changed)
        accessibility = getattr(self._hints, "accessibility", None)  # Qt 6.10+
        if accessibility is not None:
            accessibility().contrastPreferenceChanged.connect(self._settle_soon)

    @property
    def choice(self) -> str:
        """The choice applied last: ``"system"``, ``"light"`` or ``"dark"``."""
        return self._choice

    @property
    def scheme(self) -> Scheme:
        """The scheme shown now."""
        return current_scheme()

    @property
    def fallback(self) -> bool:
        """Whether the Fusion fallback is drawing the choice."""
        return self._fallback

    @property
    def high_contrast(self) -> bool:
        """Whether the system asks for high contrast, which beats the choice."""
        accessibility = getattr(self._hints, "accessibility", None)  # Qt 6.10+
        preference = getattr(Qt, "ContrastPreference", None)
        if accessibility is None or preference is None:
            return False
        return bool(accessibility().contrastPreference() == preference.HighContrast)

    def apply(self, choice: str) -> None:
        """Show ``choice``, at once natively, or once checked by the fallback.

        Raises:
            UsageError: ``choice`` isn't one of the colour-scheme preference's ids.
        """
        if not COLOR_SCHEME.kind.accepts(choice):
            raise UsageError(f"{choice!r} isn't a colour scheme; expected {COLOR_SCHEME.kind.ids}")
        self._choice = choice
        # Judged afresh: a platform that ignored one choice may honour the next natively.
        self._leave_fallback()
        if choice == "system":
            self._hints.unsetColorScheme()
        else:
            self._hints.setColorScheme(_REQUESTS[choice])
        self._settle_soon()

    def restore(self) -> None:
        """Put back the style and palette the app started with, and follow the system."""
        self._leave_fallback()
        if self._choice != "system":
            self._choice = "system"  # so a check still pending doesn't fall back again
            self._hints.unsetColorScheme()

    def _on_hint_changed(self, *_args: object) -> None:
        # The platform caught up with the request: try native again. The check re-enters
        # the fallback if the palette still disagrees.
        if self._fallback and self._hints.colorScheme() == _REQUESTS.get(self._choice):
            self._leave_fallback()
        self._settle_soon()

    def _settle_soon(self, *_args: object) -> None:
        # Never straight after the request: some platforms deliver it later (ADR-0025 §8).
        QTimer.singleShot(0, self, self._settle)

    def _settle(self) -> None:
        if self._choice == "system" or self.high_contrast:
            self._leave_fallback()
        elif not self._fallback and self._ignored():
            self._enter_fallback()
        scheme = current_scheme()
        if scheme != self._scheme:
            self._scheme = scheme
            self.changed.emit(scheme)

    def _ignored(self) -> bool:
        return (
            self._hints.colorScheme() == Qt.ColorScheme.Unknown or current_scheme() != self._choice
        )

    def _enter_fallback(self) -> None:
        app = _app()
        if app.style().name().casefold() != FALLBACK_STYLE.casefold():
            app.setStyle(FALLBACK_STYLE)
        app.setPalette(fallback_palette("dark" if self._choice == "dark" else "light"))
        self._fallback = True

    def _leave_fallback(self) -> None:
        # An application palette survives unsetColorScheme, so it's reset; and the style
        # the app started with comes back (ADR-0025 §8).
        if not self._fallback:
            return
        app = _app()
        app.setStyle(self._native_style)
        app.setPalette(QPalette())
        self._fallback = False


def _app() -> QApplication:
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        raise UsageError("the theme needs a QApplication")
    return app
