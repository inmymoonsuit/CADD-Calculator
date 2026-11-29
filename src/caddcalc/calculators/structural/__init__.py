"""Structural members calculators: section properties from drawn dimensions (ADR-0026)."""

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
)

__all__ = [
    "CALCULATORS",
    "DOMAIN",
    "AngleSection",
    "ChannelSection",
    "IShapeSection",
    "RectangleSection",
    "RectangularTubeSection",
    "RoundSection",
    "RoundTubeSection",
]
