"""Extended Trust catalog for tests that call a write service in-process (Story 2.10b, AD-4).

`trusting(*zips)` = the catalog bundled with this CLI plus the Runtime of each given consumer ZIP (fake Release
artifacts, `two_releases` bundles). In-process callers pass it as `trust_catalog=`; subprocess callers go through
`tests.ledger.cli.run_cli`, which extends the catalog itself. No environment variable or flag is involved.
"""
from __future__ import annotations

import os
from pathlib import Path

from tests.ledger.fake_release import zip_runtime
from uxui_cli.frameworkdata import TrustCatalog, bundled_runtime_digest
from uxui_cli.main import bundled_trust_catalog


def trusting(*zips: str | os.PathLike[str]) -> TrustCatalog:
    runtimes = {digest: version for version, digest in (zip_runtime(Path(z)) for z in zips)}
    return bundled_trust_catalog().extended(runtimes)


def own_payload_trust() -> str:
    """Trust level verify gives a Runtime that is this CLI's own payload (AD-4, `runtime_trust`): `catalog` on a
    release commit, where `tools/trust_catalog.py add` listed the payload's digest for VERSION, else `local-dev`
    (a development commit after the release builds another digest)."""
    return "catalog" if bundled_runtime_digest() in bundled_trust_catalog().digests else "local-dev"
