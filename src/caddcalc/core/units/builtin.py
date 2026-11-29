"""The built-in dimensions and units, each declared once with its citation (ADR-0019 §4).

Every factor is its exact definition, rounded once to the nearest double for computation
(ADR-0019 §2). Definitions that build on others are written that way, so a test can hold
them to their parts: the foot is 12 inches, and psi is a pound-force on a square inch.

NIST SP 811 (2008) predates the 2019 revision of the SI, which changes none of the
definitions cited here.
"""

from __future__ import annotations

from decimal import Decimal, localcontext
from fractions import Fraction

from caddcalc.core.citations import License, Publication, PublicationKind, cite
from caddcalc.core.errors import SpecError
from caddcalc.core.i18n import NP_
from caddcalc.core.units.model import (
    Derivation,
    Dimension,
    DimensionSpec,
    Exact,
    Precision,
    Unit,
    UnitSystem,
)

SP_811 = Publication(
    "nist_sp811",
    PublicationKind.GOVERNMENT_DOCUMENT,
    "Guide for the Use of the International System of Units (SI), NIST Special Publication 811",
    License.PUBLIC_DOMAIN,
    edition="2008 Edition (web version 3.2, July 2008)",
    url="https://www.nist.gov/pml/special-publication-811",
    public_domain_basis=(
        "17 U.S.C. §105: a work of NIST employees (NIST Technical Series); not Standard "
        "Reference Data under 15 U.S.C. §290e"
    ),
    short_title="NIST SP 811",
)
"""The units' citation: their definitions, symbols, and factors."""

FR_1959 = Publication(
    "fr_1959_yard_pound",
    PublicationKind.GOVERNMENT_DOCUMENT,
    "Refinement of Values for the Yard and the Pound (Federal Register notice, July 1, 1959)",
    License.PUBLIC_DOMAIN,
    url="https://www.govinfo.gov/app/details/FR-1959-07-01",
    public_domain_basis=(
        "17 U.S.C. §105: a notice of the National Bureau of Standards, a work of the U.S. "
        "government"
    ),
    short_title="24 FR 5348 (July 1, 1959)",
)
"""The primary source of the inch and the pound: the yard is 0.9144 m, the pound
0.453 592 37 kg. Published July 1, 1959, in the issue govinfo holds."""

YARD_POUND = cite("fr_1959", FR_1959, "Vol. 24, No. 128, p. 5348")

INCH_MM = Fraction("25.4")
"""The inch, exactly: 0.9144 m / 36 (24 FR 5348; SP 811 Appendix B.8)."""
POUND_KG = Fraction("0.45359237")
"""The avoirdupois pound, exactly (24 FR 5348)."""
STANDARD_GRAVITY = Fraction("9.80665")
"""Standard acceleration of free fall, in m/s², exactly (SP 811 Appendix B.8). With the
pound, it defines the pound-force (B.8, footnote 23); B.8's own psi and ksi factors are
rounded, so they come from these definitions instead."""
LBF_N = POUND_KG * STANDARD_GRAVITY
"""The pound-force, in newtons, exactly: the pound under standard gravity (B.8, fn. 23)."""
PSI_MPA = LBF_N / INCH_MM**2
"""A pound-force per square inch, in N/mm², which is MPa."""

_PI = Decimal("3.14159265358979323846264338327950288419716939937510582097494459")
with localcontext() as _context:
    _context.prec = 50
    RADIAN_DEG = Decimal(180) / _PI
"""A radian, in degrees: 180/π to 50 significant digits. It's exact only symbolically,
so it's the one factor held as a decimal; it rounds to the same double as ``180/math.pi``."""


