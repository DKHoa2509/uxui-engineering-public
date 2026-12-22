"""What recovery and `repair` may delete or put back (Epic 2 review HIGH 1; FR-5; AD-7, AD-8; LC-05). Pure.

The Framework zone holds user files too: every file under a Host Skill directory (the user's own Skills) and whole
instruction files (user text around the Managed block). A Journal's `createdHashes`, its `.complete` marker and the
preimages are written by whoever writes `.uxui/transactions/`, so they prove nothing. A file is deleted or replaced
only when the Framework recorded it:
- the Runtime directory and `.uxui/` (the Framework's own state) — always;
- any other zone file: its bytes equal the hash the Ownership manifest (read before recovery changes it) records, or
  the bytes of that path's Skill in a trusted Runtime tree (`recovery_proof.runtime_trusted`: installed Runtime,
  `runtime-pre-`, `runtime-new-`, alpha.1 `vendor-pre-`): a Host Skill projection. Both the bytes on disk and the
  preimage must be recorded; a missing file needs only the preimage;
- a `tokens export` output the zone admits by its file name alone (`zone.is_named_only`, any directory, so it may be
  the user's own `src/tokens.ts`): only its bytes equal an export rebuilt in memory from a trusted Runtime tree
  (`export_hashes`); the Ownership manifest never proves it (Story 6.8 follow-up);
- an instruction file (`CLAUDE.md`, `AGENTS.md`, ...): a preimage goes back only when its text outside the Managed
  block equals the file's (the Transaction changed only the block) and its block is none, the one on disk, the
  one the Ownership manifest records (`blockSha256`) or one rendered from the Lock / a trusted Runtime: a forged preimage never injects a block; a created one loses
  only its Managed block, and is deleted only when nothing else is left.
Anything else is kept and listed in `kept`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

from ..hosts import ALL_SKILL_DIRS, HOST_INSTRUCTION_FILES
from ..kernel import UxuiError, sha256_bytes
from .layout import VENDOR_REL
from .ownership_class import MANAGED, classify
from .managed_block import decode_instruction_file, locate_managed_block, remove_managed_block
from .zone import FRAMEWORK_STATE_DIR_REL, framework_zone

INSTRUCTION_FILES = frozenset(HOST_INSTRUCTION_FILES.values())
SKILL_DIRS = ALL_SKILL_DIRS  # Story 8.4: every directory a Host reads, `.gemini/skills` included
INTERNAL_DIRS = (VENDOR_REL, FRAMEWORK_STATE_DIR_REL)
DELETE, WRITE, KEEP = "delete", "write", "keep"
_ZONE = framework_zone()


def export_only(rel: str) -> bool:
    """`rel` is a `tokens export` output the zone admits by name alone: only `export_hashes` prove it."""
    return _ZONE.is_named_only(rel)


def skill_subpath(rel: str) -> str | None:
    """`rel` under a Host Skill directory → its path under a Runtime's `skills/`; None elsewhere."""
    for base in SKILL_DIRS:
        if rel.startswith(base + "/"):
            return rel[len(base) + 1:]
    return None


@dataclass(frozen=True)
class OwnershipProof:
    """What the Framework recorded writing: manifest file hashes and the Skill files of Runtime trees on disk."""

    manifest: Mapping[str, Any] = field(default_factory=dict)
    runtime_skills: tuple[Mapping[str, str], ...] = ()
    blocks: Mapping[str, str] = field(default_factory=dict)  # instruction file -> recorded `blockSha256`
    rendered_blocks: frozenset[str] = frozenset()  # SHA-256 of blocks `recovery_blocks` renders from trusted data
    # Story 6.8 follow-up: SHA-256 of every format's `tokens export` rebuilt from each trusted Runtime tree.
    export_hashes: frozenset[str] = frozenset()

    @staticmethod
    def internal(rel: str) -> bool:
        return any(rel == d or rel.startswith(d + "/") for d in INTERNAL_DIRS)

    def recorded(self, rel: str, data: bytes | None) -> bool:
        if data is None:
            return False
        sha = sha256_bytes(data)
        if export_only(rel):
            return sha in self.export_hashes
        if classify(rel, sha, self.manifest, ()) == MANAGED:
            return True
        sub = skill_subpath(rel)
        return sub is not None and any(tree.get(sub) == sha for tree in self.runtime_skills)


