"""Story 2.10b (FR-4, FR-39; AD-4, AD-18): the release workflow fails when the Trust catalog of the commit being
released does not list the Runtime digest of that version; `tools/trust_catalog.py add` appends it before the release
commit through `frameworkdata.append_trust_entry`.
"""
from __future__ import annotations

import json
from pathlib import Path

from tests.ci import RELEASE_WORKFLOW, load_workflow, run_text
from tests.generated.workspace import copy_tracked, run_python
from uxui_cli.frameworkdata import TRUST_CATALOG_NAME, parse_trust_catalog

TOOL = "tools/trust_catalog.py"
CATALOG_REL = f"uxui_cli/frameworkdata/{TRUST_CATALOG_NAME}"
NEXT = "4.0.0-alpha.99"
# The first catalog line (Story 2.10b): the Runtime released at a1e18fb, never the digest of a later tree.
ALPHA1 = "4.0.0-alpha.1"


def test_story_2_10b_release_workflow_checks_the_trust_catalog_before_building() -> None:
    wf = load_workflow(RELEASE_WORKFLOW)
    assert 'python tools/trust_catalog.py check --version="$RELEASE_VERSION"' in run_text(wf["jobs"]["check-input"])


def test_story_2_10b_check_fails_without_the_line_and_passes_after_add(tmp_path: Path) -> None:
    copy = copy_tracked(tmp_path / "fw")
    # This tree's payload is not the one released at a1e18fb: the alpha.1 line does not match it.
    refused = run_python(copy, TOOL, "check", f"--version={ALPHA1}")
    assert refused.returncode == 1 and "ERROR:" in refused.stderr, refused.stdout + refused.stderr
    missing = run_python(copy, TOOL, "check", f"--version={NEXT}")
    assert missing.returncode == 1 and "no entry" in missing.stderr
    before = parse_trust_catalog((copy / CATALOG_REL).read_text(encoding="utf-8")).entries
    added = run_python(copy, TOOL, "add", f"--version={NEXT}")
    assert added.returncode == 0, added.stdout + added.stderr
    after = parse_trust_catalog((copy / CATALOG_REL).read_text(encoding="utf-8")).entries
    assert after[:-1] == before and after[-1].version == NEXT
    assert run_python(copy, TOOL, "check", f"--version={NEXT}").returncode == 0
    # Running `add` again changes nothing; the file stays canonical JSON.
    assert run_python(copy, TOOL, "add", f"--version={NEXT}").returncode == 0
    text = (copy / CATALOG_REL).read_text(encoding="utf-8")
    assert text == json.dumps(json.loads(text), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
