"""The public API: the pure one imports without NX; the NX one, and every NX module, imports under the NXOpen
stand-in, which is what catches a wrong import name without NX."""

from __future__ import annotations

import importlib

import pytest

import banxopen.sheetmetal as sheetmetal
from banxopen.foundation.testing import fake_nxopen


def test_every_exported_name_exists():
    missing = [name for name in sheetmetal.__all__ if not hasattr(sheetmetal, name)]
    assert not missing


def test_the_nx_api_imports_without_nx_and_lists_its_names():
    nx = importlib.import_module("banxopen.sheetmetal.nx")
    assert set(nx.__all__) == {
        "BEAD_CF_CLASS",
        "BeadTool",
        "BlockContents",
        "SheetMetalServices",
        "create_curve_section",
        "edited_bead",
        "register_bead_core",
    }


@pytest.mark.parametrize("module", ["beads", "preferences", "requirements", "services"])
def test_every_nx_module_imports(module: str):
    with fake_nxopen():
        importlib.import_module(f"banxopen.sheetmetal.nx_adapters.{module}")


def test_the_tool_facades_are_pure():
    assert sheetmetal.SheetMetalAssignmentSupport.__module__ == "banxopen.sheetmetal.core.tools.assignment_support"
