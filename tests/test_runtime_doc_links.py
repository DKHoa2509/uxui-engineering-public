"""Story 1.7 follow-up (FR-19, AD-3, AD-5): the Runtime docs are self-contained, so Verify gói checks
documentation links in wheel mode too and its PASS hides no unchecked part.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from uxui_cli import frameworkdata as fd
from uxui_cli.kernel import VERSION, UxuiError, list_files
from uxui_cli.release import build_runtime_tree, check_link, md_parts, run_package_verify, verify_package

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def runtime_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The Runtime tree the generator makes from this checkout now (same layout as ZIP and wheel)."""
    return build_runtime_tree(REPO, tmp_path_factory.mktemp("runtime") / "runtime").resolve()


def _unshipped_link_targets(tree: Path) -> list[str]:
    """`file -> link` for every local Markdown link in `tree` whose target is not a file of `tree`.

    Every Markdown file is scanned, with no directory skipped (Verify gói skips evidence directories).
    """
    problems = []
    for md in (p for p in list_files(tree) if p.suffix == ".md"):
        for link in md_parts(md)[1]:
            try:
                check_link(tree, md, link)
            except UxuiError as e:
                problems.append(f"{md.relative_to(tree).as_posix()} -> {link}: {e}")
    return problems


def test_shipped_markdown_links_only_to_shipped_files(runtime_tree: Path) -> None:
    assert _unshipped_link_targets(runtime_tree) == []


def test_bundled_payload_markdown_links_only_to_shipped_files() -> None:
    assert _unshipped_link_targets(fd.bundled_runtime_dir().resolve()) == []


def test_link_to_unshipped_file_fails_the_scan_and_verify_package(runtime_tree: Path, tmp_path: Path) -> None:
    tree = Path(shutil.copytree(runtime_tree, tmp_path / "runtime"))
    readme = tree / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "\n[Spec](docs/SPEC.md)\n", encoding="utf-8")
    assert any("docs/SPEC.md" in p for p in _unshipped_link_targets(tree))
    with pytest.raises(UxuiError, match="Missing path: docs/SPEC.md"):
        verify_package(tree, version=VERSION)


def test_wheel_mode_package_verify_runs_doc_link_check() -> None:
    envelope, code = run_package_verify(None)
    assert code == 0 and envelope["status"] == "PASS", envelope
    result = envelope["result"]
    assert result["installMode"] == "wheel"
    assert result["assets"]["markdown"] > 0 and result["assets"]["local"] > 0, result
    assert "documentation" in result["scope"] and "only" not in result["scope"], result["scope"]
