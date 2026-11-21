"""The GUI's saved preferences (ADR-0025 §2, §3). Qt-free, so the store's tests use it.

The GUI declares its keys and builds the registry, as ``calculators`` decides which
calculators exist; the preferences layer only offers the mechanism.
"""

from caddcalc.core.i18n import N_
from caddcalc.gui.branding import PRODUCT_NAME
from caddcalc.preferences import Choice, FolderNames, Preference, PreferenceRegistry

COLOR_SCHEME: Preference[str] = Preference(
    key="appearance.color_scheme",
    kind=Choice((("system", N_("Match system")), ("light", N_("Light")), ("dark", N_("Dark")))),
    default="system",
    label=N_("Color scheme"),
    help=N_("Follows your computer's light or dark setting."),
)
"""Match system, Light or Dark; the Theme takes its ids from here (ADR-0025 §8)."""

REGISTRY = PreferenceRegistry((COLOR_SCHEME,))

FOLDER_NAMES = FolderNames(windows_macos=PRODUCT_NAME, linux=PRODUCT_NAME.lower().replace(" ", "-"))
"""The folder's names, from the one source of the product's name (ADR-0025 §4)."""
