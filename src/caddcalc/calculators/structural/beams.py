"""Beam checks: a cantilever and a simple span, under a point and a uniform load (ADR-0026 §3).

Euler-Bernoulli small deflection, ignoring shear deformation, with bending about a
principal axis of a prismatic beam. The section (I and S), E and the allowable stress are
inputs: the stress ratio is σ over the allowable, a number, never a verdict.
"""

from __future__ import annotations

from typing import override

from caddcalc.calculators.structural.common import (
    BEAM_FORMULAS,
    BEAM_NOTES,
    FLEXURE,
    LENGTH,
    LENGTH4,
    NASA_BEAMS,
    SKYCIV_UNIFORM,
    VOLUME,
    WOOD_HANDBOOK_BEAMS,
    check_scale,
    dimension,
    method,
    out,
    refuse,
)
from caddcalc.calculators.structural.domain import DOMAIN
from caddcalc.core import (
    N_,
    Calculator,
    Context,
    Dimension,
    Method,
    Output,
    Param,
    Verification,
)

FORCE, MOMENT, FORCE_PER_LENGTH = Dimension.FORCE, Dimension.MOMENT, Dimension.FORCE_PER_LENGTH
STRESS, RATIO = Dimension.STRESS, Dimension.RATIO


def _positive(key: str, symbol: str, label: str, dim: Dimension, default: str, help: str) -> Param:
    return Param(
        key, symbol, label, dim, default=default, minimum=0.0, min_inclusive=False, help=help
    )


def _yours(key: str, symbol: str, label: str, help: str) -> Param:
    """A material or code value with no default: the run waits for the user's own.

    A shipped E or allowable would be a value nobody gave, and the ratio would compare
    against it (ADR-0026, amendments; ADR-0014's on allowables).
    """
    return Param(
        key, symbol, label, STRESS, unit="ksi", minimum=0.0, min_inclusive=False, help=help
    )


SPAN = dimension(
    "span", "L", "Span", "60 in", "The beam's length between supports, or its overhang."
)
POINT_LOAD = _positive("load", "P", "Point load", FORCE, "500 lbf", "The concentrated load.")
UNIFORM_LOAD = _positive(
    "load", "w", "Uniform load", FORCE_PER_LENGTH, "10 lbf/in", "The load along the whole span."
)
SECTION = (
    _yours(
        "modulus",
        "E",
        "Elastic modulus",
        "The material's modulus of elasticity, from a source you cite. It has no default.",
    ),
    _positive(
        "inertia",
        "I",
        "Second moment of area",
        LENGTH4,
        "10 in⁴",
        "About the bending axis, which must be a principal axis.",
    ),
    _positive(
        "section_modulus",
        "S",
        "Section modulus",
        VOLUME,
        "3 in³",
        "At the face whose stress you want: the smaller S gives the greatest stress. For an "
        "unsymmetric section, run each face's.",
    ),
    _yours(
        "allowable",
        "Fa",
        "Allowable stress",
        "The allowable or yield stress your code or source gives, which the ratio compares. "
        "It has no default.",
    ),
)


def _outputs(*extra: Output) -> tuple[Output, ...]:
    return (
        out("moment", "M", "Maximum moment", MOMENT),
        out("shear", "V", "Maximum shear", FORCE),
        out("stress", "sigma", "Bending stress", STRESS, "σ = M/S at the face whose S you gave."),
        out(
            "ratio",
            "ratio",
            "Stress ratio",
            RATIO,
            "σ over the allowable you gave: a number to compare, not a verdict.",
        ),
        out("deflection", "delta", "Maximum deflection", LENGTH),
        *extra,
    )


def _stress(ctx: Context) -> None:
    ctx.calc("sigma", "M/S", label="Bending stress", dimension=STRESS, output="stress")
    ctx.calc("ratio", "sigma/Fa", label="Stress ratio", dimension=RATIO, output="ratio")


