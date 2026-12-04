"""The Material Assignment dialog's sheet metal support (moved from its SheetMetalSupport folder). The Bead dialog's
decisions are tested in the Bead tool."""

from __future__ import annotations

from banxopen.foundation import BodyId, BodyKind
from banxopen.materials import BodyMaterialAssignment
from banxopen.sheetmetal import (
    NO_FILTER,
    BodyCheck,
    PendingSheetMetal,
    SheetMetalAssignmentSupport,
    SheetMetalPartPreference,
    SheetMetalPreferenceStatus,
    SheetMetalRowFilter,
    SyncAction,
)

from builders import aluminum_table, body

TABLE = aluminum_table()
_ROW = TABLE.find("2024-O_0.020")
assert _ROW is not None
ROW = _ROW

# ---- the Material Assignment dialog's sheet metal support ----

SUPPORT = SheetMetalAssignmentSupport(TABLE)
PREFERENCE = SheetMetalPartPreference("2024-O_0.020", True, 0.02, 2, ROW)
A, B = body(body_id=BodyId("a"), name="A"), body(body_id=BodyId("b"), name="B")


def assigned(body_id: str, material: str) -> BodyMaterialAssignment:
    return BodyMaterialAssignment(body_id=BodyId(body_id), material_name=material, resolved_material_id=None)


def test_a_body_with_no_material_is_out_of_sync_with_preferences_naming_a_row():
    result = SUPPORT.check_body(None, 0.02, PREFERENCE)
    assert result.status is SheetMetalPreferenceStatus.MATERIAL_OUT_OF_SYNC
    assert "this body has no material" in (result.message or "")
    assert SUPPORT.check_body("Aluminum 2024-O", None, PREFERENCE).status is SheetMetalPreferenceStatus.IN_SYNC


def test_the_grade_column_marks_how_the_body_stands():
    out_of_sync = SUPPORT.check_body("Aluminum 5052-O", 0.02, PREFERENCE)
    assert SUPPORT.grade_for_body(out_of_sync, PREFERENCE) == "2024-O_0.020 (material mismatch)"
    assert SUPPORT.grade_for_body(SUPPORT.check_body("Aluminum 2024-O", 0.02, PREFERENCE), PREFERENCE) == "2024-O_0.020"
    assert SUPPORT.grade_for_body(None, PREFERENCE) == ""
    assert SUPPORT.grade_for_material("aluminum 2024-o", PREFERENCE) == "2024-O_0.020"
    assert SUPPORT.grade_for_material("Aluminum 5052-O", PREFERENCE) == ""


def test_the_open_message_lists_bodies_and_the_sync_hint():
    check = BodyCheck(A, SUPPORT.check_body("Aluminum 5052-O", 0.02, PREFERENCE))
    message = SUPPORT.open_message(PREFERENCE, [check], SyncAction.STAGED)
    assert "  [A] Sheet Metal Preferences have material '2024-O_0.020'" in message
    assert "was added to pending for the body. Apply to sync them." in message
    assert SUPPORT.suggested_sync([A], [check], PREFERENCE) == (A, ROW)
    assert SUPPORT.suggested_sync([A, B], [check], PREFERENCE) is None


def test_rows_for_a_library_and_the_default_filter():
    rows = SUPPORT.rows_for_library(["Aluminum 2024-O"])
    assert [r.name for r in rows] == ["2024-O_0.020", "2024-O_0.032"]
    assert SUPPORT.default_filter(PREFERENCE, rows) == SheetMetalRowFilter.for_row(ROW)
    assert SUPPORT.default_filter(PREFERENCE, ()) is NO_FILTER


def conflict(material: str, row_name: str | None, targets, current=None, pending=(), part_row=ROW):
    reads: list[int] = []

    def read_part_row():
        reads.append(1)
        return part_row

    result = SUPPORT.find_conflict(
        material, TABLE.find(row_name), targets, [A, B], current or {}, pending, read_part_row
    )
    return result, len(reads)


def test_no_sheet_metal_target_never_conflicts():
    assert conflict("Aluminum 5052-O", None, [body(BodyKind.SOLID)])[0] is None


def test_another_sheet_metal_body_with_another_material_conflicts():
    message, reads = conflict("Aluminum 5052-O", "5052-O_0.020", [A], {B.id: assigned("b", "Aluminum 2024-O")})
    assert message is not None
    assert message.startswith("Aluminum 5052-O [5052-O_0.020] cannot be assigned to sheet metal bodies")
    assert "  [B] Aluminum 2024-O [2024-O_0.020]" in message
    assert reads == 1


def test_the_same_material_and_row_or_assigning_every_body_together_does_not_conflict():
    current = {B.id: assigned("b", "Aluminum 2024-O")}
    assert conflict("Aluminum 2024-O", "2024-O_0.020", [A], current)[0] is None
    assert conflict("Aluminum 5052-O", "5052-O_0.020", [A, B], current)[0] is None


def test_pending_entries_count_as_what_each_body_will_have():
    staged = (PendingSheetMetal((B.id,), "Aluminum 5052-O", TABLE.find("5052-O_0.020")),)
    message, reads = conflict("Aluminum 2024-O", "2024-O_0.020", [A], {B.id: assigned("b", "Aluminum 2024-O")}, staged)
    assert "  [B] Aluminum 5052-O [5052-O_0.020] (pending)" in (message or "")
    assert reads == 0
    removal = (PendingSheetMetal((B.id,), None),)
    assert conflict("Aluminum 5052-O", None, [A], {B.id: assigned("b", "Aluminum 2024-O")}, removal)[0] is None