def recorded_manifest(manifest: object) -> dict[str, Any]:
    """The `files` entries of an Ownership manifest read leniently, in the form `classify` reads (anything malformed
    proves nothing and is left out)."""
    files = manifest.get("files") if isinstance(manifest, Mapping) else None
    if not isinstance(files, Mapping):
        return {"files": {}}
    return {"files": {rel: e for rel, e in files.items()
                      if isinstance(rel, str) and isinstance(e, Mapping) and "sha256" in e}}


def recorded_blocks(manifest: object) -> dict[str, str]:
    """`managedBlocks` of an Ownership manifest read leniently: instruction file -> `blockSha256`."""
    blocks = manifest.get("managedBlocks") if isinstance(manifest, Mapping) else None
    if not isinstance(blocks, Mapping):
        return {}
    return {rel: e["blockSha256"] for rel, e in blocks.items()
            if isinstance(rel, str) and isinstance(e, Mapping) and isinstance(e.get("blockSha256"), str)}


def _block(rel: str, data: bytes | None) -> str | None:
    """The Managed block text of an instruction file (None: no block; the caller has checked it decodes)."""
    if data is None:
        return None
    try:
        found = locate_managed_block(decode_instruction_file(data, rel), rel)
    except UxuiError:
        return None
    return None if found is None else found[2]


def _user_text(rel: str, data: bytes | None) -> str | None:
    """Text of an instruction file outside its Managed block, whitespace-trimmed; None when it cannot be told."""
    if data is None:
        return ""
    try:
        text = decode_instruction_file(data, rel)
        found = locate_managed_block(text, rel)
    except UxuiError:
        return None
    if found is None:
        return text.strip()
    s, e, _ = found
    return (text[:s] + text[e:]).strip()


def same_user_text(rel: str, a: bytes, b: bytes) -> bool:
    """Whether two versions of an instruction file hold the same user text (they may differ in the Managed block)."""
    mine = _user_text(rel, a) if rel in INSTRUCTION_FILES else None
    return mine is not None and mine == _user_text(rel, b)


def restore_decision(rel: str, current: bytes | None, preimage: bytes, proof: OwnershipProof) -> bool:
    """Whether the preimage may be written at `rel` (False: keep the file as it is and list it in `kept`)."""
    if current == preimage or proof.internal(rel):
        return True
    if rel in INSTRUCTION_FILES:
        mine = _user_text(rel, current)
        if mine is None or mine != _user_text(rel, preimage):
            return False
        block = _block(rel, preimage)
        if block is None or block == _block(rel, current):
            return True
        sha = sha256_bytes(block.encode("utf-8"))
        return sha == proof.blocks.get(rel) or sha in proof.rendered_blocks
    return (current is None or proof.recorded(rel, current)) and proof.recorded(rel, preimage)


def created_decision(rel: str, current: bytes, proof: OwnershipProof) -> tuple[str, bytes | None]:
    """What to do with a file a Transaction says it created: (`DELETE`|`WRITE` new bytes|`KEEP`, bytes)."""
    if proof.internal(rel) or proof.recorded(rel, current):
        return DELETE, None
    if rel not in INSTRUCTION_FILES:
        return KEEP, None
    try:
        rest, removed = remove_managed_block(current, rel=rel)
    except UxuiError:
        return KEEP, None
    if not removed:
        return KEEP, None
    return (DELETE, None) if rest is None else (WRITE, rest)