class CantileverPointLoad(Calculator):
    """A cantilever with a point load at its free end."""

    id = "structural.cantilever_point_load"
    name = N_("Cantilever, end load")
    domain = DOMAIN.id
    summary = N_("Moment, shear, bending stress and deflection of a cantilever loaded at its end.")
    params = (SPAN, POINT_LOAD, *SECTION)
    outputs = _outputs()
    methods = (
        method(
            "elastic",
            "Elastic, small deflection",
            "M = P·L at the fixed end, V = P, δ = P·L³/(3·E·I) at the free end",
            WOOD_HANDBOOK_BEAMS,
            NASA_BEAMS,
            FLEXURE,
            notes=BEAM_NOTES,
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        ctx.calc(
            "M", "P*L", label="Maximum moment, at the fixed end", dimension=MOMENT, output="moment"
        )
        ctx.calc("V", "P", label="Maximum shear", dimension=FORCE, output="shear")
        _stress(ctx)
        ctx.calc(
            "delta",
            "P*L**3/(3*E*I)",
            label="Deflection at the free end",
            dimension=LENGTH,
            output="deflection",
        )


class CantileverUniformLoad(Calculator):
    """A cantilever with a uniform load along its length."""

    id = "structural.cantilever_uniform_load"
    name = N_("Cantilever, uniform load")
    domain = DOMAIN.id
    summary = N_(
        "Moment, shear, bending stress and deflection of a cantilever under a uniform load, "
        "the usual first model of a post under wind."
    )
    params = (SPAN, UNIFORM_LOAD, *SECTION)
    outputs = _outputs()
    methods = (
        method(
            "elastic",
            "Elastic, small deflection",
            "M = w·L²/2 at the fixed end, V = w·L, δ = w·L⁴/(8·E·I) at the free end",
            WOOD_HANDBOOK_BEAMS,
            NASA_BEAMS,
            FLEXURE,
            notes=BEAM_NOTES,
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        ctx.calc(
            "M",
            "w*L**2/2",
            label="Maximum moment, at the fixed end",
            dimension=MOMENT,
            output="moment",
        )
        ctx.calc(
            "V", "w*L", label="Maximum shear, at the fixed end", dimension=FORCE, output="shear"
        )
        _stress(ctx)
        ctx.calc(
            "delta",
            "w*L**4/(8*E*I)",
            label="Deflection at the free end",
            dimension=LENGTH,
            output="deflection",
        )


class SimpleSpanPointLoad(Calculator):
    """A simply supported span with a point load anywhere along it."""

    id = "structural.simple_span_point_load"
    name = N_("Simple span, point load")
    domain = DOMAIN.id
    summary = N_(
        "Reactions, moment, shear, bending stress and deflection of a simply supported "
        "span with a point load anywhere along it."
    )
    params = (
        SPAN,
        POINT_LOAD,
        dimension("position", "a", "Load position", "30 in", "From the left support to the load."),
        *SECTION,
    )
    outputs = _outputs(
        out("left_reaction", "R1", "Left reaction", FORCE),
        out("right_reaction", "R2", "Right reaction", FORCE),
        out("deflection_at", "xd", "Maximum deflection's place", LENGTH, "From the left support."),
    )
    methods = (
        method(
            "elastic",
            "Elastic, small deflection",
            "M = P·a·b/L under the load; δ = P·b·(L² − b²)^(3/2)/(9·√3·E·I·L), b the shorter part",
            BEAM_FORMULAS,
            WOOD_HANDBOOK_BEAMS,
            FLEXURE,
            notes=(
                *BEAM_NOTES,
                "The greatest deflection is in the longer part of the span, √((L² − b²)/3) "
                "from the support at its end, where b is the shorter part; at midspan it's "
                "P·L³/(48·E·I), the Wood Handbook's coefficient.",
            ),
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        refuse(
            not 0 < ctx["position"] < ctx["span"],
            "The load position (a) must be between the supports: more than 0 and less than "
            "the span (L).",
        )
        ctx.calc("b", "L - a", label="From the load to the right support", dimension=LENGTH)
        ctx.calc("R1", "P*b/L", label="Left reaction", dimension=FORCE, output="left_reaction")
        ctx.calc("R2", "P*a/L", label="Right reaction", dimension=FORCE, output="right_reaction")
        ctx.calc("V", "max(R1, R2)", label="Maximum shear", dimension=FORCE, output="shear")
        ctx.calc(
            "M",
            "P*a*b/L",
            label="Maximum moment, under the load",
            dimension=MOMENT,
            output="moment",
        )
        _stress(ctx)
        ctx.calc("bs", "min(a, b)", label="The shorter part", dimension=LENGTH)
        ctx.calc(
            "delta",
            "P*bs*(L**2 - bs**2)**1.5/(9*sqrt(3)*E*I*L)",
            label="Maximum deflection",
            dimension=LENGTH,
            output="deflection",
        )
        ctx.calc(
            "xs", "sqrt((L**2 - bs**2)/3)", label="From the longer part's support", dimension=LENGTH
        )
        place = "xs" if ctx["position"] >= ctx.value("b") else "L - xs"
        ctx.calc(
            "xd",
            place,
            label="Maximum deflection's place, from the left",
            dimension=LENGTH,
            output="deflection_at",
        )


SIMPLE_UNIFORM_NOTE = (
    "Verified for δ against SkyCiv's worked example, a simply supported span of 10 m under "
    "10 kN/m, E 200 GPa and I 0.0015 m⁴, whose deflection is 4.34 mm. The other outputs are "
    "checked as an unverified beam's are (ADR-0026, Q1)."
)


class SimpleSpanUniformLoad(Calculator):
    """A simply supported span with a uniform load along it."""

    id = "structural.simple_span_uniform_load"
    name = N_("Simple span, uniform load")
    domain = DOMAIN.id
    summary = N_(
        "Moment, shear, bending stress and deflection of a simply supported span under a "
        "uniform load."
    )
    params = (SPAN, UNIFORM_LOAD, *SECTION)
    outputs = _outputs()
    methods = (
        Method(
            "elastic",
            "Elastic, small deflection",
            "M = w·L²/8 at midspan, V = w·L/2, δ = 5·w·L⁴/(384·E·I) at midspan",
            Verification.VERIFIED,
            references=(WOOD_HANDBOOK_BEAMS, NASA_BEAMS, FLEXURE, SKYCIV_UNIFORM),
            notes=BEAM_NOTES,
            scope="for δ",
            verification_note=SIMPLE_UNIFORM_NOTE,
        ),
    )

    @override
    def compute(self, ctx: Context) -> None:
        check_scale(ctx)
        ctx.calc(
            "V", "w*L/2", label="Maximum shear, at the supports", dimension=FORCE, output="shear"
        )
        ctx.calc(
            "M", "w*L**2/8", label="Maximum moment, at midspan", dimension=MOMENT, output="moment"
        )
        _stress(ctx)
        ctx.calc(
            "delta",
            "5*w*L**4/(384*E*I)",
            label="Deflection at midspan",
            dimension=LENGTH,
            output="deflection",
        )
