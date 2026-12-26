"""`raw-literal-sweep` in one verify run (Story 6.9b; AD-10, AD-11, AD-12, AD-13; Story 6.10a: AD-24).

`plan_sweep` reads the run's targets once in the main process (candidates of the selected App scopes, shared files,
and for a narrow run only those of the Scope file; staged files from the index) through the one safe reader, leaves
out Framework token files and the App scopes that disable the Check, and keeps the text of each file to sweep
(`SweepRun.texts`). Each file is then swept where the run analyses it, in a worker process or in the main one
(`summarize`): what comes back is a `SweptSummary` (Issues and counts), never facts (Story 6.10a).

A file a Source adapter also reads gets the sweep Issues merged with its own before fingerprints and exceptions
(`merge_issues`), minus each literal a specialized Check already reported at the same file, line and start column
of the literal itself (a class token Issue sits at the class: the literal's column is found in its snippet). Every
other swept file is a file of its own (`SweepRun.rest`): its Issues, its `partialFiles` entry (not for an
`UNSUPPORTED` File UI, already unchecked) or `notRunFiles`.
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from ...kernel import ReasonCode, Status
from ..adapters import SourceAdapter
from ..checks import DESIGN_RULE_ID, LITERAL_FIELD, SWEEP_CHECK_ID, CheckContext, CheckDecl, sweep_issues
from ..css_literals import LengthKey
from ..file_results import LINES, UNANALYZED_CLASS_EXPRESSIONS, partial_lines
from ..fingerprint import SNIPPET_FIELD
from ..safe_read import SafeRead, read_project_file, too_large_reason
from ..scope import NAME_NOT_UTF8_REASON, is_utf8_name
from ..source_text import source_text
from ..unread_markup import NOT_READ, merged_not_read
from ..use_contrast import ScopePalette
from .scan import SWEEP_MAX_FILE_BYTES, TokenFile, long_line_reason, sweep_file

SWEPT_FILE_COUNT = "sweptFileCount"
NOT_TEXT_REASON = "refused: the content is not UTF-8 text"
_PARSE = ReasonCode.PARSE_ERROR_RECOVERED.code
_UNANALYZED = ReasonCode.CLASS_EXPRESSION_UNANALYZED.code


@dataclass
class SweepInputs:
    """What the run gives the sweep: targets (file -> App scope or None), staged content (None: read the disk), the
    token file test, and the App scopes that disable the Check."""

    root: Path
    targets: Mapping[str, str | None]
    staged: Mapping[str, bytes] | None
    token_file: TokenFile | None
    disabled_in: Collection[str] = ()
    selected_scopes: Sequence[str] = ()
    disk_name: Callable[[str], str] = str


@dataclass
class SweptSummary:
    """The sweep's result for one file: its Issues and file-level counts, never its facts (Story 6.10a)."""

    suffix: str
    issues: list[dict[str, Any]] = field(default_factory=list)
    unanalyzed: list[int] = field(default_factory=list)  # the line of each place not read
    recovered: bool = False
    not_run: bool = False
    sources: dict[str, list[str]] = field(default_factory=dict)  # Story 7.6a: file Reason code -> lexer or adapter
    not_read: list[str] = field(default_factory=list)  # `unread_markup`


def summarize(root: Path, text: str, rel: str, owner: str | None, structural: frozenset[LengthKey],
              adapter: SourceAdapter | None, known: frozenset[str], definitions: bool = False,
              contrast: ScopePalette | None = None) -> SweptSummary:
    """Sweep one file and keep only what the run needs (`adapter`: see `scan.sweep_file`; `definitions`: a
    `tokenSources` file of a Token bridge in use, Story 7.1a)."""
    swept = sweep_file(text, rel, owner, structural, adapter)
    issues = sweep_issues(swept.facts, (), CheckContext(root, root / rel, known=known, token_definitions=definitions,
                                                         contrast=contrast))
    return SweptSummary(PurePosixPath(rel).suffix.lower(), issues, swept.unanalyzed, swept.recovered, swept.not_run,
                        swept.sources, swept.not_read)