def _unit(
    symbol: str,
    names: tuple[str, str],
    dimension: Dimension,
    exact: Exact,
    system: UnitSystem,
    locator: str,
    *,
    aliases: tuple[str, ...] = (),
    written: str = "",
    close_up: bool = False,
    primary: bool = False,
    decimals: int | None = None,
) -> Unit:
    """Declare a built-in unit, citing SP 811 at ``locator``, and 24 FR 5348 if ``primary``.

    Its ``names``, singular and plural, are US English, the source language, marked with
    ``NP_`` in the "unit" context; they're translated where they're shown (ADR-0019 U5).
    """
    unnamed = "one" if dimension is Dimension.RATIO else dimension.value
    source = cite(f"sp811_{symbol or unnamed}", SP_811, locator)
    name, plural = names
    return Unit(
        symbol,
        name,
        dimension,
        float(exact),  # the exact definition, rounded once
        aliases,
        plural,
        written=written,
        exact=exact,
        system=system,
        close_up=close_up,
        sources=(source, YARD_POUND) if primary else (source,),
        decimals=decimals,
    )


LENGTH, ANGLE, RATIO, STRESS, AREA, COUNT, VOLUME, LENGTH4 = (
    Dimension.LENGTH,
    Dimension.ANGLE,
    Dimension.RATIO,
    Dimension.STRESS,
    Dimension.AREA,
    Dimension.COUNT,
    Dimension.VOLUME,
    Dimension.LENGTH4,
)
FORCE, MOMENT, FORCE_PER_LENGTH = Dimension.FORCE, Dimension.MOMENT, Dimension.FORCE_PER_LENGTH
SI, ACCEPTED, US, NONE = (
    UnitSystem.SI,
    UnitSystem.ACCEPTED,
    UnitSystem.US_CUSTOMARY,
    UnitSystem.NONE,
)

DIMENSIONS = (
    DimensionSpec(LENGTH, "a length", "mm", Precision(4), follows_length=True),
    DimensionSpec(ANGLE, "an angle", "deg", Precision(2)),
    DimensionSpec(RATIO, "a ratio", "", Precision(4)),
    DimensionSpec(STRESS, "a stress", "MPa", Precision(1), shown_with={US: "ksi"}),
    DimensionSpec(
        AREA,
        "an area",
        "mm²",
        Precision(6, significant=True),
        follows_length=True,
        derivation=Derivation(LENGTH, 2),
    ),
    DimensionSpec(COUNT, "a count", "", Precision(0)),
    DimensionSpec(
        VOLUME,
        "a volume",
        "mm³",
        Precision(6, significant=True),
        follows_length=True,
        derivation=Derivation(LENGTH, 3),
    ),
    DimensionSpec(
        LENGTH4,
        "a length to the fourth power",
        "mm⁴",
        Precision(6, significant=True),
        follows_length=True,
        derivation=Derivation(LENGTH, 4),
    ),
    DimensionSpec(FORCE, "a force", "N", Precision(6, significant=True), shown_with={US: "lbf"}),
    DimensionSpec(
        MOMENT, "a moment", "N·mm", Precision(6, significant=True), shown_with={US: "lbf·in"}
    ),
    DimensionSpec(
        FORCE_PER_LENGTH,
        "a force per length",
        "N/mm",
        Precision(6, significant=True),
        shown_with={US: "lbf/in"},
    ),
)
"""Every dimension. A stress follows the length choice: ksi beside inches or feet, MPa
otherwise (ADR-0005, amendments). An area is the square of the length choice, in² beside
inches (ADR-0018 §3), to six significant figures, and a volume and a length to the fourth
power its cube and fourth power, the same way (ADR-0026 §6). An angle shows in degrees, a
ratio as a number, and a count as a whole number, with no decimals. A force, a moment and a
force per length follow the length's system, as a stress does: lbf, lbf·in and lbf/in
beside inches or feet, and the base units N, N·mm and N/mm beside metric lengths, each to
six significant figures (ADR-0026 §6)."""


POWERS = {2: (AREA, "²", "sq"), 3: (VOLUME, "³", "cu"), 4: (LENGTH4, "⁴", "")}
"""Each power of a length declared, with its dimension, its superscript, and the word
people type before a unit for it ("sq in", "cu in"), if there is one."""


