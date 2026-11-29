"""Test helpers: run calculators in inches, as the legacy spreadsheets did."""

from __future__ import annotations

from caddcalc.core import Calculator, Dimension
from caddcalc.core.units import from_base, to_base

EXAMPLE_INPUTS = {"modulus": (29000.0, "ksi"), "allowable": (24.0, "ksi")}
"""A value for each built-in input that has no default, by key, in the unit its picker starts
in: a beam's E and allowable, which a run waits for the user's own of (ADR-0026,
amendments). Made up, for the tests that run every calculator."""


def required_inputs(calc: Calculator, method: str | None = None) -> dict[str, float]:
    """Return the inputs ``calc`` needs beyond its defaults to run ``method``, in base units."""
    params = calc.params_for(calc.get_method(method).key)
    needed = [p for p in params if p.default is None]
    unknown = [p.key for p in needed if p.key not in EXAMPLE_INPUTS]
    assert not unknown, f"{calc.id}: give EXAMPLE_INPUTS a value for {unknown}"
    return {p.key: to_base(*EXAMPLE_INPUTS[p.key]) for p in needed}


def run_inches(calc: Calculator, method: str | None = None, **inputs: float) -> dict[str, float]:
    """Run with lengths in inches and angles in degrees. Returns outputs the same way."""
    base: dict[str, float] = {}
    for key, value in inputs.items():
        p = next(p for p in calc.params if p.key == key)
        base[key] = to_base(value, "in") if p.dimension is Dimension.LENGTH else value
    result = calc.run(base, method=method)
    return {
        o.key: from_base(result.outputs[o.key], "in")
        if o.dimension is Dimension.LENGTH
        else result.outputs[o.key]
        for o in calc.outputs
    }
