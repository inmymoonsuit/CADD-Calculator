"""The session's preferences: its values, the store that saves them, and what they drive."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal

from caddcalc.gui.preference_keys import COLOR_SCHEME
from caddcalc.gui.theme import Theme
from caddcalc.preferences import Preference, PreferenceProblem, Preferences, PreferenceStore


class PreferenceSession(QObject):
    """The values the app shows, which a failed save never undoes (ADR-0025 §5).

    ``set`` applies a change at once, then saves it. Each kind of problem is told once a
    session, through ``noticed``, and kept in ``notices`` for a window that opens later.

    Attributes:
        noticed: Emitted with a problem's message, the first time its kind occurs.
    """

    noticed = Signal(str)

    def __init__(self, store: PreferenceStore, theme: Theme, parent: QObject | None = None) -> None:
        """Start from the defaults; ``load`` reads the saved values."""
        super().__init__(parent)
        self.store = store
        self.theme = theme
        self.values = Preferences()
        """The session's values: what was loaded, with this session's changes."""
        self.notices: list[str] = []
        """Each problem's message told this session, in order."""
        self._told: set[str] = set()

    def load(self) -> None:
        """Read the saved values, tell their problems, and apply them."""
        self.values, problems = self.store.load()
        self.tell(problems)
        self.theme.apply(self.values.get(COLOR_SCHEME))

    def set(self, pref: Preference[Any], value: object) -> PreferenceProblem | None:
        """Apply ``value`` for the session, then save it; return why it wasn't saved."""
        self.values = self.values.with_value(pref, value)
        if pref is COLOR_SCHEME:
            self.theme.apply(self.values.get(COLOR_SCHEME))
        problem = self.store.write(pref, value)
        self.tell([] if problem is None else [problem])
        return problem

    def tell(self, problems: list[PreferenceProblem]) -> None:
        """Tell each problem whose kind hasn't been told this session."""
        for problem in problems:
            if problem.kind not in self._told:
                self._told.add(problem.kind)
                self.notices.append(problem.message)
                self.noticed.emit(problem.message)
