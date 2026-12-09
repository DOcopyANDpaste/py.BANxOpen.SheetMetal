"""BANxOpen SheetMetal: what a BA Bead is in NX, for any tool or custom feature that recognises or reads one.

The BA Bead custom feature's identity (class, attribute schema, the name of the native Bead it owns), its stamp, the
traceback from a curve to its bead, and the beads on a body. Building one is the Bead tool's (`banxopen.bead`).

Light on purpose: it imports NXOpen, Foundation and the pure API only, no services or configuration, so a custom
feature's core library can use it in the interpreter NX starts for it.
"""

from __future__ import annotations

from banxopen.sheetmetal.nx_adapters.bead_feature_class import (
    BEAD_CF_CLASS,
    BEAD_SCHEMA,
    DIE_RADIUS,
    FLIPPED,
    HEIGHT,
    INTERNAL_BEAD_NAME,
    RADIUS,
    SECTION,
    bead_curves,
    bead_section,
    internal_bead,
    is_bead_feature,
    section_curves,
)
from banxopen.sheetmetal.nx_adapters.units import expression_in_inches
from banxopen.sheetmetal.nx_adapters.beads import (
    BeadAttributes,
    BeadTraceback,
    NxBeadInventory,
    Traceback,
    feature_label,
    read_bead_geometry,
)

__all__ = [
    "BEAD_CF_CLASS",
    "BEAD_SCHEMA",
    "DIE_RADIUS",
    "FLIPPED",
    "HEIGHT",
    "INTERNAL_BEAD_NAME",
    "RADIUS",
    "SECTION",
    "BeadAttributes",
    "BeadTraceback",
    "NxBeadInventory",
    "Traceback",
    "bead_curves",
    "bead_section",
    "expression_in_inches",
    "feature_label",
    "internal_bead",
    "is_bead_feature",
    "read_bead_geometry",
    "section_curves",
]
