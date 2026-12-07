"""BANxOpen SheetMetal: NX API, for a tool's entry point. Needs NX (tests use
`banxopen.foundation.testing.fake_nxopen`).

    started = SheetMetalServices.create(ctx)
    if not started.ok:
        ...                                    # show started.message and stop
    services = started.value
    engine = MaterialEngine.create(ctx, services.material_modules)   # the Material Assignment dialog
"""

from __future__ import annotations

from banxopen.sheetmetal.nx_adapters.services import SheetMetalServices

__all__ = ["SheetMetalServices"]
