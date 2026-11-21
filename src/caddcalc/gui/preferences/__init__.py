"""The GUI's side of saved preferences: the session's values and the Preferences dialog.

ADR-0025 §5 and §9. The store, its file and the definitions are Qt-free
(``caddcalc.preferences``, ``gui.preference_keys``); this package shows and applies them.
"""

from caddcalc.gui.preferences.dialog import AppearancePage, PreferencesDialog, PreferencesPage
from caddcalc.gui.preferences.session import PreferenceSession

__all__ = ["AppearancePage", "PreferenceSession", "PreferencesDialog", "PreferencesPage"]
