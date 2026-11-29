"""A source note on an entered input (KI-035): checked once, kept for the run, shown and sent.

The note is the user's own record of where a value came from, beside the source's word for
who gave it. It goes with a value given for the run, on any calculator, and lives only in
the session, as the value does: nothing writes it anywhere (ADR-0013 B, amendments).
"""

from __future__ import annotations

import json

import pytest

from caddcalc.calculators.geometry import Circle
from caddcalc.calculators.structural import CantileverPointLoad
from caddcalc.cli import main
from caddcalc.core import (
    NOTE_LIMIT,
    InputError,
    InputSource,
    SourceKind,
    UsageError,
    checked_note,
)
from caddcalc.core.formatting import DisplayPrefs, ShownUnits, describe_source, result_json


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("AISC 360-22, Table B4.1b", "AISC 360-22, Table B4.1b"),
        ("  drawing 1234 rev B  ", "drawing 1234 rev B"),
        ("", ""),
        ("   ", ""),
        ("Norme NF EN 1993-1-1 §6.2.5, é", "Norme NF EN 1993-1-1 §6.2.5, é"),
        ("x" * NOTE_LIMIT, "x" * NOTE_LIMIT),
    ],
)
def test_a_note_is_kept_trimmed_on_one_line(text: str, kept: str) -> None:
    assert checked_note(text) == kept


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("line one\nline two", "one line"),
        ("a\ttab", "one line"),
        ("a separator", "one line"),
        ("zero\u200bwidth", "one line"),
        ("not\udcffUTF-8", "one line"),  # a lone surrogate, as POSIX argv gives a stray byte
        ("x" * (NOTE_LIMIT + 1), f"at most {NOTE_LIMIT} characters"),
    ],
)
def test_a_note_of_more_than_one_line_or_too_long_is_refused(text: str, said: str) -> None:
    with pytest.raises(InputError, match=said):
        checked_note(text)


def test_only_an_entered_value_has_a_note_and_only_a_checked_one() -> None:
    with pytest.raises(UsageError, match="given for the run"):
        InputSource(SourceKind.DEFAULT, note="AISC")
    with pytest.raises(UsageError, match="trimmed"):
        InputSource(SourceKind.EXPLICIT, note=" AISC ")
    with pytest.raises(UsageError, match="unchecked"):
        InputSource(SourceKind.EXPLICIT, note="two\nlines")


def test_a_note_is_worded_beside_who_gave_the_value() -> None:
    entered = InputSource(SourceKind.EXPLICIT, note="AISC 360-22")
    assert describe_source(entered) == "entered, source: AISC 360-22"
    assert describe_source(InputSource(SourceKind.EXPLICIT)) == "entered"
    labelled = InputSource(SourceKind.EXPLICIT, "course example", note="Lesson 2")
    assert describe_source(labelled) == "course example, source: Lesson 2"


def test_any_calculator_carries_a_note_to_its_result_and_its_json() -> None:
    circle = Circle()
    source = InputSource(SourceKind.EXPLICIT, note="drawing 1234 rev B")
    result = circle.run({"diameter": 50.0}, "diameter", explicit_sources={"diameter": source})
    assert result.source_of("diameter").note == "drawing 1234 rev B"
    data = result_json(circle, result, ShownUnits.generated("mm"), DisplayPrefs())
    assert data["inputs"]["diameter"]["source"]["note"] == "drawing 1234 rev B"
    plain = circle.run({"diameter": 50.0}, "diameter")
    assert (
        result_json(circle, plain, ShownUnits.generated("mm"), DisplayPrefs())["inputs"][
            "diameter"
        ]["source"]["note"]
        == ""
    )


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, str, str]:
    status = main(list(argv))
    out, err = capsys.readouterr()
    return status, out, err


BEAM = ("run", CantileverPointLoad.id, "E=29000", "Fa=24")


def test_the_cli_shows_a_note_beside_its_input_and_sends_it_in_json(
    capsys: pytest.CaptureFixture[str],
) -> None:
    status, out, _err = _run(capsys, *BEAM, "--source", "E=AISC 360-22, §A3", "--source", "Fa= ")
    assert status == 0
    assert "29000 ksi  (entered, source: AISC 360-22, §A3)" in out
    assert "24 ksi  (entered)\n" in out, "a blank note is none"
    status, out, _err = _run(capsys, *BEAM, "--source", "modulus=AISC 360-22", "--json")
    assert status == 0
    inputs = json.loads(out)["inputs"]
    assert inputs["modulus"]["source"]["note"] == "AISC 360-22"
    assert inputs["allowable"]["source"]["note"] == ""


@pytest.mark.parametrize(
    ("source", "said"),
    [
        ("I=Table 1-11", "isn't given"),
        ("E", "Expected --source NAME=TEXT"),
        ("Q=x", "Unknown input"),
        ("E=" + "x" * (NOTE_LIMIT + 1), "at most"),
    ],
)
def test_the_cli_refuses_a_note_it_cant_keep(
    capsys: pytest.CaptureFixture[str], source: str, said: str
) -> None:
    status, _out, err = _run(capsys, *BEAM, "--source", source)
    assert status != 0
    assert said in err


def test_the_cli_refuses_a_note_given_twice(capsys: pytest.CaptureFixture[str]) -> None:
    status, _out, err = _run(capsys, *BEAM, "--source", "E=a", "--source", "modulus=b")
    assert status != 0
    assert "twice" in err
