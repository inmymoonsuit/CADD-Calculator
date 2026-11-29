"""A source note on a value typed into a calculator field (KI-035; ADR-0013, amendments).

Skipped when PySide6 is not installed.
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.qt_helpers import open_window, type_into

pytestmark = [pytest.mark.gui, pytest.mark.usefixtures("qt")]

BEND = "sheet_metal.bend_allowance"
CITED = "AISC 360-22, §A3"


def source_of(window: Any, key: str) -> str:
    from caddcalc.core.formatting import describe_source

    return describe_source(window.result.source_of(key))


def note_on(window: Any, key: str, text: str) -> None:
    """Open a field's note with its Source button, and type ``text`` in it."""
    button, note = window.source_fields[key]
    if not button.isChecked():
        button.click()
    type_into(note, text)


def test_a_typed_value_carries_its_note_into_the_work() -> None:
    window = open_window()
    window.select_calculator(BEND)
    button, note = window.source_fields["inside_radius"]
    assert not button.isEnabled() and note.isHidden(), "a default has no note"
    type_into(window.fields["inside_radius"][1], "0.1")
    assert button.isEnabled() and note.isHidden(), "it opens with its button"
    note_on(window, "inside_radius", f"  {CITED}  ")
    assert not note.isHidden()
    assert source_of(window, "inside_radius") == f"entered, source: {CITED}", "trimmed"
    assert f"source: {CITED}" in window.output.toPlainText(), "shown in the work"
    button.click()
    assert note.isHidden() and source_of(window, "inside_radius") == "entered"
    button.click()
    assert source_of(window, "inside_radius") == f"entered, source: {CITED}", "text kept"
    window.close()


def test_a_note_that_cant_be_kept_is_refused_as_a_value_is() -> None:
    from caddcalc.core import NOTE_LIMIT

    window = open_window()
    window.select_calculator(BEND)
    type_into(window.fields["inside_radius"][1], "0.1")
    note_on(window, "inside_radius", "x" * (NOTE_LIMIT + 1))
    assert window.result is None, "no run while a note can't be kept"
    shown = window.output.toPlainText()
    assert f"Inside bend radius source: A source note is at most {NOTE_LIMIT}" in shown
    assert window.source_fields["inside_radius"][1].property("noteOutline")
    note_on(window, "inside_radius", CITED)
    assert window.result is not None
    assert not window.source_fields["inside_radius"][1].property("noteOutline")
    window.close()


def test_a_field_with_no_value_of_its_own_has_no_note() -> None:
    """Inheriting, its button is off and its note hidden; overriding again brings it back."""
    window = open_window()
    window.select_domain("sheet_metal")
    type_into(window.setting_fields["thickness"][1], "0.25")
    window.select_calculator(BEND)
    button, note = window.source_fields["thickness"]
    assert not button.isEnabled(), "it inherits the family's value"
    window.inherit_boxes["thickness"].setChecked(False)
    type_into(window.fields["thickness"][1], "0.3")
    note_on(window, "thickness", CITED)
    assert source_of(window, "thickness") == f"entered, source: {CITED}"
    window.inherit_boxes["thickness"].setChecked(True)
    button, note = window.source_fields["thickness"]
    assert not button.isEnabled() and note.isHidden()
    assert source_of(window, "thickness") == "Sheet Metal settings"
    window.inherit_boxes["thickness"].setChecked(False)
    assert not window.source_fields["thickness"][1].isHidden(), "its text is kept, shown"
    expected = f"copied from Sheet Metal settings, source: {CITED}"
    assert source_of(window, "thickness") == expected, "a copy can carry the note too"
    window.close()


def test_a_note_is_each_calculators_own_for_the_session() -> None:
    window = open_window()
    window.select_calculator(BEND)
    type_into(window.fields["inside_radius"][1], "0.1")
    note_on(window, "inside_radius", CITED)
    window.select_calculator("sheet_metal.segment_flat_length")
    if "inside_radius" in window.source_fields:
        assert window.source_fields["inside_radius"][1].text() == ""
    window.select_calculator(BEND)
    _button, note = window.source_fields["inside_radius"]
    assert note.text() == CITED and not note.isHidden()
    assert source_of(window, "inside_radius") == f"entered, source: {CITED}"
    window.close()
