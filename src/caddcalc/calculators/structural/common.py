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

WOOD_HANDBOOK_BEAMS = Reference(
    "USDA Forest Products Laboratory, Wood Handbook: Wood as an Engineering Material "
    "(FPL-GTR-190, 2010)",
    "Ch. 9, Eq. 9-2 and Table 9-1: bending deflection, its coefficient k_b for a cantilever "
    "and a simple span under a point and a uniform load",
)
NASA_BEAMS = Reference(
    "NASA TM X-73305, Astronautic Structures Manual, Vol. I (1975)",
    "§B4.1.1, Table B4.1.1-2: shear, moment and deflection of beams (its case numbers for the "
    "simple span not confirmed)",
)
FLEXURE = Reference(
    "Gere & Goodno, Mechanics of Materials",
    "the flexure formula, σ = M/S, for bending about a principal axis (edition and page not "
    "confirmed)",
)
BEAM_FORMULAS = Reference(
    "AISC Steel Construction Manual",
    "Table 3-23: shears, moments and deflections, a simple span with a point load at any "
    "point (case number not confirmed); also Roark's Formulas for Stress and Strain, Table "
    "8.1",
)
SKYCIV_UNIFORM = Reference(
    "SkyCiv, beam deflection worked example",
    "a simply supported span under a uniform load: its midspan deflection (title and page "
    "as Support & Review's research recorded them)",
)
BEAM_NOTES = (
    "Euler-Bernoulli small deflection of a prismatic beam: shear deformation is left out, "
    "which matters for a short, deep beam and for wood (the Wood Handbook's Eq. 9-2 adds a "
    "term for it).",
    "Bending is about a principal axis of the section only; an angle bent about another "
    "axis bends both ways at once, which this doesn't model.",
    "E, I, S and the allowable stress are yours to enter, each from a source you cite. The "
    "stress ratio is σ over that allowable: a number to compare, not a pass or a fail.",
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
