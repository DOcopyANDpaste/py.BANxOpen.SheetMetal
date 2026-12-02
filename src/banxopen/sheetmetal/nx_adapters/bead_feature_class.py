"""What a BA Bead is in NX: a custom feature of class `BEAD_CF_CLASS` that owns one native sheet metal Bead as a
construction feature (proven by the spike on NX 2606). This module only identifies and reads one; the core callbacks
and the create/edit service are in `bead_custom_feature`. It imports neither `beads` nor `features`, so both can use
it."""

# NX 2412's Python stubs declare instance methods without `self` and type enum members as int; these rules would only
# report those stub defects here.
# pyright: reportAttributeAccessIssue=false, reportArgumentType=false, reportReturnType=false

from __future__ import annotations

import logging
from typing import Final

import NXOpen
import NXOpen.Features

from banxopen.foundation import CustomAttributeSpec, CustomFeatureSchema
from banxopen.foundation.nx import find_construction_feature, nx_error_detail

_log = logging.getLogger(__name__)

BEAD_CF_CLASS: Final = "BANxOpen.CustomFeature.Bead"
"""`FeatureClass` in the UI repo's application/CustomFeatureConfiguration.xml."""
INTERNAL_BEAD_NAME: Final = "BANxOpenBead"
"""The construction Bead's feature name: how the custom feature finds it again."""

SECTION: Final = "section"
HEIGHT: Final = "height"
RADIUS: Final = "radius"
DIE_RADIUS: Final = "die_radius"
FLIPPED: Final = "flipped"

BEAD_SCHEMA: Final = CustomFeatureSchema(
    BEAD_CF_CLASS,
    (
        CustomAttributeSpec.tag(SECTION),
        CustomAttributeSpec.expression(HEIGHT),
        CustomAttributeSpec.expression(RADIUS),
        CustomAttributeSpec.expression(DIE_RADIUS),
        CustomAttributeSpec.logical(FLIPPED),
    ),
)
"""What the update callbacks need. The expressions' formulas name the SPEC's shared `Bead_<SPEC>_*` expressions. The
SPEC itself is the feature's user-attribute stamp (`BeadAttributes`), as before."""


def is_bead_feature(feature: NXOpen.Features.Feature) -> bool:
    """A BA Bead custom feature. One place, so the traceback, the inventory and the selection agree on what a bead
    is."""
    if not isinstance(feature, NXOpen.Features.CustomFeature):
        return False
    try:
        return feature.FeatureData.ClassName == BEAD_CF_CLASS
    except NXOpen.NXException as ex:
        _log.warning(
            "Could not read the class of custom feature %s: %s", feature.JournalIdentifier, nx_error_detail(ex)
        )
        return False


def internal_bead(feature: NXOpen.Features.CustomFeature) -> NXOpen.Features.Feature | None:
    """The native Bead the custom feature owns, None before its first update."""
    return find_construction_feature(feature, INTERNAL_BEAD_NAME)


def bead_section(feature: NXOpen.Features.CustomFeature) -> NXOpen.Section:
    """The custom feature's own Section (its input curves)."""
    return feature.FeatureData.CustomTagAttributeByName(SECTION).Value


def section_curves(section: NXOpen.Section) -> list[NXOpen.NXObject]:
    """The curves the section was built from, not GetOutputCurves (copies the section makes): the traceback compares
    them with the curves a user picks. Edges are refused. Empty when the section cannot be read (logged)."""
    curves: list[NXOpen.NXObject] = []
    seen: set[str] = set()
    try:
        for data in section.GetSectionData():
            for element in data.GetSectionElementsData():
                parent = element.GetSectionElementData1()[0]  # (parent, start_connector, ...)
                if parent is None or str(parent.Tag) in seen:
                    continue
                seen.add(str(parent.Tag))
                if isinstance(parent, NXOpen.Curve):
                    curves.append(parent)
    except NXOpen.NXException as ex:
        _log.warning("Could not read the curves of section '%s': %s", section.JournalIdentifier, nx_error_detail(ex))
        return []
    return curves
