"""Every formula step's binary64 value against a 50-digit reference (``reference_math``).

Each step is re-evaluated from the exact values of the floats it was computed from, so a
failure is the step's own rounding, not its inputs'. It runs every method of every
built-in calculator on its defaults and on a seeded sweep of other valid inputs.
"""

from __future__ import annotations

import math
import random
from collections.abc import Iterator
from decimal import Decimal

import pytest

from caddcalc.calculators import default_registry
from caddcalc.core.calculator import Calculator, Result
from caddcalc.core.errors import CaddCalcError
from caddcalc.core.expr import FUNCTIONS, evaluate, tan_is_undefined
from caddcalc.core.steps import Step
from tests.helpers import required_inputs
from tests.reference_math import FUNCTIONS as REFERENCE_FUNCTIONS
from tests.reference_math import reference

BUILTINS = list(default_registry(load_plugins=False))
SAMPLES = 40
SEED = 20261121

RELATIVE = Decimal("1e-12")
"""The most a step may lose relative to its exact value: about 4,500 units in the last place."""
ABSOLUTE = Decimal("1e-12")
"""In base units (mm, degrees), for a value whose exact size is near zero."""


def _swept(calc: Calculator, method: str, rng: random.Random) -> Iterator[Result]:
    """Yield the method's run on its defaults, then on valid inputs drawn around them."""
    base = calc.run(required_inputs(calc, method), method=method)
    yield base
    params = {p.key: p for p in calc.params_for(method)}
    for _ in range(SAMPLES):
        inputs: dict[str, float] = {}
        for key, value in base.inputs.items():
            param = params.get(key)
            if param is not None and param.allowed:
                inputs[key] = rng.choice(param.allowed)[0]
                continue
            low = param.minimum if param is not None and param.minimum is not None else None
            high = param.maximum if param is not None and param.maximum is not None else None
            if low is not None and high is not None:
                inputs[key] = rng.uniform(low, high)
            elif value == 0:
                inputs[key] = rng.uniform(0.0, 10.0)
            else:
                inputs[key] = value * math.exp(rng.uniform(-2.0, 2.0))
        try:
            yield calc.run(inputs, method=method)
        except CaddCalcError:
            continue  # an input combination the method refuses, as the user would see it


def _checked(step: Step) -> bool:
    """Whether the step is a formula of the calculator's own symbols, in base units."""
    return (
        step.expression is not None and step.substitution is None and step.expression_unit is None
    )


def _misses(result: Result) -> Iterator[str]:
    floats = {name: value for name, (value, _dimension) in result.symbols.items()}
    floats |= dict(result.inputs)
    for step in result.steps:
        if not _checked(step):
            continue
        assert step.expression is not None
        exact = reference(step.expression, floats)
        error = abs(Decimal(step.value) - exact)
        if error > max(RELATIVE * abs(exact), ABSOLUTE):
            yield (
                f"{result.calculator_id}/{result.method} {step.symbol} = {step.expression}: "
                f"{step.value!r} against {exact:.20g} (error {error:.3g})"
            )


PI_50 = Decimal("3.1415926535897932384626433832795028841971693993751")


@pytest.mark.parametrize(
    ("expression", "symbols", "exact"),
    [
        ("pi", {}, PI_50),
        ("sind(x)", {"x": 30.0}, Decimal("0.5")),
        ("sind(x)", {"x": 390.0}, Decimal("0.5")),
        ("sind(x)", {"x": -150.0}, Decimal("-0.5")),
        ("cosd(x)", {"x": 60.0}, Decimal("0.5")),
        ("cosd(x)", {"x": 240.0}, Decimal("-0.5")),
        ("tand(x)", {"x": 45.0}, Decimal(1)),
        ("tand(x)", {"x": 135.0}, Decimal(-1)),
        ("atand(x)", {"x": 1.0}, Decimal(45)),
        ("atand(x) + atand(y)", {"x": 4.0, "y": 0.25}, Decimal(90)),
        ("2*atand(y) - atand(x)", {"x": -0.75, "y": 3.0}, Decimal(180)),
        ("asind(x)", {"x": 0.5}, Decimal(30)),
        ("acosd(x)", {"x": 0.5}, Decimal(60)),
        ("acosd(x)", {"x": -1.0}, Decimal(180)),
        ("atan2d(y, x)", {"y": 1.0, "x": -1.0}, Decimal(135)),
        ("atan2d(y, x)", {"y": -1.0, "x": -1.0}, Decimal(-135)),
        ("atan2d(y, x)", {"y": -1.0, "x": 0.0}, Decimal(-90)),
        ("sqrt(x)**2", {"x": 2.0}, Decimal(2)),
        ("x**0.5", {"x": 6.25}, Decimal("2.5")),
    ],
)
def test_the_reference_gives_known_values(
    expression: str, symbols: dict[str, float], exact: Decimal
) -> None:
    """The reference against values known independently: exact angles, and published digits."""
    assert abs(reference(expression, symbols) - exact) <= Decimal("1e-48") * max(abs(exact), 1)


