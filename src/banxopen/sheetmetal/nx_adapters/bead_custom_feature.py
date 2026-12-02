"""The BA Bead custom feature: its core library callbacks, and creating or editing one from the dialog.

The custom feature owns one native sheet metal Bead as a construction feature, as the spike proved on NX 2606:
- **PreUpdate** creates the bead once, on a Section of its own over the custom feature's curves, with Height, Radius
  and DieRadius bound by formula to the custom feature's expressions (whose own formulas name the SPEC's shared
  `Bead_<SPEC>_*` expressions).
- **InternalFeaturePreUpdate** re-drives the side and the curves. As in the TelescopeMirror sample, the builder is
  destroyed, not committed: NX updates the bead right after.
- **CreateFeatureGeometry** reports the bead's own errors on the custom feature.

The update callbacks follow NX's rules: no rename, user attribute, undo mark or UI. Naming and stamping happen in the
dialog's Apply (`BeadCustomFeatureService`), inside its undo mark."""

# NX 2412's Python stubs declare instance methods without `self` and type enum members as int; these rules would only
# report those stub defects here.
# pyright: reportAttributeAccessIssue=false, reportArgumentType=false, reportReturnType=false
# pyright: reportCallIssue=false, reportGeneralTypeIssues=false

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

import NXOpen
import NXOpen.Features

from banxopen.foundation import CustomFeatureError, OperationResult
from banxopen.foundation.nx import (
    NxSessionContext,
    commit_custom_feature,
    create_custom_feature_data,
    edited_custom_feature,
    ensure_construction_feature,
    find_construction_feature,
    nx_error_detail,
    read_custom_attributes,
    register_custom_feature_class,
    replace_section_curves,
    write_custom_attributes,
)
from banxopen.sheetmetal import BeadSettings, BeadSpecRow, SheetMetalCodes, SheetMetalText, format_short
from banxopen.sheetmetal.nx_adapters.bead_feature_class import (
    BEAD_CF_CLASS,
    BEAD_SCHEMA,
    DIE_RADIUS,
    FLIPPED,
    HEIGHT,
    INTERNAL_BEAD_NAME,
    RADIUS,
    SECTION,
    bead_section,
    section_curves,
)
from banxopen.sheetmetal.nx_adapters.beads import BeadAttributes
from banxopen.sheetmetal.nx_adapters.features import (
    BeadFormulas,
    configure_new_bead,
    create_curve_section,
    height_side,
    spec_expressions_for,
    validation_problem,
)

_log = logging.getLogger(__name__)


# ---- Core library ----


def register_bead_core() -> None:
    """The BA Bead core library's `main`: registers the update callbacks for this NX session."""
    register_custom_feature_class(
        BEAD_CF_CLASS,
        pre_update=_pre_update,
        internal_pre_update=_internal_pre_update,
        create_geometry=_create_geometry,
        information=_information,
    )


def _pre_update(event: Any) -> None:
    custom_feature = event.GetCustomFeature()
    ensure_construction_feature(event, INTERNAL_BEAD_NAME, lambda: _create_native_bead(custom_feature))


def _create_native_bead(custom_feature: NXOpen.Features.CustomFeature) -> NXOpen.Features.Feature:
    part = custom_feature.OwningPart
    values = read_custom_attributes(custom_feature, BEAD_SCHEMA)
    formulas = BeadFormulas(values[HEIGHT].Name, values[RADIUS].Name, values[DIE_RADIUS].Name)
    builder: Any = part.Features.SheetmetalManager.CreateBeadFeatureBuilder(None)
    section: NXOpen.Section | None = None
    committed = False
    try:
        section = configure_new_bead(
            part, builder, _input_curves(values[SECTION]), height_side(bool(values[FLIPPED])), formulas
        )
        problem = validation_problem(_session_context().uf, builder)
        if problem is not None:
            raise CustomFeatureError(problem)
        feature = builder.CommitFeature()
        committed = True
        _log.debug("Native bead created for %s: %s", custom_feature.JournalIdentifier, feature.JournalIdentifier)
        return feature
    finally:
        builder.Destroy()
        if not committed and section is not None:  # a committed bead owns its Section
            try:
                section.Destroy()
            except NXOpen.NXException as ex:
                _log.warning("Destroying the unused bead Section failed: %s", nx_error_detail(ex))


def _internal_pre_update(event: Any) -> None:
    feature = event.GetFeature()
    if feature.Name != INTERNAL_BEAD_NAME:
        return
    custom_feature = event.GetCustomFeature()
    part = custom_feature.OwningPart
    values = read_custom_attributes(custom_feature, BEAD_SCHEMA)
    builder: Any = part.Features.SheetmetalManager.CreateBeadFeatureBuilder(feature)
    try:
        builder.HeightSide = height_side(bool(values[FLIPPED]))
        replace_section_curves(part, builder.Section, _input_curves(values[SECTION]))
    finally:
        builder.Destroy()


