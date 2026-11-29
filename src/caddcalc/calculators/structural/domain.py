"""The Structural members domain: members' properties from their dimensions (ADR-0026 §1)."""

from __future__ import annotations

from caddcalc.core import N_, Domain

DOMAIN = Domain(
    id="structural",
    name=N_("Structural members"),
    summary=N_(
        "Section properties of stock shapes from their drawn dimensions: area, centroid, "
        "second moments, section moduli, radii of gyration, plastic moduli and torsion "
        "constant."
    ),
)
