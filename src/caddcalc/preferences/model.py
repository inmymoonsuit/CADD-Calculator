"""What a saved preference is, and the file's format (ADR-0025 §3).

Pure: no files, no environment. Definitions are declared by the front end that owns them
(``gui.preference_keys``); a ``Preferences`` snapshot is passed in where it's needed,
never read as a global.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Literal, cast

from caddcalc.core.errors import SpecError, UsageError
from caddcalc.core.i18n import _

SCHEMA = 1
"""The file's schema; a file with a higher one is read but never written (ADR-0025 §5)."""
MAX_BYTES = 1 << 20
"""A larger file is corrupt, refused before it's read."""

_KEY = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+")

type JSONValue = str | int | float | bool | list[Any] | dict[str, Any] | None
type ProblemKind = Literal["unreadable", "corrupt", "newer", "invalid", "unwritable", "no_folder"]


class Choice:
    """A kind whose value is one of a fixed tuple of stable ids."""

    def __init__(self, options: tuple[tuple[str, str], ...]) -> None:
        """Take each option as ``(id, label)``, the label marked with ``N_``.

        Raises:
            SpecError: There are no options, or an id is empty or repeated.
        """
        ids = tuple(option_id for option_id, _label in options)
        if not ids or any(not option_id for option_id in ids) or len(set(ids)) != len(ids):
            raise SpecError(f"a choice needs distinct, non-empty ids: {ids!r}")
        self.ids = ids
        self._labels = dict(options)

    def label(self, option_id: str) -> str:
        """Return the option's label, untranslated; it's translated where it's shown."""
        return self._labels[option_id]

    def accepts(self, value: object) -> bool:
        """Return whether ``value`` is one of the ids."""
        return isinstance(value, str) and value in self._labels


@dataclass(frozen=True)
class Preference[T]:
    """One saved preference: its key, kind, default, and the user's words for it."""

    key: str
    """Two or more dotted segments; a built-in one is ``section.name``."""
    kind: Choice
    default: T
    label: str
    """Marked with ``N_``, translated where it's shown."""
    help: str = ""
    applies: Literal["live", "next_start"] = "live"
    """``next_start`` for a key the app reads only at startup, such as the language."""

    def __post_init__(self) -> None:
        """Check the key, the default and ``applies``.

        Raises:
            SpecError: One of them is malformed.
        """
        if not _KEY.fullmatch(self.key):
            raise SpecError(f"preference key {self.key!r} isn't dotted lowercase segments")
        if not self.kind.accepts(self.default):
            raise SpecError(
                f"preference {self.key!r}: its default {self.default!r} "
                "isn't one of its kind's values"
            )
        if self.applies not in ("live", "next_start"):
            raise SpecError(f"preference {self.key!r}: applies is {self.applies!r}")


class PreferenceRegistry:
    """A frozen set of definitions, by key."""

    def __init__(self, prefs: Iterable[Preference[Any]]) -> None:
        """Take the definitions.

        Raises:
            SpecError: A key is repeated, or is the start of another key.
        """
        by_key: dict[str, Preference[Any]] = {}
        for pref in prefs:
            if pref.key in by_key:
                raise SpecError(f"preference {pref.key!r} is declared twice")
            by_key[pref.key] = pref
        for key in by_key:
            if any(other.startswith(f"{key}.") for other in by_key):
                raise SpecError(f"preference {key!r} is the start of another key")
        self._by_key = MappingProxyType(by_key)

    def get(self, key: str) -> Preference[Any] | None:
        """Return the definition with ``key``, or None."""
        return self._by_key.get(key)

    def __iter__(self) -> Iterator[Preference[Any]]:
        """Iterate over the definitions."""
        return iter(self._by_key.values())

    def __contains__(self, pref: object) -> bool:
        """Return whether ``pref`` is this registry's definition for its key."""
        return isinstance(pref, Preference) and self._by_key.get(pref.key) is pref


@dataclass(frozen=True)
class PreferenceProblem:
    """Something wrong with the saved preferences, for the user; never the file's contents."""

    kind: ProblemKind
    key: str | None
    message: str
    """Translated when the problem is made, at run time."""


