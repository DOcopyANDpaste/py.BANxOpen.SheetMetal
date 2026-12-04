"""NX smoke test for BANxOpen SheetMetal: the services, the preference reads, and that BA Bead custom features are
recognised with their internal native Bead. The Bead tool's own checks (UF calls, its core library, the dialog's view)
are in the Bead repo's scripts/smoke_bead.py.

Run in NX 2606 with a sheet metal part open (File > Execute > Journal, Alt+F8). The Foundation, Materials and SheetMetal
src folders must be importable: this script adds them when run from the repo.

Read-only:
  1. SheetMetalServices.create (config root, standards file, bead settings)
  2. Standards and the part's Sheet Metal Preferences
  3. every feature's FeatureType and whether it is a BA Bead; each BA Bead's internal Bead, stamp and geometry
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
for src in (_REPO / "src", _REPO.parent / "BANxOpen.Foundation" / "src", _REPO.parent / "BANxOpen.Materials" / "src"):
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))

import NXOpen  # noqa: E402

from banxopen.foundation.nx import NxSessionContext, install_nx_logging  # noqa: E402
from banxopen.sheetmetal.nx import SheetMetalServices  # noqa: E402
from banxopen.sheetmetal.nx_beads import (  # noqa: E402
    BeadAttributes,
    internal_bead,
    is_bead_feature,
    read_bead_geometry,
)


def main() -> None:
    session = NXOpen.Session.GetSession()
    lw = session.ListingWindow
    lw.Open()
    say = lw.WriteLine
    try:
        install_nx_logging(session)
        started = NxSessionContext.try_initialize()
        if not started.ok or started.value is None:
            say(f"[0] FAILED: {started.message}")
            return
        ctx = started.value

        created = SheetMetalServices.create(ctx)
        if not created.ok or created.value is None:
            say(f"[1] services FAILED: {created.error_code}: {created.message}")
            return
        services = created.value
        table = services.table
        say(f"[1] root={services.locator.root_directory} table={table.source_path} rows={len(table.rows)}")

        standards = services.spec_cache.list_standards()
        say(f"[2] standards: {[s.id for s in standards]}")
        say(f"    preferences: {services.read_part_preference()}")

        say("[3] features:")
        beads = []
        for feature in ctx.work_part.Features:
            kind, is_bead = feature.FeatureType, is_bead_feature(feature)
            say(f"      {feature.JournalIdentifier}: FeatureType={kind!r} bead={is_bead}")
            if is_bead:
                beads.append(feature)
        for bead in beads[:5]:
            internal = internal_bead(bead)
            say(f"      {bead.JournalIdentifier}: internal={internal.JournalIdentifier if internal else None}")
            say(f"        stamp={BeadAttributes.read_stamp(bead)}")
            say(f"        geometry={read_bead_geometry(ctx, bead, 0.0)}")
        say("Smoke test finished.")
    except Exception:  # report everything: this is a diagnostic journal
        say("Smoke test crashed:\n" + traceback.format_exc())


if __name__ == "__main__":
    main()
