# Known issues and open formula questions

Stable IDs (`KI-NNN`) are referenced from code, method notes, and tests. Never reuse an ID.
When an issue is resolved, move it to **Resolved** with the date and the PR or ADR that
resolved it. Actionable work also gets a GitHub Issue that links back here.

Severity: **High** means it can produce a wrong part. **Medium** means a misleading result
or missing safeguard. **Low** means a limitation or cosmetic problem.

## Open

### KI-035: A beam's E and allowable carry no source in the result (Medium)

* **What.** ADR-0026 §3 has E and the allowable stress entered "each with its source".
  A beam check takes both as numbers: the result, its work and its JSON give them as
  entered, with no record of the handbook, code or report they came from.
* **Why it matters.** An engineer reading a beam check can't tell where its E and its
  allowable came from, and the stress ratio is only as good as the allowable.
* **For now.** Neither has a default, so a run waits for the user's own. The engine and the
  command line carry a source note on any entered input (`InputSource.note`, `--source
  NAME=TEXT`), shown beside the input and in the JSON; the desktop app's field for it is
  the slice's second part. This entry is resolved when that lands.
* **Fix.** To be fixed by the input-source slice, before wind. The maintainer decided on
  2026-11-29 to merge the beams with this entry, then build one source note for any typed
  input: a field in the GUI and an option on the command line, shown in the work and the
  JSON. Its slot is `InputSource.label` (ADR-0013 §5); wind's seven coefficients
  (ADR-0026 §4) use it too.

### KI-034: Qt finds no plugins under a folder whose name has a comma (Low, worked around)

* **Symptom.** Under `H:\_01_Work, Projects, and Development\…`, every start of Qt showed
  "This application failed to start because no Qt platform plugin could be initialized",
  the app and the GUI tests alike (2026-11-21, after the maintainer's folders moved).
* **Cause.** Qt reads its folders from PySide6's configuration and cuts each path at
  its first comma: `QLibraryInfo.path` gave `H:/_01_Work/plugins` and
  `H:/_01_Work/translations` (PySide6 6.12, measured). Without a platform plugin, Qt
  can't start; without its translations folder, no Qt catalog loads, and the build
  can't find the catalogs it bundles.
* **Workaround.** `gui/qt_paths.py`: when Qt's folder doesn't exist and PySide6 has its
  own, the app adds the plugins with `QCoreApplication.addLibraryPath` before the
  application exists, and the app and `packaging/build.py` take the translations from
  `translations_folder()`. The `qt` test fixture sets `QT_PLUGIN_PATH`, so apps the tests
  start in a subprocess find the plugins too. A packaged build places its plugins itself and is unaffected
  unless installed under such a folder, which isn't measured yet.
* **Test.** `tests/test_qt_paths.py`.
* **Remove when** PySide6 reads a path with a comma whole; report it upstream.

### KI-001: Legacy cone sheet uses two diameter bases (High until resolved)

*Lesson 4 - Cone Spread Sheet* computes the radii from the diameters as given, but the
sweep angle from `(Db − T)`: `FPA = 180·(Db − T)/FPOR`. For the course example (Dt 6, Db 10, H 5, T 0.0747):

* The bottom arc `FPOR·FPA` = 31.181 in = π·(Db − T). It matches the **mean** circumference.
* The top arc `FPIR·FPA` = 18.709 in, which rolls to a 5.955 in diameter. That is neither
  6.000 (outside) nor 5.925 (mean).
* A consistent mean-diameter development gives FPA = 133.70°, not 132.70°. That is 0.235 in
  of arc at the outside radius.

*Engineering Drawing and Design* (Ch. 23) states the sector angle as (base radius / slant
height)·360 and doesn't say which surface to use. The legacy sheet fits that rule with a mean
radius over an outside slant height.

**Options:**
1. Keep `course` as the default for coursework.
2. Default to `mean_diameter`.
3. Add an input for which surface the diameters describe (outside, inside, or mean).
   This changes only the radii. The sweep angle is 360·sin(half-angle) =
   360·((Db − Dt)/2)/CH on every parallel surface (EDD5 Ch. 23, p. 1051; EDD6 p. 883),
   so 132.70° can't come from any single surface.

**Status:** both methods ship, and the legacy method is pinned (ADR-0010). Which one is the
default is the maintainer's call.

### KI-002: Course bend-allowance formula is for one material class (Low)

`0.64T + 1.57R` is *Machinery's Handbook* 31st ed., Eq. (33) (printed p. 1421; p. 1347 in
the 29th ed.): 90° bends in half-hard copper and brass, soft steel, and aluminum. The
Handbook uses 0.55T (Eq. 32) and 0.71T (Eq. 34) for other material classes. It is equivalent to K ≈ 0.408 with π/2 rounded
to 1.57. **Possible next step:** a "Handbook 90° empirical" method with a material-class
input, plus the Handbook's worked example as a `verified` test.

