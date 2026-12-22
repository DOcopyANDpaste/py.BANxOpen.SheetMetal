"""Beads in NX: the provenance stamp, tracing a selection back to a bead (through patterns), measuring an unstamped
one, naming, and the per-body inventory the bead constraint reads. A bead is a BA Bead custom feature
(`bead_feature_class`); its geometry and body are those of the native Bead it owns."""

# pyright: reportAttributeAccessIssue=false, reportArgumentType=false, reportReturnType=false
# pyright: reportCallIssue=false, reportGeneralTypeIssues=false

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Final

import NXOpen
import NXOpen.Features

from banxopen.foundation import BodyId
from banxopen.foundation.nx import BodyResolver, NxSessionContext, nx_error_detail
from banxopen.sheetmetal import (
    NO_BEAD,
    UNSTAMPED_BEAD,
    BeadGeometry,
    BeadTracebackResult,
    BodyFeatureInventory,
    FeatureSpecStamp,
    UnstampedFeature,
    __version__,
)
from banxopen.sheetmetal.nx_adapters.bead_feature_class import (
    bead_curves,
    internal_bead,
    is_bead_feature,
)
from banxopen.sheetmetal.nx_adapters.units import expression_in_inches, part_to_inches

__all__ = [
    "BeadAttributes",
    "BeadTraceback",
    "NxBeadInventory",
    "Traceback",
    "feature_label",
    "is_bead_feature",
    "read_bead_geometry",
]

_log = logging.getLogger(__name__)


def feature_label(feature: NXOpen.Features.Feature) -> str:
    try:
        return feature.GetFeatureName()
    except NXOpen.NXException:
        return feature.JournalIdentifier


class BeadAttributes:
    """Stamps every built or updated bead with the tool, version and SPEC that drove it: the Standard and SPEC make the
    traceback possible, the dates are an audit trail."""

    APP_NAME: Final = "BEAD_APP_NAME"
    APP_VERSION: Final = "BEAD_APP_VERSION"
    CREATED_UTC: Final = "BEAD_CREATED_UTC"
    MODIFIED_UTC: Final = "BEAD_MODIFIED_UTC"
    STANDARD_ID: Final = "BEAD_STANDARD_ID"
    SPEC_ID: Final = "BEAD_SPEC_ID"
    BEAD_SPEC: Final = "BEAD_SPEC_NAME"
    """The bead SPEC name the dialog offers, not the workbook's file name. Optional when read: older stamps lack it."""
    _APP: Final = "NxSheetMetalBead"
    _NOT_AN_ARRAY: Final = -1
    _LEGACY_ARRAY_INDEX: Final = 0
    """Beads stamped before the index fix carry their attributes as one-element arrays."""

    @staticmethod
    def stamp(feature: NXOpen.Features.Feature, standard_id: str, bead_spec: str, spec_id: str, is_new: bool) -> None:
        """Update.Option.Later: an attribute does not change geometry, and Now ran a full update per attribute."""
        now = datetime.now(UTC).isoformat()
        values = {
            BeadAttributes.APP_NAME: BeadAttributes._APP,
            BeadAttributes.APP_VERSION: __version__,
            BeadAttributes.STANDARD_ID: standard_id,
            BeadAttributes.BEAD_SPEC: bead_spec,
            BeadAttributes.SPEC_ID: spec_id,
            BeadAttributes.MODIFIED_UTC: now,
        }
        if is_new:
            values[BeadAttributes.CREATED_UTC] = now
        for title, value in values.items():
            # A bead re-stamped now drops the old array form, so it never carries both.
            if feature.HasUserAttribute(
                title, NXOpen.NXObject.AttributeType.String, BeadAttributes._LEGACY_ARRAY_INDEX
            ):
                feature.DeleteUserAttribute(
                    NXOpen.NXObject.AttributeType.String, title, True, NXOpen.Update.Option.Later
                )
            feature.SetUserAttribute(title, BeadAttributes._NOT_AN_ARRAY, value, NXOpen.Update.Option.Later)

    @staticmethod
    def read(feature: NXOpen.Features.Feature, title: str) -> str | None:
        """The value, plain or (from an older version) a one-element array; None when absent."""
        for index in (BeadAttributes._NOT_AN_ARRAY, BeadAttributes._LEGACY_ARRAY_INDEX):
            if feature.HasUserAttribute(title, NXOpen.NXObject.AttributeType.String, index):
                return feature.GetStringUserAttribute(title, index)
        return None

    @staticmethod
    def read_stamp(feature: NXOpen.Features.Feature) -> BeadTracebackResult:
        standard_id = BeadAttributes.read(feature, BeadAttributes.STANDARD_ID)
        spec_id = BeadAttributes.read(feature, BeadAttributes.SPEC_ID)
        if standard_id is None or spec_id is None:
            return UNSTAMPED_BEAD
        created = BeadAttributes.read(feature, BeadAttributes.CREATED_UTC)
        try:
            created_utc = datetime.fromisoformat(created) if created else None
        except ValueError:
            created_utc = None
        return BeadTracebackResult(
            True,
            False,
            standard_id,
            spec_id,
            created_utc,
            bead_spec=BeadAttributes.read(feature, BeadAttributes.BEAD_SPEC),
        )


