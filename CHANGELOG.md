# Changelog

All notable changes to the public API (`banxopen.sheetmetal`, `banxopen.sheetmetal.nx`, `banxopen.sheetmetal.nx_beads`). Versioning is semantic, measured on the public API.

## [2.0.0] - Unreleased

### Moved to the Bead tool (breaking)
The code only the Bead dialog uses now lives in the Bead tool (`banxopen.bead`), so a change to the dialog no longer touches this shared library. SheetMetal keeps the rules every tool applies alike, and what a BA Bead *is*.
- `BeadTool`, `BlockContents`, `register_bead_core`, `edited_bead`, `create_curve_section` (`banxopen.sheetmetal.nx`) → `banxopen.bead.session` / `banxopen.bead.feature`.
- `BeadControls`, `BeadView`, `SpecPreview` and the dialog's decisions (`banxopen.sheetmetal`, `core/tools/bead_tool.py`) → `banxopen.bead.logic`.
- The preview, selection-to-chains, direction arrow, SPEC expressions and UF helpers (`nx_adapters/features.py`, `uf_modl.py`) → `banxopen.bead.preview`, `session`, `uf`.
- 71 Bead dialog messages leave `SheetMetalText` for `banxopen.bead.text.BeadText` (the mode, the selection list, the preferences label, Apply's blockers and warnings). `selection_via_pattern_suffix`, which nothing used, is gone.
- `apply_spec_name` moves to the Bead tool (only it renames a bead). `find_expression` moves to Foundation (`banxopen.foundation.nx`).

### Fixed
- **Breaking (BA Bead schema): a BA Bead stores its curves, not a Section.** `CURVES` (a tag array) replaces `SECTION`, and `bead_curves(feature)` replaces `bead_section` (`nx_beads`). The stored Section was built in code, and NX could not re-evaluate it once the model was rolled back (`Missing section string`). So Edit with Rollback showed no curves, and the bead failed to update after Cancel. This follows Siemens' TelescopeMirror, which stores its input curves. BA Beads made before this change must be deleted and made again (none were deployed).
- Refreshing the requirement expressions deletes its undo mark by its name (`DeleteUndoMark(mark, name)`, as Siemens' EditExpression sample does), not `None`, which NX's Python binding may refuse as it did for `CreateRequirementBuilder`.

### Added
- `banxopen.sheetmetal.nx_beads`: the BA Bead's identity (`BEAD_CF_CLASS`, `BEAD_SCHEMA` and its attribute names, `INTERNAL_BEAD_NAME`), `is_bead_feature`, `internal_bead`, `bead_section`, `section_curves`, `BeadAttributes`, `BeadTraceback`, `Traceback`, `NxBeadInventory`, `read_bead_geometry`, `feature_label`. Light on purpose (no services), so a custom feature's core library can import it.
- `banxopen.sheetmetal.nx` exports `read_body_profile` and `NxSheetMetalPreferences`. It imports its names directly now, instead of resolving them lazily; tests import it under `banxopen.foundation.testing.fake_nxopen`.
- `format_short` and `is_spec_data_failure` (`banxopen.sheetmetal`). The BA Bead core library imported `format_short` from here although it was never exported, so it could not have loaded even once its other import was fixed.

### Added (before the move; now in the Bead tool)
- **BA Bead custom feature** (`BANxOpen.CustomFeature.Bead`). Each bead is now an NX custom feature that owns one native sheet metal Bead as a hidden construction feature, so Edit with Rollback reopens the Bead dialog with its SPEC (proven by the spike on NX 2606):
  - `register_bead_core()` (`banxopen.sheetmetal.nx`) is the core library's `main`. Its PreUpdate callback creates the native bead, InternalFeaturePreUpdate re-drives its side and curves, CreateFeatureGeometry reports its errors, and Information shows the SPEC and values.
  - `edited_bead()`: the BA Bead Edit with Rollback opened the dialog on, or None.
  - `BEAD_CF_CLASS`: the class name for `CustomFeatureConfiguration.xml`.
  - The custom feature's height, radius and die radius are expressions whose formulas name the SPEC's shared `Bead_<SPEC>_*` expressions. Its SPEC is the user-attribute stamp, as before, now on the custom feature. Its name keeps the SPEC prefix: `B1005010-2_BA Bead(12)`.
- `BeadTool.open(controls, edited=...)`, `BeadTool.is_editing` and `BeadTool.initial_curve_sections()` (edit mode: a copy of the bead's curves for the curve block, so Cancel leaves the bead untouched).
- `SheetMetalServices.body_thicknesses(body_ids)`: many bodies' thicknesses in one pass over the part. `body_thickness_of` scans the part and re-reads the preferences on every call.

### Changed
- **Breaking:** sheet metal reads two folders, each found through Foundation with the variables read through NX: its standard files from `%STANDARDS_DIR%\SHEETMETAL` (`find_standards_folder`), and its config files from `%UGII_SITE_DIR%\Settings\SHEETMETAL` (`find_settings_folder`), where `sheetmetal-settings.json` (required) and `bead-settings.json` (optional) sit directly, without the `BA_NXOPEN_settings` subfolder. Both variables, and each folder name, are set in Foundation's `standards.json`. This replaces `SHEETMETAL` under `UGII_USER_DIR`, then GROUP, then SITE. No fallback: an unset variable, a missing standards folder, or a settings folder without `sheetmetal-settings.json` is a `FileNotFoundError` naming the variable and the folder. `SheetMetalConfigLocator` takes `read_variable` and `settings_directory`, and `SheetMetalServices.create` passes NX's reader (`nx_environment_variable`) and takes a `settings_directory`. `SEARCH_VARIABLES`, `ROOT_FOLDER_NAME` and `SETTINGS_FOLDER_NAME` are gone. `SheetMetalText.config_directory_not_found` is replaced by `sheetmetal_folder_expected` and `sheetmetal_settings_expected`.
- **Breaking:** a bead is a BA Bead custom feature. Plain native Bead features are no longer recognised by the dialog, the inventory, the Requirements or the material checks. They were never deployed. A bead's body and geometry are read off the native Bead it owns.
- **Breaking:** the Bead dialog has no feature block.
  - `BeadTool.selection_changed(curve_block_objects, controls)` drops the feature block argument.
  - `BlockContents` holds `curve_sections` only.
  - Apply creates one BA Bead per chain, or edits the one bead being edited. A bead is changed through Edit with Rollback, not by re-selecting its curves.
- In create mode, a chain whose curves already carry a bead blocks Apply and points to Edit with Rollback (`selection_curves_in_beads`, which replaces `selection_mixed_with_new_curves` and `selection_spans_beads`). An edit takes exactly one chain (`edit_takes_one_chain`). After a create Apply, the dialog clears its curve block.
- `BeadToolLogic.editing` (the edited bead's label) and the text `mode_editing_bead`, `bead_information`, `bead_update_failed`. `chain_error(bead_labels, text)` drops `new_curves`. `mode_begin`, `nothing_selected` and the bead-refusal fix no longer mention selecting bead features.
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
