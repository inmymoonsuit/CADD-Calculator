"""Saved preferences: how the app looks and behaves, kept between runs (ADR-0025).

A layer between the GUI and the calculators, standard library only and Qt-free. Nothing
in ``core`` or ``calculators`` reads a preference, and the CLI never does (ADR-0025 M1).
"""

from caddcalc.preferences.model import (
    Choice,
    Preference,
    PreferenceProblem,
    PreferenceRegistry,
    Preferences,
    decode,
    encode,
)
from caddcalc.preferences.paths import FILE_NAME, FolderNames, config_dir
from caddcalc.preferences.store import PreferenceStore

__all__ = [
    "FILE_NAME",
    "Choice",
    "FolderNames",
    "Preference",
    "PreferenceProblem",
    "PreferenceRegistry",
    "PreferenceStore",
    "Preferences",
    "config_dir",
    "decode",
    "encode",
]
