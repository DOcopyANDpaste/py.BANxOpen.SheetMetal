# Changelog

All notable changes to the public API (`banxopen.sheetmetal`, `banxopen.sheetmetal.nx`, `banxopen.sheetmetal.nx_beads`). Versioning is semantic, measured on the public API.

## [2.0.0] - Unreleased

The BA Bead: every bead is an NX custom feature that owns one native sheet metal Bead, so Edit with Rollback reopens the Bead dialog with its SPEC. Material Assignment stays on SheetMetal 1.x (`<2`) until it is tested against BA Beads.

### Changed
- **Breaking:** a bead is a BA Bead custom feature. Plain native Bead features are no longer recognised by the bead inventory, the traceback, the requirements or the material checks; a bead's body and geometry are read off the native Bead it owns. Native beads made by the C# tool were never deployed.
- **Depends on** `banxopen-foundation>=1.1,<2` (its custom feature schema).

### Fixed
- **Editing a bead to another SPEC created no requirement for the new SPEC.** The requirements are written while NX still has the part rolled back to the edited bead, and a rolled-back bead has no body, so the inventory left out the edited bead and every bead after it. `NxBeadInventory` now counts a BA Bead after the current feature as on the body. With Foundation's reuse, the old SPEC's requirement becomes the new one.
- **The launch sync missed a requirement left under its old name** (a rename NX refused part-way). It now compares names too (Foundation's `holds_exactly`) and renames it.
- **Metric parts.** NX reports lengths in the part's units, but every SPEC, material table row and requirement is in inches, so a metric part's 0.508 mm sheet was compared as 0.508 in. Lengths are now converted where they leave NX, with NX's own unit conversion: the body and preference thicknesses (`NxSheetMetalPreferences`, the bead inventory) and a bead's Height / Radius / DieRadius (`read_bead_geometry`) are in inches whatever the part's units. The bead requirement's pair check reads a new bridge expression, `BA_SM_Thickness_In` (Inch unit, formula `Sheet_Metal_Material_Thickness`), so it compares inches in a metric part too. A part written before gets it on its next requirement sync.

### Added
- `group_curve_chains(curves, tolerance, also_touch=None)`: an optional `also_touch(i, j)` joins curves that meet partway along (a T, a cross, a grid), which only NX can measure for splines; it is asked only when the ends do not already coincide. Without it the grouping is unchanged (ends only).
- `banxopen.sheetmetal.nx`: `CONFIG_LENGTH_UNIT` ("Inch"), `inch_unit`, `part_to_inches`, `inches_to_part`, `expression_in_inches`: lengths at the NX boundary, for a tool that writes or reads them itself. `expression_in_inches` is also in `nx_beads`, for a core library.
- `banxopen.sheetmetal.nx_beads`: what a BA Bead is, for any tool or custom feature core library. Light on purpose (no services or configuration), so a core library can import it in the interpreter NX starts for it.
  - Identity: `BEAD_CF_CLASS` (the class for `CustomFeatureConfiguration.xml`), `BEAD_SCHEMA` and its attributes `SECTION`, `HEIGHT`, `RADIUS`, `DIE_RADIUS`, `FLIPPED`, and `INTERNAL_BEAD_NAME`.
  - A BA Bead stores its input as the Section the Bead dialog's curve block filled (`SECTION`, a tag attribute with MandatoryInput), as Siemens' CompositeCurve (Python) and PatternCurve (C++) samples do. Edit with Rollback hands that same Section back to the curve block. An earlier development build stored the curves in a tag array, which read back as nulls in Edit with Rollback (NX 2606); BA Beads made by it must be recreated.
  - `is_bead_feature`, `internal_bead`, `bead_section`, `bead_curves` (the stored Section's curves), `section_curves`, `BeadAttributes`, `BeadTraceback`, `Traceback`, `NxBeadInventory`, `read_bead_geometry`, `feature_label`.
- `banxopen.sheetmetal.nx` exports `read_body_profile` and `NxSheetMetalPreferences`.
- `format_short` and `is_spec_data_failure` (`banxopen.sheetmetal`). The BA Bead core library imported `format_short` from here although it was never exported.

## [1.0.0] - Unreleased (first release to users)

The first release of BANxOpen SheetMetal to users, shipped with the Material Assignment tool. From here on, versions follow semantic versioning measured on the public API.

### Removed before the first release
- The Bead dialog's code (`BeadTool`, `BeadControls`, `BeadView`, `SpecPreview`, `create_curve_section`, the preview, selection and UF helpers, and the dialog's messages in `SheetMetalText`). It belongs to the Bead tool, which ships later. SheetMetal keeps what every tool applies alike, including the bead inventory and traceback that Material Assignment's bead constraint reads. This also removes `import NXOpen.Features.SheetMetal`, which fails in some NX interpreters.
- `banxopen.sheetmetal.nx` imports its names directly instead of resolving them lazily; tests import it under Foundation's `fake_nxopen`.

### Fixed
- Refreshing the requirement expressions deletes its undo mark by its name (`DeleteUndoMark(mark, name)`, as Siemens' EditExpression sample does), not `None`, which NX's Python binding may refuse as it did for `CreateRequirementBuilder`.

### Added
- `SheetMetalServices.body_thicknesses(body_ids)`: many bodies' thicknesses in one pass over the part. `body_thickness_of` scans the part and re-reads the preferences on every call.

### Changed
- **Breaking:** sheet metal reads two folders, each found through Foundation with the variables read through NX: its standard files from `%STANDARDS_DIR%\SHEETMETAL` (`find_standards_folder`), and its config files from `%UGII_SITE_DIR%\Settings\SHEETMETAL` (`find_settings_folder`), where `sheetmetal-settings.json` (required) and `bead-settings.json` (optional) sit directly, without the `BA_NXOPEN_settings` subfolder. Both variables, and each folder name, are set in Foundation's `standards.json`. This replaces `SHEETMETAL` under `UGII_USER_DIR`, then GROUP, then SITE. No fallback: an unset variable, a missing standards folder, or a settings folder without `sheetmetal-settings.json` is a `FileNotFoundError` naming the variable and the folder. `SheetMetalConfigLocator` takes `read_variable` and `settings_directory`, and `SheetMetalServices.create` passes NX's reader (`nx_environment_variable`) and takes a `settings_directory`. `SEARCH_VARIABLES`, `ROOT_FOLDER_NAME` and `SETTINGS_FOLDER_NAME` are gone. `SheetMetalText.config_directory_not_found` is replaced by `sheetmetal_folder_expected` and `sheetmetal_settings_expected`.
- **Breaking:** targets NX 2606 (Designcenter) and its embedded CPython 3.12. `requires-python` is now `==3.12.*` (was `==3.11.*`), and the code uses 3.12+ syntax (type-parameter generics such as `class OperationResult[T]`), so it no longer runs on NX 2412's Python 3.11.
- Every module starts with `from __future__ import annotations`, enforced by ruff (`required-imports`). Python 3.12 evaluates annotations as soon as the code is run, so a class naming itself in an annotation, or a name imported only under `TYPE_CHECKING`, raised `NameError` on import (for example `from banxopen.foundation.nx import NxSessionContext`). Multi-exception `except` clauses are parenthesised again (`except A, B:` needs Python 3.14).

## Pre-release history

Development versions before the first release to users; kept for reference.

### Pre-release 1.1.0 - 2026-10-28

Found while porting the two UI tools: two NX operations the C# dialogs made themselves now sit behind the facade.

#### Changed
- `SheetMetalServices.set_preferences(row)` holds its own undo mark ("Set Sheet Metal Preferences"); a caller no longer
  needs one.
- `BeadTool.selection_changed` leaves out selected objects NX reports as deleted (a sketch drawn on the fly and then
  cancelled). This was the C# bead dialog's `BlockAccessor.NotDeleted`; the UF call is `uf_modl.is_deleted` [verify].

### Pre-release 1.0.0 - 2026-10-28

#### Added
- Python port of C# BANxOpen.SheetMetal for NX 2412 (CPython 3.11).
- The tool facades. The decisions the C# dialogs made themselves now live in the library:
  - `BeadTool` returns a `BeadView` on every gesture;
  - `SheetMetalAssignmentSupport` serves the Material Assignment dialog.
- `SheetMetalServices.create` builds:
  - the material rule modules for `MaterialEngine.create`;
  - `set_preferences(row)`;
  - `read_part_preference()`.
- A SPEC workbook reader that uses the standard library only, with no third-party runtime dependency.
