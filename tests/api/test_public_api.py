"""The public API: the pure one imports without NX; the NX ones import under the NXOpen stand-in, and `nx_beads` stays
light enough for a custom feature's core library."""

from __future__ import annotations

import importlib
import sys

import banxopen.sheetmetal as sheetmetal
from banxopen.foundation.testing import fake_nxopen


def test_every_exported_name_exists():
    missing = [name for name in sheetmetal.__all__ if not hasattr(sheetmetal, name)]
    assert not missing


def test_the_nx_api_lists_its_names_and_each_exists():
    with fake_nxopen():
        nx = importlib.import_module("banxopen.sheetmetal.nx")
        assert set(nx.__all__) == {"NxSheetMetalPreferences", "SheetMetalServices", "read_body_profile"}
        assert all(hasattr(nx, name) for name in nx.__all__)


def test_the_bead_identity_api_exists_and_loads_no_services():
    with fake_nxopen():
        nx_beads = importlib.import_module("banxopen.sheetmetal.nx_beads")
        assert all(hasattr(nx_beads, name) for name in nx_beads.__all__)
        assert "banxopen.sheetmetal.nx_adapters.services" not in sys.modules
        assert "banxopen.materials.nx" not in sys.modules


def test_every_nx_module_imports():
    with fake_nxopen():
        for module in ("preferences", "requirements", "services", "beads", "bead_feature_class"):
            importlib.import_module(f"banxopen.sheetmetal.nx_adapters.{module}")


def test_the_tool_facades_are_pure():
    assert sheetmetal.SheetMetalAssignmentSupport.__module__ == "banxopen.sheetmetal.core.tools.assignment_support"


def test_a_ba_bead_stores_its_curves_as_a_tag_array_not_a_section():
    """A Section built in code could not be re-evaluated after Edit with Rollback's rollback (NX 2606)."""
    from banxopen.foundation import CustomAttributeKind

    with fake_nxopen():
        nx_beads = importlib.import_module("banxopen.sheetmetal.nx_beads")
        spec = nx_beads.BEAD_SCHEMA.attribute(nx_beads.CURVES)
        assert spec.kind is CustomAttributeKind.TAG_ARRAY and spec.mandatory_input
        assert all(a.kind is not CustomAttributeKind.TAG for a in nx_beads.BEAD_SCHEMA.attributes)
