"""Structural members calculators: section properties from drawn dimensions (ADR-0026)."""

from caddcalc.calculators.structural.beams import (
    CantileverPointLoad,
    CantileverUniformLoad,
    SimpleSpanPointLoad,
    SimpleSpanUniformLoad,
)
from caddcalc.calculators.structural.domain import DOMAIN
from caddcalc.calculators.structural.sections import (
    AngleSection,
    ChannelSection,
    IShapeSection,
    RectangleSection,
    RectangularTubeSection,
    RoundSection,
    RoundTubeSection,
)

CALCULATORS = (
    RectangleSection,
    RoundSection,
    RectangularTubeSection,
    RoundTubeSection,
    ChannelSection,
    AngleSection,
    IShapeSection,
    CantileverPointLoad,
    CantileverUniformLoad,
    SimpleSpanPointLoad,
    SimpleSpanUniformLoad,
)

__all__ = [
    "CALCULATORS",
    "DOMAIN",
    "AngleSection",
    "CantileverPointLoad",
    "CantileverUniformLoad",
    "ChannelSection",
    "IShapeSection",
    "RectangleSection",
    "RectangularTubeSection",
    "RoundSection",
    "RoundTubeSection",
    "SimpleSpanPointLoad",
    "SimpleSpanUniformLoad",
]
