"""Result fields: one boxed field per output, for every calculator (ADR-0017)."""

from __future__ import annotations

from typing import Any

import pytest

from caddcalc.core.formatting import POINT, DisplayPrefs, ShownUnits, output_parts
from tests.helpers import EXAMPLE_INPUTS, required_inputs
from tests.qt_helpers import open_window, results_text, settle, show_in, type_into

pytestmark = [pytest.mark.gui, pytest.mark.usefixtures("qt")]


def test_every_calculator_gets_one_field_per_output_in_order() -> None:
    from caddcalc.gui.result_fields import NO_VALUE_TIP

    window = open_window()
    for calc in window.registry:
        window.select_calculator(calc.id)
        for key in required_inputs(calc):  # an input with no default waits for the user's
            type_into(window.fields[key][1], f"{EXAMPLE_INPUTS[key][0]:g}")
        fields = window.results.fields
        assert list(fields) == [o.key for o in calc.outputs], calc.id
        for output in calc.outputs:
            field = fields[output.key]
            assert (field.symbol.text(), field.label.full_text) == (output.symbol, output.label)
            # Every shown value can be copied, whatever its unit (the angle's "°" too).
            assert field.parts is not None and field.copy_button.isEnabled(), output.key
            assert field.copy_button.toolTip() != NO_VALUE_TIP, output.key
    window.close()


def test_a_field_shows_its_output_as_the_core_presents_it() -> None:
    window = open_window()
    window.select_calculator("sheet_metal.bend_allowance")
    window.method_box.setCurrentIndex(0)  # course: BA = 0.3119 in
    result, calc = window.result, window.calculator
    assert result is not None and calc is not None
    for output in calc.outputs:
        field = window.results.fields[output.key]
        parts = output_parts(
            output, result.outputs[output.key], ShownUnits.generated(), DisplayPrefs()
        )
        assert field.parts == parts
        assert (field.value.text(), field.unit.text()) == (parts.number, parts.unit)
        assert field.copy_button.isEnabled()
    assert "BA Bend allowance 0.3119 in" in results_text(window)
    document = window.output.toPlainText()
    assert "Results" not in document.splitlines()[0], "the document starts after the results"
    assert "Inputs" in document and "Work" in document
    window.close()


def test_invalid_inputs_blank_every_field_so_no_old_value_shows() -> None:
    window = open_window()
    window.select_calculator("sheet_metal.bend_allowance")
    _param, thickness = window.fields["thickness"]
    type_into(thickness, "abc", enter=False)
    for field in window.results.fields.values():
        assert field.parts is None and field.value.text() == "—"
        assert not field.copy_button.isEnabled()
        assert field.copy_button.toolTip() == "No value to copy"
    type_into(thickness, "0.1046")
    assert all(f.parts is not None for f in window.results.fields.values())
    window.close()


def test_the_document_lists_notes_strongest_first() -> None:
    """A short document opens with the note that matters most (ADR-0017, amendments)."""
    from dataclasses import replace

    from caddcalc.core import Note, NoteKind, Reference
    from caddcalc.gui.window import result_html
    from tests.qt_helpers import plain

    window = open_window()
    window.select_calculator("sheet_metal.bend_allowance")
    result, calc = window.result, window.calculator
    notes = (
        Note(NoteKind.NO_APPLICABLE_VALUE, "Gap note."),
        Note(NoteKind.WARNING, "Warning note."),
        Note(NoteKind.LIMIT_EXCEEDED, "Limit note.", (Reference("Shop handbook"),)),
    )
    units = window._units_for(calc)
    text = plain(result_html(calc, replace(result, notes=notes), units, window.prefs))
    order = [text.index(f"{name} note.") for name in ("Limit", "Warning", "Gap")]
    assert order == sorted(order)
    window.close()


def test_a_note_about_an_output_outlines_its_field() -> None:
    """The formed segment's flat length goes negative when the segment is too short."""
    window = open_window()
    window.select_calculator("sheet_metal.segment_flat_length")
    type_into(window.fields["formed_dimension"][1], "0.05")
    fields = window.results.fields
    flat = fields["flat_length"]
    assert flat.outline is not None
    assert (flat.outline.role, flat.outline.width) == ("outline_note", 2)
    assert fields["bend_allowance_1"].outline is None
    window.close()


