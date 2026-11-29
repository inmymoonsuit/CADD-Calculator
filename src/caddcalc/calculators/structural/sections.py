"""Section properties of stock shapes from their drawn dimensions (ADR-0026 §2).

Axes: x is horizontal and y vertical, through the centroid; bending about x uses the
shape's depth. An unsymmetric shape gives a section modulus at each face. The plastic
modulus is the first moment of the two halves its plastic neutral axis divides the area
into, and J is labelled exact or approximate in each method's notes.
"""

from __future__ import annotations

import math
from typing import override

from caddcalc.calculators.structural.common import (
    AISC_360_HSS,
    ANGLE,
    APPROXIMATE_J_OPEN,
    AREA,
    DG9_CLOSED,
    DG9_OPEN,
    LENGTH,
    LENGTH4,
    LIBRETEXTS_I_SHAPE,
    PLANE_AREAS,
    SAINT_VENANT,
    VOLUME,
    WOOD_HANDBOOK,
    check_scale,
    dimension,
    method,
    out,
    refuse,
)
from caddcalc.calculators.structural.domain import DOMAIN
from caddcalc.core import N_, Calculator, Context, Method, Output, Param, Verification

SERIES_TERMS = 20001
"""The last odd n summed in Saint-Venant's series for a rectangle's J: the terms left out
change J by less than 1e-17 of it, below a double's resolution."""


def _symmetric_outputs() -> tuple[Output, ...]:
    return (
        out("area", "A", "Area", AREA),
        out("ix", "Ix", "Second moment about x", LENGTH4),
        out("iy", "Iy", "Second moment about y", LENGTH4),
        out("sx", "Sx", "Elastic section modulus about x", VOLUME),
        out("sy", "Sy", "Elastic section modulus about y", VOLUME),
        out("rx", "rx", "Radius of gyration about x", LENGTH),
        out("ry", "ry", "Radius of gyration about y", LENGTH),
        out("zx", "Zx", "Plastic section modulus about x", VOLUME),
        out("zy", "Zy", "Plastic section modulus about y", VOLUME),
        out("j", "J", "Torsion constant", LENGTH4),
    )


