"""Reading and writing the preferences file (ADR-0025 §5).

The session's snapshot is the GUI's: it updates it whatever a write returns, so a failed
save never undoes a choice. Problems are returned as values, never raised.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

from caddcalc.core.i18n import _
from caddcalc.preferences.model import (
    MAX_BYTES,
    Preference,
    PreferenceProblem,
    PreferenceRegistry,
    Preferences,
    corrupt_problem,
    decode,
    encode,
)

_EMPTY = encode(Preferences())


class PreferenceStore:
    """One preferences file, or none: with no path it keeps nothing and writes nothing."""

    def __init__(self, path: Path | None, registry: PreferenceRegistry) -> None:
        """Take the file's path, or None, and the definitions it holds."""
        self.path = path
        self._registry = registry

    def load(self) -> tuple[Preferences, list[PreferenceProblem]]:
        """Return the saved preferences and what's wrong with them; no file is no problem."""
        data, problem = self._read()
        if problem is not None:
            return Preferences(), [problem]
        return (Preferences(), []) if data is None else decode(data, self._registry)

    def write[T](self, pref: Preference[T], value: T) -> PreferenceProblem | None:
        """Save one key's value, merged into the file as it is now; return any problem."""
        return self._change(pref, value, reset=False)

    def reset[T](self, pref: Preference[T]) -> PreferenceProblem | None:
        """Remove one key from the file, so it takes its default; return any problem."""
        return self._change(pref, None, reset=True)

    def _change(
        self, pref: Preference[Any], value: object, *, reset: bool
    ) -> PreferenceProblem | None:
        """Re-read the file, change one key, and write it if its bytes change.

        A re-read that fails, or finds a newer schema, writes nothing. A corrupt file is
        moved aside to ``.bad`` before the new one is written. No retry (guidelines §2.3).
        """
        if self.path is None:
            return None
        data, problem = self._read()
        if problem is not None and problem.kind != "corrupt":
            return problem
        saved, problems = (Preferences(), []) if data is None else decode(data, self._registry)
        if newer := next((p for p in problems if p.kind == "newer"), None):
            return newer
        corrupt = problem is not None or any(p.kind == "corrupt" for p in problems)
        changed = encode(saved.without(pref) if reset else saved.with_value(pref, value))
        if not corrupt and changed == (_EMPTY if data is None else data):
            return None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if corrupt:
                self.path.replace(self.path.with_name(f"{self.path.name}.bad"))
            _write_atomically(self.path, changed)
        except OSError:
            message = _(
                "Your preferences couldn't be saved, so this change lasts for this session only."
            )
            return PreferenceProblem("unwritable", pref.key, message)
        return None

    def _read(self) -> tuple[bytes | None, PreferenceProblem | None]:
        """Return the file's bytes, None for no file, or a problem.

        A file over the size limit is corrupt, found from its size before it's read. A
        file that can't be read is "unreadable", never corrupt: a lock held for a moment
        mustn't set a good file aside.
        """
        if self.path is None:
            return None, None
        try:
            if self.path.stat().st_size > MAX_BYTES:
                return None, corrupt_problem()
            return self.path.read_bytes(), None
        except FileNotFoundError:
            return None, None
        except OSError:
            message = _(
                "Your preferences couldn't be read, so this session starts from the defaults."
            )
            return None, PreferenceProblem("unreadable", None, message)


def _write_atomically(path: Path, data: bytes) -> None:
    """Write ``data`` to ``path`` whole or not at all.

    A temporary file unique to this write, in the same folder, is flushed and fsynced,
    then replaces the file; on POSIX the folder is fsynced too, so the rename lasts.
    """
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}-", suffix=".tmp")
    replaced = False
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        Path(temporary).replace(path)
        replaced = True
    finally:
        if not replaced:
            Path(temporary).unlink(missing_ok=True)
    if os.name == "posix":
        folder = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(folder)
        finally:
            os.close(folder)