### KI-003: Die-opening ratio was hard-coded for mild steel (Medium)

The legacy `FDO = R/0.156` encodes the air-bending rule that the inside radius forms at
about 15.6% of the V-die opening, the course's mild-steel value. Other materials differ.
**Now:** `P` is an input (default 0.156). **Still missing:** a per-material table with
cited sources (roadmap). The rule is not in MH29, MH31's bending section (pp. 1417–1424),
or EDD5. The review session points to The Fabricator's "20 percent rule" articles (Steve
Benson). Their terms couldn't be read,
so their figures aren't reproduced here (ADR-0014 §5.2, M3), and they haven't been
re-checked.

### KI-004: The "8 × T" die-opening rule has no citation (Medium)

The `eight_t` method is a common rule of thumb, implemented without a reference. It stays
`unverified` until it is cited.

### KI-005: "Show work" substitution assumes homogeneous formulas (Low)

The numeric line substitutes values in *display* units (e.g. inches). That is valid for
every current formula because they are dimensionally homogeneous. A future formula with a
unit-specific empirical constant must convert explicitly, and its display will need care (ADR-0005).

### KI-006: Only outside (mold-line) dimensioning is supported (Medium)

Flat-length calculators assume formed dimensions are to the outside of the material, as
the course did. The main alternative convention, for bends past 90°, is EDD5 Fig. 19.11b
(p. 784); see KI-013. Inside dimensions, centerline dimensions, and dimensions to the tangent
point are not supported yet. The glossary states the convention.

### KI-007: Mean-diameter cone ignores the wall-slope correction (Low)

On a sloped wall, the horizontal offset of the mid-surface is (T/2)/cos(β), where β is the
wall's angle from vertical, not T/2. The effect is small for steep cones and larger for flat
ones. It is documented in the method notes.

### KI-008: Legacy label mistake on the non-90° sheet (Low, historical)

In the Rough Draft workbooks, cell D14 on "Non-90 Degree Bend Calculations" says "with 2
90 Degree Bends", but the formula is for two arbitrary angles. Recorded for history only;
the app doesn't reuse the labels.

### KI-010: GUI is a skeleton (Low)

No saved sessions, printing or export, fraction display toggle, dark-mode polish
(ADR-0025 plans a Light and Dark choice), accessibility review, or translations yet.
See the roadmap. **When adding the fraction
toggle:** `expr.render_numeric` substitutes text as given, so fractions in the work lines
must be parenthesized ("1/8/1/16" is ambiguous), or the work lines should stay decimal.

### KI-013: Where outside dimensions are measured on bends past 90° (High)