def test_the_work_is_set_in_the_platforms_fixed_width_face() -> None:
    """Named, not CSS's generic "monospace", which Windows has no face for.

    Qt searched its whole fallback list for that name at the first use, over a second
    with many fonts installed, and then set the work in a proportional face (ADR-0016,
    amendments).
    """
    from PySide6.QtGui import QFontDatabase

    from caddcalc.gui.window import FIXED_FAMILY, fixed_family, result_html

    if QFontDatabase.hasFamily(FIXED_FAMILY):
        fixed = FIXED_FAMILY  # Consolas, as on Windows
    else:
        fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()
    assert fixed_family() == fixed
    window = open_window()
    window.select_calculator("sheet_metal.bend_allowance")
    assert window.calculator is not None and window.result is not None
    units = window._units_for(window.calculator)
    html = result_html(window.calculator, window.result, units, window.prefs)
    assert f"<h3>Work</h3><p style=\"font-family: '{fixed}'\">" in html
    window.close()


def test_values_line_up_on_the_decimal_point() -> None:
    """The cone shows lengths to 4 places and its angle to 2; their points align."""
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QFontMetricsF

    window = open_window()
    window.select_calculator("sheet_metal.truncated_cone_layout")
    window.show()
    panel = window.results
    points = []
    for field in panel.fields.values():
        label = field.value
        _whole, _point, places = label.text().partition(".")
        metrics = QFontMetricsF(label.font())
        right = label.mapTo(panel, QPoint(label.width(), 0)).x()
        point = right - label.contentsMargins().right() - metrics.horizontalAdvance("." + places)
        points.append(round(point))
    assert len(set(points)) == 1, points
    assert {len(f.parts.number.partition(".")[2]) for f in panel.fields.values()} == {2, 4}
    window.close()


def test_a_column_is_never_narrower_than_its_text() -> None:
    """A column a fraction of a pixel narrower than its text cuts off its last pixel.

    Hinted text advances by whole pixels, and offscreen there may be no other font, so
    the bundled display face is set on the values and units unhinted, at a size where
    one of them ends under half a pixel past a whole one: rounding to the nearest pixel
    would cut it.
    """
    import math

    from PySide6.QtGui import QFont, QFontMetricsF

    from caddcalc.gui.fonts import FALLBACK, display_family

    family = display_family()
    if family == FALLBACK:
        pytest.skip("the display face couldn't be loaded")
    window = open_window()
    window.select_calculator("sheet_metal.bend_allowance")
    window.show()
    panel = window.results
    labels = [label for f in panel.fields.values() for label in (f.value, f.unit)]

    def unhinted(size: float) -> QFont:
        font = QFont(family)
        font.setPointSizeF(size)
        font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        return font

    def advance(label: Any, font: QFont) -> float:
        return float(QFontMetricsF(font).horizontalAdvance(label.text()))

    def cut_by_rounding(size: float) -> bool:
        return any(0 < advance(label, unhinted(size)) % 1 < 0.5 for label in labels)

    sizes = [size for size in (8 + i / 10 for i in range(120)) if cut_by_rounding(size)]
    if not sizes:
        pytest.skip("this platform's advances are whole pixels")
    font = unhinted(sizes[0])
    for label in labels:
        label.setFont(font)
    panel._align()
    for label in labels:
        assert label.width() >= math.ceil(advance(label, font)), label.text()
    window.close()


def test_a_column_is_never_narrower_than_its_labels_own_least_width() -> None:
    """A column is as wide as its labels' own least widths, not only their text's.

    A label's own hint counts each glyph in whole pixels, which can exceed its text's
    fractional width: on Linux CI, DejaVu Sans's ″ cut the DMS value by a pixel. An
    indent raises a label's least width the same way, without changing its text, so
    every font shows it.
    """
    window = open_window()
    window.select_calculator("conversions.angle")
    window.show()
    panel = window.results
    for field in panel.fields.values():
        field.value.setIndent(9)
        field.unit.setIndent(9)
    panel._align()
    for field in panel.fields.values():
        for label in (field.value, field.unit):
            assert label.width() >= label.minimumSizeHint().width(), label.text()
    window.close()


