"""Every NXOpen.UF call the sheet metal library makes, in one place.

NX 2412 ships no Python stubs for `NXOpen.UF`, so neither pyright nor the tests can check these. Each function states
the Python shape it assumes; `scripts/smoke_sheetmetal.py` prints what NX actually returns. [verify] marks an
assumption not yet confirmed in NX.

Python spreads UF_MODL over several UFSession attributes (Modeling, Modl, ModlFeatures, ModlGeneral, ModlSmd, ModlUi),
where C# has them all on UFSession.Modl, and the core UF_* calls are on `Uf`, not `UF`: a C# call cannot be ported as
is. The owner of each call below was read off the method tables in NX 2412's NXOpen_UF.pyd; the smoke script's [4a]
step confirms them in the running NX. A tag is a plain int in Python (no `NXOpen.Tag`), so the null tag is 0.
"""

# pyright: reportAttributeAccessIssue=false, reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportArgumentType=false, reportMissingImports=false

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Final

NULL_TAG: Final = 0

Point = tuple[float, float, float]


def curve_point(uf: Any, curve_tag: Any, parameter: float) -> Point:
    """UF_MODL_ask_curve_props at a normalised parameter (0 start, 1 end). On UFSession.ModlGeneral, not Modl (an
    AttributeError in 2606); the binding's docstring gives AskCurveProps(curveId, parm) returning
    (point, tangent, pNorm, bNorm, torsion, radOfCur)."""
    result = uf.ModlGeneral.AskCurveProps(curve_tag, parameter)
    point = result[0]
    return float(point[0]), float(point[1]), float(point[2])


def nearest_face_normal(uf: Any, face_tags: Sequence[Any], point: Point) -> Point | None:
    """The normal of the face nearest `point`, at the nearest point on it, or None when there are no faces. All three
    are on UFSession.Modeling, not Modl (an AttributeError in 2606). The binding's docstrings: AskMinimumDist(object1,
    object2, guess1Given, guess1, guess2Given, guess2) returns (minDist, ptOnObj1, ptOnObj2); AskFaceParm(faceId,
    refPnt) returns (parm, facePnt); AskFaceProps(faceId, param) returns (point, u1, v1, u2, v2, unitNorm, radii)."""
    nearest: tuple[float, Any, Any] | None = None
    for face in face_tags:
        distance, on_face, _ = uf.Modeling.AskMinimumDist(face, NULL_TAG, 0, [0.0, 0.0, 0.0], 1, list(point))
        if nearest is None or distance < nearest[0]:
            nearest = (distance, face, on_face)
    if nearest is None:
        return None
    _, face, on_face = nearest
    parameter, _ = uf.Modeling.AskFaceParm(face, on_face)
    normal = uf.Modeling.AskFaceProps(face, parameter)[5]
    return float(normal[0]), float(normal[1]), float(normal[2])


def fail_message(uf: Any, code: int) -> str:
    """UF_get_fail_message, on UFSession.Uf. [verify] Python returns the message string."""
    return str(uf.Uf.GetFailMessage(code))


def is_deleted(uf: Any, tag: Any) -> bool:
    """UF_OBJ_ask_status is UF_OBJ_DELETED, or NX will not say (treated as deleted). Not "not alive": a temporary
    object, such as the Section a curve block builds while its dialog is open, is not alive but is still in use.
    [verify] Python returns the status as an int."""
    import NXOpen
    import NXOpen.UF

    try:
        return int(uf.Obj.AskStatus(tag)) == NXOpen.UF.UFConstants.UF_OBJ_DELETED
    except NXOpen.NXException:
        return True
