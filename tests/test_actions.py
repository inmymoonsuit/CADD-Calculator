"""The app's shared commands (ADR-0015 §5). Skipped when PySide6 is not installed."""

from __future__ import annotations

import sys
from typing import Any

import pytest

from caddcalc.gui.branding import Branding
from tests.qt_helpers import open_window

pytestmark = [pytest.mark.gui, pytest.mark.usefixtures("qt")]


def menu_layout(window: Any) -> list[tuple[str, list[str]]]:
    bar = window.menuBar()
    return [
        (action.text(), [item.text() for item in action.menu().actions()])
        for action in bar.actions()
    ]


def test_each_command_carries_its_macos_menu_role() -> None:
    from PySide6.QtGui import QAction, QKeySequence

    from caddcalc.gui.actions import AppActions

    actions = AppActions(Branding(edition="shop"))
    assert actions.about.text() == "&About CADD Calculator", "the name is fixed (ADR-0016, S4)"
    assert actions.about.menuRole() is QAction.MenuRole.AboutRole
    assert actions.quit.menuRole() is QAction.MenuRole.QuitRole
    assert actions.quit.shortcuts() == QKeySequence.keyBindings(QKeySequence.StandardKey.Quit)
    assert actions.welcome.menuRole() is QAction.MenuRole.NoRole
    assert actions.preferences.menuRole() is QAction.MenuRole.PreferencesRole


def test_menus_list_file_then_help() -> None:
    from caddcalc.gui.actions import AppActions

    actions = AppActions()
    assert [(t, [a.text() for a in items]) for t, items in actions.menus()] == [
        ("&File", ["&Preferences…", "E&xit"]),
        ("&Help", ["&Welcome Screen", "&About CADD Calculator"]),
    ]


def test_the_main_window_shows_the_shared_commands() -> None:
    from caddcalc.gui.actions import AppActions

    window = open_window()
    assert menu_layout(window) == [
        ("&File", ["&Preferences…", "E&xit"]),
        ("&Help", ["&Welcome Screen", "&About CADD Calculator"]),
    ]
    shared = AppActions(window.branding)
    other = type(window)(window.registry, actions=shared)
    assert other.app_actions is shared
    assert other.menuBar().actions()[1].menu().actions() == [shared.welcome, shared.about]
    other.close()
    window.close()


def test_exit_closes_every_window(monkeypatch: pytest.MonkeyPatch) -> None:
    window = open_window()
    window.show()
    closed: list[bool] = []
    monkeypatch.setattr(type(window), "closeEvent", lambda _self, _event: closed.append(True))
    window.app_actions.quit.trigger()
    assert closed == [True]
    window.close()


def test_about_shows_over_the_active_window(monkeypatch: pytest.MonkeyPatch) -> None:
    from PySide6.QtWidgets import QApplication, QMessageBox

    window = open_window()
    monkeypatch.setattr(QApplication, "activeWindow", lambda: window)
    shown: list[tuple[Any, str]] = []
    monkeypatch.setattr(
        QMessageBox, "exec", lambda box: shown.append((box.parentWidget(), box.windowTitle())) or 0
    )
    window.app_actions.about.trigger()
    # macOS ignores a message box's title, as its guidelines ask, so Qt reports none there.
    title = "" if sys.platform == "darwin" else "About CADD Calculator"
    assert shown == [(window, title)]
    window.close()
