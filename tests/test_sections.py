"""The section calculators (ADR-0026 §2), checked against the drawn shape integrated numerically.

Each shape's width at every height is integrated in thin strips, independently of the
closed forms: area, centroid, second moment, and the plastic modulus about the axis that
halves the area. That is the independent check ADR-0026's Q1 records for an exact formula
with no published example. Inputs are made up; no shape table is used.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import pytest

from caddcalc.calculators.structural import (
    AngleSection,
    ChannelSection,
    IShapeSection,
    RectangleSection,
    RectangularTubeSection,
    RoundSection,
    RoundTubeSection,
)
from caddcalc.core import InputError

STRIPS = 40_000
CLOSE = 2e-4
"""Strips of constant width cut across a step in the width, at a flange's edge, so the
integral is good to about one strip in 40,000; the closed forms are exact."""

Width = Callable[[float], float]


def _integrated(width: Width, extent: float) -> dict[str, float]:
    """Return the area, centroid, second moment and plastic modulus of a shape's strips."""
    step = extent / STRIPS
    ys = [(i + 0.5) * step for i in range(STRIPS)]
    ws = [width(y) * step for y in ys]
    area = math.fsum(ws)
    centroid = math.fsum(y * w for y, w in zip(ys, ws, strict=True)) / area
    second = math.fsum((y - centroid) ** 2 * w for y, w in zip(ys, ws, strict=True))
    running, neutral = 0.0, extent
    for y, w in zip(ys, ws, strict=True):
        if running + w >= area / 2:
            neutral = y - step / 2 + (area / 2 - running) / w * step
            break
        running += w
    plastic = math.fsum(abs(y - neutral) * w for y, w in zip(ys, ws, strict=True))
    return {"area": area, "centroid": centroid, "second": second, "plastic": plastic}


def _close(value: float, expected: float) -> None:
    assert value == pytest.approx(expected, rel=CLOSE), (value, expected)


def _rounded(width: float, height: float, radius: float) -> Width:
    """The width at height y of a rectangle with rounded corners, 0 outside it."""

    def w(y: float) -> float:
        if not 0 <= y <= height:
            return 0.0
        edge = min(y, height - y)
        if edge >= radius:
            return width
        return width - 2 * radius + 2 * math.sqrt(radius**2 - (radius - edge) ** 2)

    return w


def _circle(diameter: float) -> Width:
    return lambda y: 2 * math.sqrt(max(0.0, (diameter / 2) ** 2 - (y - diameter / 2) ** 2))


def test_the_rectangle_and_round_match_their_drawn_shapes() -> None:
    rect = RectangleSection().run({"width": 30.0, "depth": 80.0}).outputs
    about_x = _integrated(lambda _y: 30.0, 80.0)
    about_y = _integrated(lambda _x: 80.0, 30.0)
    _close(rect["area"], about_x["area"])
    _close(rect["ix"], about_x["second"])
    _close(rect["iy"], about_y["second"])
    _close(rect["zx"], about_x["plastic"])
    _close(rect["zy"], about_y["plastic"])
    _close(rect["sx"], rect["ix"] / 40)
    round_ = RoundSection().run({"diameter": 50.0}).outputs
    drawn = _integrated(_circle(50.0), 50.0)
    _close(round_["area"], drawn["area"])
    _close(round_["i"], drawn["second"])
    _close(round_["z"], drawn["plastic"])
    _close(round_["j"], 2 * round_["i"])


def test_the_round_tube_matches_its_drawn_shape() -> None:
    tube = RoundTubeSection().run({"diameter": 60.0, "wall": 4.0}).outputs
    outer, inner = _circle(60.0), _circle(52.0)
    drawn = _integrated(lambda y: outer(y) - inner(y - 4.0), 60.0)
    _close(tube["area"], drawn["area"])
    _close(tube["i"], drawn["second"])
    _close(tube["z"], drawn["plastic"])
    assert tube["j"] == 2 * tube["i"]


@pytest.mark.parametrize("radius", [0.0, 2.0, 6.0, 15.0])
def test_the_rectangular_tube_matches_its_drawn_shape(radius: float) -> None:
    """Inner corners sharp (Ro ≤ t) and rounded (Ro > t), and a corner of half the width."""
    b, h, t = 30.0, 50.0, 4.0
    tube = RectangularTubeSection().run({"width": b, "depth": h, "wall": t, "radius": radius})
    inner_radius = max(radius - t, 0.0)
    outer, inner = _rounded(b, h, radius), _rounded(b - 2 * t, h - 2 * t, inner_radius)
    about_x = _integrated(lambda y: outer(y) - inner(y - t), h)
    outer_y, inner_y = _rounded(h, b, radius), _rounded(h - 2 * t, b - 2 * t, inner_radius)
    about_y = _integrated(lambda x: outer_y(x) - inner_y(x - t), b)
    _close(tube.outputs["area"], about_x["area"])
    _close(tube.outputs["ix"], about_x["second"])
    _close(tube.outputs["iy"], about_y["second"])
    _close(tube.outputs["zx"], about_x["plastic"])
    _close(tube.outputs["zy"], about_y["plastic"])