`segment_flat_length`, and the OSSB and BD outputs of `bend_allowance`, measure to the
**virtual sharp** (outside mold line), with setback `tan(A/2)·(R + T)`. That matches the
90° course sheets and the press-brake convention (the SOLIDWORKS help, linked in
ADR-0013's prior art, defines BD = 2·OSSB − BA). EDD5 Fig. 19.11b instead dimensions a
bend past 90° to the **outermost tangent of the outside arc**, which subtracts `R + T` at
any angle. At 135° the two setbacks are 2.414·(R + T) and 1.0·(R + T). The calculator
warns when A > 90°. **Options:** add an explicit dimension-origin input (virtual sharp /
outer-arc tangent / inside mold line), with an ADR choosing the default. The choice is
the maintainer's.

### KI-014: 180° hems are rejected (Low)

Bend angles must be below 180° because the outside setback, tan(A/2)·(R + T), is undefined
for a hem. BA itself is fine at 180° (MH31 Fig. 13 has one, MH29's Fig. 12), so the
published example's test has to double the 90° value in test code. **Possible fix:** let an `Output` be marked optional or
not-applicable, so `bend_allowance` accepts A = 180° and reports BA with OSSB and BD shown
as "n/a (hem)". That needs a small change in `Calculator.run`, which today raises SpecError
when any output is missing.

### KI-015: Slow start on machines with many fonts (Low)

On the maintainer's PC, which has 2,454 font families, the app takes 2.5 to 3.5 s to open,
packaged or run from source. Profiling a source run: about 0.5 s for Qt's DirectWrite
font database to list the families, and 1.5 s for the first `show()` (probably font
fallback for π, ·, and ° in the results). The app's own work takes 0.13 s. With
`QT_QPA_PLATFORM=windows:fontengine=gdi` the start takes 1.3 s. **Next:** measure on a
typical lab PC. If it's still slow, try naming font families for the results pane, or
show a splash screen. Switching the font engine changes how text looks, so check that
before choosing it.

### KI-018: Switching to another window mid-edit ends a calculator edit (Low)

A calculator field's edit is judged when it ends, and Qt ends it when the field loses
focus, including to another application (Alt+Tab). A half-typed value is then judged
as final: if it differs from the value in use it is kept, and in a shared field it
overrides. Typing on and pressing Enter replaces it with the intended value, but a
retype interrupted this way can leave an override that a full retype wouldn't. The
field's override note and the settings page's "Overridden in N" count show it, and
ticking "Use … value" undoes it. Accepted for now; the code that judges an edit
points here (`MainWindow._finish_field_edit`).

### KI-020: Checks by hand on real windowing systems (Low)

The welcome screen (ADR-0015) is frameless and application-modal, and the result fields
(ADR-0017) depend on the platform's keys, style, and screen reader. CI runs Qt's
offscreen platform, which can't show how real windowing systems treat them, so these
need checking by hand before a release on each platform:

* **Wayland (Linux):** the compositor places windows, so the card may not open centred;
  dragging the top bar must still move it (`startSystemMove`). Stay-on-top hints are
  ignored, but the card still blocks the main window.
* **macOS:** About and Exit (Quit) must appear in the application menu for the main
  window, and the card must open as a window, not as a sheet attached to the main
  window. A calculator's work must be in a fixed-width face: where Consolas isn't
  installed, it's the system's fixed-width family, which on macOS may be a private one,
  named with a leading dot (ADR-0016, amendments).
* **The startup order (ADR-0015, amendments):** check that the main window appears once,
  behind the card, without taking its focus, and that the card stays above it until it's
  closed: it's a window the main window owns. Wayland ignores stacking requests, so check
  there especially, and on macOS.
* **Frameless windows everywhere:** check whether the system draws a shadow, and that the
  ⓘ, the X, Esc, and dragging work.
* **Rounded corners (ADR-0016 §4):** the card is a translucent window that paints its own
  rounded corners and border. Without a compositor, a translucent window's corners show
  black, and Qt's public API doesn't say whether an X11 desktop runs one. So the card
  rounds its corners only on Windows, macOS, and Wayland, which always composite
  (`COMPOSITING_PLATFORMS` in `gui/welcome.py`), and keeps them square on X11 and any
  other platform. Rounding on X11 would need asking the X server whether a compositor
  owns the `_NET_WM_CM_Sn` selection. On Windows 11, the system's own rounding doesn't
  apply to frameless windows, so the painted radius is what shows. Check that the
  corners are clean, with no dark or light fringe, at each display scale.
* **Keyboard focus:** Tab to the ⓘ and the X on each platform's real style and check
  that a focus ring shows; they are flat (auto-raise) buttons, which some styles draw
  without one.
* **Displays:** check 100%, 150%, and 200% scaling, and a small screen (e.g. 1366 × 768 at
  150%), where the card should shrink to fit.
* **The result fields' menu keys (ADR-0017):** on a real Windows window, check that the
  Menu key and Shift+F10 on a focused copy button open its menu of copy forms. Offscreen
  tests send the menu event itself, not the platform's key-to-menu step.
* **The result fields' focus (ADR-0017):** on a native Windows window, Tab to a copy
  button and check that only the focus ring shows, with no focus frame of the style's
  own inside it.
* **Screen readers (ADR-0017):** check that Narrator or NVDA reads a result field ("Bend
  allowance, BA: 0.3119 inches"), its copy button with its value, and the announcement
  after a copy. The tests check the names and the announcement calls, not the speech.

The art specification (docs/dev/design/welcome-screen.md) points here.

### KI-024: With shorter text lines, a page can scroll at launch (Low)

The window's launch height is `launch_lines` line spacings, 738 px with 9 pt Segoe UI's
16 px lines, and it's never sized to its content (ADR-0021's amendment of 2026-10-19,
on the maintainer's ruling). The fields' heights are in pixels (ADR-0017's tokens), so
with a UI font whose lines are shorter, a page that fits on Windows scrolls as a whole
at launch (rule C). Offscreen:

* **At 15 px lines** (Inter), the right triangle, the Length converter, the cone, and
  the segment with its K-factor method scroll. The segment's course method fits, so
  choosing the K-factor brings a scroll bar and moves the output picker: ADR-0021's
  promise that it stays put as the method changes (UI/UX's M1, the Units box's until
  ADR-0024 U2) holds at 16 px lines only, for now.
* **At 14 px lines** (DejaVu Sans), the triangle, the right triangle, the polygon, the
  Length converter, the cone and the segment, with each of its methods, scroll.
* **At 16 px lines**, the right triangle scrolls, by design: the maintainer approved it
  as a long page (ADR-0023, C2). The Length converter was one too until ADR-0024's U3
  made it one value in and one out; it fits at 16 px lines now, and its figures at 14 and
  15 px lines above are from before, for UI/UX to measure again.

`test_no_calculator_page_scrolls_at_the_launch_size` checks every other page at the
design's 16 px lines, and that its output picker stays put. ADR-0023's slice 1, paired rows,
shortens the pages so they fit at shorter lines too.

**History.** An earlier resolution sized the launch window to the tallest built-in page,
with each of its methods (ADR-0021's amendments of 2026-10-18); the ruling of 2026-10-19
superseded that resolution, and the issue is open again. The engineering log records the
measure that was removed.

### KI-032: At exactly its preferred width, Qt gives a form's wrapped labels too few lines (Low, worked around)

At one window width, where a form is exactly as wide as it prefers, Qt lays it out with
row heights it worked out for another width, so its wrapped labels get less height than
their lines need; one pixel wider or narrower, they're whole. On the Sheet Metal settings
page, natively at 9 pt with a material chosen, that's a 947 px window: the Facts, which
carry the cited minimum inside radius, got 172 px of 186, and the thickness and K-factor
help 98 px of 112 and 126, so the thickness's "Used by" list showed one calculator of
four (UI/UX's review of ADR-0024's stop 3, M2). Qt 6.12's `QFormLayout::setGeometry`
(qformlayout.cpp) skips recomputing the heights at that width when it has a height cached
for it, and lays the rows out from whatever width it last worked heights out for.
Worked around by `gui.reflow.WrappingForm.setGeometry`: when a row that wraps is given
less than its height for its width, it invalidates the form, which clears the cache, and
lays it out again at once, once per geometry, since the invalidation lays the page out
again at the same geometry. `tests/test_wrapping_form.py` pins Qt's behaviour with the
repair off, checks the settings page whole at the preferred width and at each of 400
widths, and checks the repair runs once per geometry; when the first fails, Qt lays the
form out right, and the repair can go.

### KI-031: Qt squeezes a form's field when its row fits only without the gap (Low, worked around)

A `QFormLayout` that wraps long rows (`WrapLongRows`, ADR-0021 §7) decides that a row
fits side by side by its label's width and its field's least width, without the gap
between them, then lays the row out with the gap. So within the gap's width of fitting,
the row stays side by side and its field gets up to the gap less than its least width:
a widget runs past the form's edge, and a row of widgets is squeezed. Qt 6.12's
`QFormLayoutPrivate::setupVerticalLayoutData` and `setupHorizontalLayoutData`
(qformlayout.cpp) are where. At stop 3 of ADR-0024 the Windows jobs, under Fusion at
9 pt, gave the Sheet Metal settings page's unit pickers 52 px of their 55 at the least
window size; offscreen here, its Gauge, Material and Temper boxes got 236 px of their
242 at window widths 327 to 332 px past the least. Worked around
by `gui.reflow.WrappingForm`, which keeps the gap in each label's right margin, where Qt
counts it, and gives the form no horizontal spacing. `tests/test_wrapping_form.py`
checks Qt's behaviour, the workaround, and the settings page at each of 400 widths;
when Qt counts the gap, its first test fails, and the class can go.

### KI-030: A decimal half converted through three roundings can land outside the tie window (Low)

A decimal shown to its places rounds a near-half as the half, half to even, when it's
within two of its own last places of it (`formatting.round_tie`, as the inch fractions
count a tie; KI-028, resolved). A half typed in inches and shown in feet goes through
three roundings, as typed, into millimeters and into feet, and can land three last places
off: 50 of 4,000 such halves in `tests/test_decimal_ties.py`, and 5 of 3,975 typed in
inches and shown in meters. Those round as their value does, so about half of them show
the odd last digit. Widening the window to three would take a value genuinely three of its
last places off a half as a tie, which ADR-0019's amendments ruled out for the forms;
counting it in the unit the value was typed in would need the typed unit at display.

### KI-026: Geometry works with lengths from 10⁻⁷⁰ mm to 10⁷⁰ mm only (Low)

A double holds about 10⁻³⁰⁸ to 10³⁰⁸ at full precision. Heron's and Kahan's formulas
multiply up to four lengths, so a smaller length's work underflows and loses its digits.
Offscreen, for a 3-4-5 triangle scaled by 10ⁿ mm, the area loses digits from n = -80 and
is 0 at -82; the angles lose digits from -155, are 9 % off at -162, and divide by zero
at -165; a circle's area loses digits from -155 and is 0 at -162. A larger triangle's
area overflows at n = 77. Every Geometry calculator refuses a length outside
`LENGTH_SCALE`, 10⁻⁷⁰ mm to 10⁷⁰ mm, with a plain message (`geometry.common.check_scale`),
before its work. Scaling the sides by the largest before each formula would lift the
limit for the angles, but not for an area, which is the square of a length, and it would
put the scale into every step of the shown work; no drawing comes near the limit.
`test_every_length_outside_the_scale_is_refused_plainly` and
`test_a_triangle_at_either_end_of_the_scale_keeps_its_digits` check both ends. The scale
bounds lengths only: an angle as tiny as 1e-300°, with a hypotenuse of 1e-70 mm, still
gives a leg and an area of 0, its sine under the doubles' range (the cloud review of
PR #2, in the code before it too).

## Resolved

### KI-033: A family settings page could fail to build, at random (resolved 2026-10-27)

* **Symptom.** Now and then the Sheet Metal settings page showed "The settings couldn't
  be shown" with an `AttributeError` on a `QWidgetItem`, and kept only the rows built
  before it. In CI, a test then found no `inside_radius` field (a `KeyError`), and the
  `qt` fixture's teardown called `close` on a `QWidgetItem` that `topLevelWidgets()`
  returned. Both came and went with the heap's layout: in a Linux container (offscreen,
  PySide6 6.12.0), the material and domain page tests failed on the 5th run of a loop,
  the calculator page tests on the 7th, and the whole suite on the 1st of 2.
* **Cause.** `WrappingForm` asked Qt for its layout items: `itemAt` in `add_row`, for
  each row's label, and in `_short_rows`, for every item at each layout pass. Those items
  are Qt's, not Python's. PySide keeps the wrapper of each one Python gets from `itemAt`
  for as long as the form lives, and doesn't learn when `removeRow` deletes the item, so
  the wrapper stays registered at the freed address and claims to be valid. When Qt then
  made a widget at that address (a row's label, or a top-level popup), PySide gave
  Python the old `QWidgetItem` wrapper for it. The settings page's isolation boundary
  (ADR-0006) caught the `AttributeError` and showed it in place of the form.
* **Fix.** `WrappingForm` never asks Qt for an item. `add_row` makes each row's label
  itself, and the form keeps each row's label and field and measures those for KI-032's
  repair, a widget through an item of its own. A test checks that building, laying out
  and rebuilding the settings page leaves Python no wrapper of a Qt-made layout item.
  On the same container, 40 runs of those test files and 6 of the whole suite passed.

### KI-016: Packaged builds lacked third-party license notices (resolved 2026-10-25)

The app folder bundled Qt, PySide6/Shiboken, CPython, OpenSSL's libcrypto, libffi,
Nuitka's runtime, and the Microsoft C++ runtime, with only a table naming them.
**As built:** every packaged build now carries their full license texts in `licenses/`:
LGPL-3.0 and GPL-3.0, CPython's license and the software it includes (expat, libmpdec,
zlib, libffi, OpenSSL), bzip2, xz, Nuitka's Apache-2.0, the Microsoft runtime terms, and
Qt's own third-party notices (84 entries from qtbase 6.12.0's `qt_attribution.json`
files). `packaging/fetch_notices.py` vendors them from each project's repository at a
pinned tag, with SHA-256 checksums; THIRD_PARTY_NOTICES.md is the index. The build stops
if a vendored text changed, or if a notice is missing from the app folder, and a test
checks the vendored texts offline. The build also leaves out QtNetwork, its TLS
backends, and six unused image plugins, so their notices aren't needed
(`docs/dev/packaging.md`).

### KI-028: A decimal half could show the odd last digit (resolved 2026-10-19)

A value converted from a decimal half in another unit lands a little off the half, so it
rounded as its double did: 49.92751 mm, exactly 1.96565 in, showed 1.9657, and in the
cloud review's count 361 cm, m and ft cases did too, such as a 0.5 mm circle's radius
showing 0.0003 m. Resolved by ADR-0024's stop 3: every decimal shown to its places or
figures takes the inch fractions' tie window (`formatting.round_tie`), so a value within
two of its own last places of a half is the half, to even: 1.9656 in, 0.0002 m, 0.7938
mm for 1/32 in, and 0.6688 in for the course's 0.66875 in. `tests/test_decimal_ties.py`
sweeps 4,000 halves in each of seven pairs of units. A half that three roundings put
further off is KI-030.

### KI-029: The converters showed every unit at once, with no output picker (resolved 2026-10-19)

Each converter showed its value in every unit of its kind, a row per unit, with no
output picker. Resolved by ADR-0024's E-6 and U3: Length, Fraction to decimal, Decimal
to fraction, Angle, Area, and Stress and pressure each take one value and give one,
in its own picker's unit, which follows the input's unit to its counterpart until
picked (`Output.follows`); Decimal to fraction takes its fineness as a choice
(`Param.allowed`). `tests/test_conversions.py` checks each.

### KI-027: Settings fields read units in their text (resolved 2026-10-19)

A family settings field read a unit typed with its number, and a bare number in the
inch set, while a calculator field had a picker. Resolved by ADR-0024's E-5 and U2b:
each setting with a unit has its picker, reads its text in the picked unit, and refuses
a unit typed in it (`DomainSettings.field_choice`, `set_text`); a domain's setting is
checked at registration as a calculator's parameter is, so it names its unit
(`spec.check_param_choices`). A material's facts are in their source's units (Q13).

### KI-025: A count was shown as a ratio, with four decimals (resolved 2026-10-19)

The regular polygon's number of sides, N, was a ratio, the one unitless dimension, so the
inputs and the work showed it as `6.0000`, though it had to be whole, and `600 %` read as
6 sides, since a percent is a unit of the ratio. A count is now a dimension of its own,
`Dimension.COUNT`, with one unnamed unit and no decimals, and N is one (ADR-0005's and
ADR-0019's amendments of 2026-10-19). It shows as `6` in the inputs, the work, Copy, the
command line and JSON, where it's an integer; a unit or a percent on it is refused; and
`Param.check` refuses a count that isn't whole, after its range, in place of the
calculator's own check. `tests/test_count.py` checks each of these.

### KI-009: No feet-and-inches input (resolved 2026-10-18)

`parse_quantity` accepted `2'` and `1-1/2"` but not the combined `3'-4 1/2"`. Feet and
inches is now a compound form of a length, read in AutoCAD's report and input forms, the
spaced and prime forms, and words (`1 ft 4 3/16 in`), and shown `1'-4 3/16"` where an
output asks for it (ADR-0019 U3, its u3 amendment). `tests/test_compound_forms.py` checks
each form.

### KI-023: Three things didn't fit a window at its least size (resolved 2026-10-18)

The window's least size comes from the calculator page, which scrolls rather than
squeezes. At that size, three things were cut short: the disclaimer, one line across the
status bar; the method box, which elided its method; and the family settings page, which
scrolled sideways. ADR-0021 §7 fixed all three: the disclaimer wraps under the results,
the method box is as wide as its longest name with the status beside it, and the settings
page reflows. Natively, before those fixes, the disclaimer was 661 px on one line, the
least window 365 × 175, and the settings form's least width 615. After them, the least
window is 577 × 175, wider by design for the method box's and the list's least widths;
the disclaimer's 661 px of text wraps to 372 × 32; and the settings form is 263 wide.
Offscreen Windows' figures are wider, from its fallback font. The pseudo-locale
test (`tests/test_translated_gui.py`) now allows nothing, in English and en_XA, offscreen
and natively.

### KI-022: Values were always written with "." as the decimal point (resolved 2026-10-18)

The app wrote every number with ".", on screen and when copying (ADR-0017 F5), so Copy
all's rows pasted into a comma-decimal spreadsheet could read as text or dates, and
typing took only ".". ADR-0020's L4, built as i4, resolves it: the desktop app shows and
takes the regional format's decimal mark, with "." always accepted too; Copy and Ctrl+C
keep ".", for CAD; Copy all uses the locale's mark, and the menu adds "Copy 0,3119".
JSON, the command line's numbers, and numbers quoted from a source keep ".".

### KI-021: The cone's course method took a bottom diameter no larger than the thickness (resolved 2026-10-17)

The course method's sweep angle is `FPA = 180·(Db − T)/FPOR`, so a bottom diameter equal to
the thickness gave 0°, and a smaller one a negative angle: a pointed cone with Db = 2 mm,
Dt = 0, H = 5 mm, and T = 3 mm gave −35.30°. The maintainer approved a guard: "Yes, add the same input guard
to the course cone method; it doesn't change the formula." Both methods now refuse such
input with "Bottom diameter must be larger than the thickness for this method." The
formula, the golden values, and the course example (132.70°, and 132.30° with Lesson 2's
thickness) are unchanged (ADR-0010, amendments).

### KI-019: The app and the tests could crash on exit (resolved 2026-10-17)

* **Symptom.** After the window closed, the interpreter could abort or crash on exit:
  "QObject: shared QObject was deleted directly", then exit status 134 or 139 on Linux and
  macOS, and 127 or 139 on Windows. In a Linux container, the app's own `--smoke-test`
  crashed on 13 of 15 runs, and a normal close after visiting pages on 14 of 15. The test
  suite crashed after "496 passed", which failed every CI job from the phase 1 push on.
* **Cause.** Slice 6 (a2f23d0) connected each field's signals to
  `functools.partial(self._handler, key)`. Qt holds a connected callable strongly, so the
  window's own child widgets held the window: a cycle through C++ that Python's collector
  can't see. The window outlived the code that made it and was torn down during
  interpreter exit, re-entrantly: deleting a child dropped the last slot holding the
  window, which deleted the window's widget tree from inside its own teardown.
* **Fix.** The window connects through `_slot`, which holds the window weakly, so a window
  is freed when its last reference goes
  (`test_a_window_is_freed_when_the_last_reference_goes`). `main()` closes and deletes the
  window while the application still runs. The `qt` test fixture closes and deletes each
  test's windows, then delivers the deferred deletes, as pytest-qt's `qtbot` does, and
  every GUI test uses it.
* **Also found.** The `caddcalc-gui` entry point called `main()` with no arguments, so it
  ignored the command line, `--smoke-test` included. `main()` now reads `sys.argv`.

### KI-017: Switching units in the GUI rounded the typed value (resolved 2026-10-17)

Changing the GUI between in and mm rewrote each field as six-decimal text and read it
back as the user's value: `1/3` in became `0.333333` in after one round trip, a loss of
8.5e-6 mm. Calculator fields now keep what the user typed as a `TypedValue`, and other
values (defaults, inherited family values, the course example) as base values. A unit
switch changes only the display, through `core.formatting.entry_text` (ADR-0013 §9).
Tested by `tests/test_calculator_page.py::test_a_units_round_trip_never_changes_a_calculator_value`.

### KI-011: K-factor method had no page citation (resolved 2026-10-16)

It now cites EDD5 Ch. 19, pp. 782–785 (K = 0.4 instructional). The Fig. 19.12 worked example
is a test (`tests/test_published_examples.py`).

### KI-012: Source for scaling the 90° formula by A/90 (resolved 2026-10-16)

MH29 "Angle of Bend Other Than 90 Degrees", printed p. 1351, gives this rule, and Fig. 12 is
tested. In the 31st edition the rule is on p. 1421 and the example is Fig. 13, the same
numbers; the test cites MH31 now. The first draft of this entry wrongly said the Handbook didn't cover it (see the engineering log).