@dataclass(frozen=True, slots=True)
class Traceback:
    """`existing_feature` is the bead a selection resolves to: for a pattern member, its stamped original."""

    existing_feature: NXOpen.Features.Feature | None
    result: BeadTracebackResult


class BeadTraceback:
    """Whether a selection (a curve, or a Bead feature picked directly) belongs to an existing bead, and its stamp.
    A pattern does not copy attributes onto its members, so an unstamped member is followed to the stamped sibling.

    BEST GUESS, to confirm on a live patterned bead: the stamped sibling is the original (NXOpen has no "pattern seed"
    API), and editing a pattern-traced bead re-opens the original's builder."""

    def __init__(self, context: NxSessionContext) -> None:
        self._context = context

    def trace(self, selection: NXOpen.NXObject) -> Traceback:
        if isinstance(selection, NXOpen.Features.Feature):
            candidate = selection if is_bead_feature(selection) else None
        else:
            candidate = self._bead_using_curve(selection)
        if candidate is None:
            return Traceback(None, NO_BEAD)
        own = BeadAttributes.read_stamp(candidate)
        if own.found:
            return Traceback(candidate, own)
        original = self._stamped_pattern_original(candidate)
        if original is not None:
            return Traceback(original, replace(BeadAttributes.read_stamp(original), is_pattern_instance=True))
        return Traceback(candidate, UNSTAMPED_BEAD)

    def _bead_using_curve(self, curve: NXOpen.NXObject) -> NXOpen.Features.Feature | None:
        for feature in self._context.work_part.Features:
            if is_bead_feature(feature) and self._uses_curve(feature, curve):
                return feature
        return None

    def _uses_curve(self, feature: NXOpen.Features.Feature, curve: NXOpen.NXObject) -> bool:
        """Off the custom feature's stored Section: an edit builder per bead would roll the model back while open."""
        try:
            curves = bead_curves(feature)
        except NXOpen.NXException as ex:
            _log.warning("Could not read the curves of '%s': %s", feature_label(feature), nx_error_detail(ex))
            return False
        return any(c.Tag == curve.Tag for c in curves)

    def _stamped_pattern_original(self, instance: NXOpen.Features.Feature) -> NXOpen.Features.Feature | None:
        for feature in self._context.work_part.Features:
            if not isinstance(feature, NXOpen.Features.PatternFeature):
                continue
            try:
                members = list(feature.GetAllContainedFeatures())
            except NXOpen.NXException as ex:
                _log.warning(
                    "Could not read the members of pattern '%s': %s", feature_label(feature), nx_error_detail(ex)
                )
                continue
            if any(m.Tag == instance.Tag for m in members):
                stamped = next((m for m in members if is_bead_feature(m) and BeadAttributes.read_stamp(m).found), None)
                if stamped is not None:
                    return stamped
        return None


def read_bead_geometry(
    context: NxSessionContext, feature: NXOpen.Features.Feature, thickness: float
) -> BeadGeometry | None:
    """Reads back what the feature service writes (Height, Radius, DieRadius), in inches as the SPEC states them
    whatever the part's units, off the native Bead the custom feature owns, so a bead the tool built round-trips to its
    SPEC. `thickness` is in inches too. None when the bead cannot be opened: "cannot be identified"."""
    manager = context.work_part.Features.SheetmetalManager
    try:
        bead = internal_bead(feature)
        if bead is None:
            _log.warning("Bead '%s' owns no native Bead to read its geometry from.", feature_label(feature))
            return None
        builder = manager.CreateBeadFeatureBuilder(bead)
    except NXOpen.NXException as ex:
        _log.warning("Could not open bead '%s' to read its geometry: %s", feature_label(feature), nx_error_detail(ex))
        return None
    try:
        part = context.work_part
        return BeadGeometry(
            thickness,
            expression_in_inches(part, builder.Height),
            expression_in_inches(part, builder.Radius),
            expression_in_inches(part, builder.DieRadius),
        )
    except NXOpen.NXException as ex:
        _log.warning("Could not read the parameters of bead '%s': %s", feature_label(feature), nx_error_detail(ex))
        return None
    finally:
        builder.Destroy()  # opened only to read; destroying without committing leaves the feature untouched