def test_aisc_design_wall_is_the_drawn_tube_at_093_t_and_ro_2t() -> None:
    hss = RectangularTubeSection().run({"width": 100.0, "depth": 150.0, "wall": 6.0}, "aisc_hss")
    design = 0.93 * 6.0
    drawn = RectangularTubeSection().run(
        {"width": 100.0, "depth": 150.0, "wall": design, "radius": 2 * design}, "as_drawn"
    )
    for key, value in drawn.outputs.items():
        assert hss.outputs[key] == pytest.approx(value, rel=1e-15), key
    assert [s.symbol for s in hss.steps[:2]] == ["td", "R"], "the convention is shown as steps"


def test_the_tube_j_is_bredt_batho_on_the_midline() -> None:
    """A thin square tube with sharp corners: Am = (b − t)² and pm = 4·(b − t) in 4·Am²·t/pm."""
    tube = RectangularTubeSection().run(
        {"width": 100.0, "depth": 100.0, "wall": 2.0, "radius": 0.0}
    )
    mid = 98.0
    assert tube.outputs["j"] == pytest.approx(4 * mid**4 * 2.0 / (4 * mid), rel=1e-14)


def test_the_channel_matches_its_drawn_shape() -> None:
    d, bf, tf, tw = 150.0, 60.0, 9.0, 6.0
    channel = (
        ChannelSection().run({"depth": d, "flange_width": bf, "flange": tf, "web": tw}).outputs
    )
    about_x = _integrated(lambda y: bf if y < tf or y > d - tf else tw, d)
    about_y = _integrated(lambda x: d if x < tw else 2 * tf, bf)
    _close(channel["area"], about_x["area"])
    _close(channel["xbar"], about_y["centroid"])
    _close(channel["ix"], about_x["second"])
    _close(channel["iy"], about_y["second"])
    _close(channel["zx"], about_x["plastic"])
    _close(channel["zy"], about_y["plastic"])
    _close(channel["sy_back"], channel["iy"] / channel["xbar"])


def test_a_channels_j_takes_its_elements_on_their_centrelines() -> None:
    """Σ b·t³/3 with each flange bf − tw/2 long, as the angle's legs are on theirs.

    So the web's overlap with a flange isn't counted twice. The I-shape's flanges are bf
    on their centreline, with the web in the middle.
    """
    d, bf, tf, tw = 150.0, 60.0, 9.0, 6.0
    channel = ChannelSection().run({"depth": d, "flange_width": bf, "flange": tf, "web": tw})
    expected = (2 * (bf - tw / 2) * tf**3 + (d - tf) * tw**3) / 3
    assert channel.outputs["j"] == pytest.approx(expected, rel=1e-15)
    shape = IShapeSection().run({"depth": d, "flange_width": bf, "flange": tf, "web": tw})
    assert shape.outputs["j"] == pytest.approx((2 * bf * tf**3 + (d - tf) * tw**3) / 3, rel=1e-15)
    angle = AngleSection().run({"leg_x": bf, "leg_y": d, "thickness": tf})
    centrelines = (bf - tf / 2) + (d - tf / 2)
    assert angle.outputs["j"] == pytest.approx(centrelines * tf**3 / 3, rel=1e-15)


def test_a_channels_plastic_axis_may_lie_in_its_web() -> None:
    """A thick web holds more than half the area, so the axis about y is inside it."""
    d, bf, tf, tw = 100.0, 40.0, 5.0, 30.0
    channel = ChannelSection().run({"depth": d, "flange_width": bf, "flange": tf, "web": tw})
    assert channel.outputs["area"] / 2 <= d * tw
    assert channel.symbols["xp"][0] < tw
    about_y = _integrated(lambda x: d if x < tw else 2 * tf, bf)
    _close(channel.outputs["zy"], about_y["plastic"])


def test_the_i_shape_matches_its_drawn_shape() -> None:
    d, bf, tf, tw = 200.0, 100.0, 10.0, 6.0
    shape = IShapeSection().run({"depth": d, "flange_width": bf, "flange": tf, "web": tw}).outputs
    about_x = _integrated(lambda y: bf if y < tf or y > d - tf else tw, d)
    half_web = tw / 2
    about_y = _integrated(
        lambda x: 2 * tf + (d - 2 * tf if abs(x - bf / 2) < half_web else 0.0), bf
    )
    for key, drawn, part in (
        ("area", about_x, "area"),
        ("ix", about_x, "second"),
        ("iy", about_y, "second"),
        ("zx", about_x, "plastic"),
        ("zy", about_y, "plastic"),
    ):
        _close(shape[key], drawn[part])