def _power(
    root: Unit,
    power: int,
    names: tuple[str, str],
    locator: str,
    *,
    aliases: tuple[str, ...],
) -> Unit:
    """Declare a power of the length unit ``root``, in exact arithmetic (ADR-0019 §2).

    Its factor is ``root``'s exact factor to the power, so the square foot is 92 903.04 mm²
    exactly, which ``304.8**2`` misses by a unit in the last place. Its symbol is how SP
    811 writes it, in² (§6.1.8 refuses "sq in"), and the forms people type, such as
    ``in^2``, ``in2`` and ``sq in``, are aliases, read but never written.
    """
    if root.exact is None:
        raise SpecError(f"unit {root.symbol!r} has no exact factor to raise to a power")
    dimension, superscript, word = POWERS[power]
    exact = root.exact**power
    source = cite(f"sp811_{root.symbol}{power}", SP_811, locator)
    name, plural = names
    typed: tuple[str, ...] = (f"{root.symbol}^{power}", f"{root.symbol}{power}")
    if word:
        typed += (f"{word} {root.symbol}",)
    return Unit(
        f"{root.symbol}{superscript}",
        name,
        dimension,
        float(exact),  # the exact definition, rounded once
        (*typed, *aliases),
        plural,
        exact=exact,
        system=root.system,
        sources=(source, *root.sources[1:]),
        power_of=root.symbol,
    )


UNITS: tuple[Unit, ...] = (
    _unit(
        "mm",
        NP_("unit", "millimeter", "millimeters"),
        LENGTH,
        Fraction(1),
        SI,
        "Table 1 (meter) and Table 5 (milli)",
        aliases=("millimeter", "millimeters", "millimetre", "millimetres"),
    ),
    _unit(
        "cm",
        NP_("unit", "centimeter", "centimeters"),
        LENGTH,
        Fraction(10),
        SI,
        "Table 1 (meter) and Table 5 (centi)",
        aliases=("centimeter", "centimeters", "centimetre", "centimetres"),
    ),
    _unit(
        "m",
        NP_("unit", "meter", "meters"),
        LENGTH,
        Fraction(1000),
        SI,
        "Table 1 (meter)",
        aliases=("meter", "meters", "metre", "metres"),
    ),
    _unit(
        "in",
        NP_("unit", "inch", "inches"),
        LENGTH,
        INCH_MM,
        US,
        "Appendix B.8 (inch to meter)",
        aliases=('"', "″", "inch", "inches"),
        primary=True,
    ),
    _unit(
        "ft",
        NP_("unit", "foot", "feet"),
        LENGTH,
        12 * INCH_MM,
        US,
        "Appendix B.8 (foot to meter)",
        aliases=("'", "′", "foot", "feet"),
        primary=True,
    ),
    _unit(
        "deg",
        NP_("unit", "degree", "degrees"),
        ANGLE,
        Fraction(1),
        ACCEPTED,
        "Table 6 (degree), §7.2",
        aliases=("°", "degree", "degrees"),
        written="°",
        close_up=True,
    ),
    _unit(
        "rad",
        NP_("unit", "radian", "radians"),
        ANGLE,
        RADIAN_DEG,
        SI,
        "Table 3 (radian)",
        aliases=("radian", "radians"),
        decimals=4,  # 0.0001 rad is under the degree's 0.01°
    ),
    _unit("", ("ratio", ""), RATIO, Fraction(1), NONE, "§7.10 (the unit one)"),
    _unit("", ("count", ""), COUNT, Fraction(1), NONE, "§7.10 (the unit one)"),
    _unit(
        "%",
        NP_("unit", "percent", "percent"),
        RATIO,
        Fraction(1, 100),
        NONE,
        "§7.10.2 (%)",
        aliases=("percent", "per cent"),
    ),
    _unit(
        "MPa",
        NP_("unit", "megapascal", "megapascals"),
        STRESS,
        Fraction(1),
        SI,
        "Table 3 (pascal) and Table 5 (mega)",
        aliases=("megapascal", "megapascals"),
    ),
    _unit(
        "kPa",
        NP_("unit", "kilopascal", "kilopascals"),
        STRESS,
        Fraction(1, 1000),
        SI,
        "Table 3 (pascal) and Table 5 (kilo)",
        aliases=("kilopascal", "kilopascals"),
    ),
    _unit(
        "GPa",
        NP_("unit", "gigapascal", "gigapascals"),
        STRESS,
        Fraction(1000),
        SI,
        "Table 3 (pascal) and Table 5 (giga)",
        aliases=("gigapascal", "gigapascals"),
    ),
    _unit(
        "psi",
        NP_("unit", "pound per square inch", "pounds per square inch"),
        STRESS,
        PSI_MPA,
        US,
        "Appendix B.8: pound (avoirdupois), footnote 22; pound-force, footnote 23; "
        "acceleration of free fall, standard",
        primary=True,
    ),
    _unit(
        "ksi",
        NP_("unit", "kip per square inch", "kips per square inch"),
        STRESS,
        1000 * PSI_MPA,
        US,
        "Appendix B.8: pound (avoirdupois), footnote 22; pound-force, footnote 23; "
        "acceleration of free fall, standard; kip (1 kip = 1000 lbf)",
        primary=True,
    ),
    _unit(
        "arcmin",
        NP_("unit", "minute", "minutes"),
        ANGLE,
        Fraction(1, 60),
        ACCEPTED,
        "Table 6 (minute), §7.2",
        aliases=("′", "'", "arcminute", "arcminutes", "minute", "minutes"),
        written="′",
        close_up=True,
    ),
    _unit(
        "arcsec",
        NP_("unit", "second", "seconds"),
        ANGLE,
        Fraction(1, 3600),
        ACCEPTED,
        "Table 6 (second), §7.2",
        aliases=("″", '"', "arcsecond", "arcseconds", "second", "seconds"),
        written="″",
        close_up=True,
    ),
)
"""The built-in units, in the order they've always been listed, then the minute and second
of arc, which share ′ and ″ with the foot and inch (SP 811 Table 6): a unit of the
expected dimension wins (ADR-0019 §3). The squares follow."""