LIST_PX = 280
"""The list's width in these tests: its launch width at 9 pt Segoe UI. The layout is in
text units (ADR-0021), and offscreen fonts differ by platform (Windows' offscreen font is
12 px a character), so the results are tested beside a list of a fixed width."""


def _shown_at(width: int, height: int, calc_id: str) -> Any:
    """A window of that size, showing ``calc_id`` beside a ``LIST_PX`` list, laid out."""
    window = open_window()
    window.select_calculator(calc_id)
    window.resize(width, height)
    window.splitter.setSizes([LIST_PX, width])
    window.show()
    settle(window)
    return window


def _in_full_view(window: Any, field: Any) -> bool:
    """Whether every pixel of ``field``, at its full height, is in the page's view."""
    from PySide6.QtCore import QPoint, QRect

    view = window.page_scroll.viewport()
    rect = QRect(field.mapTo(view, QPoint(0, 0)), field.size())
    full = field.height() == field.sizeHint().height()
    return full and QRect(QPoint(0, 0), view.size()).contains(rect)


def _wheel(widget: Any) -> bool:
    """Turn the mouse wheel a notch down over ``widget``; return whether it took the turn.

    Qt passes a real turn that a widget doesn't take on to its parents, so a turn the
    document doesn't take reaches the page.
    """
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent
    from PySide6.QtWidgets import QApplication

    centre = widget.rect().center()
    event = QWheelEvent(
        QPointF(centre),
        QPointF(widget.mapToGlobal(centre)),
        QPoint(0, 0),
        QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(widget, event)
    return event.isAccepted()


@pytest.mark.parametrize(
    "calc_id", ["sheet_metal.bend_allowance", "sheet_metal.truncated_cone_layout"]
)
def test_every_field_shows_in_full_at_the_default_size(calc_id: str) -> None:
    """The results are never hidden behind their own scroll bar (ADR-0017 R3, amended)."""
    from PySide6.QtCore import QPoint, QRect
    from PySide6.QtWidgets import QAbstractScrollArea, QScrollBar

    window = _shown_at(1100, 720, calc_id)
    panel = window.results
    assert not isinstance(panel, QAbstractScrollArea)
    # The output picker's list has its own, in its popup window, not in the panel.
    bars = [bar for bar in panel.findChildren(QScrollBar) if bar.window() is window]
    assert not bars, "the results have no scroll bar of their own"
    # Its height follows its width, as the disclaimer's wrapped lines do (ADR-0021 §7).
    assert panel.hasHeightForWidth()
    assert panel.height() == panel.heightForWidth(panel.width())
    for key, field in panel.fields.items():
        assert _in_full_view(window, field), key
    # Wrapped text: whole when it's in view at its height for its width.
    disclaimer, view = panel.disclaimer, window.page_scroll.viewport()
    shown = QRect(disclaimer.mapTo(view, QPoint(0, 0)), disclaimer.size())
    assert QRect(QPoint(0, 0), view.size()).contains(shown), "the disclaimer is never cut off"
    assert disclaimer.height() >= disclaimer.heightForWidth(disclaimer.width())
    window.close()


def test_switching_calculators_shows_every_field_in_full_each_time() -> None:
    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    for calc_id in (
        "sheet_metal.truncated_cone_layout",
        "sheet_metal.bend_allowance",
        "sheet_metal.truncated_cone_layout",
    ):
        window.select_calculator(calc_id)
        settle(window)
        fields = window.results.fields
        assert list(fields) == [o.key for o in window.calculator.outputs]
        for key, field in fields.items():
            assert _in_full_view(window, field), (calc_id, key)
    window.close()


def test_a_short_window_scrolls_the_page_and_reaches_every_field_in_full() -> None:
    window = _shown_at(1100, 420, "sheet_metal.truncated_cone_layout")
    page = window.page_scroll
    assert page.verticalScrollBar().maximum() > 0, "the page scrolls as a whole"
    panel = window.results
    assert panel.height() == panel.heightForWidth(panel.width()), "never squeezed"
    for key, field in panel.fields.items():
        page.ensureWidgetVisible(field, 0, 0)
        settle(window)
        assert _in_full_view(window, field), key
    window.close()


def test_a_page_that_scrolls_shows_its_document_in_full_with_one_scroll_bar() -> None:
    """Never a scroll inside a scroll: the page's is the only one (ADR-0017 R3, amended)."""
    from PySide6.QtCore import Qt

    window = _shown_at(1100, 420, "sheet_metal.truncated_cone_layout")
    page, document = window.page_scroll.verticalScrollBar(), window.output
    assert page.maximum() > 0 and document.full
    assert document.verticalScrollBar().maximum() == 0, "the document has no scroll of its own"
    policy = document.verticalScrollBarPolicy()
    assert policy == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    assert document.height() >= document.document().size().height()
    # The wheel over the document scrolls the page, since the document can't take it.
    assert not _wheel(document.viewport())
    assert _wheel(window.page_scroll.viewport()) and page.value() > 0
    # New content, such as another result, still shows in full.
    longer = page.maximum()
    document.setHtml(document.toHtml() * 2)
    settle(window)
    assert document.verticalScrollBar().maximum() == 0 and page.maximum() > longer
    window.close()


def test_a_page_that_fits_keeps_its_documents_own_scroll() -> None:
    from caddcalc.gui.ui_style import ui_style

    # Tall enough for the cone's page with its disclaimer (ADR-0021 §7).
    window = _shown_at(1100, 800, "sheet_metal.truncated_cone_layout")
    page, document = window.page_scroll.verticalScrollBar(), window.output
    assert page.maximum() == 0 and not document.full
    assert document.height() >= ui_style().result_field.document_min_height
    own = document.verticalScrollBar()
    assert own.maximum() > 0, "the cone's work is longer than the room left"
    assert _wheel(document.viewport()) and own.value() > 0, "the wheel scrolls the document"
    assert page.value() == 0
    window.close()


def test_a_page_that_grows_short_and_tall_again_goes_back_to_filling() -> None:
    # Tall enough for the cone's page with its disclaimer (ADR-0021 §7).
    window = _shown_at(1100, 800, "sheet_metal.truncated_cone_layout")
    assert not window.output.full
    window.resize(1100, 420)
    settle(window)
    assert window.output.full
    window.resize(1100, 900)
    settle(window)
    assert not window.output.full and window.page_scroll.verticalScrollBar().maximum() == 0
    window.close()


def test_the_page_is_never_narrower_than_its_content() -> None:
    """The page scrolls vertically only, so a narrower page would clip its right side."""
    window = _shown_at(1100, 720, "sheet_metal.truncated_cone_layout")
    window.resize(1, 720)  # as narrow as the window allows
    settle(window)
    page = window.page_scroll
    assert page.widget().width() <= page.viewport().width()
    window.close()


def test_a_family_page_is_not_made_to_scroll_by_the_hidden_calculator_page() -> None:
    window = _shown_at(1100, 420, "sheet_metal.truncated_cone_layout")
    assert window.page_scroll.verticalScrollBar().maximum() > 0
    window.select_domain("sheet_metal")
    settle(window)
    assert window.page_scroll.verticalScrollBar().maximum() == 0
    window.close()


def test_the_title_lines_up_with_the_frames_and_the_spacing_is_as_documented() -> None:
    """The visible gap and inset include the focus ring's room, and the design doc says so."""
    from pathlib import Path

    from caddcalc.gui.ui_style import ui_style

    tokens = ui_style().result_field
    ring = tokens.focus_width + tokens.focus_gap
    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    panel = window.results
    first, second = list(panel.fields.values())[:2]
    frame_left = first.x() + round(first.frame.left())
    from PySide6.QtCore import QPoint

    title = panel.title.mapTo(panel, QPoint(panel.title.contentsRect().left(), 0)).x()
    assert title == frame_left
    gap = (second.y() + round(second.frame.top())) - (first.y() + round(first.frame.bottom()))
    assert gap == round(tokens.stack_gap + 2 * ring)
    assert frame_left == round(tokens.panel_inset[1] + ring)
    spec = Path(__file__).parents[1] / "docs" / "dev" / "design" / "result-fields.md"
    text = spec.read_text(encoding="utf-8")
    assert f"a visible {gap} px" in text and f"a visible {frame_left} px" in text
    window.close()


def test_a_degree_sign_is_written_against_its_number_as_in_the_document() -> None:
    window = _shown_at(1100, 720, "sheet_metal.truncated_cone_layout")
    angle, length = window.results.fields["sweep_angle"], window.results.fields["slant_height"]
    assert angle.parts is not None and angle.parts.unit_close_up
    assert (angle.value.text(), angle.unit.text()) == (angle.parts.with_unit, "")
    assert angle.value.text().endswith("°") and angle.value.text() in window.output.toPlainText()
    assert length.parts is not None and not length.parts.unit_close_up
    assert (length.value.text(), length.unit.text()) == (length.parts.number, "in")
    window.close()


def test_a_plugin_calculator_gets_fields_with_no_code_of_its_own() -> None:
    from caddcalc.core import Registry
    from caddcalc.gui.window import MainWindow
    from tests.test_domains import ACME, _AcmeWidget

    registry = Registry()
    registry.register_domain(ACME)
    registry.register(_AcmeWidget)
    window = MainWindow(registry=registry, symbols=POINT)
    window.select_calculator("acme.widget")
    (field,) = window.results.fields.values()
    assert (field.symbol.text(), field.value.text(), field.unit.text()) == ("Y", "1.0000", "in")
    window.close()


def test_the_disclaimer_is_under_the_results_and_the_status_bar_passes_messages() -> None:
    """It's the results' last line, whole, in the secondary text (ADR-0021 §7)."""
    from PySide6.QtWidgets import QLabel

    from caddcalc.core.formatting import DISCLAIMER
    from caddcalc.gui.icons import current_scheme
    from caddcalc.gui.ui_style import secondary_text

    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    disclaimer = window.results.disclaimer
    assert disclaimer.text() == DISCLAIMER and disclaimer.isVisible()
    assert disclaimer.wordWrap(), "wrapped, never elided"
    last = window.results.layout().itemAt(window.results.layout().count() - 1).layout()
    assert last.itemAt(0).widget() is disclaimer, "the panel's last line"
    assert secondary_text(current_scheme()) in disclaimer.styleSheet()
    labels = window.statusBar().findChildren(QLabel)
    assert not any(label.text() == DISCLAIMER for label in labels), "not in the status bar"
    window.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_field_draws_its_border_and_its_outline(
    scheme: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from caddcalc.gui import result_fields
    from caddcalc.gui.icons import role_color
    from caddcalc.gui.outlines import Outline

    monkeypatch.setattr(result_fields, "current_scheme", lambda: scheme)
    window = open_window()
    window.select_calculator("sheet_metal.bend_allowance")
    window.show()
    field: Any = window.results.fields["bend_allowance"]
    frame = field.frame.toRect()
    middle = frame.center().x()
    image = field.grab().toImage()
    assert image.pixelColor(middle, frame.top()).name().upper() == role_color(
        "field_border", scheme
    )
    field.show_parts(field.parts, Outline("outline_limit", "solid", 2, 3))
    image = field.grab().toImage()
    limit = role_color("outline_limit", scheme)
    assert image.pixelColor(middle, frame.top()).name().upper() == limit
    assert image.pixelColor(middle, frame.top() + 1).name().upper() == limit, "2 px"
    window.close()


def test_the_results_title_is_the_size_of_the_documents_headings() -> None:
    """The panel's title reads as one of the document's headings."""
    from PySide6.QtGui import QTextCursor

    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    document = window.output.document()
    block = document.begin()
    while block.isValid() and block.text() != "Inputs":
        block = block.next()
    assert block.isValid()
    cursor = QTextCursor(block)
    cursor.movePosition(QTextCursor.MoveOperation.Right)
    heading = cursor.charFormat().font()
    title = window.results.title.font()
    assert title.pointSizeF() == pytest.approx(heading.pointSizeF())
    assert title.bold() and heading.bold()
    window.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_document_has_the_fields_surface(scheme: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Light or dark, the document has the fields' surface."""
    from PySide6.QtCore import QPoint

    from caddcalc.gui import result_fields
    from caddcalc.gui import window as window_module
    from caddcalc.gui.icons import role_color
    from caddcalc.gui.ui_style import ui_style

    monkeypatch.setattr(window_module, "current_scheme", lambda: scheme)
    monkeypatch.setattr(result_fields, "current_scheme", lambda: scheme)
    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    window._on_color_scheme_changed()
    surface = role_color(ui_style().result_field.fill_role, scheme)
    viewport = window.output.viewport()
    image = viewport.grab().toImage()
    corner = QPoint(viewport.width() - 2, viewport.height() - 2)
    assert image.pixelColor(corner).name().upper() == surface
    field = window.results.fields["bend_allowance"]
    middle = field.frame.center().toPoint()
    assert field.grab().toImage().pixelColor(middle.x(), middle.y() - 12).name().upper() == surface
    window.close()


def _runs(colors: list[str], color: str) -> tuple[list[int], list[int]]:
    """The lengths of the runs of ``color``, and of the runs between them."""
    on, off, last, length = [], [], None, 0
    for c in colors:
        same = c == color
        if same == last:
            length += 1
            continue
        if last is not None:
            (on if last else off).append(length)
        last, length = same, 1
    return on, off


def test_a_dashed_outline_reads_eight_on_and_four_off() -> None:
    """Flat caps: the pattern's 4 and 2 line widths, not 10 and 2."""
    from caddcalc.core import NoteKind
    from caddcalc.gui.icons import role_color
    from caddcalc.gui.outlines import note_outline

    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    field = window.results.fields["bend_allowance"]
    dashed = note_outline(NoteKind.NO_APPLICABLE_VALUE)
    field.show_parts(field.parts, dashed)
    image = field.grab().toImage()
    frame = field.frame.toRect()
    color = role_color(dashed.role, "light")
    top = [
        image.pixelColor(x, frame.top()).name().upper() for x in range(frame.left(), frame.right())
    ]
    on, off = _runs(top, color)
    width = round(dashed.width)
    assert set(on[1:-1]) == {4 * width} and set(off[1:-1]) == {2 * width}, (on, off)
    window.close()


def test_the_focus_ring_is_even_and_whole_at_150_percent() -> None:
    """Each side: the same gap and the same ring, in whole device pixels."""
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QImage

    from caddcalc.gui.icons import role_color
    from caddcalc.gui.ui_style import ui_style

    tokens = ui_style().result_field
    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    field = window.results.fields["bend_allowance"]
    field.copy_button.hasFocus = lambda: True  # paint as focused
    ratio = 1.5
    image = QImage(
        QSize(round(field.width() * ratio), round(field.height() * ratio)),
        QImage.Format.Format_ARGB32,
    )
    image.setDevicePixelRatio(ratio)
    image.fill(Qt.GlobalColor.white)
    field.render(image)
    focus = role_color(tokens.focus_role, "light")
    border = role_color(tokens.border_role, "light")
    middle_x, middle_y = image.width() // 2, image.height() // 2
    sides = {
        "top": [image.pixelColor(middle_x, y) for y in range(image.height())],
        "left": [image.pixelColor(x, middle_y) for x in range(image.width())],
    }
    sides["bottom"] = sides["top"][::-1]
    sides["right"] = sides["left"][::-1]
    ring = round(tokens.focus_width * ratio)
    for side, line in sides.items():
        names = [c.name().upper() for c in line]
        assert names[:ring] == [focus] * ring, (side, names[:8])
        gap = names.index(border) - ring
        assert gap == round(tokens.focus_gap * ratio), (side, names[:8])
    window.close()


def test_the_window_never_shrinks_below_a_title_a_method_row_and_one_field() -> None:
    """The window can't shrink to a sliver when the page scrolls."""
    from caddcalc.gui.ui_style import ui_style

    tokens = ui_style().result_field
    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    window.resize(1100, 1)
    settle(window)
    field = tokens.min_height + 2 * (tokens.focus_width + tokens.focus_gap)
    least = window.title.sizeHint().height() + window.method_row.sizeHint().height() + field
    assert window.page_scroll.height() >= least
    window.close()


def test_the_panel_fills_the_page_up_to_the_pages_cap() -> None:
    """``panel_max_chars`` is the page's cap, so the panel always fills it (ADR-0021 §4)."""
    from caddcalc.gui.text_units import text_unit
    from caddcalc.gui.ui_style import ui_style
    from caddcalc.gui.window_layout import chars

    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    panel = window.results
    page = panel.parentWidget()
    assert panel.width() == page.width(), "the whole page's width"
    layout, unit = ui_style().layout, text_unit(window.font())
    assert panel.maximumWidth() == chars(layout.panel_max_chars, unit)
    window.resize(LIST_PX + chars(layout.page_max_chars, unit) + 600, 900)
    settle(window)
    assert panel.width() == page.width(), "it fills the capped page"
    assert window.page_scroll.width() == chars(layout.page_max_chars, unit)
    window.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_sources_are_body_size_and_lighter_yet_readable(scheme: str) -> None:
    """Sources in the Inputs grid and on a note's last line."""
    from caddcalc.core import Note, NoteKind, Reference
    from caddcalc.gui.style_tokens import contrast, luminance, palette_color
    from caddcalc.gui.ui_style import secondary_text
    from caddcalc.gui.window import result_html

    color = secondary_text(scheme)
    background = palette_color("background", scheme)
    assert contrast(luminance(color), luminance(background)) >= 4.5
    expected = {"light": "#646662", "dark": "#BCBEBC"}[scheme]
    assert color == expected, "5.80:1 and 8.32:1"
    window = _shown_at(1100, 720, "sheet_metal.bend_allowance")
    note = Note(NoteKind.LIMIT_EXCEEDED, "Too tight.", (Reference("Shop handbook"),))
    result = window.result
    from dataclasses import replace

    calc = window.calculator
    units = window._units_for(calc)
    html = result_html(calc, replace(result, notes=(note,)), units, window.prefs, scheme)
    assert "<small>" not in html
    assert f"color:{color}'>default<" in html and f"color:{color}'>Sources: Shop handbook<" in html
    window.close()


def test_an_error_row_shows_its_sign_and_says_which_way_it_runs() -> None:
    """The label's tooltip is the output's help, the user guide's sentence."""
    from caddcalc.gui.name_tips import tip_text

    window = open_window()
    window.show()
    window.select_calculator("conversions.decimal_to_fraction")
    settle(window)
    _param, value = window.fields["value"]
    type_into(value, "0.31")
    field = window.results.fields["error"]
    help_text = "The nearest fraction less the length: positive where the fraction is longer"
    assert field.output.help.startswith(help_text)
    assert field.value.text() == "+0.002500" and field.unit.text() == "in"
    assert field.label.toolTip() == field.output.help == field.accessibleDescription()
    assert "plus 0.002500 inches" in field.accessibleName()
    description = field.copy_button.accessibleDescription()
    assert description == f"E: plus 0.002500 inches. {field.output.help}", "Tab reaches it"
    assert "Copy with unit" in [a.text() for a in field.context_menu().actions()]
    field.label.resize(8, field.label.height())
    assert field.label.toolTip() == tip_text(field.output.label, field.output.help), "elided"
    window.close()


def test_decimal_to_fraction_lists_its_input_as_typed_and_its_error_as_a_decimal() -> None:
    """UI/UX's review of PR #3: M1, and its call on the page's display."""
    window = open_window()
    window.show()
    window.select_calculator("conversions.decimal_to_fraction")
    settle(window)
    picker = window.results.set_picker
    sets = [picker.itemData(i) for i in range(picker.count())]
    assert sets == ["in", "ft", "mm", "cm", "m"], "Show in offers decimals only"
    _param, value = window.fields["value"]
    type_into(value, "0.09375")
    settle(window)
    assert window.results.fields["nearest"].value.text() == '1/8"'
    assert window.results.fields["error"].value.text() == "+0.031250", "never a false 0"
    assert "0.09375" in window.output.toPlainText(), "the Inputs list, as typed"
    show_in(window, "mm")
    settle(window)
    error = window.results.fields["error"]
    assert (error.value.text(), error.unit.text()) == ("+0.793750", "mm")
    window.close()


@pytest.mark.usefixtures("qt")
def test_an_elided_label_fits_its_text_at_every_width() -> None:
    """It elides until its text fits by its own size hint's measure, as macOS's needs."""
    from PySide6.QtWidgets import QApplication, QWidget

    from caddcalc.gui.result_fields import _ElidedLabel

    parent = QWidget()
    parent.resize(400, 60)
    parent.show()
    for text in ("Hypotenuse", "Area of the right triangle", "Bend allowance"):
        label = _ElidedLabel(text, parent)
        label.show()
        wide = []
        for width in range(16, 260):
            label.resize(width, 20)
            QApplication.processEvents()
            if label.minimumSizeHint().width() > width:
                wide.append(width)
        assert wide == [], text
    parent.close()