@pytest.mark.parametrize(("b", "d"), [(80.0, 120.0), (100.0, 100.0), (150.0, 60.0), (60.0, 10.0)])
def test_the_angle_matches_its_drawn_shape(b: float, d: float) -> None:
    t = 8.0
    angle = AngleSection().run({"leg_x": b, "leg_y": d, "thickness": t})
    out = angle.outputs
    about_x = _integrated(lambda y: b if y < t else t, d)
    about_y = _integrated(lambda x: d if x < t else t, b)
    _close(out["area"], about_x["area"])
    _close(out["ybar"], about_x["centroid"])
    _close(out["xbar"], about_y["centroid"])
    _close(out["ix"], about_x["second"])
    _close(out["iy"], about_y["second"])
    _close(out["zx"], about_x["plastic"])
    _close(out["zy"], about_y["plastic"])
    # Ixy: each strip at height y runs from x = 0 to its width w(y).
    step = d / STRIPS
    xbar, ybar = out["xbar"], out["ybar"]
    product = 0.0
    for i in range(STRIPS):
        y = (i + 0.5) * step
        w = b if y < t else t
        product += (y - ybar) * (w**2 / 2 - xbar * w) * step
    _close(out["ixy"], product)


def test_an_angles_principal_moments_are_its_extremes() -> None:
    """I1 and I2 are the greatest and least second moments over every axis, at θ and θ + 90°."""
    out = AngleSection().run({"leg_x": 75.0, "leg_y": 125.0, "thickness": 10.0}).outputs
    ix, iy, ixy = out["ix"], out["iy"], out["ixy"]

    def about(degrees: float) -> float:
        a = math.radians(degrees)
        return ix * math.cos(a) ** 2 + iy * math.sin(a) ** 2 - 2 * ixy * math.sin(a) * math.cos(a)

    moments = [about(a / 10) for a in range(-900, 900)]  # every 0.1°: within 1e-5 of the extremes
    assert out["i1"] == pytest.approx(max(moments), rel=1e-5)
    assert out["i2"] == pytest.approx(min(moments), rel=1e-5)
    assert min(moments) >= out["i2"] and max(moments) <= out["i1"]
    assert about(out["theta"]) == pytest.approx(out["i1"], rel=1e-12)
    assert out["i1"] + out["i2"] == pytest.approx(ix + iy, rel=1e-15)


def test_an_equal_angles_major_axis_is_at_45_degrees() -> None:
    out = AngleSection().run({"leg_x": 100.0, "leg_y": 100.0, "thickness": 10.0}).outputs
    assert out["theta"] == pytest.approx(45.0, abs=1e-12)
    assert out["ixy"] < 0


def test_the_rectangles_j_is_saint_venants() -> None:
    """A square's J is 0.1406 a⁴, and a long thin strip's tends to b·t³/3.

    0.1406 is Timoshenko and Goodier's tabulated coefficient for a square, to its places.
    """
    square = RectangleSection().run({"width": 10.0, "depth": 10.0}).outputs["j"]
    assert square / 10.0**4 == pytest.approx(0.1406, abs=5e-5)
    strip = RectangleSection().run({"width": 1.0, "depth": 1000.0}).outputs["j"]
    assert strip == pytest.approx(1000.0 / 3, rel=1e-3)
    assert RectangleSection().run({"width": 7.0, "depth": 3.0}).outputs["j"] == pytest.approx(
        RectangleSection().run({"width": 3.0, "depth": 7.0}).outputs["j"], rel=1e-15
    )


@pytest.mark.parametrize(
    ("calc", "inputs", "method"),
    [
        (RoundTubeSection(), {"diameter": 50.0, "wall": 25.0}, "as_drawn"),
        (
            RectangularTubeSection(),
            {"width": 40.0, "depth": 80.0, "wall": 20.0, "radius": 0.0},
            "as_drawn",
        ),
        (
            RectangularTubeSection(),
            {"width": 40.0, "depth": 80.0, "wall": 2.0, "radius": 21.0},
            "as_drawn",
        ),
        (RectangularTubeSection(), {"width": 10.0, "depth": 80.0, "wall": 6.0}, "aisc_hss"),
        (
            ChannelSection(),
            {"depth": 20.0, "flange_width": 50.0, "flange": 10.0, "web": 5.0},
            "as_drawn",
        ),
        (
            ChannelSection(),
            {"depth": 100.0, "flange_width": 5.0, "flange": 10.0, "web": 5.0},
            "as_drawn",
        ),
        (
            IShapeSection(),
            {"depth": 100.0, "flange_width": 5.0, "flange": 10.0, "web": 6.0},
            "as_drawn",
        ),
        (AngleSection(), {"leg_x": 50.0, "leg_y": 10.0, "thickness": 10.0}, "as_drawn"),
    ],
)
def test_dimensions_that_draw_no_such_shape_are_refused(
    calc: object, inputs: dict[str, float], method: str
) -> None:
    with pytest.raises(InputError):
        calc.run(inputs, method)  # type: ignore[attr-defined]
