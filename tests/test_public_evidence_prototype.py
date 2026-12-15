"""Prototype checks only. This suite is not referenced by any publication workflow."""
from dataclasses import replace
from pathlib import Path

import pytest

from tools.public_evidence import (
    LEGACY, checked_scratch_parent, inventories, project_results, selected_nodes, validate_map,
)

ROOT = Path(__file__).resolve().parents[1]


def test_inventory_complete_and_each_public_node_is_disjoint() -> None:
    rows, nodes, original = inventories(ROOT)
    by_class = {kind: sum(r.public_class == kind for r in rows) for kind in {r.public_class for r in rows}}
    assert by_class == {
        "UNRESOLVED": 22, "PUBLIC_ANCESTOR_SNAPSHOT": 1,
        "SYNTHETIC_LEGACY_BEHAVIOR": 12, "CURRENT_PUBLIC_CONTRACT": 8,
    }
    assert len(rows) == 43 and len(nodes) == 83
    assert len({i for ids in nodes.values() for i in ids}) == 46
    assert len(selected_nodes(rows, nodes)) == 104
    assert original == "a1e18fb7eca6fbd9c06e62f2b824a10aba40a145"
    selected = set(selected_nodes(rows, nodes))
    assert selected.isdisjoint(r.history_node for r in rows)


def test_no_omissions_or_duplicated_or_swapped_history_ids() -> None:
    rows, _, _ = inventories(ROOT)
    expected = [r.history_node for r in rows]
    for altered in (rows[1:], [*rows, rows[0]], [rows[1], rows[0], *rows[2:]]):
        with pytest.raises(ValueError, match="exactly once"):
            validate_map(altered, expected, ROOT)


def test_no_unknown_claim_legacy_relabel_or_fake_fixture() -> None:
    rows, _, _ = inventories(ROOT)
    expected = [r.history_node for r in rows]
    first = next(r for r in rows if r.public_node != "-")
    choices = (
        {"public_class": "EQUIVALENT"},
        {"public_class": "UNRESOLVED"},
        {"public_node": rows[0].history_node},
        {"public_node": "tests/test_missing.py::test_invented_pass"},
        {"limit": " "},
    )
    for kwargs in choices:
        with pytest.raises(ValueError):
            validate_map([replace(first, **kwargs) if r == first else r for r in rows], expected, ROOT)


def test_even_perfect_public_results_do_not_satisfy_legacy_or_release_gate() -> None:
    rows, nodes, original = inventories(ROOT)
    green = {n: "passed" for n in selected_nodes(rows, nodes)}
    result = project_results(rows, nodes, original, green, 0)
    assert result["exactPublicNodesPassed"] == result["exactPublicNodesSelected"] == 104
    assert result["localPublicFixtureStatus"] == "OBSERVED"
    assert result["releaseEligibility"] == "NOT_EVALUATED"
    assert result["legacyHistoryStatus"] == result["legacyBaselineStatus"] == LEGACY
    assert all(row["historical"] == LEGACY for row in result["historyCases"])
    assert all(row["original"] == LEGACY for row in result["baselineCli"]["nodes"])


def test_unselected_missing_skipped_and_failed_results_not_counted_as_complete() -> None:
    rows, nodes, original = inventories(ROOT)
    planned = selected_nodes(rows, nodes)
    green = {n: "passed" for n in planned}
    with pytest.raises(ValueError, match="Unexpected fixture result"):
        project_results(rows, nodes, original, {**green, rows[0].history_node: "passed"}, 0)
    assert project_results(rows, nodes, original, green, 4)["localPublicFixtureStatus"] == "INCOMPLETE"
    assert project_results(rows, nodes, original, {}, None)["localPublicFixtureStatus"] == "NOT_RUN"
    for changed in ({**green, planned[0]: "skipped"}, {**green, planned[0]: "failed-assertion"},
                    {n: "passed" for n in planned[1:]}):
        assert project_results(rows, nodes, original, changed, 0)["localPublicFixtureStatus"] == "INCOMPLETE"


@pytest.mark.parametrize("directory", [False, True])
def test_scratch_parent_rejects_even_an_invalid_ancestor_git_marker(tmp_path: Path, directory: bool) -> None:
    base = tmp_path / "synthetic-git-root"
    work = base / "test-scratch"
    work.mkdir(parents=True)
    marker = base / ".git"
    if directory:
        marker.mkdir()
    else:
        marker.write_text("not a real worktree reference", encoding="utf-8")
    with pytest.raises(ValueError, match=r"outside every \.git marker"):
        checked_scratch_parent(work)
