"""Task hint quality measures (Story 9.3; FR-26, FR-56; AD-15, AD-19, AD-22).

Pure helpers over the label files of this folder, the Workflow contract and the Rule index; the tests in
`tests/test_task_hint_quality.py` feed them the matcher's output. Standard library only.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SKILL_LABELS_FILE = HERE / "skill-default-hints.json"
QUESTION_SET_FILE = HERE / "labeled-questions.json"
# The Workflow contract field of a Skill's default Task hint: `defaultTaskHint` from contract schema v2
# (Story 8.2, feat/r2-epic8); alpha.1 (schema v1) names it `task`.
HINT_FIELDS = ("defaultTaskHint", "task")
PROFILE_FIELD = "defaultProfile"
# Story 9.3 AC 1: a Skill whose default Profile is `all` is measured on a fixture with this Profile.
ALL_PROFILES = "all"
ALL_PROFILES_FIXTURE = "saas-erp-crm"
# Last `-` of a Rule ID separates its group prefix from its number (`A11Y-001` -> `A11Y`).
GROUP_SEPARATOR = "-"


@dataclass(frozen=True)
class SkillDefault:
    name: str
    task_hint: str
    profile: str  # the fixture Profile: `all` is already mapped to ALL_PROFILES_FIXTURE


@dataclass(frozen=True)
class Question:
    lang: str
    task: str
    profile: str
    expected: frozenset[str]


@dataclass(frozen=True)
class Score:
    precision: float
    recall: float
    wrong: tuple[str, ...]  # one line per question whose groups differ from its label


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def rule_group(rule_id: str) -> str:
    return rule_id.rsplit(GROUP_SEPARATOR, 1)[0]


def skill_defaults(contract: dict[str, Any]) -> list[SkillDefault]:
    """Every Skill of the Workflow contract with its default Task hint and fixture Profile."""
    out = []
    for skill in contract["skills"]:
        hint = next((skill[f] for f in HINT_FIELDS if f in skill), None)
        if not isinstance(hint, str) or not hint.strip():
            raise ValueError(f"{skill.get('name')}: no default Task hint ({' / '.join(HINT_FIELDS)})")
        profile = skill[PROFILE_FIELD]
        out.append(SkillDefault(skill["name"], hint, ALL_PROFILES_FIXTURE if profile == ALL_PROFILES else profile))
    return out


def unlabeled_skills(defaults: list[SkillDefault], labels: dict[str, list[str]]) -> list[str]:
    return sorted(d.name for d in defaults if not labels.get(d.name))


def missing_must_groups(must_ids: list[str], expected: list[str]) -> list[str]:
    """Expected groups without a MUST Rule among `must_ids`."""
    got = {rule_group(r) for r in must_ids}
    return sorted(set(expected) - got)


def keyword_target_errors(table: dict[str, Any], rule_ids: list[str]) -> list[str]:
    """`<group>/<keyword> -> <target>` for each prefix matching no Rule and each Rule ID not in the index."""
    known = set(rule_ids)
    errors = []
    for group in table["groups"]:
        keywords = [kw for lang in sorted(group["keywords"]) for kw in group["keywords"][lang]]
        for target in group["targets"]:
            ok = any(r.startswith(target) for r in known) if target.endswith(GROUP_SEPARATOR) else target in known
            if not ok:
                errors.append(f"{group['id']}/{', '.join(keywords)} -> {target}")
    return errors


def questions(doc: dict[str, Any]) -> list[Question]:
    return [Question(q["lang"], q["task"], q["profile"], frozenset(q["expectedGroups"])) for q in doc["questions"]]


def micro_score(results: list[tuple[Question, frozenset[str]]]) -> Score:
    """Micro-averaged precision and recall of returned Rule groups against the labels, over every question."""
    hit = returned = expected = 0
    wrong = []
    for q, got in results:
        hit += len(got & q.expected)
        returned += len(got)
        expected += len(q.expected)
        if got != q.expected:
            wrong.append(f"[{q.lang}] {q.task!r} ({q.profile}): extra {sorted(got - q.expected)},"
                         f" missing {sorted(q.expected - got)}")
    precision = hit / returned if returned else 0.0
    recall = hit / expected if expected else 0.0
    return Score(precision, recall, tuple(wrong))
