"""Lengths at the NX boundary: NX's values are in the part's units, the configuration's in inches."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from banxopen.foundation.testing import fake_nxopen

_MM_PER_INCH = 25.4


@dataclass(frozen=True)
class _Unit:
    name: str


class _Units:
    """Stands in for NXOpen.UnitCollection: Inch and MilliMeter, the part's base length unit given."""

    def __init__(self, base: str) -> None:
        self._units = {"Inch": _Unit("Inch"), "MilliMeter": _Unit("MilliMeter")}
        self._base = base

    def FindObject(self, name: str) -> _Unit:  # noqa: N802  (NX's name)
        return self._units[name]

    def GetBase(self, measure: str) -> _Unit:  # noqa: N802
        assert measure == "Length"
        return self._units[self._base]

    def Convert(self, source: _Unit, target: _Unit, value: float) -> float:  # noqa: N802
        if source == target:
            return value
        return value / _MM_PER_INCH if source.name == "MilliMeter" else value * _MM_PER_INCH


def _part(base: str) -> SimpleNamespace:
    return SimpleNamespace(UnitCollection=_Units(base))


def _units_module():
    return importlib.import_module("banxopen.sheetmetal.nx_adapters.units")


def test_a_metric_parts_lengths_are_converted_to_and_from_inches():
    with fake_nxopen():
        units = _units_module()
        part = _part("MilliMeter")
        assert units.part_to_inches(part, 0.508) == pytest.approx(0.02)
        assert units.inches_to_part(part, 0.0625) == pytest.approx(1.5875)


def test_an_inch_parts_lengths_pass_through():
    with fake_nxopen():
        units = _units_module()
        part = _part("Inch")
        assert units.part_to_inches(part, 0.02) == 0.02
        assert units.inches_to_part(part, 0.0625) == 0.0625


def test_an_expression_is_read_in_its_own_unit_not_the_parts():
    with fake_nxopen():
        units = _units_module()
        part = _part("Inch")  # a metric expression in an inch part still reads in inches
        expression = SimpleNamespace(Units=_Unit("MilliMeter"), Value=1.5875)
        assert units.expression_in_inches(part, expression) == pytest.approx(0.0625)


def test_the_configuration_unit_is_inches():
    with fake_nxopen():
        assert _units_module().CONFIG_LENGTH_UNIT == "Inch"