_ROOTS = {unit.symbol: unit for unit in UNITS}

POWERED: tuple[Unit, ...] = (
    _power(
        _ROOTS["mm"],
        2,
        NP_("unit", "square millimeter", "square millimeters"),
        "Table 2 (area: square meter) and Table 5 (milli)",
        aliases=(
            "square millimeter",
            "square millimeters",
            "square millimetre",
            "square millimetres",
        ),
    ),
    _power(
        _ROOTS["cm"],
        2,
        NP_("unit", "square centimeter", "square centimeters"),
        "Table 2 (area: square meter) and Table 5 (centi)",
        aliases=(
            "square centimeter",
            "square centimeters",
            "square centimetre",
            "square centimetres",
        ),
    ),
    _power(
        _ROOTS["m"],
        2,
        NP_("unit", "square meter", "square meters"),
        "Table 2 (area: square meter)",
        aliases=("square meter", "square meters", "square metre", "square metres"),
    ),
    _power(
        _ROOTS["in"],
        2,
        NP_("unit", "square inch", "square inches"),
        "Appendix B.8 (square inch to square meter)",
        aliases=("square inch", "square inches"),
    ),
    _power(
        _ROOTS["ft"],
        2,
        NP_("unit", "square foot", "square feet"),
        "Appendix B.8 (square foot to square meter)",
        aliases=("square foot", "square feet"),
    ),
    _power(
        _ROOTS["mm"],
        3,
        NP_("unit", "cubic millimeter", "cubic millimeters"),
        "Table 2 (volume: cubic meter) and Table 5 (milli)",
        aliases=("cubic millimeter", "cubic millimeters", "cubic millimetre", "cubic millimetres"),
    ),
    _power(
        _ROOTS["cm"],
        3,
        NP_("unit", "cubic centimeter", "cubic centimeters"),
        "Table 2 (volume: cubic meter) and Table 5 (centi)",
        aliases=("cubic centimeter", "cubic centimeters", "cubic centimetre", "cubic centimetres"),
    ),
    _power(
        _ROOTS["m"],
        3,
        NP_("unit", "cubic meter", "cubic meters"),
        "Table 2 (volume: cubic meter)",
        aliases=("cubic meter", "cubic meters", "cubic metre", "cubic metres"),
    ),
    _power(
        _ROOTS["in"],
        3,
        NP_("unit", "cubic inch", "cubic inches"),
        "Appendix B.8 (cubic inch to cubic meter)",
        aliases=("cubic inch", "cubic inches"),
    ),
    _power(
        _ROOTS["ft"],
        3,
        NP_("unit", "cubic foot", "cubic feet"),
        "Appendix B.8 (cubic foot to cubic meter)",
        aliases=("cubic foot", "cubic feet"),
    ),
    _power(
        _ROOTS["mm"],
        4,
        NP_("unit", "millimeter to the fourth power", "millimeters to the fourth power"),
        "Table 1 (meter), to the fourth power and Table 5 (milli)",
        aliases=(),
    ),
    _power(
        _ROOTS["cm"],
        4,
        NP_("unit", "centimeter to the fourth power", "centimeters to the fourth power"),
        "Table 1 (meter), to the fourth power and Table 5 (centi)",
        aliases=(),
    ),
    _power(
        _ROOTS["m"],
        4,
        NP_("unit", "meter to the fourth power", "meters to the fourth power"),
        "Table 1 (meter), to the fourth power",
        aliases=(),
    ),
    _power(
        _ROOTS["in"],
        4,
        NP_("unit", "inch to the fourth power", "inches to the fourth power"),
        "Appendix B.8 (inch to the fourth power to meter to the fourth power)",
        aliases=(),
    ),
    _power(
        _ROOTS["ft"],
        4,
        NP_("unit", "foot to the fourth power", "feet to the fourth power"),
        "Appendix B.8 (foot to meter), to the fourth power",
        aliases=(),
    ),
)
"""The squares, cubes and fourth powers of the length units, generated from them
(ADR-0018 §3, ADR-0019 §2, ADR-0026 §6)."""

