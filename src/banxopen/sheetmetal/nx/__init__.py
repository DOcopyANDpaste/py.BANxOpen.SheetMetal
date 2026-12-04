"""BANxOpen SheetMetal: NX API, for a tool's entry point and its NX session. Needs NX (tests use
`banxopen.foundation.testing.fake_nxopen`).

    started = SheetMetalServices.create(ctx)
    if not started.ok:
        ...                                    # show started.message and stop
    services = started.value
    engine = MaterialEngine.create(ctx, services.material_modules)   # the Material Assignment dialog

What a BA Bead is (identity, stamp, inventory) is in `banxopen.sheetmetal.nx_beads`, which a custom feature's core
library can import without pulling in these services.
"""

from __future__ import annotations

from banxopen.sheetmetal.nx_adapters.preferences import NxSheetMetalPreferences, read_body_profile
from banxopen.sheetmetal.nx_adapters.services import SheetMetalServices

__all__ = ["NxSheetMetalPreferences", "SheetMetalServices", "read_body_profile"]
