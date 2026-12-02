# Changelog

All notable changes to the public API (`banxopen.sheetmetal`, `banxopen.sheetmetal.nx`). Versioning is semantic, measured on the public API.

## [1.0.0] - Unreleased (first release to users)

The first release of BANxOpen SheetMetal to users, shipped with the Material Assignment tool. From here on, versions follow semantic versioning measured on the public API.

### Removed before the first release
- The Bead dialog's code (`BeadTool`, `BeadControls`, `BeadView`, `SpecPreview`, `create_curve_section`, the preview, selection and UF helpers, and the dialog's messages in `SheetMetalText`). It belongs to the Bead tool, which ships later. SheetMetal keeps what every tool applies alike, including the bead inventory and traceback that Material Assignment's bead constraint reads. This also removes `import NXOpen.Features.SheetMetal`, which fails in some NX interpreters.
- `banxopen.sheetmetal.nx` imports its names directly instead of resolving them lazily; tests import it under Foundation's `fake_nxopen`.


### Fixed
- Refreshing the requirement expressions deletes its undo mark by its name (`DeleteUndoMark(mark, name)`, as Siemens' EditExpression sample does), not `None`, which NX's Python binding may refuse as it did for `CreateRequirementBuilder`.

### Added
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