UNITS += POWERED

DECLARED_PRODUCTS: tuple[Unit, ...] = (
    _unit(
        "N",
        NP_("unit", "newton", "newtons"),
        FORCE,
        Fraction(1),
        SI,
        "Table 3 (newton)",
        aliases=("newton", "newtons"),
    ),
    _unit(
        "kN",
        NP_("unit", "kilonewton", "kilonewtons"),
        FORCE,
        Fraction(1000),
        SI,
        "Table 3 (newton) and Table 5 (kilo)",
        aliases=("kilonewton", "kilonewtons"),
    ),
    _unit(
        "lbf",
        NP_("unit", "pound-force", "pounds-force"),
        FORCE,
        LBF_N,
        US,
        "Appendix B.8: pound-force to newton; footnote 23",
        aliases=("pound force", "pounds force"),
    ),
    _unit(
        "kip",
        NP_("unit", "kip", "kips"),
        FORCE,
        1000 * LBF_N,
        US,
        "Appendix B.8: pound-force to newton; kip (1 kip = 1000 lbf)",
        aliases=("kips",),
    ),
    _unit(
        "N·mm",
        NP_("unit", "newton millimeter", "newton millimeters"),
        MOMENT,
        Fraction(1),
        SI,
        "Table 3 (newton), Table 1 (meter) and Table 5 (milli)",
        aliases=(
            "Nmm",
            "newton millimeter",
            "newton millimeters",
            "newton millimetre",
            "newton millimetres",
        ),
    ),
    _unit(
        "N·m",
        NP_("unit", "newton meter", "newton meters"),
        MOMENT,
        Fraction(1000),
        SI,
        "Table 3 (newton) and Table 1 (meter)",
        aliases=("Nm", "newton meter", "newton meters", "newton metre", "newton metres"),
    ),
    _unit(
        "kN·m",
        NP_("unit", "kilonewton meter", "kilonewton meters"),
        MOMENT,
        Fraction(1000000),
        SI,
        "Table 3 (newton), Table 1 (meter) and Table 5 (kilo)",
        aliases=(
            "kNm",
            "kilonewton meter",
            "kilonewton meters",
            "kilonewton metre",
            "kilonewton metres",
        ),
    ),
    _unit(
        "lbf·in",
        NP_("unit", "pound-force inch", "pound-force inches"),
        MOMENT,
        LBF_N * INCH_MM,
        US,
        "Appendix B.8: pound-force inch to newton meter",
        aliases=("pound force inch", "pound force inches"),
    ),
    _unit(
        "lbf·ft",
        NP_("unit", "pound-force foot", "pound-force feet"),
        MOMENT,
        LBF_N * 12 * INCH_MM,
        US,
        "Appendix B.8: pound-force foot to newton meter",
        aliases=("pound force foot", "pound force feet"),
    ),
    _unit(
        "kip·in",
        NP_("unit", "kip inch", "kip inches"),
        MOMENT,
        1000 * LBF_N * INCH_MM,
        US,
        "Appendix B.8: pound-force inch to newton meter; kip (1 kip = 1000 lbf)",
        aliases=("kip inch", "kip inches"),
    ),
    _unit(
        "kip·ft",
        NP_("unit", "kip foot", "kip feet"),
        MOMENT,
        1000 * LBF_N * 12 * INCH_MM,
        US,
        "Appendix B.8: pound-force foot to newton meter; kip (1 kip = 1000 lbf)",
        aliases=("kip foot", "kip feet"),
    ),
    _unit(
        "N/mm",
        NP_("unit", "newton per millimeter", "newtons per millimeter"),
        FORCE_PER_LENGTH,
        Fraction(1),
        SI,
        "Table 3 (newton), Table 1 (meter) and Table 5 (milli)",
        aliases=(
            "newton per millimeter",
            "newtons per millimeter",
            "newton per millimetre",
            "newtons per millimetre",
        ),
    ),
    _unit(
        "N/m",
        NP_("unit", "newton per meter", "newtons per meter"),
        FORCE_PER_LENGTH,
        Fraction(1, 1000),
        SI,
        "Table 3 (newton) and Table 1 (meter)",
        aliases=("newton per meter", "newtons per meter", "newton per metre", "newtons per metre"),
    ),
    _unit(
        "kN/m",
        NP_("unit", "kilonewton per meter", "kilonewtons per meter"),
        FORCE_PER_LENGTH,
        Fraction(1),
        SI,
        "Table 3 (newton), Table 1 (meter) and Table 5 (kilo)",
        aliases=(
            "kilonewton per meter",
            "kilonewtons per meter",
            "kilonewton per metre",
            "kilonewtons per metre",
        ),
    ),
    _unit(
        "lbf/in",
        NP_("unit", "pound-force per inch", "pounds-force per inch"),
        FORCE_PER_LENGTH,
        LBF_N / INCH_MM,
        US,
        "Appendix B.8: pound-force per inch to newton per meter",
        aliases=("pound force per inch", "pounds force per inch"),
    ),
    _unit(
        "lbf/ft",
        NP_("unit", "pound-force per foot", "pounds-force per foot"),
        FORCE_PER_LENGTH,
        LBF_N / (12 * INCH_MM),
        US,
        "Appendix B.8: pound-force per foot to newton per meter",
        aliases=("pound force per foot", "pounds force per foot"),
    ),
    _unit(
        "kip/ft",
        NP_("unit", "kip per foot", "kips per foot"),
        FORCE_PER_LENGTH,
        1000 * LBF_N / (12 * INCH_MM),
        US,
        "Appendix B.8: pound-force per foot to newton per meter; kip (1 kip = 1000 lbf)",
        aliases=("kip per foot", "kips per foot"),
    ),
)
"""The force, the moment and the force per length, each declared from SP 811's definitions:
the pound-force is the pound under standard gravity, and the kip 1000 of them (ADR-0026
§6). A moment and a force per length are products and quotients of a force and a length,
which a derivation (a power of one dimension) can't express."""

UNITS += DECLARED_PRODUCTS