def _arguments(name: str, rng: random.Random) -> list[tuple[float, ...]]:
    """Arguments for one whitelisted function: its special points, then a seeded sweep."""
    angles = [0.0, 30.0, 45.0, 60.0, 90.0, 135.0, 180.0, 270.0, 360.0, -45.0, -180.0, 1e-9, 719.5]
    if name in ("asind", "acosd"):
        values = [-1.0, -0.5, 0.0, 0.5, 1.0, *(rng.uniform(-1.0, 1.0) for _ in range(200))]
        return [(x,) for x in values]
    if name in ("atan2d", "min", "max"):
        pairs = [(1.0, 0.0), (0.0, -1.0), (-1.0, -1.0), (1e-300, 1.0)]
        return [*pairs, *((rng.uniform(-1e3, 1e3), rng.uniform(-1e3, 1e3)) for _ in range(200))]
    if name == "sqrt":
        return [
            (x,) for x in [0.0, 2.0, 1e-300, 1e300, *(rng.uniform(0.0, 1e6) for _ in range(200))]
        ]
    if name == "tand":
        angles = [a for a in angles if a % 180.0 != 90.0]
    if name in ("atand", "abs"):
        return [(x,) for x in [0.0, 1.0, -1e9, 1e-9, *(rng.uniform(-1e4, 1e4) for _ in range(200))]]
    sweep = (rng.uniform(-720.0, 720.0) for _ in range(200))
    return [(x,) for x in [*angles, *sweep] if not (name == "tand" and tan_is_undefined(x))]


def test_the_reference_covers_every_whitelisted_function() -> None:
    assert set(FUNCTIONS) == set(REFERENCE_FUNCTIONS)


@pytest.mark.parametrize("name", sorted(FUNCTIONS))
def test_every_whitelisted_function_is_within_rounding_of_its_exact_value(name: str) -> None:
    """Each function the evaluator offers, whether or not a calculator uses it yet."""
    rng = random.Random(f"{SEED}:{name}")
    misses = []
    for args in _arguments(name, rng):
        symbols = {f"x{i}": value for i, value in enumerate(args)}
        expression = f"{name}({', '.join(symbols)})"
        value = evaluate(expression, symbols)
        exact = reference(expression, symbols)
        if abs(Decimal(value) - exact) > max(RELATIVE * abs(exact), ABSOLUTE):
            misses.append(f"{expression} at {args}: {value!r} against {exact:.20g}")
    assert misses == [], "\n".join(misses[:20])


@pytest.mark.parametrize("calc", BUILTINS, ids=lambda c: c.id)
def test_every_formula_step_is_within_rounding_of_its_exact_value(calc: Calculator) -> None:
    rng = random.Random(f"{SEED}:{calc.id}")
    checked = 0
    misses: list[str] = []
    for method in calc.methods:
        for result in _swept(calc, method.key, rng):
            checked += sum(_checked(step) for step in result.steps)
            misses.extend(_misses(result))
    assert misses == [], "\n".join(misses[:20])
    formulas = [
        s
        for m in calc.methods
        for s in calc.run(required_inputs(calc, m.key), method=m.key).steps
        if s.expression
    ]
    assert checked > 0 or not formulas, f"{calc.id} has formula steps, and none was checked"
