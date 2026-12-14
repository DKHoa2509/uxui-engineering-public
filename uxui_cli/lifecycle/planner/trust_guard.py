"""Runtime trust check of `init`, `install` and `update` (AD-4, FR-4; Story 2.10b).

Pure: the command reads the Trust catalog (handed down from the console entry point) and the Runtime digest of the
CLI install's own payload, then the planner checks the staged tree with `frameworkdata.runtime_trust`, the same
function verify uses (Story 3.3). An untrusted tree stops the command before anything is written
(`UNTRUSTED_RUNTIME`, exit 4) unless the user passed `--allow-untrusted-runtime`; then the Lock records the override.

The digest checked is the one of the bytes that will be installed: every regular file of the staged tree
(`StagedRuntime.files`, no skip list; the Journal copies the whole staged tree), not the `MANIFEST.json` claim. A
tree whose files differ from its descriptor (an extra `__pycache__/` file, an unlisted file) is untrusted.
"""
from __future__ import annotations

from dataclasses import dataclass

from ...frameworkdata import (
    DESCRIPTOR_NAME,
    LOCK_TRUST_OVERRIDDEN,
    UNTRUSTED_RUNTIME,
    TrustCatalog,
    build_artifact_manifest,
    runtime_digest,
    runtime_trust,
)
from ...kernel import ConflictError
from .write_plan import StagedRuntime

# The explicit opt-in of `init`, `install` and `update` (AD-4); named in the refusal message.
ALLOW_UNTRUSTED_FLAG = "--allow-untrusted-runtime"


@dataclass(frozen=True)
class TrustPolicy:
    """What the planner checks a staged Runtime against."""

    catalog: TrustCatalog
    # AD-20 Runtime digest of the CLI install's bundled payload (`local-dev` level).
    payload_digest: str
    allow_untrusted: bool = False


def staged_tree_digest(runtime: StagedRuntime) -> str:
    """AD-20 digest of every staged file (descriptor left out, as in the Artifact manifest)."""
    files = {rel: digest for rel, digest in runtime.files.items() if rel != DESCRIPTOR_NAME}
    return runtime_digest(build_artifact_manifest(runtime.version, files))


def guard_runtime_trust(runtime: StagedRuntime, policy: TrustPolicy) -> str | None:
    """None for a trusted tree; the Lock's override marker when an untrusted tree is allowed; else refuse."""
    tree = staged_tree_digest(runtime)
    level = UNTRUSTED_RUNTIME
    if tree == runtime.runtime_digest:  # the descriptor describes exactly the bytes staged
        level = runtime_trust(tree, policy.catalog, payload_digest=policy.payload_digest)
    if level != UNTRUSTED_RUNTIME:
        return None
    if policy.allow_untrusted:
        return LOCK_TRUST_OVERRIDDEN
    raise ConflictError(
        f"Runtime {runtime.version} (staged tree digest {tree}, descriptor digest {runtime.runtime_digest}) is not in "
        "the Trust catalog of this CLI and is not its own payload; nothing was written. Install a released artifact, "
        f"or pass {ALLOW_UNTRUSTED_FLAG} to install it anyway (the Lock records the override)",
        reason_code=UNTRUSTED_RUNTIME,
    )
