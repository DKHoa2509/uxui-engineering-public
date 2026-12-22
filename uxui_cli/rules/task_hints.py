"""The Task hint keyword table (FR-26; AD-4, AD-15, AD-22; Story 9.1) and the one Task hint matcher.

`rules` owns the table: the data file `governance/task-hints.json` (`schemaVersion` 1, JSON Schema
`task-hints.schema.json` shipped with this package) travels in the Runtime, so it is read from the
`OpenedRuntime` that `frameworkdata.open_runtime` returned. Runtimes released before the table existed
(`4.0.0-alpha.1`, `4.0.0-alpha.2`) do not hold it; their Rules are then matched with the table of the CLI
install's own payload (`open_bundled_runtime`), never with a table the project declares.

`match_task_hint` is the only matcher: whole words, multi-word keywords only as adjacent words in order,
an unaccented hint word also matches the accented keyword word (`bang du lieu` ~ `bảng dữ liệu`). Story 9.3: the
longest keyword wins, so a keyword whose every occurrence lies inside a longer matched keyword does not count
(`design tokens` selects the `tokens` group, not `design`; `biến thiết kế` not `thiết kế`). English `in an` and
Vietnamese `ai` (who) are not the keywords `in ấn` and `ai` (`hint_homographs`).
"""
from __future__ import annotations

from dataclasses import dataclass
from importlib import resources
from typing import Any

from jsonschema import Draft202012Validator

from ..frameworkdata import OpenedRuntime, open_bundled_runtime
from ..kernel import InvalidError, parse_json
from .hint_homographs import is_other_word
from .hint_text import HintWord, normalize_task_hint

TASK_HINTS_SCHEMA_VERSION = 1
# Runtime path of the table and the package-data name of its JSON Schema (AD-22: both owned by `rules`).
TASK_HINTS_FILE = "governance/task-hints.json"
TASK_HINTS_SCHEMA_NAME = "task-hints.schema.json"
# A target ending with this character is a Rule group prefix (`TBL-`); any other target is one Rule ID.
PREFIX_END = "-"
# Reason code of a table that breaks its schema (exit 2, as every other unsupported Framework data format).
TABLE_INVALID_CODE = "UNSUPPORTED_SCHEMA"


@dataclass(frozen=True)
class HintKeyword:
    group: str
    text: str
    words: tuple[HintWord, ...]


@dataclass(frozen=True)
class TaskHintTable:
    """Parsed keyword table: groups (id → targets) and every keyword in table order."""

    groups: dict[str, tuple[str, ...]]
    keywords: tuple[HintKeyword, ...]


@dataclass(frozen=True)
class TaskHintMatch:
    """Result of `match_task_hint`: matched keywords, their groups and the Rule targets those select."""

    keywords: tuple[str, ...]
    groups: tuple[str, ...]
    targets: tuple[str, ...]

    def selects(self, rule_id: str) -> bool:
        rid = rule_id.upper()
        return any(rid.startswith(t) if t.endswith(PREFIX_END) else rid == t for t in self.targets)


def task_hints_schema() -> dict[str, Any]:
    text = resources.files(__package__).joinpath(TASK_HINTS_SCHEMA_NAME).read_text(encoding="utf-8")
    schema: dict[str, Any] = parse_json(text)
    return schema


def task_hints_errors(doc: Any) -> list[str]:
    """Schema errors of a keyword table, plus duplicate group ids and keywords (after normalization)."""
    validator = Draft202012Validator(task_hints_schema())
    errors = sorted(validator.iter_errors(doc), key=lambda e: [str(p) for p in e.path])
    out = [f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors]
    if out:
        return out
    seen_groups: set[str] = set()
    seen_words: dict[tuple[str, ...], str] = {}
    for group in doc["groups"]:
        if group["id"] in seen_groups:
            out.append(f"groups: duplicate id {group['id']}")
        seen_groups.add(group["id"])
        for lang in sorted(group["keywords"]):
            for kw in group["keywords"][lang]:
                key = tuple(w.text for w in normalize_task_hint(kw))
                if not key:
                    out.append(f"groups/{group['id']}/keywords/{lang}: keyword {kw!r} has no word")
                elif key in seen_words:
                    out.append(f"groups/{group['id']}/keywords/{lang}: keyword {kw!r} also in {seen_words[key]}")
                else:
                    seen_words[key] = f"{group['id']}/{lang}"
    return out


def parse_task_hints(doc: Any) -> TaskHintTable:
    errors = task_hints_errors(doc)
    if errors:
        raise InvalidError(f"Invalid {TASK_HINTS_FILE}: " + "; ".join(errors), reason_code=TABLE_INVALID_CODE)
    groups = {g["id"]: tuple(g["targets"]) for g in doc["groups"]}
    keywords = tuple(
        HintKeyword(g["id"], kw, normalize_task_hint(kw))
        for g in doc["groups"] for lang in sorted(g["keywords"]) for kw in g["keywords"][lang]
    )
    return TaskHintTable(groups, keywords)


def load_task_hints(runtime: OpenedRuntime) -> TaskHintTable:
    """The keyword table of `runtime`; a Runtime released without one uses the CLI install's own table."""
    source = runtime if runtime.has(TASK_HINTS_FILE) else open_bundled_runtime()
    return parse_task_hints(source.read_json(TASK_HINTS_FILE))


def _word_matches(hint: HintWord, keyword: HintWord) -> bool:
    return hint.text == keyword.text or (hint.unaccented and hint.folded == keyword.folded)


def _spans(hint: tuple[HintWord, ...], keyword: tuple[HintWord, ...]) -> list[range]:
    """Word positions of every occurrence of `keyword` in `hint` (adjacent words, in order)."""
    n = len(keyword)
    return [
        range(i, i + n) for i in range(len(hint) - n + 1)
        if all(_word_matches(hint[i + j], keyword[j]) for j in range(n)) and not is_other_word(hint, range(i, i + n))
    ]


def _inside_longer(span: range, others: list[range]) -> bool:
    return any(len(o) > len(span) and o.start <= span.start and span.stop <= o.stop for o in others)


def match_task_hint(task: str, table: TaskHintTable) -> TaskHintMatch:
    """Keywords of `table` found in `task` as whole words, their groups and Rule targets (table order).

    Story 9.3: a keyword counts only where it is not inside a longer matched keyword (longest match wins).
    """
    hint = normalize_task_hint(task)
    found = [(kw, _spans(hint, kw.words)) for kw in table.keywords if kw.words]
    found = [(kw, spans) for kw, spans in found if spans]
    every = [s for _, spans in found for s in spans]
    hits = [kw for kw, spans in found if any(not _inside_longer(s, every) for s in spans)]
    groups = tuple(dict.fromkeys(kw.group for kw in hits))
    targets = tuple(dict.fromkeys(t for g in groups for t in table.groups[g]))
    return TaskHintMatch(tuple(kw.text for kw in hits), groups, targets)
