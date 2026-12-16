"""Which visual preset a recorded token export was rendered with (A6-R1; FR-23; AD-6, AD-8).

The Lock records an export's format and path, not its preset, and `--preset` may differ from the config. `rollback`
therefore reads it off the bytes: the presets whose render, by a Runtime this project holds (installed, or a Backup
slot), equals the export file, or the hash the Ownership manifest recorded when the file is gone or edited (the edited
file is refused later by `plan_export_writes`). The slot's render of that preset is what gets written. No match, a preset
the slot does not have, or presets the slot renders differently: refused before any write, never the default preset.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path

from ..kernel import ConflictError, UxuiError, sha256_bytes
from .planner.drift import MODIFIED_MANAGED_FIELD

# A Runtime tree -> format -> preset -> export text (`tokens.runtime_export_variants`, bound by `cli`).
ExportVariants = Callable[[Path], Mapping[str, Mapping[str, str]]]
# What a broken token source raises while it is rendered: that tree then identifies no preset.
_RENDER_ERRORS = (UxuiError, OSError, KeyError, ValueError, TypeError)
_AGAIN = ("run `uxui tokens export --format {fmt} --out <dir> --preset <name> --apply` with the preset you want, "
          "then roll back again")


def _presets(trees: Iterable[Path], variants: ExportVariants, fmt: str, hashes: Sequence[str]) -> frozenset[str]:
    """Presets of the first hash any tree renders."""
    rendered = []
    for tree in trees:
        try:
            rendered.append(variants(tree).get(fmt, {}))
        except _RENDER_ERRORS:
            continue
    for wanted in hashes:
        found = frozenset(name for one in rendered for name, text in one.items()
                          if sha256_bytes(text.encode("utf-8")) == wanted)
        if found:
            return found
    return frozenset()


def slot_export_text(fmt: str, rel: str, hashes: Sequence[str], *, slot_vendor: Path, trees: Iterable[Path],
                     variants: ExportVariants) -> str:
    """The slot Runtime's export of `fmt` in the preset of the export now at `rel` (module text). `hashes`: SHA-256 of
    the file, then of its manifest entry; `trees`: the other Runtimes of the project."""
    slot = variants(slot_vendor)[fmt]
    presets = _presets([slot_vendor, *trees], variants, fmt, hashes)
    if not presets:
        raise ConflictError(f"Rollback refused: the visual preset of the {fmt} token export {rel} is unknown (its bytes "
                            f"match no export of a Runtime this project holds); {_AGAIN.format(fmt=fmt)}",
                            reason_code="MODIFIED_MANAGED_FILE", paths=[rel], fields={MODIFIED_MANAGED_FIELD: [rel]})
    texts = {slot[name] for name in presets if name in slot}
    if len(texts) != 1:
        why = "does not have" if not texts else "renders differently for"
        raise ConflictError(f"Rollback refused: the Backup slot {why} the visual preset of {rel} "
                            f"({', '.join(sorted(presets))}); {_AGAIN.format(fmt=fmt)}", paths=[rel])
    return texts.pop()
