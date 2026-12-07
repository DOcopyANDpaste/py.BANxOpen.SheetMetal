"""What a BA Bead is in NX: a custom feature of class `BEAD_CF_CLASS` that owns one native sheet metal Bead as a
construction feature (proven by the spike on NX 2606). This module only identifies and reads one: building one is the
Bead tool's (`banxopen.bead.feature`). Public through `banxopen.sheetmetal.nx_beads`."""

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

CURVES: Final = "curves"
HEIGHT: Final = "height"
RADIUS: Final = "radius"
DIE_RADIUS: Final = "die_radius"
FLIPPED: Final = "flipped"

BEAD_SCHEMA: Final = CustomFeatureSchema(
    BEAD_CF_CLASS,
    (
        CustomAttributeSpec.tag_array(CURVES),
        CustomAttributeSpec.expression(HEIGHT),
        CustomAttributeSpec.expression(RADIUS),
        CustomAttributeSpec.expression(DIE_RADIUS),
        CustomAttributeSpec.logical(FLIPPED),
    ),
)
"""What the update callbacks need. The input curves are stored as such (a tag array), as Siemens' TelescopeMirror
stores its inputs, not as a Section: a Section built in code and stored on the feature cannot be re-evaluated once NX
has rolled the model back ("Missing section string", NX 2606), which broke Edit with Rollback. The update code builds
the native Bead's own Section from the curves each time. The expressions' formulas name the SPEC's shared
`Bead_<SPEC>_*` expressions. The SPEC itself is the feature's user-attribute stamp (`BeadAttributes`)."""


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


def bead_curves(feature: NXOpen.Features.CustomFeature) -> list[NXOpen.NXObject]:
    """The curves the BA Bead is built on, read straight off its data: nothing to evaluate, so this also works while
    NX has the model rolled back (Edit with Rollback). Raises NXException when the feature's data cannot be read."""
    return list(feature.FeatureData.CustomTagArrayAttributeByName(CURVES).GetValues())


def section_curves(section: NXOpen.Section) -> list[NXOpen.NXObject]:
    """The curves the section is built from, through `EvaluateAndAskOutputEntities` (the section's elements, not
    GetOutputCurves' internal copies): the traceback compares them with the curves a user picks. Proven on NX 2606 by
    the spike; `GetSectionData`'s element parents came back empty for the dialog's curve block. Anything that is not a
    curve (an edge, a point) is left out with a warning naming its type. Empty when the section cannot be read."""
    try:
        entities = list(section.EvaluateAndAskOutputEntities())
    except NXOpen.NXException as ex:
        _log.warning("Could not read the curves of section '%s': %s", section.JournalIdentifier, nx_error_detail(ex))
        return []
    curves: list[NXOpen.NXObject] = []
    seen: set[str] = set()
    left_out: list[str] = []
    for entity in entities:
        if entity is None or str(entity.Tag) in seen:
            continue
        seen.add(str(entity.Tag))
        if isinstance(entity, NXOpen.Curve):
            curves.append(entity)
        else:
            left_out.append(f"{type(entity).__name__} {entity.JournalIdentifier}")
    if left_out:
        _log.warning(
            "Section '%s': %d element(s) are not curves and were left out: %s.",
            section.JournalIdentifier,
            len(left_out),
            ", ".join(left_out),
        )
    if not curves:
        _log.warning("Section '%s' gave no curves (%d element(s) evaluated).", section.JournalIdentifier, len(entities))
    return curves
