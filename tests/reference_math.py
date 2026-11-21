"""A reference evaluator for calculator formulas, to 50 significant digits.

It reads the same formula text as ``core.expr`` (its parser and whitelist), and evaluates
it in ``decimal`` arithmetic from the exact values of the floats a step was computed
from. So it measures what the app's binary64 evaluation lost, independently of it: no
float operation and no ``math`` function is used here. The elementary functions are
their Taylor series after argument reduction.

It can't find a wrong formula, since it evaluates the formula as written; the published
examples and the legacy golden values do that.
"""

from __future__ import annotations

import ast
from collections.abc import Callable, Mapping
from decimal import Context, Decimal, localcontext

from caddcalc.core.expr import parse

DIGITS = 50
_WORK = Context(prec=DIGITS + 10)


def _series(terms: Callable[[int, Decimal], Decimal], first: Decimal) -> Decimal:
    """Sum a series from ``first``, each term made from the last, until it stops changing."""
    total, term, n = first, first, 1
    while True:
        term = terms(n, term)
        if total + term == total:
            return total
        total += term
        n += 1


def _atan_small(x: Decimal) -> Decimal:
    """Arctangent of ``|x| <= 1/4`` by its series."""
    x2 = x * x
    total, power, n = x, x, 1
    while True:
        power = -power * x2
        term = power / (2 * n + 1)
        if total + term == total:
            return total
        total += term
        n += 1


def _pi() -> Decimal:
    """π by Machin's formula, 16 atan(1/5) − 4 atan(1/239)."""
    return 16 * _atan_small(Decimal(1) / 5) - 4 * _atan_small(Decimal(1) / 239)


def _atan(x: Decimal) -> Decimal:
    """Arctangent, by halving the angle until the series converges fast."""
    if x < 0:
        return -_atan(-x)
    halvings = 0
    while x > Decimal("0.25"):
        x = x / (1 + (1 + x * x).sqrt())
        halvings += 1
    return _atan_small(x) * (2**halvings)


def _sin_cos(degrees: Decimal) -> tuple[Decimal, Decimal]:
    """Sine and cosine of an angle in degrees, reduced exactly to a quarter turn first."""
    turn = degrees % 360  # exact: the input is the exact value of a float
    if turn < 0:
        turn += 360
    quadrant = int(turn // 90)
    x = (turn - 90 * quadrant) * _pi() / 180
    sin = _series(lambda n, t: -t * x * x / ((2 * n) * (2 * n + 1)), x)
    cos = _series(lambda n, t: -t * x * x / ((2 * n - 1) * (2 * n)), Decimal(1))
    return [(sin, cos), (cos, -sin), (-sin, -cos), (-cos, sin)][quadrant]


def _degrees(radians: Decimal) -> Decimal:
    return radians * 180 / _pi()


def _asind(x: Decimal) -> Decimal:
    if abs(x) > 1:
        raise ValueError("asin of a value outside [-1, 1]")
    if abs(x) == 1:
        return 90 * x
    return _degrees(_atan(x / (1 - x * x).sqrt()))


def _atan2d(y: Decimal, x: Decimal) -> Decimal:
    if x > 0:
        return _degrees(_atan(y / x))
    if x == 0:
        return 90 * (1 if y > 0 else -1 if y < 0 else 0)
    angle = _degrees(_atan(y / x))
    return angle + 180 if y >= 0 else angle - 180


def _tand(x: Decimal) -> Decimal:
    sin, cos = _sin_cos(x)
    return sin / cos


FUNCTIONS: dict[str, Callable[..., Decimal]] = {
    "sqrt": lambda x: x.sqrt(),
    "abs": abs,
    "min": min,
    "max": max,
    "sind": lambda x: _sin_cos(x)[0],
    "cosd": lambda x: _sin_cos(x)[1],
    "tand": _tand,
    "asind": _asind,
    "acosd": lambda x: 90 - _asind(x),
    "atand": lambda x: _degrees(_atan(x)),
    "atan2d": _atan2d,
}


def reference(expression: str, symbols: Mapping[str, float]) -> Decimal:
    """Return ``expression``'s value from the exact values of ``symbols``, to 50 digits."""
    exact = {name: Decimal(value) for name, value in symbols.items()}
    with localcontext(_WORK):
        value = _eval(parse(expression), exact)
    with localcontext(Context(prec=DIGITS)):
        return +value


def _eval(node: ast.expr, symbols: Mapping[str, Decimal]) -> Decimal:
    if isinstance(node, ast.Constant):
        return Decimal(str(node.value))  # a literal as written, as the formula's author meant it
    if isinstance(node, ast.Name):
        return _pi() if node.id == "pi" else symbols[node.id]
    if isinstance(node, ast.BinOp):
        left, right = _eval(node.left, symbols), _eval(node.right, symbols)
        match node.op:
            case ast.Add():
                return left + right
            case ast.Sub():
                return left - right
            case ast.Mult():
                return left * right
            case ast.Div():
                return left / right
            case ast.Pow():
                return left**right
    if isinstance(node, ast.UnaryOp):
        operand = _eval(node.operand, symbols)
        return -operand if isinstance(node.op, ast.USub) else operand
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return FUNCTIONS[node.func.id](*(_eval(arg, symbols) for arg in node.args))
    raise TypeError(f"unsupported node {ast.dump(node)}")
