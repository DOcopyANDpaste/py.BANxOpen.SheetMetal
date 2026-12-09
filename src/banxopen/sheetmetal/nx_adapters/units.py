"""Lengths at the NX boundary. NX hands out lengths in the part's units (mm in a metric part); every SPEC workbook,
material table row and requirement is in inches, the configuration unit. Lengths are converted here, where they enter
or leave NX, with NX's own unit conversion, so everything past this point (`model.thickness`, the logic, the text) is in
inches whatever the part's units."""

# pyright: reportAttributeAccessIssue=false, reportArgumentType=false, reportReturnType=false
# pyright: reportCallIssue=false, reportGeneralTypeIssues=false

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    import NXOpen

CONFIG_LENGTH_UNIT: Final = "Inch"
"""The configuration's length unit: NX's name for it (`UnitCollection.FindObject`)."""


def inch_unit(part: NXOpen.Part) -> Any:
    """The part's Inch unit, for expressions written in configuration values."""
    return part.UnitCollection.FindObject(CONFIG_LENGTH_UNIT)


def part_length_unit(part: NXOpen.Part) -> Any:
    """The part's own length unit (inch or mm): what lengths NX returns are in."""
    return part.UnitCollection.GetBase("Length")


def part_to_inches(part: NXOpen.Part, value: float) -> float:
    """A length NX returned (part units), in inches."""
    units = part.UnitCollection
    return float(units.Convert(part_length_unit(part), inch_unit(part), value))


def inches_to_part(part: NXOpen.Part, value: float) -> float:
    """A configuration length (inches), in the part's units, for an NX call that takes a literal value."""
    units = part.UnitCollection
    return float(units.Convert(inch_unit(part), part_length_unit(part), value))


def expression_in_inches(part: NXOpen.Part, expression: NXOpen.Expression) -> float:
    """A length expression's value in inches, from the expression's own unit (which need not be the part's)."""
    return float(part.UnitCollection.Convert(expression.Units, inch_unit(part), expression.Value))
