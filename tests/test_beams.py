"""The beam checks (ADR-0026 §3), against statics and the elastic curve integrated numerically.

Each beam's moment diagram comes from equilibrium alone, and its deflection from that
diagram integrated twice, M/(E·I), with the supports' conditions: independently of the
closed forms. That is the independent check ADR-0026's Q1 records for a beam with no
published example. Inputs are made up, in base units (mm, N, MPa).
"""

from __future__ import annotations

from collections.abc import Callable

import pytest

from caddcalc.calculators.structural import (
    CantileverPointLoad,
    CantileverUniformLoad,
    SimpleSpanPointLoad,
    SimpleSpanUniformLoad,
)
from caddcalc.core import InputError

SECTION = {"modulus": 200_000.0, "inertia": 8.0e6, "section_modulus": 1.0e5, "allowable": 250.0}
STEPS = 20_000
CLOSE = 1e-6

Moment = Callable[[float], float]


def _curve(moment: Moment, span: float, *, fixed: bool, ei: float) -> tuple[float, float]:
    """Return the greatest deflection and its place, from the moment diagram integrated twice.

    Curvature is M/(E·I). A cantilever is fixed at x = 0 (no deflection, no slope there); a
    simple span rests at both ends (no deflection at either).
    """
    h = span / STEPS
    xs = [i * h for i in range(STEPS + 1)]
    kappa = [moment(x) / ei for x in xs]
    slope, y = [0.0], [0.0]
    for i in range(STEPS):
        slope.append(slope[-1] + (kappa[i] + kappa[i + 1]) * h / 2)
        y.append(y[-1] + (slope[i] + slope[i + 1]) * h / 2)
    if not fixed:  # rest at both ends: take out the line through the two supports
        y = [yi - y[-1] * x / span for yi, x in zip(y, xs, strict=True)]
    magnitudes = [abs(v) for v in y]
    peak = max(magnitudes)
    return peak, xs[magnitudes.index(peak)]


def _run(calc: object, **inputs: float) -> dict[str, float]:
    return calc.run({**SECTION, **inputs}).outputs  # type: ignore[attr-defined, no-any-return]


EI = SECTION["modulus"] * SECTION["inertia"]


def test_a_cantilever_with_an_end_load_matches_statics_and_its_curve() -> None:
    span, load = 2000.0, 3000.0
    out = _run(CantileverPointLoad(), span=span, load=load)
    assert out["moment"] == pytest.approx(load * span, rel=1e-15)
    assert out["shear"] == load
    delta, place = _curve(lambda x: load * (span - x), span, fixed=True, ei=EI)
    assert out["deflection"] == pytest.approx(delta, rel=CLOSE)
    assert place == span, "the free end"
    assert out["stress"] == pytest.approx(out["moment"] / SECTION["section_modulus"], rel=1e-15)
    assert out["ratio"] == pytest.approx(out["stress"] / SECTION["allowable"], rel=1e-15)


def test_a_cantilever_with_a_uniform_load_matches_statics_and_its_curve() -> None:
    span, w = 2500.0, 4.0
    out = _run(CantileverUniformLoad(), span=span, load=w)
    assert out["shear"] == pytest.approx(w * span, rel=1e-15)
    assert out["moment"] == pytest.approx(w * span * span / 2, rel=1e-15)
    delta, place = _curve(lambda x: w * (span - x) ** 2 / 2, span, fixed=True, ei=EI)
    assert out["deflection"] == pytest.approx(delta, rel=CLOSE)
    assert place == span


@pytest.mark.parametrize("position", [500.0, 1500.0, 2000.0, 3100.0, 3999.0])
def test_a_simple_span_with_a_point_load_matches_statics_and_its_curve(position: float) -> None:
    span, load = 4000.0, 5000.0
    out = _run(SimpleSpanPointLoad(), span=span, load=load, position=position)
    left, right = out["left_reaction"], out["right_reaction"]
    assert left + right == pytest.approx(load, rel=1e-15), "the reactions balance the load"
    assert left * position == pytest.approx(right * (span - position), rel=1e-12), "and its moment"

    def moment(x: float) -> float:
        return left * x - (load * (x - position) if x > position else 0.0)

    peak_moment = max(moment(i * span / STEPS) for i in range(STEPS + 1))
    assert out["moment"] == pytest.approx(peak_moment, rel=1e-4)
    assert out["moment"] == pytest.approx(moment(position), rel=1e-12), "under the load"
    assert out["shear"] == max(left, right)
    delta, place = _curve(moment, span, fixed=False, ei=EI)
    assert out["deflection"] == pytest.approx(delta, rel=CLOSE)
    assert out["deflection_at"] == pytest.approx(place, abs=2 * span / STEPS)


