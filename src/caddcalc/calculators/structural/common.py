"""Citations and shared pieces of the section calculators (ADR-0026 §2).

Each shape is computed as drawn, from its dimensions, with sharp corners except a tube's
stated corner radius: no shape table is read or shipped. The citations are Support &
Review's research of 2026-11-29; a locator it couldn't confirm at source says so.
"""

from __future__ import annotations

from caddcalc.core import (
    Context,
    Dimension,
    InputError,
    Method,
    Output,
    Param,
    Reference,
    Verification,
)

LENGTH, ANGLE, AREA = Dimension.LENGTH, Dimension.ANGLE, Dimension.AREA
VOLUME, LENGTH4 = Dimension.VOLUME, Dimension.LENGTH4

LENGTH_SCALE = (1e-60, 1e60)
"""The least and greatest dimension a section calculator works with, in mm.

Its formulas multiply up to four lengths and a few constants, so a fourth power of a
length in this range is a normal double, with room to spare.
"""

WOOD_HANDBOOK = Reference(
    "USDA Forest Products Laboratory, Wood Handbook: Wood as an Engineering Material "
    "(FPL-GTR-190, 2010)",
    "Ch. 9, Eq. 9-3: the second moment of area of a rectangle and of a circle",
)
PLANE_AREAS = Reference(
    "Gere & Goodno, Mechanics of Materials",
    "centroids and moments of inertia of plane areas: composite areas, the parallel-axis "
    "theorem, products of inertia and principal axes (edition and page not confirmed)",
)
SAINT_VENANT = Reference(
    "Timoshenko & Goodier, Theory of Elasticity, 3rd ed.",
    "torsion of a bar of rectangular cross section, Saint-Venant's series (section number "
    "not confirmed)",
)
DG9_OPEN = Reference(
    "Seaburg & Carter, AISC Design Guide 9: Torsional Analysis of Structural Steel Members "
    "(AISC, 1997)",
    "Eq. 3.4: the torsion constant of an open section of thin rectangles, without fillets",
)
DG9_CLOSED = Reference(
    "Seaburg & Carter, AISC Design Guide 9: Torsional Analysis of Structural Steel Members "
    "(AISC, 1997)",
    "Table 3.1: the torsion constant of a thin-walled closed section, Bredt-Batho, on the "
    "wall's midline",
)
AISC_360_HSS = Reference(
    "AISC 360, Specification for Structural Steel Buildings",
    "§B4.2: the design wall thickness of electric-resistance-welded HSS, 0.93 × the "
    "nominal; with the AISC Manual's outside corner radius of 2 × the wall (wording not "
    "confirmed at source)",
)

LIBRETEXTS_I_SHAPE = Reference(
    "Baker & Haynes, Engineering Statics: Open and Interactive (LibreTexts)",
    "§10.4, Example 10.4.1: an I-shape's second moment of area about its strong axis",
)

UNVERIFIED = (
    "Not verified: no published worked example runs through this calculator in the tests "
    "yet (ADR-0010). Each step is checked against its exact value, and the shape's area, "
    "centroid, second moments and plastic moduli against the drawn shape integrated "
    "numerically, in the tests (ADR-0026, Q1)."
)

APPROXIMATE_J_OPEN = (
    "J is approximate: Σ b·t³/3 over the shape's rectangles, without fillets (AISC Design "
    "Guide 9, Eq. 3.4). The other properties are exact for the drawn, sharp-cornered shape."
)


def method(
    key: str,
    label: str,
    summary: str,
    *references: Reference,
    notes: tuple[str, ...] = (),
) -> Method:
    """Declare a section method: unverified until a published example tests it (Q1)."""
    return Method(
        key,
        label,
        summary,
        Verification.UNVERIFIED,
        references=references,
        notes=notes,
        verification_note=UNVERIFIED,
    )


def dimension(key: str, symbol: str, label: str, default: str, help: str, *methods: str) -> Param:
    """Declare a drawn dimension: finite and greater than zero."""
    return Param(
        key,
        symbol,
        label,
        LENGTH,
        default=default,
        minimum=0.0,
        min_inclusive=False,
        help=help,
        methods=methods,
    )


def out(key: str, symbol: str, label: str, dim: Dimension, help: str = "") -> Output:
    """Declare one section property."""
    return Output(key, symbol, label, dim, help)


def check_scale(ctx: Context) -> None:
    """Refuse a dimension outside ``LENGTH_SCALE``, whose fourth power would be wrong.

    Raises:
        InputError: A dimension is too small or too large to work with.
    """
    least, greatest = LENGTH_SCALE
    for p in ctx.calculator.params_for(ctx.method):
        value = ctx[p.key]
        if p.dimension is LENGTH and value > 0 and not least <= value <= greatest:
            size = "small" if value < least else "large"
            raise InputError(
                f"{p.named} is too {size} to work with: section dimensions are from "
                f"{least:g} mm to {greatest:g} mm.".replace("e+", "e")
            )


def refuse(condition: bool, message: str) -> None:
    """Refuse dimensions that draw no such shape, with the reason.

    Raises:
        InputError: ``condition`` holds.
    """
    if condition:
        raise InputError(message)