class RectangleSection(Calculator):
    """A solid rectangular bar's section properties."""

    id = "structural.rectangle_section"
    name = N_("Solid rectangle")
    domain = DOMAIN.id
    summary = N_("Section properties of a solid rectangular bar from its width and depth.")
    params = (
        dimension("width", "b", "Width", "1.5 in", "The side along x."),
        dimension("depth", "h", "Depth", "3.5 in", "The side along y, the bending depth about x."),
    )
    outputs = _symmetric_outputs()
    methods = (
        method(
            "as_drawn",
            "As drawn",
            "A = b·h, Ix = b·h³/12, Sx = b·h²/6, Zx = b·h²/4",
            WOOD_HANDBOOK,
            PLANE_AREAS,
            SAINT_VENANT,
            notes=(
                "J is Saint-Venant's series for a rectangle, summed until the terms left "
                "out are below a double's resolution, so it's exact to rounding. The other "
                "properties are exact.",
            ),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        ctx.calc("A", "b*h", label="Area", dimension=AREA, output="area")
        ctx.calc("Ix", "b*h**3/12", label="Second moment about x", dimension=LENGTH4, output="ix")
        ctx.calc("Iy", "h*b**3/12", label="Second moment about y", dimension=LENGTH4, output="iy")
        ctx.calc("Sx", "b*h**2/6", label="Section modulus about x", dimension=VOLUME, output="sx")
        ctx.calc("Sy", "h*b**2/6", label="Section modulus about y", dimension=VOLUME, output="sy")
        ctx.calc(
            "rx", "h/sqrt(12)", label="Radius of gyration about x", dimension=LENGTH, output="rx"
        )
        ctx.calc(
            "ry", "b/sqrt(12)", label="Radius of gyration about y", dimension=LENGTH, output="ry"
        )
        ctx.calc("Zx", "b*h**2/4", label="Plastic modulus about x", dimension=VOLUME, output="zx")
        ctx.calc("Zy", "h*b**2/4", label="Plastic modulus about y", dimension=VOLUME, output="zy")
        long, short = max(ctx["width"], ctx["depth"]), min(ctx["width"], ctx["depth"])
        ratio = long / short
        series = math.fsum(
            math.tanh(n * math.pi * ratio / 2) / n**5 for n in range(SERIES_TERMS, 0, -2)
        )
        torsion = long * short**3 / 3 * (1 - 192 / math.pi**5 / ratio * series)
        ctx.record(
            "J",
            torsion,
            label="Torsion constant",
            dimension=LENGTH4,
            note=(
                "Saint-Venant's series: J = (a·c³/3)·(1 − (192/π⁵)·(c/a)·Σ tanh(n·π·a/(2·c))/n⁵) "
                "over odd n, with a the longer side and c the shorter, summed to n = "
                f"{SERIES_TERMS:,}"
            ),
            output="j",
        )


class RoundSection(Calculator):
    """A solid round bar's section properties."""

    id = "structural.round_section"
    name = N_("Solid round")
    domain = DOMAIN.id
    summary = N_("Section properties of a solid round bar from its diameter.")
    params = (dimension("diameter", "d", "Diameter", "1 in", "The bar's diameter."),)
    outputs = (
        out("area", "A", "Area", AREA),
        out("i", "I", "Second moment about any diameter", LENGTH4),
        out("s", "S", "Elastic section modulus", VOLUME),
        out("r", "r", "Radius of gyration", LENGTH),
        out("z", "Z", "Plastic section modulus", VOLUME),
        out("j", "J", "Torsion constant", LENGTH4),
    )
    methods = (
        method(
            "as_drawn",
            "As drawn",
            "A = π·d²/4, I = π·d⁴/64, S = π·d³/32, Z = d³/6, J = π·d⁴/32",
            WOOD_HANDBOOK,
            PLANE_AREAS,
            notes=("Every property is exact; J is the polar moment, exact for a round.",),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        ctx.calc("A", "pi*d**2/4", label="Area", dimension=AREA, output="area")
        ctx.calc("I", "pi*d**4/64", label="Second moment", dimension=LENGTH4, output="i")
        ctx.calc("S", "pi*d**3/32", label="Section modulus", dimension=VOLUME, output="s")
        ctx.calc("r", "d/4", label="Radius of gyration", dimension=LENGTH, output="r")
        ctx.calc("Z", "d**3/6", label="Plastic modulus", dimension=VOLUME, output="z")
        ctx.calc("J", "pi*d**4/32", label="Torsion constant", dimension=LENGTH4, output="j")


class RoundTubeSection(Calculator):
    """A round tube's or pipe's section properties."""

    id = "structural.round_tube_section"
    name = N_("Round tube")
    domain = DOMAIN.id
    summary = N_("Section properties of a round tube or pipe from its outside diameter and wall.")
    params = (
        dimension("diameter", "D", "Outside diameter", "2.375 in", "The tube's outside diameter."),
        dimension("wall", "t", "Wall", "0.154 in", "The wall thickness, less than half of D."),
    )
    outputs = RoundSection.outputs
    methods = (
        method(
            "as_drawn",
            "As drawn",
            "A = π·t·(D − t), I = π·(D² + d²)·t·(D − t)/16, Z = t·(D² + D·d + d²)/3, J = 2·I",
            WOOD_HANDBOOK,
            PLANE_AREAS,
            notes=(
                "Every property is exact; J is the polar moment, exact for a round tube. "
                "The differences of powers are factored, as D² − d² = 4·t·(D − t), so a "
                "thin wall keeps its digits.",
            ),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        refuse(
            2 * ctx["wall"] >= ctx["diameter"],
            "The wall (t) must be less than half the outside diameter (D); a wall of half "
            "is a solid round.",
        )
        ctx.calc("d", "D - 2*t", label="Inside diameter", dimension=LENGTH)
        ctx.calc("A", "pi*t*(D - t)", label="Area", dimension=AREA, output="area")
        ctx.calc(
            "I",
            "pi*(D**2 + d**2)*t*(D - t)/16",
            label="Second moment",
            dimension=LENGTH4,
            output="i",
        )
        ctx.calc("S", "2*I/D", label="Section modulus", dimension=VOLUME, output="s")
        ctx.calc("r", "sqrt(I/A)", label="Radius of gyration", dimension=LENGTH, output="r")
        ctx.calc(
            "Z", "t*(D**2 + D*d + d**2)/3", label="Plastic modulus", dimension=VOLUME, output="z"
        )
        ctx.calc("J", "2*I", label="Torsion constant", dimension=LENGTH4, output="j")


def _rounded_i(width: str, height: str, radius: str) -> str:
    """The second moment, about its centroid's horizontal axis, of a rounded rectangle.

    The full rectangle less its four corner spandrels (each a square of side R less a
    quarter circle), each moved to the axis by the parallel-axis rule.
    """
    arm = f"({height}/2 - {radius})"
    spandrel = f"{radius}**4*(1/3 - pi/16) + {arm}*{radius}**3/3 + {arm}**2*(1 - pi/4)*{radius}**2"
    return f"{width}*{height}**3/12 - 4*({spandrel})"


def _rounded_half_moment(width: str, height: str, radius: str) -> str:
    """The first moment of a rounded rectangle's upper half about its centroid's axis."""
    arm = f"({height}/2 - {radius})"
    return f"{width}*{height}**2/8 - 2*({radius}**3/6 + {arm}*(1 - pi/4)*{radius}**2)"


class RectangularTubeSection(Calculator):
    """A rectangular or square tube's section properties, as drawn or at AISC's design wall."""

    id = "structural.rectangular_tube_section"
    name = N_("Rectangular or square tube")
    domain = DOMAIN.id
    summary = N_(
        "Section properties of a rectangular or square tube from its outside size, wall, "
        "and outside corner radius."
    )
    params = (
        dimension("width", "B", "Outside width", "4 in", "The outside size along x."),
        dimension("depth", "H", "Outside depth", "6 in", "The outside size along y."),
        dimension(
            "wall",
            "t",
            "Wall",
            "0.25 in",
            "The wall thickness: as drawn, or the nominal wall for AISC's design wall.",
        ),
        Param(
            "radius",
            "Ro",
            "Outside corner radius",
            LENGTH,
            default="0.5 in",
            minimum=0.0,
            help="The outside corner radius, 0 for sharp corners. The inside radius is Ro − t, "
            "or 0 where that's below zero.",
            methods=("as_drawn",),
        ),
    )
    outputs = _symmetric_outputs()
    methods = (
        method(
            "as_drawn",
            "As drawn",
            "The outer rounded rectangle less the inner one, Ri = max(Ro − t, 0)",
            PLANE_AREAS,
            DG9_CLOSED,
            notes=(
                "J is approximate: Bredt-Batho's thin-walled closed section on the wall's "
                "midline, 4·Am²·t/pm (AISC Design Guide 9, Table 3.1). The other properties "
                "are exact for the drawn shape and its corner radii.",
            ),
        ),
        method(
            "aisc_hss",
            "AISC HSS design wall",
            "As drawn at t = 0.93 × the nominal wall and Ro = 2·t",
            AISC_360_HSS,
            PLANE_AREAS,
            DG9_CLOSED,
            notes=(
                "AISC's convention for electric-resistance-welded HSS: the design wall is "
                "0.93 × the nominal wall, and the outside corner radius is 2 × the design "
                "wall. Its wording in AISC 360 §B4.2 and the Manual wasn't confirmed at "
                "source, since AISC's pages couldn't be read; check them before relying on "
                "it. Submerged-arc-welded and ASTM A1085 tube take the nominal wall: use "
                "As drawn for them.",
                "J is approximate, as in As drawn.",
            ),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        if ctx.method == "aisc_hss":
            ctx.calc("td", "0.93*t", label="Design wall", dimension=LENGTH)
            ctx.calc("R", "2*td", label="Outside corner radius", dimension=LENGTH)
            wall, radius = "td", "R"
        else:
            wall, radius = "t", "Ro"
        b, h = ctx["width"], ctx["depth"]
        t, r = ctx.value(wall), ctx.value(radius)
        refuse(
            2 * t >= min(b, h),
            "The wall must be less than half of the smaller outside size (B or H).",
        )
        refuse(
            r > min(b, h) / 2,
            "The outside corner radius can be at most half of the smaller outside size.",
        )
        ctx.calc("Bi", f"B - 2*{wall}", label="Inside width", dimension=LENGTH)
        ctx.calc("Hi", f"H - 2*{wall}", label="Inside depth", dimension=LENGTH)
        ctx.calc("Ri", f"max({radius} - {wall}, 0)", label="Inside corner radius", dimension=LENGTH)
        ctx.calc("Ao", f"B*H - (4 - pi)*{radius}**2", label="Outer area", dimension=AREA)
        ctx.calc("Ai", "Bi*Hi - (4 - pi)*Ri**2", label="Inner area", dimension=AREA)
        ctx.calc("A", "Ao - Ai", label="Area", dimension=AREA, output="area")
        ctx.calc("Ixo", _rounded_i("B", "H", radius), label="Outer Ix", dimension=LENGTH4)
        ctx.calc("Ixi", _rounded_i("Bi", "Hi", "Ri"), label="Inner Ix", dimension=LENGTH4)
        ctx.calc("Ix", "Ixo - Ixi", label="Second moment about x", dimension=LENGTH4, output="ix")
        ctx.calc("Iyo", _rounded_i("H", "B", radius), label="Outer Iy", dimension=LENGTH4)
        ctx.calc("Iyi", _rounded_i("Hi", "Bi", "Ri"), label="Inner Iy", dimension=LENGTH4)
        ctx.calc("Iy", "Iyo - Iyi", label="Second moment about y", dimension=LENGTH4, output="iy")
        ctx.calc("Sx", "2*Ix/H", label="Section modulus about x", dimension=VOLUME, output="sx")
        ctx.calc("Sy", "2*Iy/B", label="Section modulus about y", dimension=VOLUME, output="sy")
        ctx.calc(
            "rx", "sqrt(Ix/A)", label="Radius of gyration about x", dimension=LENGTH, output="rx"
        )
        ctx.calc(
            "ry", "sqrt(Iy/A)", label="Radius of gyration about y", dimension=LENGTH, output="ry"
        )
        ctx.calc(
            "Qxo",
            _rounded_half_moment("B", "H", radius),
            label="Outer half's Q about x",
            dimension=VOLUME,
        )
        ctx.calc(
            "Qxi",
            _rounded_half_moment("Bi", "Hi", "Ri"),
            label="Inner half's Q about x",
            dimension=VOLUME,
        )
        ctx.calc(
            "Zx", "2*(Qxo - Qxi)", label="Plastic modulus about x", dimension=VOLUME, output="zx"
        )
        ctx.calc(
            "Qyo",
            _rounded_half_moment("H", "B", radius),
            label="Outer half's Q about y",
            dimension=VOLUME,
        )
        ctx.calc(
            "Qyi",
            _rounded_half_moment("Hi", "Bi", "Ri"),
            label="Inner half's Q about y",
            dimension=VOLUME,
        )
        ctx.calc(
            "Zy", "2*(Qyo - Qyi)", label="Plastic modulus about y", dimension=VOLUME, output="zy"
        )
        ctx.calc(
            "Rm", f"max({radius} - {wall}/2, 0)", label="Midline corner radius", dimension=LENGTH
        )
        ctx.calc(
            "Am",
            f"(B - {wall})*(H - {wall}) - (4 - pi)*Rm**2",
            label="Area inside the midline",
            dimension=AREA,
        )
        ctx.calc(
            "pm",
            f"2*((B - {wall}) + (H - {wall})) - (8 - 2*pi)*Rm",
            label="Midline perimeter",
            dimension=LENGTH,
        )
        ctx.calc("J", f"4*Am**2*{wall}/pm", label="Torsion constant", dimension=LENGTH4, output="j")


class ChannelSection(Calculator):
    """A channel's section properties, with constant flanges and the web at the back."""

    id = "structural.channel_section"
    name = N_("Channel")
    domain = DOMAIN.id
    summary = N_("Section properties of a channel from its depth, flange width, and thicknesses.")
    params = (
        dimension("depth", "d", "Depth", "6 in", "The overall depth, along y."),
        dimension(
            "flange_width",
            "bf",
            "Flange width",
            "2 in",
            "Each flange's width, from the back of the web.",
        ),
        dimension("flange", "tf", "Flange thickness", "0.375 in", "Each flange's thickness."),
        dimension("web", "tw", "Web thickness", "0.25 in", "The web's thickness."),
    )
    outputs = (
        out("area", "A", "Area", AREA),
        out("xbar", "xbar", "Centroid, from the back of the web", LENGTH),
        out("ix", "Ix", "Second moment about x", LENGTH4),
        out("iy", "Iy", "Second moment about y", LENGTH4),
        out("sx", "Sx", "Elastic section modulus about x", VOLUME),
        out("sy_back", "Sy_back", "Elastic section modulus about y, at the web's back", VOLUME),
        out("sy_toe", "Sy_toe", "Elastic section modulus about y, at the flange toes", VOLUME),
        out("rx", "rx", "Radius of gyration about x", LENGTH),
        out("ry", "ry", "Radius of gyration about y", LENGTH),
        out("zx", "Zx", "Plastic section modulus about x", VOLUME),
        out("zy", "Zy", "Plastic section modulus about y", VOLUME),
        out("j", "J", "Torsion constant", LENGTH4),
    )
    methods = (
        method(
            "as_drawn",
            "As drawn",
            "A web and two flanges of constant thickness, by the parallel-axis rule",
            PLANE_AREAS,
            DG9_OPEN,
            notes=(
                "J is approximate: Σ b·t³/3 over its rectangles on their centrelines, "
                "the web d − tf long and each flange bf − tw/2, without fillets (AISC "
                "Design Guide 9, Eq. 3.4, for Σ b·t³/3). The other properties are exact "
                "for the drawn, sharp-cornered shape.",
                "A sloped-flange channel (C, MC) is modelled at its average flange "
                "thickness, without fillets, so its results are a little low against AISC's "
                "tabulated values, which include them.",
            ),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        refuse(
            2 * ctx["flange"] >= ctx["depth"],
            "The two flanges (2·tf) must be thinner than the depth (d).",
        )
        refuse(
            ctx["web"] >= ctx["flange_width"],
            "The web (tw) must be thinner than the flange width (bf).",
        )
        ctx.calc("A", "2*bf*tf + (d - 2*tf)*tw", label="Area", dimension=AREA, output="area")
        ctx.calc(
            "xbar",
            "(d*tw**2/2 + tf*(bf**2 - tw**2))/A",
            label="Centroid",
            dimension=LENGTH,
            output="xbar",
        )
        ctx.calc(
            "Ix",
            "(bf*d**3 - (bf - tw)*(d - 2*tf)**3)/12",
            label="Second moment about x",
            dimension=LENGTH4,
            output="ix",
        )
        ctx.calc(
            "Iy",
            "d*tw**3/12 + d*tw*(xbar - tw/2)**2"
            " + tf*(bf - tw)**3/6 + 2*tf*(bf - tw)*((bf + tw)/2 - xbar)**2",
            label="Second moment about y",
            dimension=LENGTH4,
            output="iy",
        )
        ctx.calc("Sx", "2*Ix/d", label="Section modulus about x", dimension=VOLUME, output="sx")
        ctx.calc(
            "Sy_back",
            "Iy/xbar",
            label="Section modulus about y, back",
            dimension=VOLUME,
            output="sy_back",
        )
        ctx.calc(
            "Sy_toe",
            "Iy/(bf - xbar)",
            label="Section modulus about y, toes",
            dimension=VOLUME,
            output="sy_toe",
        )
        ctx.calc(
            "rx", "sqrt(Ix/A)", label="Radius of gyration about x", dimension=LENGTH, output="rx"
        )
        ctx.calc(
            "ry", "sqrt(Iy/A)", label="Radius of gyration about y", dimension=LENGTH, output="ry"
        )
        ctx.calc(
            "Zx",
            "bf*tf*(d - tf) + tw*(d - 2*tf)**2/4",
            label="Plastic modulus about x",
            dimension=VOLUME,
            output="zx",
        )
        area, depth, web = ctx.value("A"), ctx["depth"], ctx["web"]
        if area / 2 <= depth * web:
            ctx.calc("xp", "A/(2*d)", label="Plastic neutral axis, in the web", dimension=LENGTH)
            zy = "d*xp**2/2 + d*(tw - xp)**2/2 + 2*tf*(bf - tw)*((bf + tw)/2 - xp)"
        else:
            ctx.calc(
                "xp",
                "tw + (A/2 - d*tw)/(2*tf)",
                label="Plastic neutral axis, in the flanges",
                dimension=LENGTH,
            )
            zy = "d*tw*(xp - tw/2) + tf*(xp - tw)**2 + tf*(bf - xp)**2"
        ctx.calc("Zy", zy, label="Plastic modulus about y", dimension=VOLUME, output="zy")
        ctx.calc(
            "J",
            "(2*(bf - tw/2)*tf**3 + (d - tf)*tw**3)/3",
            label="Torsion constant",
            dimension=LENGTH4,
            output="j",
        )


class IShapeSection(Calculator):
    """A doubly symmetric I-shape's section properties."""

    id = "structural.i_shape_section"
    name = N_("I-shape")
    domain = DOMAIN.id
    summary = N_(
        "Section properties of a doubly symmetric I-shape from its depth, flange width, "
        "and thicknesses."
    )
    params = (
        dimension("depth", "d", "Depth", "8 in", "The overall depth, along y."),
        dimension("flange_width", "bf", "Flange width", "4 in", "Each flange's width."),
        dimension("flange", "tf", "Flange thickness", "0.5 in", "Each flange's thickness."),
        dimension("web", "tw", "Web thickness", "0.25 in", "The web's thickness."),
    )
    outputs = _symmetric_outputs()
    methods = (
        Method(
            "as_drawn",
            "As drawn",
            "Two flanges and a web, Ix = (bf·d³ − (bf − tw)·(d − 2·tf)³)/12",
            Verification.VERIFIED,
            references=(PLANE_AREAS, DG9_OPEN, LIBRETEXTS_I_SHAPE),
            notes=(
                APPROXIMATE_J_OPEN,
                "Fillets are left out, so a rolled shape's results are a little low.",
            ),
            scope="for Ix",
            verification_note=(
                "Verified for Ix only, against Baker & Haynes, Engineering Statics "
                "(LibreTexts), §10.4, Example 10.4.1, which gives 226 in⁴. The other "
                "properties are checked as an unverified shape's are (ADR-0026, Q1)."
            ),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        refuse(
            2 * ctx["flange"] >= ctx["depth"],
            "The two flanges (2·tf) must be thinner than the depth (d).",
        )
        refuse(
            ctx["web"] >= ctx["flange_width"],
            "The web (tw) must be thinner than the flange width (bf).",
        )
        ctx.calc("A", "2*bf*tf + (d - 2*tf)*tw", label="Area", dimension=AREA, output="area")
        ctx.calc(
            "Ix",
            "(bf*d**3 - (bf - tw)*(d - 2*tf)**3)/12",
            label="Second moment about x",
            dimension=LENGTH4,
            output="ix",
        )
        ctx.calc(
            "Iy",
            "(2*tf*bf**3 + (d - 2*tf)*tw**3)/12",
            label="Second moment about y",
            dimension=LENGTH4,
            output="iy",
        )
        ctx.calc("Sx", "2*Ix/d", label="Section modulus about x", dimension=VOLUME, output="sx")
        ctx.calc("Sy", "2*Iy/bf", label="Section modulus about y", dimension=VOLUME, output="sy")
        ctx.calc(
            "rx", "sqrt(Ix/A)", label="Radius of gyration about x", dimension=LENGTH, output="rx"
        )
        ctx.calc(
            "ry", "sqrt(Iy/A)", label="Radius of gyration about y", dimension=LENGTH, output="ry"
        )
        ctx.calc(
            "Zx",
            "bf*tf*(d - tf) + tw*(d - 2*tf)**2/4",
            label="Plastic modulus about x",
            dimension=VOLUME,
            output="zx",
        )
        ctx.calc(
            "Zy",
            "bf**2*tf/2 + (d - 2*tf)*tw**2/4",
            label="Plastic modulus about y",
            dimension=VOLUME,
            output="zy",
        )
        ctx.calc(
            "J",
            "(2*bf*tf**3 + (d - tf)*tw**3)/3",
            label="Torsion constant",
            dimension=LENGTH4,
            output="j",
        )


def _angle_plastic(leg: str, other: str, axis: str) -> tuple[str, str, str, str]:
    """The plastic neutral axis and modulus about one of an angle's geometric axes.

    ``leg`` is the leg lying along the axis, whose strips are its full length up to the
    thickness, and ``other`` the leg across it. Returns the axis's position, and the
    modulus, for an axis within ``leg``'s thickness, then for one beyond it in ``other``.
    """
    p = f"{axis}p"
    return (
        f"A/(2*{leg})",
        f"{leg}*{p}**2/2 + {leg}*(t - {p})**2/2 + t*({other} - t)*(({other} + t)/2 - {p})",
        f"t + (A/2 - {leg}*t)/t",
        f"{leg}*t*({p} - t/2) + t*({p} - t)**2/2 + t*({other} - {p})**2/2",
    )


class AngleSection(Calculator):
    """An angle's section properties, its principal axes, and its plastic moduli."""

    id = "structural.angle_section"
    name = N_("Angle")
    domain = DOMAIN.id
    summary = N_(
        "Section properties of an angle from its legs and thickness, with its product of "
        "inertia and principal axes."
    )
    params = (
        dimension(
            "leg_x", "b", "Horizontal leg", "3 in", "The leg along x, including the thickness."
        ),
        dimension(
            "leg_y", "d", "Vertical leg", "4 in", "The leg along y, including the thickness."
        ),
        dimension("thickness", "t", "Thickness", "0.375 in", "Both legs' thickness."),
    )
    outputs = (
        out("area", "A", "Area", AREA),
        out("xbar", "xbar", "Centroid, from the back of the vertical leg", LENGTH),
        out("ybar", "ybar", "Centroid, from the back of the horizontal leg", LENGTH),
        out("ix", "Ix", "Second moment about x", LENGTH4),
        out("iy", "Iy", "Second moment about y", LENGTH4),
        out(
            "ixy",
            "Ixy",
            "Product of inertia",
            LENGTH4,
            "∫x·y dA about the centroid, x and y measured from it.",
        ),
        out("i1", "I1", "Major principal moment", LENGTH4),
        out("i2", "I2", "Minor principal moment", LENGTH4),
        out(
            "theta",
            "theta",
            "Major axis angle",
            ANGLE,
            "From x to the major principal axis, counterclockwise.",
        ),
        out("sx_top", "Sx_top", "Section modulus about x, at the vertical leg's tip", VOLUME),
        out(
            "sx_bottom",
            "Sx_bottom",
            "Section modulus about x, at the horizontal leg's back",
            VOLUME,
        ),
        out("sy_heel", "Sy_heel", "Section modulus about y, at the vertical leg's back", VOLUME),
        out("sy_toe", "Sy_toe", "Section modulus about y, at the horizontal leg's tip", VOLUME),
        out("rx", "rx", "Radius of gyration about x", LENGTH),
        out("ry", "ry", "Radius of gyration about y", LENGTH),
        out("r_min", "r2", "Least radius of gyration", LENGTH, "About the minor principal axis."),
        out("zx", "Zx", "Plastic section modulus about x", VOLUME),
        out("zy", "Zy", "Plastic section modulus about y", VOLUME),
        out("j", "J", "Torsion constant", LENGTH4),
    )
    methods = (
        method(
            "as_drawn",
            "As drawn",
            "Two rectangles meeting at a sharp heel, with principal moments from Ix, Iy and Ixy",
            PLANE_AREAS,
            DG9_OPEN,
            notes=(
                "The heel is at the origin, the vertical leg along y and the horizontal leg "
                "along x. Ixy is ∫x·y dA about the centroid, and the major axis lies "
                "counterclockwise from x by θ = ½·atan2(−2·Ixy, Ix − Iy).",
                "The plastic moduli are about the geometric axes x and y only: about the "
                "principal axes they have no closed form.",
                "J is approximate: (b + d − t)·t³/3, without the fillet (AISC Design Guide 9, "
                "Eq. 3.4).",
            ),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        refuse(
            ctx["thickness"] >= min(ctx["leg_x"], ctx["leg_y"]),
            "The thickness (t) must be less than each leg (b and d).",
        )
        ctx.calc("A", "t*(b + d - t)", label="Area", dimension=AREA, output="area")
        ctx.calc(
            "xbar",
            "t*(d*t + b**2 - t**2)/(2*A)",
            label="Centroid along x",
            dimension=LENGTH,
            output="xbar",
        )
        ctx.calc(
            "ybar",
            "t*(b*t + d**2 - t**2)/(2*A)",
            label="Centroid along y",
            dimension=LENGTH,
            output="ybar",
        )
        ctx.calc(
            "Ix",
            "t*d**3/12 + t*d*(d/2 - ybar)**2 + (b - t)*t**3/12 + (b - t)*t*(t/2 - ybar)**2",
            label="Second moment about x",
            dimension=LENGTH4,
            output="ix",
        )
        ctx.calc(
            "Iy",
            "d*t**3/12 + d*t*(t/2 - xbar)**2 + t*(b - t)**3/12 + t*(b - t)*((b + t)/2 - xbar)**2",
            label="Second moment about y",
            dimension=LENGTH4,
            output="iy",
        )
        ctx.calc(
            "Ixy",
            "t*d*(t/2 - xbar)*(d/2 - ybar) + (b - t)*t*((b + t)/2 - xbar)*(t/2 - ybar)",
            label="Product of inertia",
            dimension=LENGTH4,
            output="ixy",
        )
        ctx.calc(
            "Rc", "sqrt(((Ix - Iy)/2)**2 + Ixy**2)", label="Mohr's circle radius", dimension=LENGTH4
        )
        ctx.calc(
            "I1", "(Ix + Iy)/2 + Rc", label="Major principal moment", dimension=LENGTH4, output="i1"
        )
        ctx.calc(
            "I2", "(Ix + Iy)/2 - Rc", label="Minor principal moment", dimension=LENGTH4, output="i2"
        )
        ctx.calc(
            "theta",
            "atan2d(-2*Ixy, Ix - Iy)/2",
            label="Major axis angle",
            dimension=ANGLE,
            output="theta",
        )
        ctx.calc(
            "Sx_top",
            "Ix/(d - ybar)",
            label="Section modulus about x, top",
            dimension=VOLUME,
            output="sx_top",
        )
        ctx.calc(
            "Sx_bottom",
            "Ix/ybar",
            label="Section modulus about x, bottom",
            dimension=VOLUME,
            output="sx_bottom",
        )
        ctx.calc(
            "Sy_heel",
            "Iy/xbar",
            label="Section modulus about y, heel",
            dimension=VOLUME,
            output="sy_heel",
        )
        ctx.calc(
            "Sy_toe",
            "Iy/(b - xbar)",
            label="Section modulus about y, toe",
            dimension=VOLUME,
            output="sy_toe",
        )
        ctx.calc(
            "rx", "sqrt(Ix/A)", label="Radius of gyration about x", dimension=LENGTH, output="rx"
        )
        ctx.calc(
            "ry", "sqrt(Iy/A)", label="Radius of gyration about y", dimension=LENGTH, output="ry"
        )
        ctx.calc(
            "r2", "sqrt(I2/A)", label="Least radius of gyration", dimension=LENGTH, output="r_min"
        )
        area, t = ctx.value("A"), ctx["thickness"]
        # About x the axis is a height (yp), within the horizontal leg b or beyond it.
        for axis, about, leg, other, key in (
            ("y", "x", "b", "d", "leg_x"),
            ("x", "y", "d", "b", "leg_y"),
        ):
            within, z_within, beyond, z_beyond = _angle_plastic(leg, other, axis)
            inside = area / 2 <= ctx[key] * t
            ctx.calc(
                f"{axis}p",
                within if inside else beyond,
                label="Plastic neutral axis" + (", in its leg" if inside else ", in the other leg"),
                dimension=LENGTH,
            )
            ctx.calc(
                f"Z{about}",
                z_within if inside else z_beyond,
                label=f"Plastic modulus about {about}",
                dimension=VOLUME,
                output=f"z{about}",
            )
        ctx.calc("J", "(b + d - t)*t**3/3", label="Torsion constant", dimension=LENGTH4, output="j")
