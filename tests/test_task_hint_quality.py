"""Story 9.3 (FR-26, FR-56; AD-15, AD-19, AD-22): Task hint quality is measured, per Skill and on a question set.

- Every Skill of the Workflow contract (`workflows/workflow-contracts.json`) gets, for its default Task hint on a
  project fixture with its own default Profile (`all` -> `saas-erp-crm`), a MUST Rule of each group its label in
  `tests/rules/skill-default-hints.json` names. The Skill list, hints and Profiles come from the contract.
- Every target of the keyword table of `rules` exists in the Rule index (no `MBN-`).
- The labeled question set `tests/rules/labeled-questions.json` (>= 40, Vietnamese/English within 2) reaches
  micro precision and recall >= 0.8 on returned Rule groups; the scores and wrong questions go to stderr.
- Its `noMatchQuestions` (backend tasks, misread unaccented words) match no keyword (audit 2026-12-22 item 17).

SA-01 and E2E-04 are closed `baseline-cli` entries (Story 9.1); the two measuring tests here import `uxui_cli`, so
the ledger lists them under `fixTests` of those entries.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import alpha1_config  # Story 5.1: a config that loads (valid on alpha.1 too)
from tests.rules import quality
from uxui_cli import rules
from uxui_cli.context import TASK_HINT_NO_MATCH, ContextRequest, query_rules, run_context
from uxui_cli.frameworkdata import RULE_INDEX_FILE, open_bundled_runtime
from uxui_cli.kernel import UxuiError

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_FILE = ROOT / "workflows/workflow-contracts.json"
# Story 9.3 ACs 3-4 [ASSUMPTION: 40 questions, thresholds 0.8]; Vietnamese and English counts differ by <= 2.
MIN_QUESTIONS = 40
MAX_LANGUAGE_GAP = 2
LANGUAGES = ("vi", "en")
MIN_PRECISION = 0.8
MIN_RECALL = 0.8
MUST = "MUST"
# Audit 2026-12-22 item 17: tasks with no UI in them (backend, SQL, infrastructure) and unaccented Vietnamese that
# only looks like a keyword (`hien thi bang` is "bằng", not "bảng"). They have no Rule group: `task` and `lang` only.
NO_MATCH_QUESTIONS = "noMatchQuestions"
MIN_NO_MATCH_QUESTIONS = 15
# Nouns people write in the plural; verbs and mass nouns of the table (`build`, `security`) have none.
PLURALS = [(w, w + "s") for w in (
    "token", "theme", "component", "button", "icon", "avatar", "form", "input field", "text field", "table",
    "data table", "data grid", "banner", "breakpoint", "chatbot", "shopping cart", "booking", "reservation",
    "appointment", "upload", "file upload", "notification", "toast", "wireframe", "landing page", "dashboard", "kpi",
    "chart", "navbar", "menu", "sidebar", "breadcrumb", "filter", "dialog", "modal", "drawer", "tooltip", "popup",
    "popover", "empty state", "loading state", "error state", "spinner", "dropdown", "date picker", "tab",
    "product page", "product card", "carousel", "animation", "layout", "font")] + [("checkbox", "checkboxes")]
# AC 1 (Given): the alpha.1 default Profiles of the Workflow contract; every other Skill uses `all`.
ALPHA1_PROFILES = {"uxui-banner": "landing-content", "uxui-ai": "ai-native", "uxui-enterprise": "saas-erp-crm"}


def _contract() -> dict[str, Any]:
    doc: dict[str, Any] = quality.load_json(CONTRACT_FILE)
    return doc


def _skill_labels() -> dict[str, list[str]]:
    labels: dict[str, list[str]] = quality.load_json(quality.SKILL_LABELS_FILE)["skills"]
    return labels


def _table_doc() -> dict[str, Any]:
    doc: dict[str, Any] = open_bundled_runtime().read_json(rules.TASK_HINTS_FILE)
    return doc


def _rule_ids() -> list[str]:
    return [r["id"] for r in open_bundled_runtime().read_json(RULE_INDEX_FILE)["rules"]]


def _fixture(base: Path, profile: str) -> Path:
    project = base / profile
    project.mkdir(exist_ok=True)
    (project / "design.config.json").write_text(json.dumps({**alpha1_config(), "profiles": [profile]}) + "\n", encoding="utf-8")
    return project


# AC 1: per Skill, from the Workflow contract.
def test_story_9_3_skill_defaults_come_from_the_workflow_contract() -> None:
    defaults = quality.skill_defaults(_contract())
    assert [d.name for d in defaults] == [s["name"] for s in _contract()["skills"]]
    raw = {s["name"]: s[quality.PROFILE_FIELD] for s in _contract()["skills"]}
    assert {n: p for n, p in raw.items() if p != quality.ALL_PROFILES} == ALPHA1_PROFILES
    assert all(d.profile == quality.ALL_PROFILES_FIXTURE for d in defaults if raw[d.name] == quality.ALL_PROFILES)


def test_sa01_every_skill_default_task_hint_returns_a_must_rule_of_each_labeled_group(tmp_path: Path) -> None:
    defaults = quality.skill_defaults(_contract())
    labels = _skill_labels()
    assert quality.unlabeled_skills(defaults, labels) == [], "Skills without a label in skill-default-hints.json"
    failures = []
    for d in defaults:
        summary = run_context(ContextRequest(project=_fixture(tmp_path, d.profile), task=d.task_hint))
        must_ids = summary["applicableRulesSummary"]["mustIds"]
        missing = quality.missing_must_groups(must_ids, labels[d.name])
        if missing:
            failures.append(f"{d.name} (--task {d.task_hint!r}, {d.profile}): no MUST Rule of {missing}; got {must_ids}")
    assert failures == []


def test_story_9_3_skill_added_without_a_label_fails_naming_the_skill() -> None:
    contract = _contract()
    contract["skills"].append({"name": "uxui-new", "defaultTaskHint": "build", quality.PROFILE_FIELD: "all"})
    assert quality.unlabeled_skills(quality.skill_defaults(contract), _skill_labels()) == ["uxui-new"]


def test_story_9_3_skill_without_a_default_task_hint_is_named() -> None:
    contract = {"skills": [{"name": "uxui-blank", quality.PROFILE_FIELD: "all"}]}
    with pytest.raises(ValueError, match="uxui-blank"):
        quality.skill_defaults(contract)


# AC 2: every keyword target exists in the Rule index.
def test_story_9_3_every_keyword_table_target_matches_the_rule_index() -> None:
    assert quality.keyword_target_errors(_table_doc(), _rule_ids()) == []


def test_story_9_3_broken_target_fails_naming_keyword_and_target() -> None:
    doc = _table_doc()
    banner = next(g for g in doc["groups"] if g["id"] == "banner")
    banner["targets"] += ["MBN-", "LND-999"]
    errors = quality.keyword_target_errors(doc, _rule_ids())
    assert len(errors) == 2 and all("banner" in e for e in errors)
    assert errors[0].endswith("-> MBN-") and errors[1].endswith("-> LND-999")


def test_story_9_3_mbn_is_replaced_by_med_and_banner_hero_point_to_lnd() -> None:
    doc = _table_doc()
    targets = [t for g in doc["groups"] for t in g["targets"]]
    assert "MBN-" not in targets
    table = rules.parse_task_hints(doc)
    for hint in ("banner", "hero", "performance"):
        assert "MED-" in rules.match_task_hint(hint, table).targets, hint
    for hint in ("banner", "hero"):
        assert "LND-" in rules.match_task_hint(hint, table).targets, hint


def test_story_9_3_longest_keyword_wins_over_a_keyword_inside_it() -> None:
    table = rules.load_task_hints(open_bundled_runtime())
    assert rules.match_task_hint("design tokens", table).groups == ("tokens",)
    assert rules.match_task_hint("biến thiết kế", table).groups == ("tokens",)
    assert rules.match_task_hint("design the tokens", table).groups == ("tokens", "design")


# AC 3: size and language balance of the question set.
def test_story_9_3_question_set_has_40_questions_balanced_between_vietnamese_and_english() -> None:
    qs = quality.questions(quality.load_json(quality.QUESTION_SET_FILE))
    counts = {lang: sum(q.lang == lang for q in qs) for lang in LANGUAGES}
    assert len(qs) >= MIN_QUESTIONS and sum(counts.values()) == len(qs)
    assert abs(counts["vi"] - counts["en"]) <= MAX_LANGUAGE_GAP, counts
    assert all(q.expected for q in qs)
    assert len({(q.task, q.profile) for q in qs}) == len(qs)


# AC 4: micro precision and recall >= 0.8, printed to stderr with the wrong questions.
def _returned_groups(task: str, profile: str) -> frozenset[str]:
    try:
        found = query_rules(profile=profile, task=task)["rules"]
    except UxuiError as err:
        if err.reason_code != TASK_HINT_NO_MATCH:
            raise
        return frozenset()  # an unmatched question returns no Rule: every expected group is missed
    return frozenset(quality.rule_group(r["id"]) for r in found)


def test_e2e04_labeled_question_set_precision_and_recall_at_least_0_8() -> None:
    qs = quality.questions(quality.load_json(quality.QUESTION_SET_FILE))
    score = quality.micro_score([(q, _returned_groups(q.task, q.profile)) for q in qs])
    report = [f"task hint quality: precision={score.precision:.3f} recall={score.recall:.3f}"
              f" questions={len(qs)} wrong={len(score.wrong)}", *score.wrong]
    print("\n".join(report), file=sys.stderr)
    assert score.precision >= MIN_PRECISION and score.recall >= MIN_RECALL, "\n".join(report)


# Audit 2026-12-22 item 17: everyday UI wording is covered, backend wording is still refused.
def _hint_table() -> rules.TaskHintTable:
    return rules.load_task_hints(open_bundled_runtime())


def test_item17_every_labeled_question_matches_a_keyword() -> None:
    table = _hint_table()
    qs = quality.questions(quality.load_json(quality.QUESTION_SET_FILE))
    assert [q.task for q in qs if not rules.match_task_hint(q.task, table).keywords] == []


def test_item17_backend_and_misread_unaccented_questions_match_no_keyword() -> None:
    table = _hint_table()
    tasks = [q["task"] for q in quality.load_json(quality.QUESTION_SET_FILE)[NO_MATCH_QUESTIONS]]
    assert len(tasks) == len(set(tasks)) >= MIN_NO_MATCH_QUESTIONS
    assert {t: hit for t in tasks if (hit := rules.match_task_hint(t, table).keywords)} == {}


@pytest.mark.parametrize(("one", "many"), PLURALS)
def test_item17_english_plural_selects_the_groups_of_the_singular(one: str, many: str) -> None:
    table = _hint_table()
    groups = rules.match_task_hint(one, table).groups
    assert groups and rules.match_task_hint(many, table).groups == groups


def test_story_9_3_micro_score_counts_every_returned_and_expected_group() -> None:
    q1 = quality.Question("en", "a", "p", frozenset({"A", "B"}))
    q2 = quality.Question("vi", "b", "p", frozenset({"C"}))
    score = quality.micro_score([(q1, frozenset({"A", "X", "Y"})), (q2, frozenset({"C"}))])
    assert (score.precision, score.recall) == (2 / 4, 2 / 3)
    assert len(score.wrong) == 1 and "'a'" in score.wrong[0]
