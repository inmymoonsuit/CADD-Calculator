"""The Preferences command, its dialog, and the session's saved values (ADR-0025 §5, §9)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from caddcalc.gui.branding import GENERIC

pytestmark = [pytest.mark.gui, pytest.mark.usefixtures("qt")]


def settle() -> None:
    from PySide6.QtWidgets import QApplication

    for _turn in range(3):
        QApplication.processEvents()


@pytest.fixture
def session_at(tmp_path: Path) -> Iterator[Any]:
    """Make sessions saving to a file, restoring the app's style and palette after."""
    from caddcalc.gui.preference_keys import REGISTRY
    from caddcalc.gui.preferences import PreferenceSession
    from caddcalc.gui.theme import Theme
    from caddcalc.preferences import PreferenceStore

    made: list[Any] = []

    def make(path: Path | None = tmp_path / "prefs" / "preferences.json") -> Any:
        session = PreferenceSession(PreferenceStore(path, REGISTRY), Theme())
        made.append(session)
        return session

    yield make
    for session in made:
        session.theme.restore()
    settle()


def saved(path: Path) -> dict[str, object]:
    preferences: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))["preferences"]
    return preferences


def button(dialog: Any, value: str) -> Any:
    group = dialog.pages[0].groups[0]
    return next(b for b in group.buttons.buttons() if b.property("value") == value)


def test_preferences_is_a_shared_command_with_its_platform_role_and_keys() -> None:
    from PySide6.QtGui import QAction, QKeySequence

    from caddcalc.gui.actions import PREFERENCES_KEYS, AppActions
    from caddcalc.gui.welcome import WelcomeScreen

    actions = AppActions()
    assert actions.preferences.text() == "&Preferences…"
    assert actions.preferences.menuRole() is QAction.MenuRole.PreferencesRole
    standard = QKeySequence.keyBindings(QKeySequence.StandardKey.Preferences)
    assert actions.preferences.shortcuts() == (standard or list(PREFERENCES_KEYS))
    welcome = WelcomeScreen(GENERIC, actions)
    assert actions.preferences in welcome.actions(), "its shortcut works over the card"
    welcome.close()


def test_the_dialog_shows_one_page_and_the_sessions_choice(session_at: Any) -> None:
    from caddcalc.gui.preferences import PreferencesDialog

    dialog = PreferencesDialog(session_at())
    assert dialog.windowModality().name == "WindowModal"
    assert dialog.page_list.isHidden(), "a list of pages only once there are two"
    group = dialog.pages[0].groups[0]
    assert group.title() == "Color scheme"
    assert [b.text() for b in group.buttons.buttons()] == ["&Match system", "&Light", "&Dark"]
    assert button(dialog, "system").isChecked()
    assert group.help.text() == "Follows your computer's light or dark setting."
    dialog.close()


def test_a_choice_applies_and_saves_at_once_and_match_system_resets(session_at: Any) -> None:
    from caddcalc.gui.preferences import PreferencesDialog

    session = session_at()
    path = session.store.path
    dialog = PreferencesDialog(session)
    button(dialog, "dark").click()
    settle()
    assert (session.theme.choice, session.theme.scheme) == ("dark", "dark")
    assert saved(path) == {"appearance.color_scheme": "dark"}
    assert dialog.problem.isHidden()
    button(dialog, "system").click()
    settle()
    assert session.theme.choice == "system"
    assert saved(path) == {}, "Match system is the default: the key is reset"
    dialog.close()


def test_a_failed_save_keeps_the_choice_for_the_session(session_at: Any, tmp_path: Path) -> None:
    from caddcalc.gui.preference_keys import COLOR_SCHEME
    from caddcalc.gui.preferences import PreferencesDialog

    blocked = tmp_path / "a-file"
    blocked.write_text("", encoding="utf-8")
    session = session_at(blocked / "preferences.json")  # its folder is a file
    told: list[str] = []
    session.noticed.connect(told.append)
    dialog = PreferencesDialog(session)
    button(dialog, "dark").click()
    settle()
    assert session.values.get(COLOR_SCHEME) == "dark" and session.theme.scheme == "dark"
    assert not dialog.problem.isHidden() and dialog.problem.text()
    button(dialog, "light").click()
    settle()
    assert session.theme.scheme == "light"
    assert len(told) == 1, "each kind of problem is told once a session"
    dialog.close()


def test_a_saved_choice_comes_back_in_the_next_session(session_at: Any) -> None:
    from caddcalc.gui.preference_keys import COLOR_SCHEME

    first = session_at()
    first.load()
    assert first.set(COLOR_SCHEME, "dark") is None
    second = session_at()
    second.load()
    settle()
    assert second.values.get(COLOR_SCHEME) == "dark"
    assert (second.theme.choice, second.theme.scheme) == ("dark", "dark")


def test_the_main_window_tells_a_problem_from_startup(session_at: Any) -> None:
    from caddcalc.gui.actions import AppActions
    from caddcalc.gui.window import MainWindow

    session = session_at()
    session.store.path.parent.mkdir(parents=True)
    session.store.path.write_text("not json", encoding="utf-8")
    session.load()
    assert len(session.notices) == 1
    window = MainWindow(actions=AppActions(GENERIC, preferences=session))
    assert window.statusBar().currentMessage() == session.notices[0]
    window.close()


def test_pages_get_a_list_once_there_are_two(session_at: Any) -> None:
    from caddcalc.gui.preferences import AppearancePage, PreferencesDialog, PreferencesPage

    session = session_at()
    pages = [AppearancePage(session.theme), PreferencesPage("Another", ())]
    dialog = PreferencesDialog(session, pages=pages)
    assert not dialog.page_list.isHidden() and dialog.page_list.count() == 2
    dialog.page_list.setCurrentRow(1)
    assert dialog.stack.currentWidget() is pages[1]
    dialog.close()


@pytest.mark.parametrize("letters", [("Match system", "Light", "Dark"), ("Aa", "Ab", "Ac")])
def test_mnemonics_are_unique_letters(letters: tuple[str, ...]) -> None:
    from caddcalc.gui.preferences.dialog import with_mnemonic

    taken: set[str] = set()
    marked = [with_mnemonic(text, taken) for text in letters]
    keys = [text[text.index("&") + 1].casefold() for text in marked]
    assert len(set(keys)) == len(keys), marked


def test_a_smoke_run_saves_dark_then_the_next_run_shows_it(qt: Any, tmp_path: Path) -> None:
    """ADR-0025 §10: run 1 loads Match system and saves Dark; run 2 loads and shows Dark."""
    from caddcalc.gui.app import main

    report_dir = tmp_path / "report"
    reports = []
    for _run in range(2):
        assert main([f"--smoke-test={report_dir}"]) == 0
        reports.append(json.loads((report_dir / "smoke-test.json").read_text(encoding="utf-8")))
    first, second = (report["preferences"] for report in reports)
    assert first == {
        "file": "preferences/preferences.json",
        "loaded": {"appearance.color_scheme": "system"},
        "saved": True,
        "color_scheme": "light",
    }
    assert second["loaded"] == {"appearance.color_scheme": "dark"}
    assert (second["saved"], second["color_scheme"]) == (False, "dark")
    assert reports[1]["theme_scheme"] == "dark" and reports[1]["theme_style"] == "fusion"
    assert qt.QApplication.style().name() == reports[0]["theme_style"], "put back on the way out"
