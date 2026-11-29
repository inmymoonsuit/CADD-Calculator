"""Main window: calculators and their families on the left; their pages on the right."""

from __future__ import annotations

import functools
import math
import sys
import traceback
import weakref
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from functools import cache
from html import escape
from itertools import pairwise
from typing import Any, Concatenate, cast, override

from PySide6.QtCore import (
    QModelIndex,
    QPersistentModelIndex,
    Qt,
    QTimer,
    QUrl,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QFont,
    QFontDatabase,
    QFontMetricsF,
    QGuiApplication,
    QPalette,
    QScreen,
    QTextDocument,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSplitter,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from caddcalc.core import (
    CaddCalcError,
    Calculator,
    Choice,
    DerivedValue,
    Domain,
    DomainSettings,
    DomainValues,
    Fact,
    InputError,
    InputSource,
    Method,
    Note,
    NoteKind,
    OutOfRangeError,
    Param,
    Reference,
    Registry,
    Result,
    SourceKind,
    StartingValue,
    TypedValue,
    UnitSet,
    UsageError,
    ValueOrigin,
    checked_note,
)
from caddcalc.core.formatting import (
    HEADED,
    DisplayPrefs,
    NumberSymbols,
    ShownUnits,
    choice_text,
    describe_error,
    describe_note,
    describe_override,
    describe_setting_uses,
    describe_source,
    echo,
    format_output,
    input_in_set,
    method_notes,
    param_parts,
    picked_text,
    render_step,
    unit_parts,
    unit_suffix,
)
from caddcalc.core.i18n import _
from caddcalc.core.spec import named
from caddcalc.core.units import (
    CLOSE_UP_SYMBOLS,
    Dimension,
    Unit,
    UnitInTextError,
    base_text,
    registry,
)
from caddcalc.gui.actions import AppActions
from caddcalc.gui.branding import GENERIC, PRODUCT_NAME, Branding
from caddcalc.gui.focus_ring import OUTLINED, FocusRing
from caddcalc.gui.icons import (
    TABLER_DIR,
    Scheme,
    clear_cache,
    current_scheme,
    icon,
    render,
    role_color,
)
from caddcalc.gui.name_tips import NameTips
from caddcalc.gui.outlines import Outline, error_outline, strongest, strongest_first
from caddcalc.gui.pages import (
    PageDocument,
    PageScrollArea,
    PageStack,
    PageWidget,
)
from caddcalc.gui.reflow import Reflow, WrappingForm
from caddcalc.gui.regional import number_symbols
from caddcalc.gui.result_fields import COPY_ALL_KEYS, COPY_ALL_NAME, ResultsPanel, announce
from caddcalc.gui.style_tokens import Rect, Size
from caddcalc.gui.text_units import line_spacing, text_unit
from caddcalc.gui.ui_style import secondary_text, ui_style
from caddcalc.gui.unit_picker import (
    EchoField,
    UnitPicker,
    WheelGuard,
    choice_name,
    picker_text_width,
)
from caddcalc.gui.welcome import WelcomeScreen
from caddcalc.gui.window_layout import Margins, chars, fit_window, launch_size

ID_ROLE = Qt.ItemDataRole.UserRole
"""Tree item data holding a calculator row's calculator id."""
DOMAIN_ROLE = int(Qt.ItemDataRole.UserRole) + 1
"""Tree item data holding a family row's domain id."""
NO_CALCULATORS = "No calculators loaded"
"""Shown under a family with no calculator, e.g. when all its plugin calculators failed."""
CHECK_INPUTS = "Check the inputs:"
"""Heads the work when an input can't be used: the user can fix it."""
CALCULATION_FAILED = "The calculation failed:"
"""Heads the work when the calculation itself failed, such as a plugin's bug."""
ICON_URL_SCHEME = "icon"
ICON_PX = 32
"""Pixel size icons are rendered at for the results pane; shown at 16 px, so sharp on HiDPI."""


COURSE_EXAMPLE = "course example"
"""How results name a value set by Load course example."""
NO_CHOICE = "None"
"""The first item of a choice with no default: nothing chosen, so values are typed."""
CHOOSE = "Choose…"
"""The first item of a grouped choice's options, until one is chosen in the group."""
CHOICE_CHARACTERS = 24
"""How many characters a choice's box is sized to show before it elides an option."""
METHOD_STATUS_ROLE = int(Qt.ItemDataRole.UserRole) + 1
"""Method box item data holding the method's status, e.g. "unverified · reproduces legacy"."""
METHOD_NOTE_ROLE = int(Qt.ItemDataRole.UserRole) + 2
"""Method box item data holding what the status rests on: the status's tooltip."""


class EntryOrigin(Enum):
    """How a calculator field's own value got there; results name all but typed ones."""

    TYPED = "typed"
    COURSE_EXAMPLE = "course example"
    FAMILY_COPY = "family copy"
    """Copied from the family value when the user unticked "Use … value"."""


@dataclass(frozen=True)
class FieldEntry:
    """A calculator field's own value: text the user typed, or a base value set for them."""

    value: TypedValue | float
    origin: EntryOrigin = EntryOrigin.TYPED
    copied_from: DerivedValue | None = None
    """The derived value a family copy was made from; its note stays with the copy."""
    applied: ValueOrigin | None = None
    """The origin of the applied family value a copy was made from; its citation and its
    note stay with the copy, as a derived value's do (ADR-0014 M2)."""

    @property
    def base_value(self) -> float:
        """The value, in base units."""
        return self.value.value if isinstance(self.value, TypedValue) else self.value


@dataclass(frozen=True)
class _SourceNote:
    """A field's source note as typed, and the origin of the value it was written for."""

    origin: EntryOrigin
    text: str = ""


@dataclass(frozen=True)
class _EditStart:
    """How a calculator field stood when the user began editing it."""

    entry: FieldEntry | None
    overridden: bool
    shown: str
    in_use: float | None


def _slot(method: Callable[..., object], *args: object) -> Callable[..., None]:
    """Return a slot that calls the bound ``method`` with ``args`` first, holding it weakly.

    A ``functools.partial`` of a bound method, connected to a signal of the window's own
    widget, kept the window alive from its children: Qt holds the slot and the slot holds
    the window, a cycle through C++ that Python's collector can't see. The window then
    outlived the code that made it and was torn down during interpreter exit, re-entrantly,
    which crashed (KI-019). This slot does nothing once the window is gone.
    """
    owner = weakref.WeakMethod(method)

    def call(*signal_args: object) -> None:
        bound = owner()
        if bound is not None:
            bound(*args, *signal_args)

    return call


class _MethodItems(QStyledItemDelegate):
    """Shows each method in the method box's open list with its status, so they compare.

    The closed box shows the name alone, with the status beside it (ADR-0021 §7).
    """

    @override
    def initStyleOption(
        self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex
    ) -> None:
        super().initStyleOption(option, index)
        status = index.data(METHOD_STATUS_ROLE)
        if status:
            option.text = f"{option.text}  [{status}]"


class ResultsBrowser(PageDocument):
    """A results pane that can show the vendored icons inline.

    It serves ``icon:<scheme>/<role>/<name>`` image URLs (written by ``_img``) by rendering
    the Tabler icon in the palette color for that role and scheme.
    """

    @override
    def loadResource(self, type: int, name: QUrl | str) -> Any:
        url = QUrl(name) if isinstance(name, str) else name
        kind = getattr(type, "value", type)
        if kind == QTextDocument.ResourceType.ImageResource.value and (
            url.scheme() == ICON_URL_SCHEME
        ):
            parts = url.path().split("/")
            if len(parts) == 3 and parts[0] in ("light", "dark"):
                scheme, role, icon_name = parts
                if (TABLER_DIR / f"{icon_name}.svg").is_file():
                    return render(icon_name, role_color(role, cast(Scheme, scheme)), ICON_PX)
        return super().loadResource(type, name)


def _settings_boundary[**P](
    action: Callable[Concatenate[MainWindow, P], None],
) -> Callable[Concatenate[MainWindow, P], None]:
    """Make a settings-page action an isolation boundary (ADR-0006, amendments).

    The page runs the family's code, perhaps a plugin's: its options, the values it
    derives, its facts and starting values. If that fails, the page shows the error in
    place of the form, never a half-built one.
    """

    @functools.wraps(action)
    def guarded(window: MainWindow, /, *args: P.args, **kwargs: P.kwargs) -> None:
        try:
            action(window, *args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            window._settings_page_failed(exc)

    return guarded


PAGE_TITLE_POINTS = 16
"""The calculator page's title size, in points."""


class MainWindow(QMainWindow):
    """The main window: calculators and their families on the left; a page on the right.

    A calculator's page has its inputs, results, and work. A family's page has its shared
    settings (ADR-0013 §8).
    """

    def __init__(
        self,
        registry: Registry | None = None,
        branding: Branding = GENERIC,
        actions: AppActions | None = None,
        symbols: NumberSymbols | None = None,
        *,
        build: bool = True,
    ) -> None:
        """Make the window over ``registry``'s calculators, and build it unless told not to.

        Args:
            registry: The calculators and domains to show; the built-ins and plugins when
                ``None``.
            branding: The app's identity, for the title and About.
            actions: The app's shared commands; the window makes its own when ``None``.
            symbols: How numbers are written and typed; the system's regional format
                when ``None`` (ADR-0020 §4).
            build: Build its contents now. Startup makes the window's shell first, so the
                welcome card can be its owned window before the card shows, and builds it
                once the card has painted (ADR-0015, amendments).
        """
        super().__init__()
        self.registry: Registry
        """The calculators and domains shown, once the window is built."""
        self._registry = registry
        self.built = False
        """Whether its contents are built (``build``)."""
        self.branding = branding
        self.app_actions = actions if actions is not None else AppActions(branding, self)
        self.prefs = DisplayPrefs(symbols=number_symbols() if symbols is None else symbols)
        self.output_sets: dict[str, str] = {}
        """The key of the output set the user picked for each calculator, by its id; a
        calculator not named follows its inputs (ADR-0024 §6)."""
        self.followed_sets: dict[str, str] = {}
        """The key of the set each calculator's results last followed its inputs to, kept
        while its length fields disagree (``_output_set``)."""
        self.output_picks: dict[tuple[str, str], str] = {}
        """The choice the user picked for each output with its own picker, by calculator
        id and output key."""
        self.calculator: Calculator | None = None
        """The calculator whose page is shown, if one is."""
        self.domain: Domain | None = None
        """The domain whose settings page is shown, if one is."""
        self.entries: dict[str, dict[str, FieldEntry]] = {}
        """Each calculator's own values, by calculator id and parameter key.

        An absent key means the calculator's default.
        """
        self.overrides: dict[str, set[str]] = {}
        """The shared parameters each calculator overrides; sticky for the session (C)."""
        self.fields: dict[str, tuple[Param, EchoField]] = {}
        self.pickers: dict[str, UnitPicker] = {}
        """Each shown field's unit picker, by parameter key; a unitless field has none."""
        self.unit_fixes: dict[str, tuple[QWidget, QLabel, QPushButton]] = {}
        """Each shown field's offer to move a unit typed in it into its picker (Q5)."""
        self.source_fields: dict[str, tuple[QPushButton, QLineEdit]] = {}
        """Each shown field's Source button and the note it opens, by parameter key."""
        self.source_notes: dict[tuple[str, str], _SourceNote] = {}
        """Each field's source note, by (calculator id, key), for the session only, as the
        values are (ADR-0013 B, amendments).

        A value carries only the note the user wrote for it: the note goes once the field
        has no value of its own, or a value of another origin, such as a course example.
        """
        self.field_choices: dict[tuple[str, str], str] = {}
        """The unit or form each calculator field is picked in, by (calculator id, key),
        where it isn't its default: the user's pick, or one it followed (ADR-0024 §3)."""
        self.led_dimensions: set[tuple[str, Dimension]] = set()
        """The dimensions whose pickers the user has changed on each calculator, by
        (calculator id, dimension): the first change carries to the pickers the user
        hasn't set, and after it each picker is the user's (ADR-0024 Q6)."""
        self.pending_fields: dict[tuple[str, str], str] = {}
        """Text typed in a calculator field that can't be read, by (calculator id, key).

        It outlives the page, so the text and its explanation are still there when the
        user comes back.
        """
        self.edit_starts: dict[tuple[str, str], _EditStart] = {}
        """How each field being edited stood when its edit began, by (calculator id, key)."""
        self.field_notices: dict[tuple[str, str], str] = {}
        """One-time notes for calculator fields, shown until the user leaves the page."""
        self.result: Result | None = None
        """The shown calculator's last result, or ``None`` while its inputs have errors."""
        self.inherit_boxes: dict[str, QCheckBox] = {}
        self.override_notes: dict[str, QLabel] = {}
        self.domain_settings = DomainSettings()
        """The domain settings the user has set; kept for the life of the window (§7)."""
        self.setting_fields: dict[str, tuple[Param, QLineEdit]] = {}
        self.setting_abouts: dict[str, QLabel] = {}
        self.allowed_boxes: dict[str, QComboBox] = {}
        """The choice box of each input that takes only certain values (``Param.allowed``)."""
        self.setting_pickers: dict[str, UnitPicker] = {}
        """Each family setting's unit picker, for a setting with a unit (ADR-0024 U2b)."""
        self.setting_fixes: dict[str, tuple[QWidget, QLabel, QPushButton]] = {}
        """Each setting's "Use 3 mm?" row, shown while its text names a unit (Q5)."""
        self.choice_rows: dict[str, tuple[QComboBox | None, QComboBox]] = {}
        """Each choice's group box (``None`` when its options have no groups) and option box."""
        self.choice_groups: dict[tuple[str, str], str] = {}
        """The group picked for a choice with no option chosen yet, by (domain id, key)."""
        self.domain_notices: list[str] = []
        """Choices the last change cleared, announced on the settings page until the next."""
        self._wheel_guard = WheelGuard(self)
        self.facts_label: QLabel | None = None
        """What the domain tells about its selections, when it tells anything."""
        self.start_rows: dict[str, QHBoxLayout] = {}
        """The row under each settings field that holds its starting-value buttons."""
        self.start_buttons: dict[str, list[QPushButton]] = {}
        """The buttons offering each setting's cited starting values (ADR-0014 M2)."""
        self.pending_settings: dict[tuple[str, str], str] = {}
        """Text typed in a settings field but not applied, by (domain id, setting key).

        It outlives the page, so refused text and its explanation are still there when the
        user comes back.
        """

        self.setWindowTitle(PRODUCT_NAME)
        if build:
            self.build()

    def build(self) -> None:
        """Build the window's contents: the list, the pages, and the menus.

        It loads the registry, plugins included, when none was given, takes its launch
        size, and opens the first built-in calculator. Building twice does nothing.
        """
        if self.built:
            return
        self.built = True
        # The calculators load here, with the contents: startup imports this module for
        # the shell, before the welcome card's first paint (ADR-0015, amendments).
        from caddcalc.calculators import default_registry

        self.registry = default_registry() if self._registry is None else self._registry
        self.focus_ring = FocusRing(self)
        """Focus around whichever outlined input has it (WCAG 2.4.7); the window owns it."""
        self._build_ui()
        self._build_menu()
        self._apply_icons()
        # Passing messages only, such as "Copied"; the disclaimer is under the results,
        # never cut off (ADR-0021 §7).
        self.statusBar()
        self.results.announced.connect(self._show_copied)
        self.results.set_picked.connect(self._on_set_picked)
        self.results.output_picked.connect(self._on_output_picked)
        # Copy all, from anywhere in the window, while a calculator's results show (§5).
        self.copy_all_action = QAction(COPY_ALL_NAME, self)
        self.copy_all_action.setShortcut(COPY_ALL_KEYS)
        self.copy_all_action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        self.copy_all_action.triggered.connect(self._copy_all)
        self.addAction(self.copy_all_action)
        self.app_actions.theme.changed.connect(self._on_color_scheme_changed)
        # Saved preferences' problems, each told once a session (ADR-0025 §5).
        self.app_actions.session.noticed.connect(self.statusBar().showMessage)
        if notices := self.app_actions.session.notices:
            self.statusBar().showMessage(" ".join(notices))

        # It opens on the first built-in calculator: a plugin's calculator in a built-in
        # family can sort above it, and its code runs only once it's chosen.
        items = list(self._calculator_items())
        first = next((i for i in items if i.data(0, ID_ROLE) in builtin_ids()), None)
        first = first or next(iter(items), None)
        if first is not None:
            self.tree.setCurrentItem(first)

    # --- layout ---------------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        # A row too narrow for its name gives the whole name in its tooltip.
        self.tree.setItemDelegate(NameTips(self.tree))
        grouped = self.registry.by_domain()
        for domain in self.registry.domains():
            parent = QTreeWidgetItem([_(domain.name)])
            parent.setData(0, DOMAIN_ROLE, domain.id)
            parent.setToolTip(0, _(domain.summary))
            for calc in grouped.get(domain, []):
                child = QTreeWidgetItem([_(calc.name)])
                child.setData(0, ID_ROLE, calc.id)
                child.setToolTip(0, _(calc.summary))
                parent.addChild(child)
            if not parent.childCount():
                placeholder = QTreeWidgetItem([NO_CALCULATORS])
                placeholder.setFlags(Qt.ItemFlag.NoItemFlags)
                parent.addChild(placeholder)
            self.tree.addTopLevelItem(parent)
        self.tree.expandAll()
        self.tree.currentItemChanged.connect(self._on_tree_changed)

        self.title = QLabel()
        # A font, not a style sheet: a style sheet keeps the palette it was polished with
        # when the scheme changes (ADR-0025 §8).
        title_font = QFont(self.title.font())
        title_font.setPointSizeF(PAGE_TITLE_POINTS)
        title_font.setWeight(QFont.Weight.DemiBold)
        self.title.setFont(title_font)
        self.summary = QLabel()
        self.summary.setWordWrap(True)

        self.method_box = QComboBox()
        self.method_box.currentIndexChanged.connect(self._on_method_changed)
        # The box shows the method's name; its status, which matters for trust, shows
        # beside it, or under it when narrow, and the open list shows both (ADR-0021 §7).
        self.method_box.setItemDelegate(_MethodItems(self.method_box))
        self.method_box.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.method_box.setMinimumContentsLength(self._method_min_chars())
        # One short line, never wrapped: it moves under the box rather than squeezing.
        self.method_status = QLabel()
        method_parts = Reflow()
        method_parts.add(self.method_box, 1)
        method_parts.add(self.method_status)
        self.method_row = QWidget()
        method_layout = QHBoxLayout(self.method_row)
        method_layout.setContentsMargins(0, 0, 0, 0)
        method_layout.addWidget(QLabel("Method:"))
        method_layout.addWidget(method_parts, 1)

        self.form_box = QGroupBox("Inputs")
        self.form = QFormLayout(self.form_box)
        self.example_button = QPushButton("Load course example")
        self.example_button.setToolTip(
            "Fill every input with the course example, overriding the family settings."
        )
        self.example_button.clicked.connect(self.load_course_example)
        example_row = QHBoxLayout()
        example_row.addWidget(self.example_button)
        example_row.addStretch(1)
        self.results = ResultsPanel()
        # The document fills the height the results leave, down to its least; below
        # that, the page scrolls and the document shows in full (ADR-0017 R3).
        self.output = ResultsBrowser(round(ui_style().result_field.document_min_height))
        self.output.setOpenExternalLinks(True)
        self.calculator_page = QWidget()
        calc_col = QVBoxLayout(self.calculator_page)
        calc_col.setContentsMargins(0, 0, 0, 0)
        calc_col.addLayout(example_row)
        calc_col.addWidget(self.form_box)
        # The panel grows to its cap, then stays centred: the space beyond is shared.
        results_row = QHBoxLayout()
        results_row.setContentsMargins(0, 0, 0, 0)
        results_row.addStretch(0)
        results_row.addWidget(self.results, 1)
        results_row.addStretch(0)
        calc_col.addLayout(results_row)
        calc_col.addWidget(self.output, 1)

        self.settings_box = QGroupBox("Family settings")
        # A narrow page puts each label above its field, rather than scrolling sideways.
        self.settings_form = WrappingForm(self.settings_box)
        self.clear_settings_button = QPushButton("Clear all")
        self.clear_settings_button.setToolTip(
            "Unset every setting of this family, and return each choice to its default."
        )
        self.clear_settings_button.clicked.connect(self._clear_domain_settings)
        self.settings_failed = False
        """Whether the settings page shows why it couldn't be built, in place of its form."""
        self.domain_note = QLabel()
        self.domain_note.setWordWrap(True)
        self.domain_note.setTextFormat(Qt.TextFormat.RichText)
        buttons = QHBoxLayout()
        buttons.addWidget(self.clear_settings_button)
        buttons.addStretch(1)
        # The page scrolls down, never sideways: a material's facts and a setting's help can
        # outgrow the window's height, and its rows reflow to its width (ADR-0021 §7).
        domain_content = PageWidget()
        self.domain_page = PageScrollArea(domain_content)
        domain_col = QVBoxLayout(domain_content)
        domain_col.setContentsMargins(0, 0, 0, 0)
        domain_col.addWidget(self.settings_box)
        domain_col.addLayout(buttons)
        domain_col.addWidget(self.domain_note)
        domain_col.addStretch(1)

        self.pages = PageStack()
        self.pages.addWidget(self.calculator_page)
        self.pages.addWidget(self.domain_page)

        right = PageWidget()
        col = QVBoxLayout(right)
        col.addWidget(self.title)
        col.addWidget(self.summary)
        col.addWidget(self.method_row)
        col.addWidget(self.pages, 1)

        # Too short a window scrolls the page as a whole: title, options, inputs,
        # every result field, and the document's least height (ADR-0017 R3).
        self.page_scroll = PageScrollArea(right, self.output)
        # The least a page shows, so the window can't shrink to a sliver.
        self.page_scroll.setMinimumHeight(self._least_page_height())
        layout, unit = ui_style().layout, text_unit(self.font())
        self.page_scroll.setMaximumWidth(chars(layout.page_max_chars, unit))
        # The page sits left-aligned beside the list, up to its cap, with its scroll bar at
        # its own edge; beyond it is plain background, a future right-hand pane's place
        # (ADR-0021 §4, §5).
        page_slot = QWidget()
        slot = QHBoxLayout(page_slot)
        slot.setContentsMargins(0, 0, 0, 0)
        slot.setSpacing(0)
        slot.addWidget(self.page_scroll, 1)
        slot.addStretch(0)
        self.splitter = QSplitter()
        self.splitter.addWidget(self.tree)
        self.splitter.addWidget(page_slot)
        # The list never collapses; a window resize goes to the page, up to its cap.
        self.splitter.setChildrenCollapsible(False)
        self.tree.setMinimumWidth(chars(layout.list_min_chars, unit))
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        launch = self.launch_size()
        width, height = round(launch.width), round(launch.height)
        listed = chars(layout.list_width_chars, unit)
        self.splitter.setSizes([listed, width - listed - self.splitter.handleWidth()])
        self.setCentralWidget(self.splitter)
        self.resize(width, height)
        self._style_document()

    def launch_size(self) -> Size:
        """Return the window's preferred content size, in its font's text units.

        That's the list at its launch width, its handle, and a page at its cap, by
        ``launch_lines`` line spacings: never sized to the pages, so a taller page scrolls
        as a whole (ADR-0021 §3, amendments; KI-024).
        """
        font = self.font()
        handle = self.splitter.handleWidth()
        layout = ui_style().layout
        return launch_size(layout, text_unit(font), line_spacing(font), handle)

    def fit_to_screen(self, screen: QScreen | None = None) -> None:
        """Give the window its launch size, fitted to ``screen``, and centre it there.

        It shrinks to the screen's work area less its frame and ``screen_margin``, never
        below its least size, and stays a window, never maximized: the app is used beside a
        CAD window (ADR-0021 §3). Call it before the window shows, so the frame can be
        measured from the native window.

        Args:
            screen: The screen to open on, such as the welcome card's; the window's own,
                or the primary screen, when ``None``.
        """
        screen = screen or self.screen() or QGuiApplication.primaryScreen()
        if screen is None:
            return
        self.winId()  # the native window, whose frame the platform knows before it shows
        handle = self.windowHandle()
        if handle is not None and handle.screen() is not screen:
            handle.setScreen(screen)
        margins = handle.frameMargins() if handle is not None else None
        frame = (
            Margins(margins.left(), margins.top(), margins.right(), margins.bottom())
            if margins is not None
            else Margins(0, 0, 0, 0)
        )
        area = screen.availableGeometry()
        least = self.minimumSizeHint()
        content = fit_window(
            self.launch_size(),
            Size(least.width(), least.height()),
            frame,
            Rect(area.x(), area.y(), area.width(), area.height()),
            ui_style().layout.screen_margin,
        )
        self.setGeometry(
            round(content.x), round(content.y), round(content.width), round(content.height)
        )

    def _method_min_chars(self) -> int:
        """Return the method box's least width: its longest method name, measured.

        It's counted in the widths of "X" that a combo box's least contents length counts,
        over every method in the registry, so no method's name is ever cut off
        (``method_min_chars``, ADR-0021 §7).
        """
        metrics = QFontMetricsF(self.method_box.font())
        x = metrics.horizontalAdvance("X")
        names = (m.label for calc in self.registry for m in calc.methods)
        longest = max((metrics.horizontalAdvance(name) for name in names), default=0.0)
        return math.ceil(longest / x) if x > 0 else 0

    def _least_page_height(self) -> int:
        """The page's title, its method row, and one result field, with their spacing."""
        tokens = ui_style().result_field
        field = round(tokens.min_height + 2 * (tokens.focus_width + tokens.focus_gap))
        page = self.page_scroll.widget()
        column = page.layout() if page is not None else None
        top, spacing = (
            (0, 0) if column is None else (column.contentsMargins().top(), column.spacing())
        )
        method = self.method_row.sizeHint().height()
        return top + self.title.sizeHint().height() + spacing + method + spacing + field

    def _style_document(self) -> None:
        """Give the document the result fields' surface, so they match in both themes."""
        color = QColor(role_color(ui_style().result_field.fill_role, current_scheme()))
        palette = self.output.palette()
        palette.setColor(QPalette.ColorRole.Base, color)
        self.output.setPalette(palette)
        # Windows 11's style stops a scroll area's viewport filling its background and
        # paints its own control colour there, which would hide this surface.
        self.output.viewport().setAutoFillBackground(True)

    def _calculator_items(self) -> Iterator[QTreeWidgetItem]:
        """Yield the tree's calculator rows, in order."""
        for i in range(self.tree.topLevelItemCount()):
            domain = self.tree.topLevelItem(i)
            for j in range(domain.childCount() if domain is not None else 0):
                child = domain.child(j) if domain is not None else None
                if child is not None and child.data(0, ID_ROLE):
                    yield child

    def _build_menu(self) -> None:
        self.app_actions.fill(self.menuBar())
        self.app_actions.welcome.triggered.connect(self.show_welcome)

    def _apply_icons(self) -> None:
        """(Re)color every icon for the current light or dark scheme."""
        for i in range(self.tree.topLevelItemCount()):
            domain = self.tree.topLevelItem(i)
            if domain is not None:
                domain.setIcon(0, icon("category"))
        for child in self._calculator_items():
            child.setIcon(0, icon("calculator"))
        self.app_actions.about.setIcon(icon("info-circle"))

    def _on_color_scheme_changed(self, *_args: object) -> None:
        clear_cache()
        self._apply_icons()
        self._style_document()
        self.results.restyle()
        self._show_method_status()
        self.recompute()
        self._show_setting_problems()

    def show_welcome(self) -> WelcomeScreen:
        """Open the welcome screen over this window (Help > Welcome Screen).

        It belongs to this window, blocks it until it's closed, and is deleted when closed
        (ADR-0015, amendments).
        """
        welcome = WelcomeScreen(self.branding, self.app_actions, self)
        welcome.show()
        return welcome

    # --- selection ------------------------------------------------------------------------

    def _on_tree_changed(self, current: QTreeWidgetItem | None, _previous: object) -> None:
        if current is None:
            return
        if calc_id := current.data(0, ID_ROLE):
            self.select_calculator(str(calc_id))
        elif domain_id := current.data(0, DOMAIN_ROLE):
            self.select_domain(str(domain_id))

    def select_calculator(self, calc_id: str) -> None:
        """Show the calculator with ``calc_id`` and build its input form."""
        calc = self.registry.get(calc_id)
        self._apply_setting_edits()
        self._leave_calculator()
        self.calculator = calc
        self.domain = None
        self.title.setText(_(calc.name))
        self.summary.setText(_(calc.summary))
        self.method_row.show()
        self.pages.setCurrentWidget(self.calculator_page)
        self.method_box.blockSignals(True)
        self.method_box.clear()
        for m in calc.methods:
            self.method_box.addItem(m.label, m.key)
            self.method_box.setItemData(self.method_box.count() - 1, m.status, METHOD_STATUS_ROLE)
            self.method_box.setItemData(
                self.method_box.count() - 1, m.verification_note, METHOD_NOTE_ROLE
            )
        self.method_box.blockSignals(False)
        # As wide as the widest status, so choosing another method changes only the words,
        # never the row (UI/UX's promotion review).
        self.method_status.setFixedWidth(self._widest_status(calc))
        view = self.method_box.view()
        view.setMinimumWidth(view.sizeHintForColumn(0) + 2 * view.frameWidth())
        self._show_method_status()
        self.results.build(calc)
        self._rebuild_form()

    def select_domain(self, domain_id: str) -> None:
        """Show the settings page of the domain with ``domain_id``."""
        domain = self.registry.domain(domain_id)
        self._apply_setting_edits()
        self._leave_calculator()
        self.domain = domain
        self.calculator = None
        self.title.setText(_(domain.name))
        self.summary.setText(_(domain.summary))
        self.method_row.hide()
        self.pages.setCurrentWidget(self.domain_page)
        self._rebuild_domain_form()

    @property
    def method_key(self) -> str:
        """The key of the method selected in the method box."""
        return str(self.method_box.currentData())

    def _widest_status(self, calc: Calculator) -> int:
        """Return the width the status label needs for the widest of ``calc``'s statuses.

        Measured on a label of its own: the status label, once fixed, gives its fixed
        width as its size hint, whatever its text.
        """
        probe = QLabel()
        probe.setFont(self.method_status.font())
        widths = []
        for method in calc.methods:
            probe.setText(method.status)
            widths.append(probe.sizeHint().width())
        return max(widths, default=0)

    def _show_method_status(self) -> None:
        """Show the chosen method's status beside its box, e.g. "unverified · legacy".

        It's in the same quiet colour whatever it says: "verified" is a method's checked
        scope, never a sign that a result is safe to use (UI/UX's promotion review).
        """
        status = self.method_box.currentData(METHOD_STATUS_ROLE)
        self.method_status.setText("" if status is None else str(status))
        note = self.method_box.currentData(METHOD_NOTE_ROLE)
        self.method_status.setToolTip(str(note) if note else "")
        color = secondary_text(current_scheme())
        self.method_status.setStyleSheet(f"color: {color};")

    def _on_method_changed(self, _index: int) -> None:
        self._show_method_status()
        if self.calculator is not None:
            self._finish_field_edits()
            self._rebuild_form()

    # --- calculator form ------------------------------------------------------------------
    # Each field shows the value the run uses for it. Only the user's own typing creates
    # intent: a unit switch, an inherited value, and a loaded example keep their base value
    # and are never re-read from the field (ADR-0013 §9). Fields recompute as the user types,
    # but an edit is judged when it ends (Enter, focus leaving, or leaving the page or
    # switching units): keystrokes such as "0.1" on the way to "0.156" are provisional, so
    # retyping the value in use, or ending on unreadable text, records nothing (decision C).
    # A field inheriting a set family value is read-only; only unticking its box overrides.

    def _rebuild_form(self) -> None:
        """Build the calculator's form for its method, then recompute.

        An isolation boundary: building the form asks the family's code, perhaps a
        plugin's, what its shared fields inherit. If that fails, the form is cleared and
        the error shows, never a half-built form (ADR-0006, amendments).
        """
        if self.calculator is None:
            return
        try:
            self._build_form(self.calculator)
        except Exception as exc:  # noqa: BLE001
            self._clear_form()
            self._report_failure(exc)
            return
        self._chain_tabs()
        self.recompute()

    def _clear_form(self) -> None:
        for _p, old in self.fields.values():
            old.blockSignals(True)  # removing a field mustn't edit it mid-rebuild
        for box in self.allowed_boxes.values():
            box.blockSignals(True)
        for _button, note in self.source_fields.values():
            note.blockSignals(True)
        while self.form.rowCount():
            self.form.removeRow(0)
        self.fields.clear()
        self.allowed_boxes.clear()
        self.pickers.clear()
        self.unit_fixes.clear()
        self.source_fields.clear()
        self.inherit_boxes.clear()
        self.override_notes.clear()

    def _build_form(self, calc: Calculator) -> None:
        self._clear_form()
        domain = self.registry.domain(calc.domain)
        self.example_button.setVisible(any(m.legacy for m in calc.methods))
        spacers: list[QWidget] = []
        for p in calc.params_for(self.method_key):
            if p.allowed:
                self._add_allowed_row(calc, p)
                continue
            edit = EchoField()
            if self._inherits_family_value(calc, p):
                dropped = self.pending_fields.pop((calc.id, p.key), None)
                if dropped is not None:  # it can't apply while the field inherits
                    self.field_notices[calc.id, p.key] = (
                        f"Your unapplied text {dropped!r} for {p.label.lower()} was "
                        f"discarded; it now uses the {domain.name} value."
                    )
            pending = self.pending_fields.get((calc.id, p.key))
            edit.setText(self._shown_text(calc, p) if pending is None else pending)
            choice = self._choice(calc, p)
            default = p.default_value()
            if default is not None:
                shown = choice_text(default, choice, p.dimension, self.prefs)
                edit.setPlaceholderText(f"default {shown}")
            edit.set_help(p.help)
            edit.textEdited.connect(_slot(self._on_field_edited, p.key))
            edit.editingFinished.connect(_slot(self._finish_field_edit, p.key))
            field = QHBoxLayout()
            field.addWidget(edit, 1)
            # A unitless field ends where a picker would begin, so every field on the page
            # ends on one line and the pickers stand in one column (ADR-0024 §1).
            if len(p.choices) > 1:
                picker = UnitPicker(p.label, p.choices, p.dimension)
                picker.set_choice(choice)
                picker.picked.connect(_slot(self._on_picked, p.key))
                picker.stepped.connect(_slot(self._on_stepped, p.key))
                picker.installEventFilter(self._wheel_guard)
                field.addWidget(picker)
                self.pickers[p.key] = picker
            else:
                spacer = QWidget()
                field.addWidget(spacer)
                spacers.append(spacer)
            row = QVBoxLayout()
            row.addLayout(field)
            self._add_source_note(calc, p, field, row)
            fix = QWidget()
            fix_row = QHBoxLayout(fix)
            fix_row.setContentsMargins(0, 0, 0, 0)
            fix_note = QLabel()
            fix_note.setWordWrap(True)
            fix_button = QPushButton()
            fix_button.clicked.connect(_slot(self._apply_unit_fix, p.key))
            fix_row.addWidget(fix_note, 1)
            fix_row.addWidget(fix_button)
            fix.hide()
            row.addWidget(fix)
            self.unit_fixes[p.key] = (fix, fix_note, fix_button)
            if p.shared:
                box = QCheckBox(f"Use {domain.name} value")
                box.setToolTip(
                    f"Use the {domain.name} settings' value. Untick to give this calculator "
                    "its own value."
                )
                box.toggled.connect(_slot(self._on_inherit_toggled, p.key))
                field.addWidget(box)
                note = QLabel()
                note.setWordWrap(True)
                row.addWidget(note)
                self.inherit_boxes[p.key] = box
                self.override_notes[p.key] = note
            self.form.addRow(p.named, row)
            self.fields[p.key] = (p, edit)
        least = picker_text_width(self.pickers.values())
        for picker in self.pickers.values():
            picker.set_text_width(least)
        width = max((pk.sizeHint().width() for pk in self.pickers.values()), default=0)
        for spacer in spacers:
            spacer.setFixedWidth(width)

    def _add_source_note(
        self, calc: Calculator, p: Param, field: QHBoxLayout, row: QVBoxLayout
    ) -> None:
        """Add a field's Source button, and under the field the note it opens.

        The note is the user's record of where the value came from, shown in the work and
        the JSON (ADR-0013, amendments). It's open while its button is, which a field
        with a note starts with, and only while the field has a value of its own.
        """
        kept = self.source_notes.get((calc.id, p.key))
        button = QPushButton("Source")
        button.setCheckable(True)
        button.setAccessibleName(f"Source note for {p.label}")
        note = QLineEdit()
        note.setAccessibleName(f"Source of {p.label}")
        note.setPlaceholderText("Where this value comes from, such as a code section or table")
        note.setText("" if kept is None else kept.text)
        button.setChecked(kept is not None)
        button.toggled.connect(_slot(self._on_source_toggled, p.key))
        note.textEdited.connect(_slot(self._on_source_edited, p.key))
        note.editingFinished.connect(self.recompute)
        note.hide()  # until _refresh_fields shows it
        field.addWidget(button)
        row.addWidget(note)
        self.source_fields[p.key] = (button, note)

    def _on_source_toggled(self, key: str, checked: bool) -> None:
        """Open a field's note, ready to type in, or close it, keeping its text."""
        calc = self.calculator
        if calc is not None and checked and (calc.id, key) not in self.source_notes:
            self.source_notes[calc.id, key] = _SourceNote(self._entry_origin(calc, key))
        self.recompute()
        if checked:
            self.source_fields[key][1].setFocus()

    def _on_source_edited(self, key: str, text: str) -> None:
        calc = self.calculator
        if calc is not None:
            self.source_notes[calc.id, key] = _SourceNote(self._entry_origin(calc, key), text)

    def _entry_origin(self, calc: Calculator, key: str) -> EntryOrigin:
        entry = self.entries.get(calc.id, {}).get(key)
        return EntryOrigin.TYPED if entry is None else entry.origin

    def _source_note(self, calc: Calculator, p: Param) -> str:
        """Return the note a field's value carries: its text as checked, while it's open."""
        shown = self.source_fields.get(p.key)
        if shown is None or not shown[0].isChecked():
            return ""
        kept = self.source_notes.get((calc.id, p.key))
        try:
            return "" if kept is None else checked_note(kept.text)
        except InputError:  # _refresh_fields has reported it, and the run waits for a fix
            return ""

    def _add_allowed_row(self, calc: Calculator, p: Param) -> None:
        """Add an input that takes only certain values, as a choice box (ADR-0024 §7)."""
        box = QComboBox()
        for value, label in p.allowed:
            box.addItem(label, value)
        box.setCurrentIndex(max(box.findData(self._value_in_use(calc, p)), 0))
        box.setAccessibleName(p.label)
        box.setToolTip(p.help)
        box.installEventFilter(self._wheel_guard)
        box.activated.connect(_slot(self._on_allowed_chosen, p.key))
        self.form.addRow(p.named, box)
        self.allowed_boxes[p.key] = box

    def _on_allowed_chosen(self, key: str, index: int) -> None:
        """Use the value chosen in an input's choice box, as the user's own."""
        calc = self.calculator
        if calc is None or key not in self.allowed_boxes:
            return
        p = next(p for p in calc.params if p.key == key)
        value = float(self.allowed_boxes[key].itemData(index))
        entry = TypedValue.read(f"{value:g}", p.default_choice or "", p.dimension)
        self.entries.setdefault(calc.id, {})[key] = FieldEntry(entry)
        self.recompute()

    def _chain_tabs(self) -> None:
        """Tab down the page: the inputs, each result's copy button, Copy all, the document.

        An input's stops follow its row as it reads: the field, its picker, its Source
        button and its "Use … value" box, then the note under the row (ADR-0013,
        amendments). A disabled or hidden stop takes no Tab.
        """
        stops: list[QWidget] = []
        for key in [p.key for p in self.calculator.params] if self.calculator else []:
            if key in self.allowed_boxes:
                stops.append(self.allowed_boxes[key])
            if key not in self.fields:
                continue
            edit = self.fields[key][1]
            stops.append(edit)
            if key in self.pickers:
                stops.append(self.pickers[key])
            if key in self.source_fields:
                stops.append(self.source_fields[key][0])
            if key in self.inherit_boxes:
                stops.append(self.inherit_boxes[key])
            if key in self.source_fields:
                stops.append(self.source_fields[key][1])
        stops += [*self.results.focus_chain(), self.output]
        for before, after in pairwise(stops):
            QWidget.setTabOrder(before, after)

    def _copy_all(self) -> None:
        if self.pages.currentWidget() is self.calculator_page:
            self.results.copy_all()

    def _show_copied(self, message: str) -> None:
        """Show a copy's message long enough to read; its check shows for less (R4)."""
        self.statusBar().showMessage(message, round(ui_style().result_field.copied_status_ms))

    def _inherits(self, calc: Calculator, p: Param) -> bool:
        """Whether ``p`` takes its domain's value in ``calc``, rather than overriding it."""
        return p.shared and p.key not in self.overrides.get(calc.id, set())

    def _family_value(self, calc: Calculator, p: Param) -> TypedValue | None:
        """The value ``p`` takes from ``calc``'s domain, if any: the set one, else a derived one.

        A derived value shows and inherits exactly like a set one (ADR-0014, review M3).
        """
        if not p.shared:
            return None
        set_value = self.domain_settings.get(self.registry.domain(calc.domain), p.key)
        if set_value is not None:
            return set_value
        derived = self._derived_value(calc, p)
        return None if derived is None else _derived_entry(derived, p.dimension)

    def _derived_value(self, calc: Calculator, p: Param) -> DerivedValue | None:
        """The value ``p`` takes from its domain's choices, when no value is set for it."""
        if not p.shared:
            return None
        domain = self.registry.domain(calc.domain)
        if self.domain_settings.get(domain, p.key) is not None:
            return None
        return self.domain_settings.for_domain(domain).derived.get(p.key)

    def _inherits_family_value(self, calc: Calculator, p: Param) -> bool:
        return self._inherits(calc, p) and self._family_value(calc, p) is not None

    def _own_value(self, calc: Calculator, p: Param) -> float | None:
        """The value ``calc`` itself has for ``p``: what the user set, or else the default."""
        entry = self.entries.get(calc.id, {}).get(p.key)
        return p.default_value() if entry is None else entry.base_value

    def _value_in_use(self, calc: Calculator, p: Param) -> float | None:
        """The value the run uses for ``p``: the family's, or else the calculator's own."""
        inherited = self._family_value(calc, p)
        if self._inherits(calc, p):
            return p.default_value() if inherited is None else inherited.value
        return self._own_value(calc, p)

    def _shown_text(self, calc: Calculator, p: Param) -> str:
        """Return the text a field shows: the value the run uses for it."""
        choice = self._choice(calc, p)
        if self._inherits(calc, p):
            inherited = self._family_value(calc, p)
            if inherited is not None:
                return picked_text(inherited, choice, self.prefs)
        else:
            entry = self.entries.get(calc.id, {}).get(p.key)
            if entry is not None and isinstance(entry.value, TypedValue):
                return picked_text(entry.value, choice, self.prefs)
        value = self._value_in_use(calc, p)
        return "" if value is None else choice_text(value, choice, p.dimension, self.prefs)

    def _choice(self, calc: Calculator, p: Param) -> str:
        """Return the unit or form ``p``'s field is picked in on ``calc``: set, or its default."""
        return self.field_choices.get((calc.id, p.key), p.default_choice or "")

    def _units_for(self, calc: Calculator | None = None) -> ShownUnits:
        """Return the units a calculator's results are shown in.

        That's its output set, each output's own pick, and each field's choice. A
        calculator with no sets, whose every output has its own unit, form or picks, takes
        the inch set for its notes and messages.
        """
        calc = self.calculator if calc is None else calc
        if calc is None:
            return _settings_units()
        unit_set = self._output_set(calc)
        picks = {
            o.key: self.output_picks[calc.id, o.key]
            for o in calc.outputs
            if (calc.id, o.key) in self.output_picks
        }
        inputs = {p.key: self._choice(calc, p) for p in calc.params}
        if unit_set is None:
            return replace(_settings_units(), picks=picks, inputs=inputs, key="")
        return ShownUnits.of(unit_set, picks=picks, inputs=inputs)

    def _output_set(self, calc: Calculator) -> UnitSet | None:
        """Return the set ``calc``'s results show in: the user's pick, or the followed one.

        Until the user picks one, it follows the length fields the method shows while
        they're all in one choice. While they disagree it stays on the set it last
        followed, the first set if none yet (ADR-0024 §6, as amended at stop 2): a field
        of another method, hidden, doesn't count.
        """
        sets = calc.unit_sets()
        if not sets:
            return None
        by_key = {unit_set.key: unit_set for unit_set in sets}
        if (picked := self.output_sets.get(calc.id)) in by_key:
            return by_key[picked]
        method = self.method_key if calc is self.calculator else ""
        # While a page is built its method box can still hold another calculator's.
        known = method in {m.key for m in calc.methods}
        shown = calc.params_for(method) if known else calc.params
        lengths = {self._choice(calc, p) for p in shown if p.dimension is Dimension.LENGTH}
        if len(lengths) == 1:
            (choice,) = lengths
            for unit_set in sets:
                if unit_set.choices.get(Dimension.LENGTH) == choice:
                    self.followed_sets[calc.id] = unit_set.key
                    return unit_set
        return by_key.get(self.followed_sets.get(calc.id, ""), sets[0])

    def _on_set_picked(self, key: str) -> None:
        """Show the results in the set the user picked, for the rest of the session."""
        if self.calculator is not None and key:
            self.output_sets[self.calculator.id] = key
            self.recompute()

    def _on_output_picked(self, key: str, choice: str) -> None:
        """Show an output with its own picker in the choice the user picked."""
        if self.calculator is not None:
            self.output_picks[self.calculator.id, key] = choice
            self.recompute()

    def _setting_units(self, domain: Domain, setting: Param) -> ShownUnits:
        """Return the units a family setting's messages and work are in: its picker's.

        The rest, such as a note's stress, are the inch set's, as a settings page has no
        output set (ADR-0024 U2b).
        """
        choice = self.domain_settings.field_choice(domain, setting.key)
        return _settings_units().with_inputs({setting.key: choice})

    @property
    def _decimal(self) -> str:
        """The regional format's decimal mark, which typing may use besides "."."""
        return self.prefs.symbols.decimal

    def _read(self, p: Param, text: str) -> TypedValue:
        """Read a field's text in the unit or form its picker shows (ADR-0024 E2).

        Raises:
            InputError: The text isn't a value in it, or names a unit.
        """
        calc = self.calculator
        if calc is None:
            raise UsageError("a field is read only on a calculator's page")
        choice = self._choice(calc, p)
        return TypedValue.read(text, choice, p.dimension, decimal=self._decimal)

    def _field_problem(self, p: Param, text: str) -> str | None:
        """Return why ``text`` can't be read as a value of ``p``, or ``None`` if it can."""
        try:
            self._read(p, text)
        except UnitInTextError as exc:
            if exc.choice is not None and exc.choice in p.choices:
                # The fix's sentence and button are in the field's note area; the list
                # says only what's wrong, so the sentence shows once.
                return f"{p.label}: {exc.text!r} names a unit"
            # A unit the picker doesn't offer, as ′ in a bend angle, gets no "Use 30′?":
            # there's nothing to pick (review L1 at stop 1).
            return f"{p.label}: {_unit_fix_text(exc, offered=False)}"
        except InputError as exc:
            return f"{p.label}: {exc}"
        return None

    def _unit_fix(self, p: Param, text: str) -> UnitInTextError | None:
        """Return the fix for text that names a unit, if it does and the fix is one."""
        try:
            self._read(p, text)
        except UnitInTextError as exc:
            return exc if exc.choice is not None and exc.choice in p.choices else None
        except InputError:
            return None
        return None

    def _on_field_edited(self, key: str, text: str) -> None:
        """Apply a keystroke provisionally, so results follow the typing.

        The first keystroke of an edit records how the field stood, so the edit can be
        judged, and undone if it changes nothing, when it ends (``_finish_field_edit``).
        Empty text drops the field's own value; unreadable text is kept and applies nothing.
        """
        calc = self.calculator
        if calc is None:
            return
        p, _edit = self.fields[key]
        own = self.entries.setdefault(calc.id, {})
        overrides = self.overrides.setdefault(calc.id, set())
        if (calc.id, key) not in self.edit_starts:
            pending = self.pending_fields.get((calc.id, key))
            self.edit_starts[calc.id, key] = _EditStart(
                entry=own.get(key),
                overridden=key in overrides,
                shown=self._shown_text(calc, p) if pending is None else pending,
                in_use=self._value_in_use(calc, p),
            )
        if not text.strip():
            self.pending_fields.pop((calc.id, key), None)
            own.pop(key, None)
        elif self._field_problem(p, text) is not None:
            self.pending_fields[calc.id, key] = text
        else:
            self.pending_fields.pop((calc.id, key), None)
            own[key] = FieldEntry(self._read(p, text))
            if p.shared:
                overrides.add(key)
        self.recompute()

    def _finish_field_edit(self, key: str) -> None:
        """Judge an edit as it ends: keep it, or put the field back as it stood.

        An edit that ends on the text the field showed, or on the value already in use,
        changes nothing; nor does one that ends on unreadable text, which stays shown with
        its error. Anything else is kept, and in a shared field overrides for the session.
        """
        calc = self.calculator
        if calc is None or key not in self.fields:
            return
        # KI-018: focus leaving for another window (Alt+Tab) also ends an edit here.
        start = self.edit_starts.pop((calc.id, key), None)
        if start is None:
            return
        p, edit = self.fields[key]
        text = edit.text()
        if not text.strip():
            unchanged = self._value_in_use(calc, p) == start.in_use
        elif self._field_problem(p, text) is not None:
            unchanged = True
        else:
            value = self._read(p, text).value
            unchanged = text.strip() == start.shown or value == start.in_use
        if unchanged:
            own = self.entries.setdefault(calc.id, {})
            if start.entry is None:
                own.pop(key, None)
            else:
                own[key] = start.entry
            overrides = self.overrides.setdefault(calc.id, set())
            if start.overridden:
                overrides.add(key)
            else:
                overrides.discard(key)
        self.recompute()

    def _finish_field_edits(self) -> None:
        """End every edit in the shown calculator's fields, as leaving each field would."""
        for key in list(self.fields):
            self._finish_field_edit(key)

    def _on_stepped(self, key: str, choice: str) -> None:
        """Re-read a field as its closed picker steps to ``choice``, with nothing more (§3).

        Each step is reversible, so only the field's own text is re-read, or its value
        shown converted; the fields that follow, and the announcement, wait until the
        choice settles (``_on_picked``).
        """
        calc = self.calculator
        if calc is None or key not in self.fields:
            return
        p, _edit = self.fields[key]
        try:
            self._finish_field_edits()
            if choice != self._choice(calc, p):
                self._switch(calc, p, choice)
        finally:
            self._show_choices(calc)  # the picker shows what the field reads, whatever failed

    def _on_picked(self, key: str, choice: str) -> None:
        """Settle a field's unit or form, carry it to the fields that follow, and say so.

        The user's own number is kept and re-read in the new choice; a value the user
        didn't type keeps its quantity and is shown converted (Q4). The first settled
        pick of a dimension on a calculator carries to its other fields of that
        dimension that show a value the user didn't type: a field the user typed a
        number in is set, since the number was typed in the unit its picker showed (Q6,
        §3 as amended). After it, each picker is the user's.
        """
        calc = self.calculator
        if calc is None or key not in self.fields:
            return
        p, _edit = self.fields[key]
        followers: list[Param] = []
        try:
            self._finish_field_edits()
            if choice != self._choice(calc, p):
                self._switch(calc, p, choice)
            if (calc.id, p.dimension) not in self.led_dimensions:
                self.led_dimensions.add((calc.id, p.dimension))
                followers = [
                    q
                    for q in calc.params
                    if q.dimension is p.dimension
                    and q.key != key
                    and choice in q.choices
                    and self._choice(calc, q) != choice
                    and not self._typed_in(calc, q)
                ]
            for q in followers:
                self._switch(calc, q, choice)
        finally:
            self._show_choices(calc)  # the pickers show what the fields read, whatever failed
        said = [self._said(calc, p)]
        # Every follower moves, the other methods' too, but only the shown ones are named.
        shown = [q for q in followers if q.key in self.fields]
        if shown:
            labels = ", ".join(q.label.lower() for q in shown)
            plural = DIMENSION_PLURALS.get(p.dimension, p.dimension.value.capitalize())
            said.append(f"{plural} now in {choice_name(choice, p.dimension)}: {labels}")
        message = ". ".join(said)
        self.statusBar().showMessage(message, round(ui_style().result_field.copied_status_ms))
        announce(self.pickers.get(key, self), message)

    def _typed_in(self, calc: Calculator, p: Param) -> bool:
        """Whether the user typed a number in ``p``'s field: its own text, or text pending."""
        entry = self.entries.get(calc.id, {}).get(p.key)
        typed = entry is not None and entry.origin is EntryOrigin.TYPED
        return typed or (calc.id, p.key) in self.pending_fields

    def _said(self, calc: Calculator, p: Param) -> str:
        """Say how ``p``'s field reads now: its typed number re-read, or its value shown."""
        name = choice_name(self._choice(calc, p), p.dimension)
        text = self._own_text(calc, p)
        if text is None or self._inherits_family_value(calc, p):
            shown = self._shown_text(calc, p)
            return f"{p.label}: shown in {name}, {shown}" if shown else f"{p.label}: in {name}"
        if (calc.id, p.key) in self.pending_fields:
            return f"{p.label}: {text} can't be read in {name}"
        return f"{p.label}: {text} now read as {name}"

    def _own_text(self, calc: Calculator, p: Param) -> str | None:
        """The text the user typed in ``p``'s field, pending or read, if there's any."""
        pending = self.pending_fields.get((calc.id, p.key))
        if pending is not None:
            return pending
        entry = self.entries.get(calc.id, {}).get(p.key)
        if entry is not None and entry.origin is EntryOrigin.TYPED:
            return entry.value.text if isinstance(entry.value, TypedValue) else None
        return None

    def _show_choices(self, calc: Calculator) -> None:
        """Show each field in its choice, in place, then recompute.

        In place, not by rebuilding the form: the picker that was picked is still
        emitting its signal, and a rebuild would delete it under its own feet.
        """
        for key, (p, edit) in self.fields.items():
            choice = self._choice(calc, p)
            picker = self.pickers.get(key)
            if picker is not None and picker.choice != choice:
                picker.set_choice(choice)
            pending = self.pending_fields.get((calc.id, key))
            text = self._shown_text(calc, p) if pending is None else pending
            if edit.text() != text:  # so a field the pick didn't change keeps its undo
                edit.setText(text)
            default = p.default_value()
            if default is not None:
                shown = choice_text(default, choice, p.dimension, self.prefs)
                edit.setPlaceholderText(f"default {shown}")
        self.recompute()

    def _switch(self, calc: Calculator, p: Param, choice: str) -> None:
        """Pick ``choice`` for ``p``'s field, and re-read the text the user typed in it.

        The field forgets its undo: an earlier text undone would be read in ``choice``,
        a value never entered (review L2 at stop 1).
        """
        self.field_choices[calc.id, p.key] = choice
        if p.key in self.fields:
            edit = self.fields[p.key][1]
            edit.setText(edit.text())  # setText clears a line edit's undo
        text = self._own_text(calc, p)
        if text is None or self._inherits_family_value(calc, p):
            return  # a value the user didn't type keeps its quantity, shown converted
        own = self.entries.setdefault(calc.id, {})
        try:
            own[p.key] = FieldEntry(self._read(p, text))
            self.pending_fields.pop((calc.id, p.key), None)
        except InputError:
            self.pending_fields[calc.id, p.key] = text

    def _apply_unit_fix(self, key: str) -> None:
        """Move a unit typed in a field into its picker: pick it, and keep the number (Q5).

        The user's click is the picker's author, as a pick is, so it carries to the fields
        that follow, and the number then reads as typed in it.
        """
        calc = self.calculator
        if calc is None or key not in self.fields:
            return
        p, edit = self.fields[key]
        fix = self._unit_fix(p, edit.text())
        if fix is None or fix.choice is None:
            return
        if fix.choice != self._choice(calc, p):
            self.pending_fields[calc.id, key] = fix.number  # so the pick re-reads it
            self._on_picked(key, fix.choice)
        # The number is the user's, typed in the choice the click set: kept as typed,
        # never judged as an edit that ended where it began.
        self.edit_starts.pop((calc.id, key), None)
        self.pending_fields.pop((calc.id, key), None)
        p, edit = self.fields[key]
        self.entries.setdefault(calc.id, {})[key] = FieldEntry(self._read(p, fix.number))
        if p.shared:
            self.overrides.setdefault(calc.id, set()).add(key)
        edit.setText(fix.number)
        self.recompute()
        edit.setFocus()

    def _leave_calculator(self) -> None:
        """End the shown calculator's edits, and forget notices it has already shown."""
        if self.calculator is not None:
            self._finish_field_edits()
            calc_id = self.calculator.id
            for key in [k for k in self.field_notices if k[0] == calc_id]:
                del self.field_notices[key]

    def _on_inherit_toggled(self, key: str, inherit: bool) -> None:
        """Tick to use the family value; untick to override it with an exact copy of it.

        The copy changes nothing until the user edits it (as CAD tools do), and results
        name it as copied from the family settings.
        """
        calc = self.calculator
        if calc is None:
            return
        self._finish_field_edit(key)
        p, edit = self.fields[key]
        overrides = self.overrides.setdefault(calc.id, set())
        if inherit:
            overrides.discard(key)
        else:
            inherited = self._family_value(calc, p)
            if inherited is not None:
                applied = self.domain_settings.origin(self.registry.domain(calc.domain), key)
                self.entries.setdefault(calc.id, {})[key] = FieldEntry(
                    inherited, EntryOrigin.FAMILY_COPY, self._derived_value(calc, p), applied
                )
            overrides.add(key)
        self.pending_fields.pop((calc.id, key), None)
        self.field_notices.pop((calc.id, key), None)
        edit.setText(self._shown_text(calc, p))
        self.recompute()

    def load_course_example(self) -> None:
        """Fill the course method's inputs with the course example (decision D).

        The built-in defaults are the course examples (docs/user/calculators/sheet-metal.md),
        so each input the course method uses gets its default as an explicit value, and
        shared ones override the family settings. A method that isn't the course's is
        switched to the course method, so the example gives the lesson's answer. Inputs
        the course doesn't use, such as K, are left exactly as they were.
        """
        calc = self.calculator
        if calc is None:
            return
        course = next((m for m in calc.methods if m.legacy), None)
        if course is None:
            return
        self._finish_field_edits()  # a shortcut or script may load mid-edit
        if not calc.get_method(self.method_key).legacy:
            self.method_box.blockSignals(True)
            self.method_box.setCurrentIndex(self.method_box.findData(course.key))
            self.method_box.blockSignals(False)
        lesson = calc.params_for(course.key)
        self.entries.setdefault(calc.id, {}).update(
            {
                p.key: FieldEntry(value, EntryOrigin.COURSE_EXAMPLE)
                for p in lesson
                if (value := p.default_value()) is not None
            }
        )
        self.overrides.setdefault(calc.id, set()).update(p.key for p in lesson if p.shared)
        for p in lesson:
            self.pending_fields.pop((calc.id, p.key), None)
        self._rebuild_form()

    def _entry_label(self, calc: Calculator, p: Param, entry: FieldEntry) -> str:
        """Return how results name ``entry``'s value; empty for a value the user typed.

        A copy of the family value is credited to where it came from, the family settings
        or a derived value such as a gauge's, only while that still gives the same value.
        """
        if entry.origin is EntryOrigin.COURSE_EXAMPLE:
            return COURSE_EXAMPLE
        if entry.origin is EntryOrigin.FAMILY_COPY:
            domain = self.registry.domain(calc.domain)
            if entry.copied_from is not None:
                name = describe_source(entry.copied_from.source)
                derived = self._derived_value(calc, p)
                same = derived is not None and (derived.source, derived.value) == (
                    entry.copied_from.source,
                    entry.base_value,
                )
            else:
                family = InputSource(
                    SourceKind.DOMAIN,
                    domain.settings_label,
                    domain=domain.id,
                    reference=None if entry.applied is None else entry.applied.reference,
                )
                name = describe_source(family)
                inherited = self.domain_settings.get(domain, p.key)
                same = (
                    inherited is not None
                    and inherited.value == entry.base_value
                    and self.domain_settings.origin(domain, p.key) == entry.applied
                )
            return f"copied from {name}" if same else f"copied earlier from {name}"
        return ""

    def _run_arguments(
        self, calc: Calculator
    ) -> tuple[dict[str, float], dict[str, InputSource], dict[str, Note], DomainValues]:
        """Return the explicit inputs, their labels and notes, and the settings for ``calc``.

        An inheriting field passes nothing, so the run takes the family value, set or
        derived, or else the default. An overriding field passes its own value, or nothing
        for its default, and its key is left out of the settings, set, derived, and applied
        alike, so the family value can't take its place. A copy of a derived or applied
        value carries its note.
        """
        own = self.entries.get(calc.id, {})
        inputs: dict[str, float] = {}
        labels: dict[str, InputSource] = {}
        notes: dict[str, Note] = {}
        for p in calc.params_for(self.method_key):
            entry = own.get(p.key)
            if entry is not None and not self._inherits(calc, p):
                inputs[p.key] = entry.base_value
                label = self._entry_label(calc, p, entry)
                note = self._source_note(calc, p)
                if label or note:
                    # A copy of an applied or derived value keeps its citation, or its table,
                    # so result checks see where it came from too.
                    reference = None
                    if entry.origin is EntryOrigin.FAMILY_COPY:
                        copied = entry.applied or entry.copied_from
                        reference = None if copied is None else _reference_of(copied)
                    labels[p.key] = InputSource(
                        SourceKind.EXPLICIT, label, reference=reference, note=note
                    )
                if entry.origin is EntryOrigin.FAMILY_COPY:
                    source = entry.copied_from or entry.applied
                    if source is not None and source.note is not None:
                        notes[p.key] = source.note
        domain = self.registry.domain(calc.domain)
        overridden = self.overrides.get(calc.id, set())
        family = self.domain_settings.for_domain(domain)
        settings = replace(
            family,
            values={k: v for k, v in family.values.items() if k not in overridden},
            derived={k: v for k, v in family.derived.items() if k not in overridden},
            origins={k: v for k, v in family.origins.items() if k not in overridden},
        )
        return inputs, labels, notes, settings

    def _refresh_fields(self, calc: Calculator) -> list[str]:
        """Show each field's state, and return why any field's text can't be read.

        Shared fields show their box while a family value is set, are read-only while
        inheriting it, and show a note while overriding it or after unapplied text in them
        was discarded.
        """
        domain = self.registry.domain(calc.domain)
        problems = []
        for key, (p, edit) in self.fields.items():
            pending = self.pending_fields.get((calc.id, key))
            problem = None if pending is None else self._field_problem(p, pending)
            _set_outline(edit, error_outline() if problem else None)
            if problem:
                problems.append(problem)
            edit.setReadOnly(self._inherits_family_value(calc, p))
            entry = self.entries.get(calc.id, {}).get(key)
            typed = (
                entry.value
                if pending is None
                and entry is not None
                and isinstance(entry.value, TypedValue)
                and not self._inherits(calc, p)
                and entry.value.choice == self._choice(calc, p)
                else None
            )
            edit.set_echo(None if typed is None else echo(typed, self.prefs))
            own_entry = None if self._inherits(calc, p) else entry
            if source_problem := self._refresh_source(calc, p, own_entry):
                problems.append(source_problem)
            fix_row, fix_note, fix_button = self.unit_fixes[key]
            fix = None if pending is None else self._unit_fix(p, pending)
            fix_row.setVisible(fix is not None)
            if fix is not None:
                fix_note.setText(_unit_fix_text(fix))
                fix_button.setText(_unit_fix_button(fix))
            box = self.inherit_boxes.get(key)
            note = self.override_notes.get(key)
            if box is None or note is None:
                continue
            inherited = self._family_value(calc, p)
            box.setVisible(inherited is not None)
            box.blockSignals(True)
            box.setChecked(self._inherits(calc, p))
            box.blockSignals(False)
            own = self._own_value(calc, p)
            text = self.field_notices.get((calc.id, key), "")
            if inherited is not None and not self._inherits(calc, p) and own is not None:
                text = describe_override(
                    domain.name,
                    inherited.value,
                    own,
                    p.dimension,
                    self._choice(calc, p),
                    self.prefs,
                )
            note.setText(text)
            note.setVisible(bool(text))
        return problems

    def _refresh_source(self, calc: Calculator, p: Param, entry: FieldEntry | None) -> str | None:
        """Show a field's Source button and note; return why its note can't be kept.

        ``entry`` is the field's own value, or None while it inherits or is on its
        default, when there's nothing for a note to go with and the button is off. A note
        written for a value of another origin, or for one now gone, goes with it: a family
        copy or a course example never shows a note the user wrote for their own value.
        """
        button, note = self.source_fields[p.key]
        kept = self.source_notes.get((calc.id, p.key))
        if kept is not None and (entry is None or entry.origin is not kept.origin):
            del self.source_notes[calc.id, p.key]
            kept = None
            note.setText("")
            button.blockSignals(True)
            button.setChecked(False)
            button.blockSignals(False)
        own = entry is not None
        button.setEnabled(own)
        button.setToolTip(
            "Note where this value comes from, shown in the work and the JSON."
            if own
            else "Give this input a value of its own to note where it comes from."
        )
        shown = own and button.isChecked()
        note.setVisible(shown)
        problem = None
        if shown and kept is not None:
            try:
                checked_note(kept.text)
            except InputError as exc:
                problem = f"{p.label} source: {exc}"
        _set_outline(note, error_outline() if problem else None)
        return problem

    def recompute(self) -> None:
        """Run the calculator on the form's values, and show the result or the input errors.

        The focus ring follows the outlines only once the run is shown, so nothing about
        the ring can stop a run or leave an old result on screen.
        """
        try:
            self._recompute()
        finally:
            self.focus_ring.refresh()  # an outline may have come or gone

    def _recompute(self) -> None:
        calc = self.calculator
        if calc is None:
            return
        self.result = None
        # An isolation boundary: whatever goes wrong reading the fields, running, or
        # showing the result, the fields go blank and the error shows; a result from
        # before never stays on screen (ADR-0017 §4, amendments). The fields' state comes
        # from the family's values, which a plugin's code may derive.
        try:
            problems = self._refresh_fields(calc)
            if problems:
                self._show_failure(problems, CHECK_INPUTS)
                return
            inputs, labels, notes, settings = self._run_arguments(calc)
            result = calc.run(
                inputs,
                method=self.method_key,
                settings=settings,
                explicit_sources=labels,
                explicit_notes=notes,
            )
            for key, outline in strongest(result.notes, self.fields).items():
                _set_outline(self.fields[key][1], outline)
            units = self._units_for(calc)
            self._show_output_units(units)
            self.results.show_result(result, units, self.prefs)
            self.output.setHtml(
                result_html(
                    calc,
                    result,
                    units,
                    self.prefs,
                    current_scheme(),
                    include_results=False,
                    typed=self._typed(calc),
                )
            )
            self.result = result
        except Exception as exc:  # noqa: BLE001
            self._report_failure(exc)

    def _typed(self, calc: Calculator) -> dict[str, TypedValue]:
        """Return what the user typed in each of ``calc``'s fields, by parameter key."""
        own = self.entries.get(calc.id, {})
        return {
            key: entry.value
            for key, entry in own.items()
            if entry.origin is EntryOrigin.TYPED and isinstance(entry.value, TypedValue)
        }

    def _show_output_units(self, units: ShownUnits) -> None:
        """Show the set and each output's pick, or what it follows, in the output pickers."""
        self.results.show_set(units.key)
        calc = self.calculator
        for output in calc.outputs if calc is not None else ():
            if output.picks:
                self.results.show_pick(output.key, units.output_choice(output))

    def _report_failure(self, exc: Exception) -> None:
        """Show why there's no result: an input to fix, or a calculation that failed."""
        _write_bug(exc)
        if isinstance(exc, InputError):
            self._show_failure([describe_error(exc, self._units_for(), self.prefs)], CHECK_INPUTS)
        else:
            message = _failure_text(exc, self._units_for(), self.prefs)
            self._show_failure([message], CALCULATION_FAILED)

    def _show_failure(self, errors: list[str], heading: str) -> None:
        """Blank the results, and show why there are none in the work."""
        self.result = None
        units = self._units_for()
        self._show_output_units(units)
        self.results.show_result(None, units, self.prefs)
        self.output.setHtml(_error_html(errors, current_scheme(), heading))

    # --- domain settings page -------------------------------------------------------------
    # Fields apply on Enter or when focus leaves them, and are checked as the user types.
    # Applying every keystroke would store passing prefixes ("1" on the way to "15") in
    # values that calculators the user can't see from here will use.

    @_settings_boundary
    def _rebuild_domain_form(self) -> None:
        """Build a row per choice and per setting of ``self.domain``.

        A setting's field holds unapplied text or the set value. What the choices derive
        for it shows as its placeholder and under it (``_refresh_domain_details``).
        """
        domain = self.domain
        if domain is None:
            return
        self.settings_failed = False
        self._clear_settings_form()
        for choice in domain.choices:
            self._add_choice_row(domain, choice)
        if domain.details is not None:
            self.facts_label = QLabel()
            self.facts_label.setTextFormat(Qt.TextFormat.RichText)
            self.facts_label.setWordWrap(True)
            self.settings_form.add_row("Facts", self.facts_label)
        spacers: list[QWidget] = []
        for setting in domain.settings:
            edit = QLineEdit()
            edit.setPlaceholderText("not set")
            picked = self.domain_settings.field_choice(domain, setting.key)
            pending = self.pending_settings.get((domain.id, setting.key))
            if pending is not None:
                edit.setText(pending)
                edit.setModified(True)
            elif (entry := self.domain_settings.get(domain, setting.key)) is not None:
                edit.setText(picked_text(entry, picked, self.prefs))
            edit.setToolTip(setting.help)
            edit.textEdited.connect(_slot(self._on_setting_edited, setting.key))
            edit.editingFinished.connect(_slot(self._apply_setting, setting.key))
            field = QHBoxLayout()
            field.addWidget(edit, 1)
            # As on a calculator page: a picker for a setting with a unit, and a spacer
            # for one without, so the fields end in one column (ADR-0024 U2b).
            if len(setting.choices) > 1:
                picker = UnitPicker(setting.label, setting.choices, setting.dimension)
                picker.set_choice(picked)
                picker.picked.connect(_slot(self._on_setting_picked, setting.key))
                picker.stepped.connect(_slot(self._on_setting_picked, setting.key))
                picker.installEventFilter(self._wheel_guard)
                field.addWidget(picker)
                self.setting_pickers[setting.key] = picker
            else:
                spacer = QWidget()
                field.addWidget(spacer)
                spacers.append(spacer)
            about = QLabel()
            about.setTextFormat(Qt.TextFormat.RichText)
            about.setWordWrap(True)
            starts = QHBoxLayout()
            starts.addStretch(1)
            row = QVBoxLayout()
            row.addLayout(field)
            # As a calculator field offers it: a unit typed in the text moves to the
            # picker at a click, its number kept (ADR-0024 Q5; UI/UX's PR #3 L3).
            fix = QWidget()
            fix_row = QHBoxLayout(fix)
            fix_row.setContentsMargins(0, 0, 0, 0)
            fix_note = QLabel()
            fix_note.setWordWrap(True)
            fix_button = QPushButton()
            fix_button.clicked.connect(_slot(self._apply_setting_fix, setting.key))
            fix_row.addWidget(fix_note, 1)
            fix_row.addWidget(fix_button)
            fix.hide()
            row.addWidget(fix)
            self.setting_fixes[setting.key] = (fix, fix_note, fix_button)
            row.addLayout(starts)
            row.addWidget(about)
            self.start_rows[setting.key] = starts
            self.settings_form.add_row(named(setting.label, setting.symbol), row)
            self.setting_fields[setting.key] = (setting, edit)
            self.setting_abouts[setting.key] = about
        least = picker_text_width(self.setting_pickers.values())
        for picker in self.setting_pickers.values():
            picker.set_text_width(least)
        width = max((pk.sizeHint().width() for pk in self.setting_pickers.values()), default=0)
        for spacer in spacers:
            spacer.setFixedWidth(width)
        for choice in domain.choices:
            self._fill_choice(domain, choice)
        self.settings_box.setVisible(bool(domain.settings or domain.choices))
        self.clear_settings_button.setEnabled(bool(domain.settings or domain.choices))
        self._refresh_domain_details()
        self._show_setting_problems()

    def _clear_settings_form(self) -> None:
        for _setting, old in self.setting_fields.values():
            old.blockSignals(True)  # removing a focused field mustn't apply it mid-rebuild
        for picker in self.setting_pickers.values():
            picker.blockSignals(True)
        for boxes in self.choice_rows.values():
            for box in boxes:
                if box is not None:
                    box.blockSignals(True)
        while self.settings_form.rowCount():
            self.settings_form.removeRow(0)
        self.setting_fields.clear()
        self.setting_abouts.clear()
        self.setting_pickers.clear()
        self.setting_fixes.clear()
        self.choice_rows.clear()
        self.start_rows.clear()
        self.start_buttons.clear()
        self.facts_label = None

    def _settings_page_failed(self, exc: Exception) -> None:
        """Show why the family's settings can't be shown, in place of the whole form."""
        _write_bug(exc)
        self.settings_failed = True
        # Hidden at once, and cleared once control is back in the event loop: the failure
        # can come from a signal of one of the form's own boxes, which mustn't be deleted
        # while it's emitting.
        self.settings_box.hide()
        QTimer.singleShot(0, self, self._clear_failed_settings)
        color = role_color("text_error", current_scheme())
        message = escape(_failure_text(exc, _settings_units(), self.prefs))
        self.domain_note.setText(
            f"<p style='color:{color}'><b>The settings couldn't be shown:</b></p>"
            f"<ul><li>{message}</li></ul>"
        )

    def _clear_failed_settings(self) -> None:
        if self.settings_failed:  # not if the page was built again since
            self._clear_settings_form()

    def _add_choice_row(self, domain: Domain, choice: Choice) -> None:
        """Add a choice's row: a group box when its options are grouped, and an option box."""
        grouped = any(o.group for o in domain.options(choice.key, self._selections(domain)))
        group_box = QComboBox() if grouped else None
        option_box = QComboBox()
        for box in (group_box, option_box):
            if box is not None:
                box.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
                box.installEventFilter(self._wheel_guard)
                # Sized to a short label, not the longest option, so the page doesn't widen;
                # the open list still shows each option whole.
                box.setSizeAdjustPolicy(
                    QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
                )
                box.setMinimumContentsLength(CHOICE_CHARACTERS)
        # Side by side when there's room for both, else one above the other (ADR-0021 §7).
        boxes = Reflow()
        if group_box is not None:
            group_box.setToolTip(choice.help)
            group_box.currentIndexChanged.connect(_slot(self._on_choice_group_changed, choice.key))
            boxes.add(group_box, 2)
        option_box.setToolTip(choice.help)
        option_box.currentIndexChanged.connect(_slot(self._on_choice_option_changed, choice.key))
        boxes.add(option_box, 1)
        about = QLabel(f"<small>{escape(choice.help)}</small>")
        about.setTextFormat(Qt.TextFormat.RichText)
        about.setWordWrap(True)
        row = QVBoxLayout()
        row.addWidget(boxes)
        row.addWidget(about)
        self.settings_form.add_row(choice.label, row)
        self.choice_rows[choice.key] = (group_box, option_box)

    def _selections(self, domain: Domain) -> dict[str, str]:
        """Return the option selected for each of ``domain``'s choices that has one."""
        return {
            c.key: option
            for c in domain.choices
            if (option := self.domain_settings.choice(domain, c.key)) is not None
        }

    def _fill_choice(self, domain: Domain, choice: Choice, *, groups: bool = True) -> None:
        """Show a choice's options under the current selections, and select its own.

        Args:
            domain: The domain the choice belongs to.
            choice: The choice.
            groups: Refill the group box too. Its own change handler passes False.
        """
        group_box, option_box = self.choice_rows[choice.key]
        options = domain.options(choice.key, self._selections(domain))
        current = self.domain_settings.choice(domain, choice.key)
        chosen = next((o for o in options if o.key == current), None)
        shown = list(options)
        for box in (group_box, option_box):
            if box is not None:
                box.blockSignals(True)
        if group_box is not None:
            names = list(dict.fromkeys(o.group for o in options))
            group = chosen.group if chosen else self.choice_groups.get((domain.id, choice.key))
            if groups:
                group_box.clear()
                if choice.default is None:
                    group_box.addItem(NO_CHOICE, None)
                for name in names:
                    group_box.addItem(name, name)
                group_box.setCurrentIndex(max(group_box.findData(group), 0))
            group = group_box.currentData()
            shown = [o for o in options if o.group == group] if group else []
        option_box.clear()
        # A choice that always has an option, such as a temper its material marks as its
        # default, offers no "None": choosing it would only select the default again.
        always = any(o.default for o in options) or (
            choice.default is not None and any(o.key == choice.default for o in options)
        )
        if group_box is not None or not always:
            option_box.addItem(CHOOSE if group_box is not None else NO_CHOICE, None)
        for option in shown:
            option_box.addItem(option.label, option.key)
        option_box.setCurrentIndex(max(option_box.findData(current), 0) if chosen else 0)
        option_box.setEnabled(bool(shown))
        for box in (group_box, option_box):
            if box is not None:
                box.blockSignals(False)

    def _on_choice_group_changed(self, key: str, _index: int) -> None:
        """Show the picked group's options and reset the choice's option, e.g. the gauge."""
        domain = self.domain
        if domain is None:
            return
        group_box, _option_box = self.choice_rows[key]
        group = None if group_box is None else group_box.currentData()
        if group:
            self.choice_groups[domain.id, key] = group
        else:
            self.choice_groups.pop((domain.id, key), None)
        self._change_choice(domain, key, None)

    def _on_choice_option_changed(self, key: str, _index: int) -> None:
        domain = self.domain
        if domain is not None:
            self._change_choice(domain, key, self.choice_rows[key][1].currentData())

    @_settings_boundary
    def _change_choice(self, domain: Domain, key: str, option: str | None) -> None:
        """Choose ``option`` for the choice ``key``, or clear it, and show what follows.

        Choices that depended on it and lost their option are announced (ADR-0014).
        """
        before = self.domain_settings
        if option is None:
            self.domain_settings = before.clear_choice(domain, key)
        else:
            self.domain_settings = before.set_choice(domain, key, option)
        self.domain_notices = [
            f"{domain.choice(cleared.key).label} "
            + ("reset to its default." if cleared.outcome == "default" else "cleared.")
            for cleared in self.domain_settings.cleared_choices(domain, before)
        ]
        for choice in domain.choices:
            if choice.key != key:
                self._fill_choice(domain, choice)
            elif option is None:
                self._fill_choice(domain, choice, groups=False)
        self._refresh_domain_details()
        self._show_setting_problems()

    def _refresh_domain_details(self) -> None:
        """Show what the choices derive for each setting, and who uses it.

        A derived value shows as the field's placeholder, and under the field with its
        source, its caution, and its work. A value typed in the field overrides it by
        precedence; clearing the field restores it.
        """
        domain = self.domain
        if domain is None:
            return
        family = self.domain_settings.for_domain(domain)
        self._refresh_selection_details(domain)
        for key, (setting, edit) in self.setting_fields.items():
            derived = family.derived.get(key)
            choice = self.domain_settings.field_choice(domain, key)
            if derived is None:
                edit.setPlaceholderText("not set")
            else:
                entry = _derived_entry(derived, setting.dimension)
                shown = picked_text(entry, choice, self.prefs)
                edit.setPlaceholderText(f"{shown} ({derived.source.label})")
            uses = self.registry.setting_uses(domain.id, key)
            self.setting_abouts[key].setText(
                _setting_about_html(
                    setting,
                    uses,
                    overridden_in=[
                        calc.name
                        for calc, _methods in uses
                        if key in self.overrides.get(calc.id, set())
                    ],
                    derived=_derived_html(
                        setting,
                        derived,
                        overridden=key in family.values,
                        choice=choice,
                        units=self._setting_units(domain, setting),
                        prefs=self.prefs,
                        scheme=current_scheme(),
                    ),
                    applied=self.domain_settings.origin(domain, key),
                )
            )

    def _refresh_selection_details(self, domain: Domain) -> None:
        """Show the domain's facts about the selections, and its starting-value buttons."""
        selections = self._selections(domain)
        if self.facts_label is not None:
            facts = domain.facts(selections)
            self.facts_label.setText(_facts_html(facts, self.prefs))
            self.settings_form.setRowVisible(self.facts_label, bool(facts))
        offered = domain.starting_values(selections)
        for key, row in self.start_rows.items():
            for button in self.start_buttons.pop(key, []):
                # Hidden now: deletion waits for the event loop, and a removed button
                # would show meanwhile at a child's default size, over the form.
                row.removeWidget(button)
                button.hide()
                button.deleteLater()
            buttons = []
            for start in (s for s in offered if s.setting == key):
                button = QPushButton(f"Use {start.label}")
                button.setToolTip(_start_tooltip(start))
                button.clicked.connect(_slot(self._apply_starting_value, start))
                row.insertWidget(row.count() - 1, button)
                buttons.append(button)
            self.start_buttons[key] = buttons

    @_settings_boundary
    def _apply_starting_value(self, start: StartingValue, *_checked: object) -> None:
        """Set a cited starting value as the user's own, keeping its citation and prompt.

        It is applied exactly as offered, with its table entry (ADR-0014 M2); typing over
        the field afterwards drops the citation.
        """
        domain = self.domain
        if domain is None or start.setting not in self.setting_fields:
            return
        self.domain_settings = self.domain_settings.set(
            domain, start.setting, start.entry, origin=start.origin
        )
        self.pending_settings.pop((domain.id, start.setting), None)
        _setting, edit = self.setting_fields[start.setting]
        choice = self.domain_settings.field_choice(domain, start.setting)
        edit.setText(picked_text(start.entry, choice, self.prefs))
        edit.setModified(False)
        self._refresh_domain_details()
        self._show_setting_problems()

    def _setting_problem(self, setting: Param, text: str) -> str | None:
        """Return why ``text`` can't be applied to ``setting``, or ``None`` if it can."""
        domain = self.domain
        if domain is None or not text.strip():
            return None
        try:
            self.domain_settings.set_text(domain, setting.key, text, decimal=self._decimal)
        except UnitInTextError as exc:
            if exc.choice is not None and exc.choice in setting.choices:
                # The fix's sentence and button are under the field; the list says only
                # what's wrong, so the sentence shows once, as on a calculator page.
                return f"{named(setting.label, setting.symbol)}: {exc.text!r} names a unit"
            return f"{named(setting.label, setting.symbol)}: {_unit_fix_text(exc, offered=False)}"
        except InputError as exc:
            message = describe_error(exc, self._setting_units(domain, setting), self.prefs)
            if isinstance(exc, OutOfRangeError):  # a range error already names the setting
                return message
            return f"{named(setting.label, setting.symbol)}: {message}"
        return None

    def _setting_fix(self, setting: Param, text: str) -> UnitInTextError | None:
        """Return the fix for a setting's text that names a unit, if it does and it's one."""
        domain = self.domain
        if domain is None:
            return None
        try:
            self.domain_settings.set_text(domain, setting.key, text, decimal=self._decimal)
        except UnitInTextError as exc:
            return exc if exc.choice is not None and exc.choice in setting.choices else None
        except InputError:
            return None
        return None

    @_settings_boundary
    def _apply_setting_fix(self, key: str) -> None:
        """Move a unit typed in a setting into its picker, and apply the number (Q5).

        As a calculator field's fix does: the click picks the unit, and the number is then
        read as typed in it. Only the fix's row hides; the form isn't rebuilt under the
        button's own signal (KI-019).
        """
        domain = self.domain
        if domain is None or key not in self.setting_fields:
            return
        setting, edit = self.setting_fields[key]
        pending = self.pending_settings.get((domain.id, key))
        fix = None if pending is None else self._setting_fix(setting, pending)
        if fix is None or fix.choice is None:
            return
        picker = self.setting_pickers.get(key)
        if fix.choice and fix.choice != self.domain_settings.field_choice(domain, key):
            self.domain_settings = self.domain_settings.set_field_choice(domain, key, fix.choice)
            if picker is not None:
                picker.set_choice(fix.choice)
        edit.setText(fix.number)
        edit.setModified(True)
        self.pending_settings[domain.id, key] = fix.number
        self._apply_setting(key)
        if fix.choice:
            said = self._setting_said(setting, fix.choice, fix.number, read=True)
            self.statusBar().showMessage(said, round(ui_style().result_field.copied_status_ms))
            announce(picker if picker is not None else self, said)
        edit.setFocus()

    def _setting_said(self, setting: Param, choice: str, text: str, *, read: bool) -> str:
        """Say how a setting's field reads after a pick, in a calculator field's words.

        A number the user typed is re-read, "25 now read as millimeters", or "can't be read
        in" it; a value they didn't type is shown converted, "shown in millimeters,
        2.65684"; an empty field is only "in millimeters" (ADR-0024 §2; UI/UX's PR #3 L4).
        """
        name = choice_name(choice, setting.dimension)
        if not text:
            return f"{setting.label}: in {name}"
        if not read:
            return f"{setting.label}: shown in {name}, {text}"
        if self._setting_problem(setting, text) is not None:
            return f"{setting.label}: {text} can't be read in {name}"
        return f"{setting.label}: {text} now read as {name}"

    @_settings_boundary
    def _on_setting_picked(self, key: str, choice: str) -> None:
        """Set a setting's picker: re-read the text the user typed, or show the value in it.

        As on a calculator field (ADR-0024 §2): a number the user typed stays and is read
        in the new unit, and a value the user applied from a citation keeps its size and
        is shown converted. A settings page has no follow, so a step does the same.
        """
        domain = self.domain
        if domain is None or key not in self.setting_fields:
            return
        setting, edit = self.setting_fields[key]
        self.domain_settings = self.domain_settings.set_field_choice(domain, key, choice)
        pending = self.pending_settings.get((domain.id, key))
        entry = self.domain_settings.get(domain, key)
        typed = entry is not None and self.domain_settings.origin(domain, key) is None
        if pending is None and entry is not None and typed:
            try:
                self.domain_settings = self.domain_settings.set_text(
                    domain, key, entry.text, decimal=self._decimal
                )
            except InputError:  # its text, refused in the new unit, waits to be fixed
                self.domain_settings = self.domain_settings.clear(domain, key)
                self.pending_settings[domain.id, key] = pending = entry.text
        if pending is not None:
            edit.setText(pending)
            edit.setModified(True)
            said = self._setting_said(setting, choice, pending, read=True)
        else:
            current = self.domain_settings.get(domain, key)
            edit.setText("" if current is None else picked_text(current, choice, self.prefs))
            edit.setModified(False)
            said = self._setting_said(setting, choice, edit.text(), read=typed)
        self._refresh_domain_details()
        self._show_setting_problems()
        self.statusBar().showMessage(said, round(ui_style().result_field.copied_status_ms))
        announce(self.setting_pickers.get(key, self), said)

    def _on_setting_edited(self, key: str, text: str) -> None:
        """Check what the user is typing, without applying it."""
        if self.domain is not None:
            self.pending_settings[self.domain.id, key] = text
            self._show_setting_problems()

    @_settings_boundary
    def _apply_setting(self, key: str) -> None:
        """Apply a field's edited text; empty text unsets, and refused text applies nothing."""
        domain = self.domain
        if domain is None or key not in self.setting_fields:
            return
        setting, edit = self.setting_fields[key]
        if not edit.isModified():
            return  # shown text, never re-read as a value (ADR-0013 §9)
        text = edit.text()
        if self._setting_problem(setting, text) is None:
            if text.strip():
                updated = self.domain_settings.set_text(domain, key, text, decimal=self._decimal)
            else:
                updated = self.domain_settings.clear(domain, key)
            self.domain_settings = updated
            self.pending_settings.pop((domain.id, key), None)
            edit.setModified(False)
            self._refresh_domain_details()
        else:
            self.pending_settings[domain.id, key] = text
        self._show_setting_problems()

    def _apply_setting_edits(self) -> None:
        """Apply every field's unapplied text, as leaving each field would."""
        for key in list(self.setting_fields):
            self._apply_setting(key)

    @_settings_boundary
    def _clear_domain_settings(self) -> None:
        """Unset every setting of the shown family, and return each choice to its default."""
        domain = self.domain
        if domain is not None:
            self.domain_settings = self.domain_settings.clear_domain(domain)
            for key in [k for k in self.pending_settings if k[0] == domain.id]:
                del self.pending_settings[key]
            for key in [k for k in self.choice_groups if k[0] == domain.id]:
                del self.choice_groups[key]
            self.domain_notices = []
            self._rebuild_domain_form()

    def _show_setting_problems(self) -> None:
        """Outline each field whose text is refused, and explain why under the form."""
        domain = self.domain
        if domain is None or self.settings_failed:  # its note says why there's no form
            return
        problems = []
        for key, (setting, edit) in self.setting_fields.items():
            pending = self.pending_settings.get((domain.id, key))
            problem = None if pending is None else self._setting_problem(setting, pending)
            _set_outline(edit, error_outline() if problem else None)
            if problem:
                problems.append(problem)
            fix_row, fix_note, fix_button = self.setting_fixes[key]
            fix = None if pending is None else self._setting_fix(setting, pending)
            fix_row.setVisible(fix is not None)
            if fix is not None:
                fix_note.setText(_unit_fix_text(fix))
                fix_button.setText(_unit_fix_button(fix))
        self.domain_note.setText(
            _domain_note_html(
                domain,
                has_calculators=bool(self.registry.by_domain().get(domain)),
                errors=problems,
                notices=self.domain_notices,
                scheme=current_scheme(),
            )
        )
        self.focus_ring.refresh()  # last, once the page says what's wrong


def _img(name: str, role: str, scheme: Scheme) -> str:
    """Return an inline icon for the results pane, served by ``ResultsBrowser``."""
    return (
        f'<img src="{ICON_URL_SCHEME}:{scheme}/{role}/{name}" width="16" height="16" '
        'align="middle">&nbsp;'
    )


_NOTE_ICONS = {
    NoteKind.WARNING: ("alert-triangle", "icon_warning"),
    NoteKind.LIMIT_EXCEEDED: ("alert-circle", "icon_error"),
    NoteKind.NO_APPLICABLE_VALUE: ("info-circle", "icon"),
    NoteKind.INFEASIBLE: ("alert-circle", "icon_error"),
}
"""The icon and palette role that mark each kind of note in the results pane."""

_NOTE_TEXT = {NoteKind.LIMIT_EXCEEDED: "text_limit"}
"""The palette role of a note's text in the results pane, where it isn't the body text's."""


def _outline(outline: Outline) -> str:
    """Return a style sheet outlining an input field, in its role's colour for the scheme.

    It has no ``:focus`` rule, which would hide the outline while the field has focus;
    the window's ``FocusRing`` adds focus outside the outline instead.
    """
    color = role_color(outline.role, current_scheme())
    return f"QLineEdit {{ border: {outline.width:g}px {outline.style} {color}; }}"


def _set_outline(edit: QLineEdit, outline: Outline | None) -> None:
    """Outline an input, or clear its outline, and mark it for the focus ring."""
    edit.setStyleSheet("" if outline is None else _outline(outline))
    edit.setProperty(OUTLINED, outline is not None)


def _error_html(errors: list[str], scheme: Scheme = "light", heading: str = CHECK_INPUTS) -> str:
    items = "".join(f"<li>{escape(e)}</li>" for e in errors)
    return (
        f"<p style='color:{role_color('text_error', scheme)}'>"
        f"{_img('alert-circle', 'icon_error', scheme)}"
        f"<b>{escape(heading)}</b></p><ul>{items}</ul>"
    )


def _failure_text(exc: Exception, units: ShownUnits, prefs: DisplayPrefs) -> str:
    """Return a failure's message for users: caddcalc's own as worded, else its type too."""
    if isinstance(exc, CaddCalcError):
        return describe_error(exc, units, prefs)
    return f"Unexpected error: {type(exc).__name__}: {exc}"


def _write_bug(exc: Exception) -> None:
    """Write a bug's traceback to stderr, its cause's included, for whoever wrote the code.

    That's an error that isn't caddcalc's own, or one caddcalc wrapped, such as a
    plugin's error in a SpecError; an input the user can fix isn't a bug.
    """
    if not isinstance(exc, CaddCalcError) or exc.__cause__ is not None:
        traceback.print_exception(exc, file=sys.stderr)


@cache
def _settings_units() -> ShownUnits:
    """Return the units the window falls back on with no calculator's set: the inch set.

    A settings page shows a setting in its own picker's unit (``_setting_units``) and its
    other values, such as a note's stress, in these. It's built on first use, once the
    units registry is complete.
    """
    return ShownUnits.generated("in")


DIMENSION_PLURALS = {
    Dimension.LENGTH: "Lengths",
    Dimension.ANGLE: "Angles",
    Dimension.STRESS: "Stresses",
    Dimension.AREA: "Areas",
    Dimension.VOLUME: "Volumes",
    Dimension.LENGTH4: "Lengths to the fourth power",
    Dimension.FORCE: "Forces",
    Dimension.MOMENT: "Moments",
    Dimension.FORCE_PER_LENGTH: "Forces per length",
}
"""How an announcement names the fields of a dimension that follow a pick (ADR-0024 §3)."""


def _unit_fix_text(fix: UnitInTextError, *, offered: bool = True) -> str:
    """Return what a field says about a unit typed in it: "Units go in the picker. Use 25 mm?".

    A fix whose choice the picker doesn't ``offered`` is worded as one with none.
    """
    if fix.choice is None or not offered:
        return f"Units go in the picker: {fix.text!r} names {fix.shown}."
    if fix.choice == "":
        return f"This field takes a plain number, not {fix.shown}. Use {fix.number}?"
    if fix.number == fix.text:
        return f"Units go in the picker. Use {fix.shown}?"
    return f"Units go in the picker. Use {_with_unit(fix)}?"


def _unit_fix_button(fix: UnitInTextError) -> str:
    """Return the button that applies a unit's fix: "Use 25 mm", "Use ft-in", "Use 0.44"."""
    if fix.choice == "":
        return f"Use {fix.number}"
    if fix.number == fix.text:
        return f"Use {fix.shown}"
    return f"Use {_with_unit(fix)}"


def _with_unit(fix: UnitInTextError) -> str:
    """Write a fix's number and unit as they're written: "25 mm", but "30°" (SP 811 §7.2)."""
    joined = fix.shown in CLOSE_UP_SYMBOLS
    return f"{fix.number}{fix.shown}" if joined else f"{fix.number} {fix.shown}"


def _reference_of(copied: ValueOrigin | DerivedValue) -> Reference | None:
    """Return what a copy of a family value cites: an applied value's source, or a table."""
    if isinstance(copied, ValueOrigin):
        return copied.reference
    return copied.source.reference


def _derived_entry(derived: DerivedValue, dimension: Dimension) -> TypedValue:
    """Return a derived value as an entry: as its source states it, else in base units."""
    if derived.stated is not None:
        return derived.stated
    return TypedValue.parse(base_text(derived.value, dimension), dimension)


def _derived_html(
    setting: Param,
    derived: DerivedValue | None,
    *,
    overridden: bool,
    choice: str,
    units: ShownUnits,
    prefs: DisplayPrefs,
    scheme: Scheme = "light",
) -> str:
    """Return what a choice derives for a setting: the value, its source, caution, and work.

    The value is in the setting's picked ``choice``, and its work in ``units``.
    """
    if derived is None:
        return ""
    shown = picked_text(_derived_entry(derived, setting.dimension), choice, prefs)
    # Prose has no picker beside it, so the value names its unit, as a form's marks do.
    picked = registry().choice(choice, setting.dimension)
    if isinstance(picked, Unit):
        shown += unit_suffix(picked)
    value = escape(shown)
    source = escape(describe_source(derived.source))
    if overridden:
        lines = [f"<b>Overrides</b> {value} from {source}. Clear the field to use that value."]
    else:
        lines = [f"<b>From {source}:</b> {value}"]
    if derived.note is not None:
        lines.append(_note_html(derived.note, units, prefs, scheme))
    if derived.work is not None:
        symbolic, numeric, shown = render_step(derived.work, None, units, prefs)
        work = " = ".join(x for x in (f"{setting.symbol}", symbolic, numeric, shown) if x)
        if derived.work.note:
            work += f" ({derived.work.note})"
        lines.append(f"Work: {escape(work)}")
    return "<br>".join(lines)


def _facts_html(facts: Sequence[Fact], prefs: DisplayPrefs) -> str:
    """Return a domain's facts about its selections, each quantity in its source's unit.

    They're cited facts, not results, so no picker sets their unit (ADR-0024 Q13).
    """
    lines = []
    for fact in facts:
        text = fact.text.format(
            *(unit_parts(q.value, q.unit, prefs).with_unit for q in fact.quantities)
        )
        cited = "; ".join(f"{r.short}: {r.scope}" if r.scope else r.short for r in fact.references)
        source = f"<br><small>{escape(cited)}</small>" if cited else ""
        lines.append(f"<b>{escape(fact.heading)}:</b> {escape(text)}{source}")
    return "<br>".join(lines)


def _start_tooltip(start: StartingValue) -> str:
    """Say where a starting value comes from and that applying it needs a test bend."""
    reference = start.origin.reference
    scope = f": {reference.scope}" if reference.scope else ""
    prompt = f" {start.origin.note.text}" if start.origin.note else ""
    return (
        f"Sets {start.entry.text} as the family value, cited to {reference.short}{scope}.{prompt}"
    )


def _setting_about_html(
    setting: Param,
    uses: Sequence[tuple[Calculator, Sequence[Method]]],
    *,
    overridden_in: Sequence[str],
    derived: str = "",
    applied: ValueOrigin | None = None,
) -> str:
    """Return a setting's help, what a choice derives for it, and who uses or overrides it.

    A value applied from a citation names it and repeats its prompt, such as a test bend.
    """
    lines = describe_setting_uses(uses)
    used = "".join(f"<br>&nbsp;&nbsp;• {escape(line)}" for line in lines)
    overridden = (
        f"<br><b>Overridden in {len(overridden_in)}:</b> {escape('; '.join(overridden_in))}"
        if overridden_in
        else ""
    )
    derived_text = f"<br>{derived}" if derived else ""
    if applied is not None:
        prompt = f" {escape(applied.note.text)}" if applied.note else ""
        derived_text += f"<br><b>Starting value from {escape(applied.reference.short)}.</b>{prompt}"
    return (
        f"<small>{escape(setting.help)}{derived_text}"
        f"<br><b>Used by:</b>{used or ' no loaded calculator'}{overridden}</small>"
    )


def _domain_note_html(
    domain: Domain,
    *,
    has_calculators: bool,
    errors: Sequence[str],
    notices: Sequence[str] = (),
    scheme: Scheme = "light",
) -> str:
    """Return the note under a settings page: cleared choices, no calculators, refusals."""
    parts = [f"<p>{escape(notice)}</p>" for notice in notices]
    if not has_calculators:
        parts.append(
            f"<p><b>{NO_CALCULATORS}.</b> No calculator uses the {escape(domain.name)} "
            "settings in this session.</p>"
        )
    if errors:
        items = "".join(f"<li>{escape(e)}</li>" for e in errors)
        parts.append(
            f"<p style='color:{role_color('text_error', scheme)}'><b>Not applied.</b> Each of "
            "these settings keeps its "
            f"previous value until its text is fixed:</p><ul>{items}</ul>"
        )
    return "".join(parts)


def _secondary(text: str, scheme: Scheme) -> str:
    """Return ``text``, escaped, in the secondary text colour: body size, lighter, 4.5:1."""
    return f"<span style='color:{secondary_text(scheme)}'>{escape(text)}</span>"


def _note_html(note: Note, units: ShownUnits, prefs: DisplayPrefs, scheme: Scheme = "light") -> str:
    """Return a note as rich text: its heading and lead, its detail, then its sources.

    The sources are in the secondary text colour, at the body's size (ADR-0017,
    amendments): the palette's muted role is under 4.5:1 for words.
    """
    text = describe_note(note, units, prefs)
    first = escape(text.lead)
    if text.heading:
        first = f"<b>{escape(HEADED.format(heading=text.heading, lead=''))}</b>{first}"
    lines = [first]
    if text.detail:
        lines.append(escape(text.detail))
    if text.sources:
        lines.append(_secondary(text.sources, scheme))
    return "<br>".join(lines)


def _text_style(kind: NoteKind, scheme: Scheme) -> str:
    """Return the style attribute that colours a note's text, if its kind has a colour."""
    role = _NOTE_TEXT.get(kind)
    return "" if role is None else f" style='color:{role_color(role, scheme)}'"


FIXED_FAMILY = "Consolas"
"""The face the work's lines are set in where it's installed, as on Windows (UI/UX's
choice, ADR-0016, amendments)."""


@cache
def builtin_ids() -> frozenset[str]:
    """Return the built-in calculators' ids: the only pages that open before one is chosen.

    A plugin's page runs the plugin's code, so it opens only when chosen (ADR-0019). The
    calculators load on the first call, from ``build``, not with this module.
    """
    from caddcalc.calculators import BUILTIN_CALCULATORS

    return frozenset(calc.id for calc in BUILTIN_CALCULATORS)


@cache
def fixed_family() -> str:
    """Return the fixed-width family the work's lines are set in.

    ``FIXED_FAMILY`` where it's installed, and the platform's own fixed-width family
    elsewhere. It's named, rather than CSS's generic "monospace": Windows has no face by
    that name, so Qt searched its whole fallback list for it at the first use, over a
    second with many fonts installed, and then set the work in a proportional face
    (ADR-0016, amendments).
    """
    if QFontDatabase.hasFamily(FIXED_FAMILY):
        return FIXED_FAMILY
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()


def result_html(
    calc: Calculator,
    result: Result,
    units: ShownUnits,
    prefs: DisplayPrefs,
    scheme: Scheme = "light",
    *,
    include_results: bool = True,
    typed: Mapping[str, TypedValue] | None = None,
) -> str:
    """Return the results as rich text: results, notes, inputs, work, and method.

    The window shows the results in their own fields (ADR-0017), so it leaves them out;
    the whole document stays available, for export and for print. Each input is shown in
    its field's choice where ``units`` names one, and everything else in the set's.
    ``typed`` holds what the user typed in each field they typed in, so a plain decimal
    is listed as typed (``param_parts``).
    """
    typed = typed or {}
    method = calc.get_method(result.method)
    rows = "".join(
        f"<tr><td><b>{escape(o.symbol)}</b></td><td>{escape(o.label)}</td>"
        f"<td align='right'><b>{escape(format_output(o, result.outputs[o.key], units, prefs))}"
        "</b></td></tr>"
        for o in calc.outputs
    )
    parts = [f"<h3>Results</h3><table cellpadding='4'>{rows}</table>"] if include_results else []
    if result.notes:
        # The kind's icon marks each note; there's no list bullet as well (F2).
        warn = "".join(
            f"<tr><td valign='top'>{_img(*_NOTE_ICONS[note.kind], scheme)}</td>"
            f"<td{_text_style(note.kind, scheme)}>"
            f"{_note_html(note, units, prefs, scheme)}</td></tr>"
            for note in strongest_first(result.notes)
        )
        parts.append(
            f"<h3 style='color:{role_color('text_warning', scheme)}'>"
            f"{_img('alert-triangle', 'icon_warning', scheme)}"
            f"Notes</h3><table cellpadding='3'>{warn}</table>"
        )
    # Inputs on the result fields' grid, symbol, label, value, unit, with the source
    # set smaller after them (F3).
    # Each input's value in the results' units too, where its field is picked in another
    # (ADR-0024 §5), "T 0.1046 in = 2.6568 mm", in a column only a table with one has.
    params = calc.params_for(result.method)
    in_set = {
        p.key: "= " + shown.with_unit
        for p in params
        if (shown := input_in_set(p.key, result.inputs[p.key], p.dimension, units, prefs))
    }
    input_rows = []
    for p in params:
        shown = param_parts(p, result.inputs[p.key], units, prefs, typed.get(p.key))
        number, unit = (shown.with_unit, "") if shown.unit_close_up else (shown.number, shown.unit)
        source = _secondary(describe_source(result.source_of(p.key)), scheme)
        converted = f"<td>{escape(in_set.get(p.key, ''))}</td>" if in_set else ""
        input_rows.append(
            f"<tr><td><b>{escape(p.symbol)}</b></td><td>{escape(p.label)}</td>"
            f"<td align='right'>{escape(number)}</td><td>{escape(unit)}</td>"
            f"{converted}<td>{source}</td></tr>"
        )
    parts.append(f"<h3>Inputs</h3><table cellpadding='4'>{''.join(input_rows)}</table>")
    work = []
    for step in result.steps:
        symbolic, numeric, value = render_step(step, result, units, prefs)
        lines = [f"{step.symbol} = {symbolic}"]
        if numeric:
            lines.append(f"= {numeric}")
        lines.append(f"= {value}")
        if step.expression is not None and step.note:
            lines.append(f"({step.note})")
        work.append("<br>&nbsp;&nbsp;&nbsp;&nbsp;".join(escape(x) for x in lines))
    family = fixed_family().replace("'", "")
    parts.append(f"<h3>Work</h3><p style=\"font-family: '{family}'\">")
    parts.append("<br><br>".join(work) + "</p>")
    refs = "".join(f"<li>{escape(str(r))}</li>" for r in method.references)
    notes = "".join(f"<li>{escape(n)}</li>" for n in method_notes(method, units, prefs))
    parts.append(
        f"<h3>Method</h3><p><b>{escape(method.label)}</b>: {escape(method.summary)}<br>"
        f"Status: <b>{escape(method.status)}</b></p>"
        + (f"<ul>{notes}</ul>" if notes else "")
        + (f"<p>References:</p><ul>{refs}</ul>" if refs else "<p>References: none yet.</p>")
    )
    return "".join(parts)