@dataclass(frozen=True)
class Preferences:
    """The user's overrides, with the keys this build can't use kept untouched.

    ``values`` holds each valid override that differs from its default. ``kept`` holds
    the keys this build doesn't know, and the raw value of a known key whose saved value
    was invalid, until the user sets that key; both are written back as they were.
    """

    values: Mapping[str, JSONValue] = field(default_factory=lambda: MappingProxyType({}))
    kept: Mapping[str, JSONValue] = field(default_factory=lambda: MappingProxyType({}))

    def get[T](self, pref: Preference[T]) -> T:
        """Return the user's value for ``pref``, or its default."""
        return cast("T", self.values.get(pref.key, pref.default))

    def with_value[T](self, pref: Preference[T], value: T) -> Preferences:
        """Return a copy with ``value`` set; a value equal to the default is dropped.

        Raises:
            UsageError: ``value`` isn't one of the preference's values.
        """
        if not pref.kind.accepts(value):
            raise UsageError(f"{value!r} isn't a value of preference {pref.key!r}")
        changed = self.without(pref)
        if value == pref.default:
            return changed
        return Preferences(
            MappingProxyType({**changed.values, pref.key: cast("JSONValue", value)}), changed.kept
        )

    def without[T](self, pref: Preference[T]) -> Preferences:
        """Return a copy with ``pref`` back to its default: Reset.

        A raw value kept for the key goes too: the user has now set it.
        """
        values = {k: v for k, v in self.values.items() if k != pref.key}
        kept = {k: v for k, v in self.kept.items() if k != pref.key}
        return Preferences(MappingProxyType(values), MappingProxyType(kept))


def _refuse_constant(name: str) -> None:
    """Refuse NaN and the infinities, which JSON doesn't have."""
    raise ValueError(f"{name} isn't JSON")


def corrupt_problem() -> PreferenceProblem:
    """Return the problem of a file whose content isn't preferences."""
    message = _(
        "Your preferences file couldn't be read as preferences, so this session uses the defaults. "
        "It will be set aside when you next change a preference."
    )
    return PreferenceProblem("corrupt", None, message)


def decode(
    data: bytes, registry: PreferenceRegistry
) -> tuple[Preferences, list[PreferenceProblem]]:
    """Read a file's bytes into a snapshot, with what's wrong with them.

    Bad content (too large, not UTF-8, not JSON, not an object, no integer schema) is
    corrupt: defaults, and one problem. A newer schema is read best effort, with a
    problem. A known key's invalid value is kept raw, with a problem naming the key.
    """
    if len(data) > MAX_BYTES:
        return Preferences(), [corrupt_problem()]
    try:
        document = json.loads(data.decode("utf-8-sig"), parse_constant=_refuse_constant)
    except (ValueError, RecursionError):  # deep nesting within the size cap, too
        return Preferences(), [corrupt_problem()]
    if not isinstance(document, dict):
        return Preferences(), [corrupt_problem()]
    schema = document.get("schema")
    saved = document.get("preferences", {})
    if (
        not isinstance(schema, int)
        or isinstance(schema, bool)
        or schema < 1
        or not isinstance(saved, dict)
    ):
        return Preferences(), [corrupt_problem()]
    problems: list[PreferenceProblem] = []
    if schema > SCHEMA:
        message = _(
            "Your preferences were saved by a newer version, "
            "so changes this session won't be saved."
        )
        problems.append(PreferenceProblem("newer", None, message))
    values: dict[str, JSONValue] = {}
    kept: dict[str, JSONValue] = {}
    for key, value in saved.items():
        pref = registry.get(key)
        if pref is None:
            kept[key] = value
        elif not pref.kind.accepts(value):
            kept[key] = value
            message = _(
                "The saved value of {key} isn't one this version knows, "
                "so it's back to its default."
            )
            problems.append(PreferenceProblem("invalid", key, message.format(key=key)))
        elif value != pref.default:
            values[key] = value
    return Preferences(MappingProxyType(values), MappingProxyType(kept)), problems


def encode(prefs: Preferences) -> bytes:
    """Return the file's bytes: the same snapshot always gives the same bytes."""
    document = {"schema": SCHEMA, "preferences": {**prefs.kept, **prefs.values}}
    text = json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return f"{text}\n".encode()