def test_a_point_load_mirrored_across_midspan_mirrors_the_beam() -> None:
    span = 3000.0
    near = _run(SimpleSpanPointLoad(), span=span, load=1000.0, position=700.0)
    far = _run(SimpleSpanPointLoad(), span=span, load=1000.0, position=span - 700.0)
    for key in ("moment", "shear", "stress", "deflection"):
        assert near[key] == pytest.approx(far[key], rel=1e-14), key
    assert near["left_reaction"] == pytest.approx(far["right_reaction"], rel=1e-15)
    assert near["deflection_at"] == pytest.approx(span - far["deflection_at"], rel=1e-12)


def test_a_point_load_at_midspan_is_the_wood_handbooks_case() -> None:
    """P·L/4 and P·L³/(48·E·I): Table 9-1's coefficient k_b = 1/48 for a midspan load."""
    span, load = 3600.0, 2000.0
    out = _run(SimpleSpanPointLoad(), span=span, load=load, position=span / 2)
    assert out["moment"] == pytest.approx(load * span / 4, rel=1e-15)
    assert out["deflection"] == pytest.approx(load * span**3 / (48 * EI), rel=1e-14)
    assert out["deflection_at"] == pytest.approx(span / 2, rel=1e-14)


def test_two_point_loads_superpose_to_the_beams_with_each() -> None:
    """At midspan, a load at a and one at L − a deflect the span as twice one load's.

    By symmetry and superposition, which the elastic curve of the two loads together confirms.
    """
    span, load, a = 4000.0, 1000.0, 1000.0
    one = _run(SimpleSpanPointLoad(), span=span, load=load, position=a)
    both = load  # each reaction, by symmetry

    def moment(x: float) -> float:
        m = both * x
        if x > a:
            m -= load * (x - a)
        if x > span - a:
            m -= load * (x - (span - a))
        return m

    delta, place = _curve(moment, span, fixed=False, ei=EI)
    assert place == pytest.approx(span / 2, abs=span / STEPS)
    # One load's deflection at midspan, from its own elastic curve, doubled.
    left = load * (span - a) / span

    def single(x: float) -> float:
        return left * x - (load * (x - a) if x > a else 0.0)

    h = span / STEPS
    slope, y = [0.0], [0.0]
    for i in range(STEPS):
        k0, k1 = single(i * h) / EI, single((i + 1) * h) / EI
        slope.append(slope[-1] + (k0 + k1) * h / 2)
        y.append(y[-1] + (slope[i] + slope[i + 1]) * h / 2)
    midspan = abs(y[STEPS // 2] - y[-1] / 2)
    assert delta == pytest.approx(2 * midspan, rel=CLOSE)
    assert one["deflection"] >= midspan, "a single load's greatest deflection isn't at midspan"


def test_a_simple_span_with_a_uniform_load_matches_statics_and_its_curve() -> None:
    span, w = 5000.0, 3.0
    out = _run(SimpleSpanUniformLoad(), span=span, load=w)
    assert out["shear"] == pytest.approx(w * span / 2, rel=1e-15)
    assert out["moment"] == pytest.approx(w * span**2 / 8, rel=1e-15)
    delta, place = _curve(lambda x: w * span * x / 2 - w * x * x / 2, span, fixed=False, ei=EI)
    assert out["deflection"] == pytest.approx(delta, rel=CLOSE)
    assert place == pytest.approx(span / 2, abs=span / STEPS)


@pytest.mark.parametrize("key", ["modulus", "allowable"])
def test_a_beam_waits_for_the_users_e_and_allowable(key: str) -> None:
    """Neither has a default: a shipped one would be a value nobody gave (ADR-0026, M2)."""
    for calc in (CantileverPointLoad, CantileverUniformLoad, SimpleSpanUniformLoad):
        assert calc.params[[p.key for p in calc.params].index(key)].default is None
        inputs = {k: v for k, v in SECTION.items() if k != key}
        with pytest.raises(InputError, match="Missing input"):
            calc().run({"span": 2000.0, "load": 1.0, **inputs})


@pytest.mark.parametrize("position", [0.0, 4000.0, 4500.0])
def test_a_load_off_the_span_is_refused(position: float) -> None:
    """At a support by its field's range; at or past the far one by the span."""
    with pytest.raises(InputError, match=r"between the supports|greater than 0"):
        _run(SimpleSpanPointLoad(), span=4000.0, load=1000.0, position=position)


@pytest.mark.parametrize(
    "key", ["span", "load", "modulus", "inertia", "section_modulus", "allowable"]
)
def test_a_beam_refuses_a_value_that_isnt_positive(key: str) -> None:
    inputs = {**SECTION, "span": 2000.0, "load": 1000.0, key: 0.0}
    with pytest.raises(InputError):
        CantileverPointLoad().run(inputs)