class NxBeadInventory:
    """The beads on one body, for the bead constraint and the bead tool. Stamps are read through the traceback, so a
    pattern member resolves to its original exactly as the bead tool resolves it. Every feature is scanned per call.

    A BA Bead NX has rolled back (Edit with Rollback on it or on a bead before it) counts as on the body. Its native
    bead gives no body while rolled back, and the bead tool writes the requirements before NX rolls forward: left out,
    the edited bead's new SPEC got no requirement and its old one was deleted. The tools that read this work on a part
    with one sheet metal body, so a rolled-back bead is on that body."""

    def __init__(self, context: NxSessionContext, traceback: BeadTraceback) -> None:
        self._context = context
        self._traceback = traceback

    def read(self, body_id: BodyId) -> BodyFeatureInventory:
        try:
            features = list(self._context.work_part.Features)
        except NXOpen.NXException as ex:
            _log.error(
                "Could not enumerate features while checking bead SPECs on '%s': %s", body_id, nx_error_detail(ex)
            )
            return BodyFeatureInventory.unreadable(nx_error_detail(ex))

        stamps: list[FeatureSpecStamp] = []
        unstamped: list[UnstampedFeature] = []
        thickness: float | None = None
        thickness_read = False
        rolled_back_after = self._current_timestamp()
        for feature in features:
            if not is_bead_feature(feature):
                continue
            body = self._body_of(feature, body_id)
            rolled_back = body is None and _is_rolled_back(feature, rolled_back_after)
            if body is None and not rolled_back:
                continue
            trace = self._traceback.trace(feature)
            bead = trace.existing_feature or feature
            key = str(bead.Tag)  # a pattern member follows its original, so selecting the original lifts both
            result = trace.result
            if result.found and result.standard_id is not None and result.spec_id is not None:
                stamps.append(FeatureSpecStamp(result.standard_id, result.spec_id, key, feature_label(feature)))
            elif result.has_unstamped_feature:
                if body is None:  # rolled back: no body to measure the sheet on, so it cannot be identified
                    unstamped.append(UnstampedFeature(feature_label(feature), None, key))
                    continue
                if not thickness_read:
                    thickness, thickness_read = self._thickness_of(body), True
                geometry = read_bead_geometry(self._context, bead, thickness) if thickness is not None else None
                unstamped.append(UnstampedFeature(feature_label(feature), geometry, key))
        return BodyFeatureInventory(tuple(stamps), tuple(unstamped))

    def _current_timestamp(self) -> int | None:
        """The timestamp of the part's current feature; a feature after it is rolled back. None when NX gives none."""
        try:
            current = self._context.work_part.CurrentFeature
            return None if current is None else int(current.Timestamp)
        except NXOpen.NXException as ex:
            _log.warning("Could not read the current feature: %s", nx_error_detail(ex))
            return None

    def _thickness_of(self, body: NXOpen.Body) -> float | None:
        """In inches: NX reports it in the part's units."""
        try:
            part = self._context.work_part
            return part_to_inches(part, float(part.Features.SheetmetalManager.GetBodyThickness(body)))
        except NXOpen.NXException as ex:
            _log.warning("Could not read the thickness of '%s': %s", body.Name, nx_error_detail(ex))
            return None

    @staticmethod
    def _body_of(feature: NXOpen.Features.Feature, body_id: BodyId) -> NXOpen.Body | None:
        """The body a bead forms, read off the native Bead it owns: the custom feature makes no body of its own
        (IsWithoutBody). None for anything that is not a bead."""
        if not is_bead_feature(feature):
            return None
        bead = internal_bead(feature)
        if bead is None:
            _log.warning("Bead '%s' owns no native Bead; it is left out of the inventory.", feature_label(feature))
            return None
        try:
            return next((b for b in bead.GetBodies() if BodyResolver.body_id(b) == body_id), None)
        except NXOpen.NXException as ex:
            _log.warning("Could not read the body of bead '%s': %s", feature_label(feature), nx_error_detail(ex))
            return None


def _is_rolled_back(feature: NXOpen.Features.Feature, current_timestamp: int | None) -> bool:
    """After the current feature: rolled back by NX, not suppressed by the user. A bead the user suppressed before the
    current feature stays out of the inventory."""
    if current_timestamp is None:
        return False
    try:
        return int(feature.Timestamp) > current_timestamp
    except NXOpen.NXException as ex:
        _log.warning("Could not read the timestamp of '%s': %s", feature_label(feature), nx_error_detail(ex))
        return False