def _create_geometry(event: Any) -> None:
    """The custom feature makes no geometry of its own (IsWithoutBody): the native bead forms the sheet."""
    bead = find_construction_feature(event, INTERNAL_BEAD_NAME)
    if bead is None:
        raise CustomFeatureError("The bead feature it owns is missing.")
    errors = list(bead.GetFeatureErrorMessages())
    if errors:
        raise CustomFeatureError(f"The bead failed to update: {' '.join(errors)}")


def _information(event: Any) -> None:
    custom_feature = event.GetCustomFeature()
    stamp = BeadAttributes.read_stamp(custom_feature)
    values = read_custom_attributes(custom_feature, BEAD_SCHEMA)
    event.SetInformation(
        SheetMetalText.DEFAULT.bead_information(
            stamp.standard_id,
            stamp.spec_id,
            {
                name: (values[name].RightHandSide, format_short(values[name].Value))
                for name in (HEIGHT, RADIUS, DIE_RADIUS)
            },
            bool(values[FLIPPED]),
        )
    )


def _session_context() -> NxSessionContext:
    started = NxSessionContext.try_initialize()
    if not started.ok or started.value is None:
        raise CustomFeatureError(started.message or "No NX session.")
    return started.value


def _input_curves(section: NXOpen.Section) -> list[NXOpen.NXObject]:
    """The custom feature Section's curves, as the native bead takes them (proven by the spike)."""
    curves = list(section.EvaluateAndAskOutputEntities())
    if not curves:
        raise CustomFeatureError("Its curves are missing (deleted, or the section is empty).")
    return curves


# ---- UI library ----


def edited_bead() -> NXOpen.Features.CustomFeature | None:
    """The BA Bead NX is editing (Edit with Rollback), or None when the dialog creates."""
    return edited_custom_feature(BEAD_CF_CLASS)


def bead_chain(custom_feature: NXOpen.Features.CustomFeature) -> list[NXOpen.NXObject]:
    """The curves a BA Bead is built on, as the dialog's curve block should show them."""
    return section_curves(bead_section(custom_feature))


class BeadCustomFeatureService:
    """Creates or edits one BA Bead from the dialog. Run inside the caller's undo mark: a failure leaves partial work
    (expressions, a Section) for that mark to take back."""

    def __init__(self, context: NxSessionContext, settings: BeadSettings, text: SheetMetalText) -> None:
        self._context = context
        self._settings = settings
        self._text = text

    def create(
        self, chain: Sequence[NXOpen.NXObject], spec: BeadSpecRow, flipped: bool
    ) -> OperationResult[NXOpen.Features.CustomFeature]:
        part = self._context.work_part
        try:
            formulas = self._formulas(spec)
            data = create_custom_feature_data(
                part,
                BEAD_SCHEMA,
                {SECTION: create_curve_section(part, chain), FLIPPED: flipped, **formulas},
            )
        except NXOpen.NXException as ex:
            _log.error("The BA Bead's data could not be created: %s", nx_error_detail(ex))
            return OperationResult.fail(SheetMetalCodes.BEAD_CREATE_FAILED, nx_error_detail(ex))
        return self._checked(commit_custom_feature(part, None, data))

    def edit(
        self,
        custom_feature: NXOpen.Features.CustomFeature,
        chain: Sequence[NXOpen.NXObject],
        spec: BeadSpecRow,
        flipped: bool,
    ) -> OperationResult[NXOpen.Features.CustomFeature]:
        """Writes the edited feature's own data in place (its Section takes `chain`), then commits the edit."""
        part = self._context.work_part
        try:
            formulas = self._formulas(spec)
            replace_section_curves(part, bead_section(custom_feature), chain)
            write_custom_attributes(custom_feature, BEAD_SCHEMA, {FLIPPED: flipped, **formulas})
        except NXOpen.NXException as ex:
            _log.error(
                "The BA Bead '%s' could not be edited: %s", custom_feature.JournalIdentifier, nx_error_detail(ex)
            )
            return OperationResult.fail(SheetMetalCodes.BEAD_CREATE_FAILED, nx_error_detail(ex))
        return self._checked(commit_custom_feature(part, custom_feature))

    def _formulas(self, spec: BeadSpecRow) -> dict[str, str]:
        """Before any builder opens: the dialog never edits expressions with a builder open."""
        expressions = spec_expressions_for(self._context, self._settings, spec)
        return {
            HEIGHT: expressions.depth.Name,
            RADIUS: expressions.radius.Name,
            DIE_RADIUS: expressions.die_radius.Name,
        }

    def _checked(
        self, committed: OperationResult[NXOpen.Features.CustomFeature]
    ) -> OperationResult[NXOpen.Features.CustomFeature]:
        """A committed feature whose update failed is a failure too: its callbacks logged why on the feature."""
        feature = committed.value
        if not committed.ok or feature is None:
            return committed
        errors = list(feature.GetFeatureErrorMessages())
        if errors:
            _log.error("BA Bead %s failed to update: %s", feature.JournalIdentifier, " ".join(errors))
            return OperationResult.fail(SheetMetalCodes.BEAD_CREATE_FAILED, self._text.bead_update_failed(errors))
        return committed