def merge_issues(swept: SweptSummary | None, raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if swept is None:
        return raw
    reported = _reported(raw)
    return raw + [i for i in swept.issues if (i["line"], i["column"]) not in reported]


def merge_partial(rel: str, swept: SweptSummary | None, entry: dict[str, Any] | None) -> dict[str, Any] | None:
    if swept is None or not (swept.recovered or swept.unanalyzed):
        return entry
    codes = list(entry["reasonCodes"]) if entry is not None else []
    count = (entry[UNANALYZED_CLASS_EXPRESSIONS] if entry is not None else 0) + len(swept.unanalyzed)
    wanted = [c for c, on in ((_PARSE, swept.recovered or _PARSE in codes), (_UNANALYZED, count > 0)) if on]
    named = merged_not_read(entry.get(NOT_READ, ()) if entry is not None else (), swept.not_read)
    return {"file": rel, "status": Status.PARTIAL.value, "reasonCode": wanted[0], "reasonCodes": wanted,
            UNANALYZED_CLASS_EXPRESSIONS: count,
            LINES: partial_lines([*(entry[LINES] if entry is not None else ()), *swept.unanalyzed]),
            **({NOT_READ: named} if named else {})}


@dataclass
class SweepRun:
    inputs: SweepInputs
    texts: dict[str, tuple[str, str | None]] = field(default_factory=dict)  # file -> (text, App scope or None)
    files: dict[str, SweptSummary] = field(default_factory=dict)
    count: dict[str, int] = field(default_factory=dict)
    refused: dict[str, str] = field(default_factory=dict)  # file -> why it is refused (safe reader, line length, name)
    not_text: dict[str, str] = field(default_factory=dict)  # file -> why its content is no text (not UTF-8)

    @property
    def ran(self) -> bool:
        return bool(self.texts)

    def collect(self, swept: Mapping[str, SweptSummary | None]) -> None:
        """The summaries of the swept files, as the run analysed them."""
        for rel in self.texts:
            summary = swept.get(rel)
            if summary is not None:
                self.files[rel] = summary
                self.count[summary.suffix] = self.count.get(summary.suffix, 0) + 1

    def rest(self, done: Collection[str]) -> Iterator[tuple[str, SweptSummary, list[dict[str, Any]]]]:
        """(file, summary, Issues) of each swept file no Source adapter read, in path order."""
        for rel in sorted(set(self.files) - set(done)):
            yield rel, self.files[rel], self.files[rel].issues

    def ran_ids(self) -> set[str]:
        return {SWEEP_CHECK_ID} if self.ran else set()

    def fields(self) -> dict[str, Any]:
        return {SWEPT_FILE_COUNT: dict(sorted(self.count.items()))}


def disabled_scopes(disabled: Mapping[str, Sequence[Mapping[str, str]]]) -> set[str]:
    """App scopes whose `checks.raw-literal-sweep.enabled` is false (`disabled_checks.selected_disabled`)."""
    return {name for name, items in disabled.items() if any(d["checkId"] == SWEEP_CHECK_ID for d in items)}


def _reported(raw: Sequence[Mapping[str, Any]]) -> set[tuple[int, int]]:
    """Positions of the raw-value literals the specialized Checks reported (the literal's own start column)."""
    out: set[tuple[int, int]] = set()
    for i in raw:
        if i.get("ruleId") != DESIGN_RULE_ID or "line" not in i or "column" not in i:
            continue
        out.add((i["line"], i["column"]))
        literal, snippet = str(i.get(LITERAL_FIELD) or ""), str(i.get(SNIPPET_FIELD) or "")
        at = snippet.lower().find(literal) if literal else -1
        if at > 0:
            out.add((i["line"], i["column"] + at))
        # Merge of Epic 7: an `Unknown token` inside a colour function is reported at its `var()`; the sweep hit of
        # that function starts at the value (`hsl(var(--x))`), the same place.
        value = str(i.get("value") or "")
        start = snippet.find(value) if value else -1
        if 0 <= start < at and literal and snippet.find(literal, start) == at:
            out.add((i["line"], i["column"] - (at - start)))
    return out


def _read(inputs: SweepInputs, rel: str) -> SafeRead:
    """The file's bytes through the one safe reader (staged: the index blob, capped the same way)."""
    if inputs.staged is None:
        return read_project_file(inputs.root, inputs.disk_name(rel), SWEEP_MAX_FILE_BYTES)
    data = inputs.staged.get(rel)
    if data is not None and len(data) > SWEEP_MAX_FILE_BYTES:
        return SafeRead(refused=too_large_reason(SWEEP_MAX_FILE_BYTES))
    return SafeRead(data=data)


def plan_sweep(inputs: SweepInputs, checks: Sequence[CheckDecl]) -> SweepRun:
    out = SweepRun(inputs)
    if not any(c.check_id == SWEEP_CHECK_ID for c in checks):
        return out  # `RULE_NOT_IN_RUNTIME`: listed in `checksNotRun` by the caller
    every_off = bool(inputs.selected_scopes) and set(inputs.selected_scopes) <= set(inputs.disabled_in)
    for rel, owner in inputs.targets.items():
        if (owner in inputs.disabled_in) or (owner is None and every_off):
            continue  # Story 5.5: `checks.raw-literal-sweep.enabled: false` (gap `CHECKS_DISABLED`)
        if not is_utf8_name(inputs.disk_name(rel)):
            out.refused[rel] = NAME_NOT_UTF8_REASON  # `rel` is not its real name: listed under it, never read
            continue
        got = _read(inputs, rel)
        if got.refused is not None:
            out.refused[rel] = got.refused
            continue
        data = got.data
        if data is None or (inputs.token_file is not None and inputs.token_file(rel, data)):
            continue  # deleted, or a Framework token file of the pinned Runtime (Story 6.8)
        try:
            text = source_text(data)
        except UnicodeDecodeError:
            out.not_text[rel] = NOT_TEXT_REASON  # `scan_work.work_items`: refused, or bad input of a Source adapter
            continue
        too_long = long_line_reason(text, PurePosixPath(rel).suffix.lower())
        if too_long is not None:
            out.refused[rel] = too_long  # security review: never lexed, `NOT_RUN`
            continue
        out.texts[rel] = (text, owner)
    return out
