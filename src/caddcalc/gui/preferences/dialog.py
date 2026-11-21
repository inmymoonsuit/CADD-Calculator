"""The Preferences dialog and its pages (ADR-0025 §9).

A page shows a group of preferences and reports each edit; it never touches the store.
The dialog applies and saves each edit at once, through the session, so it has one Close
button and nothing to cancel.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QRadioButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from caddcalc.core.i18n import _
from caddcalc.gui.preference_keys import COLOR_SCHEME
from caddcalc.gui.preferences.session import PreferenceSession
from caddcalc.gui.theme import Theme
from caddcalc.preferences import Preference, Preferences


def with_mnemonic(text: str, taken: set[str]) -> str:
    """Return ``text`` with ``&`` before its first letter not in ``taken``, which it joins.

    Chosen from the translated text, so every language gets keys of its own.
    """
    for i, char in enumerate(text):
        if char.isalpha() and char.casefold() not in taken:
            taken.add(char.casefold())
            return f"{text[:i]}&{text[i:]}"
    return text


class ChoiceGroup(QGroupBox):
    """One choice preference: its label as the title, a radio button per value, its help.

    Attributes:
        chosen: Emitted with the id of the value the user picks.
    """

    chosen = Signal(str)

    def __init__(self, pref: Preference[str], parent: QWidget | None = None) -> None:
        """Build the buttons, in the order of the preference's ids."""
        super().__init__(_(pref.label), parent)
        self.pref = pref
        layout = QVBoxLayout(self)
        self.buttons = QButtonGroup(self)
        taken: set[str] = set()
        for value in pref.kind.ids:
            button = QRadioButton(with_mnemonic(_(pref.kind.label(value)), taken), self)
            button.setProperty("value", value)
            self.buttons.addButton(button)
            layout.addWidget(button)
        self.help = QLabel(_(pref.help), self)
        self.help.setWordWrap(True)
        self.help.setVisible(bool(pref.help))
        layout.addWidget(self.help)
        self.setAccessibleDescription(_(pref.help))
        self.buttons.buttonClicked.connect(
            lambda button: self.chosen.emit(button.property("value"))
        )

    def show_value(self, value: str) -> None:
        """Check the button for ``value``, without reporting it as chosen."""
        for button in self.buttons.buttons():
            button.setChecked(button.property("value") == value)


class PreferencesPage(QWidget):
    """A page of the dialog: a group for each of its preferences.

    Attributes:
        edited: Emitted with a preference and the value the user gave it.
    """

    edited = Signal(object, object)

    def __init__(
        self, title: str, prefs: Sequence[Preference[str]], parent: QWidget | None = None
    ) -> None:
        """Lay out ``prefs`` under the page's ``title``, already translated."""
        super().__init__(parent)
        self.title = title
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.groups: list[ChoiceGroup] = []
        for pref in prefs:
            group = ChoiceGroup(pref, self)
            group.chosen.connect(lambda value, pref=pref: self.edited.emit(pref, value))
            self.groups.append(group)
            self.column.addWidget(group)
        self.column.addStretch(1)

    def show_values(self, values: Preferences) -> None:
        """Show ``values``, the session's."""
        for group in self.groups:
            group.show_value(values.get(group.pref))


class AppearancePage(PreferencesPage):
    """The colour scheme, and why it's the system's while high contrast is on."""

    def __init__(self, theme: Theme, parent: QWidget | None = None) -> None:
        """Show the colour scheme, with the theme's high-contrast note."""
        super().__init__(_("Appearance"), (COLOR_SCHEME,), parent)
        self.theme = theme
        self.contrast_note = QLabel(
            _("High contrast is on in your system's settings, so the system chooses the colors."),
            self,
        )
        self.contrast_note.setWordWrap(True)
        self.column.insertWidget(len(self.groups), self.contrast_note)
        theme.changed.connect(self._show_contrast)
        self._show_contrast()

    def _show_contrast(self, *_args: object) -> None:
        self.contrast_note.setVisible(self.theme.high_contrast)


class PreferencesDialog(QDialog):
    """Preferences: its pages, a note when a change can't be saved, and Close.

    It's window-modal over the window it opens from, the welcome screen included. A
    list of pages appears only once there are two.
    """

    def __init__(
        self,
        session: PreferenceSession,
        parent: QWidget | None = None,
        pages: Sequence[PreferencesPage] | None = None,
    ) -> None:
        """Show ``pages``, by default the Appearance page, with the session's values."""
        super().__init__(parent)
        self.session = session
        self.setWindowTitle(_("Preferences"))
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.pages = list(pages) if pages is not None else [AppearancePage(session.theme)]
        self.stack = QStackedWidget(self)
        self.page_list = QListWidget(self)
        self.page_list.setAccessibleName(_("Pages"))
        for page in self.pages:
            self.stack.addWidget(page)
            self.page_list.addItem(page.title)
            page.show_values(session.values)
            page.edited.connect(self._on_edited)
        self.page_list.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.page_list.setCurrentRow(0)
        self.page_list.setVisible(len(self.pages) > 1)
        self.problem = QLabel(self)
        self.problem.setWordWrap(True)
        self.problem.hide()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        row = QHBoxLayout()
        row.addWidget(self.page_list, 1)
        row.addWidget(self.stack, 3)
        column = QVBoxLayout(self)
        column.addLayout(row)
        column.addWidget(self.problem)
        column.addWidget(buttons)

    def _on_edited(self, pref: Preference[Any], value: object) -> None:
        problem = self.session.set(pref, value)
        self.problem.setText("" if problem is None else problem.message)
        self.problem.setVisible(problem is not None)
