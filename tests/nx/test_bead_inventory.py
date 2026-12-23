"""The bead inventory under Edit with Rollback, with the NXOpen stand-in and plain fake features."""

from __future__ import annotations

import importlib
from types import SimpleNamespace
from typing import Any

import pytest

from banxopen.foundation.testing import fake_nxopen

BODY = "body-1"


def _feature(tag: int, timestamp: int, spec_id: str, *, has_body: bool) -> Any:
    return SimpleNamespace(
        Tag=tag,
        Timestamp=timestamp,
        spec_id=spec_id,
        native=SimpleNamespace(GetBodies=lambda: [SimpleNamespace(id=BODY)] if has_body else []),
        GetFeatureName=lambda: f"BA Bead({tag})",
    )


def _inventory(monkeypatch: pytest.MonkeyPatch, features: list[Any], current: Any) -> Any:
    module = importlib.import_module("banxopen.sheetmetal.nx_adapters.beads")
    monkeypatch.setattr(module, "is_bead_feature", lambda f: hasattr(f, "spec_id"))
    monkeypatch.setattr(module, "internal_bead", lambda f: f.native)
    monkeypatch.setattr(module, "BodyResolver", SimpleNamespace(body_id=lambda b: b.id))
    traceback = SimpleNamespace(
        trace=lambda f: SimpleNamespace(
            existing_feature=None,
            result=SimpleNamespace(found=True, standard_id="STD", spec_id=f.spec_id, has_unstamped_feature=False),
        )
    )
    part = SimpleNamespace(Features=features, CurrentFeature=current)
    return module.NxBeadInventory(SimpleNamespace(work_part=part), traceback)


def test_edit_with_rollback_keeps_the_edited_bead_and_the_beads_after_it(monkeypatch: pytest.MonkeyPatch):
    """Editing BA Bead(5): NX rolls back to BA Bead(3), so 5 and 6 give no body. Left out, 5's new SPEC got no
    requirement and its old one was deleted (NX 2606 syslog, 2026-12-22)."""
    with fake_nxopen():
        bead3 = _feature(3, 3, "B-1", has_body=True)
        bead5 = _feature(5, 5, "B-3", has_body=False)
        bead6 = _feature(6, 6, "B-2", has_body=False)

        read = _inventory(monkeypatch, [bead3, bead5, bead6], current=bead3).read(BODY)

        assert [(s.spec_id, s.feature_key) for s in read.stamps] == [("B-1", "3"), ("B-3", "5"), ("B-2", "6")]


def test_a_bead_without_a_body_before_the_current_feature_stays_out(monkeypatch: pytest.MonkeyPatch):
    """Suppressed by the user, not rolled back."""
    with fake_nxopen():
        suppressed = _feature(2, 2, "B-9", has_body=False)
        bead3 = _feature(3, 3, "B-1", has_body=True)

        read = _inventory(monkeypatch, [suppressed, bead3], current=bead3).read(BODY)

        assert [s.spec_id for s in read.stamps] == ["B-1"]
