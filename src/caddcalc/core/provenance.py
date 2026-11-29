"""Where each input value of a run came from (ADR-0013 §5)."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from enum import Enum
from typing import Any

from caddcalc.core.errors import InputError, UsageError
from caddcalc.core.reference import Reference

NOTE_LIMIT = 120
"""The most characters a source note may have: a citation, not a paragraph."""


class SourceKind(Enum):
    """Where an input value came from, in precedence order (ADR-0013 §4)."""

    EXPLICIT = "explicit"
    """Given for this run: a form field set to override, a CLI argument, or the API."""
    DOMAIN = "domain"
    """A domain setting the user has set."""
    DERIVED = "derived"
    """Computed from a built-in table, such as a gauge's thickness (ADR-0014)."""
    DEFAULT = "default"
    """The calculator parameter's own default."""


@dataclass(frozen=True)
class InputSource:
    """The provenance of one input value."""

    kind: SourceKind
    label: str = ""
    """Who supplied the value, e.g. ``"Sheet Metal settings"``.

    An explicit value may have one too, e.g. ``"course example"``; empty means typed or
    given plainly. A default has none.
    """
    domain: str | None = None
    """The domain id, when ``kind`` is ``DOMAIN`` or ``DERIVED``."""
    reference: Reference | None = None
    """The table and version a derived value came from; for a domain value, or an explicit
    copy of one, the citation of a starting value the user applied rather than typed
    (ADR-0014 M2)."""
    note: str = ""
    """The user's own note of where an entered value came from, e.g. ``"AISC 360-22,
    Table B4.1b"``, beside ``label``'s word for who supplied it; empty for none. Only an
    explicit value has one, and it's kept for the session only, as the value is (ADR-0013 B,
    amendments). Make it with ``checked_note``."""

    def __post_init__(self) -> None:
        """Refuse a note on a value the user didn't give, or one ``checked_note`` wouldn't keep.

        Raises:
            UsageError: The note is on a value that isn't explicit, or isn't as checked.
        """
        if not self.note:
            return
        if self.kind is not SourceKind.EXPLICIT:
            raise UsageError(
                f"Only a value given for the run has a source note, not a {self.kind.value} one"
            )
        try:
            kept = checked_note(self.note)
        except InputError as exc:
            raise UsageError(f"An unchecked source note: {exc}") from None
        if kept != self.note:
            raise UsageError(f"A source note is kept trimmed: {self.note!r}")

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable form. ``reference`` is ``None`` or its fields."""
        return {
            "kind": self.kind.value,
            "label": self.label,
            "domain": self.domain,
            "reference": None if self.reference is None else self.reference.to_dict(),
            "note": self.note,
        }


def checked_note(text: str) -> str:
    """Return a source note as it's kept: trimmed, on one line, of printable characters.

    A blank note is kept as none, ``""``. Every front end checks a note here, so each
    refuses the same notes with the same words (ADR-0013 §5).

    Raises:
        InputError: The note has a line break or another control character, or is longer
            than ``NOTE_LIMIT`` characters.
    """
    note = text.strip()
    # Cs: a lone surrogate, as POSIX argv's surrogateescape makes of bytes that aren't
    # UTF-8, can't be printed or written as JSON.
    if any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in note):
        raise InputError("A source note is one line of text, with no line breaks or tabs")
    if len(note) > NOTE_LIMIT:
        raise InputError(
            f"A source note is at most {NOTE_LIMIT} characters; this one has {len(note)}"
        )
    return note


EXPLICIT = InputSource(SourceKind.EXPLICIT)
"""The source of a value given for the run."""
DEFAULT = InputSource(SourceKind.DEFAULT)
"""The source of a parameter's own default."""
