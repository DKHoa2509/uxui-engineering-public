"""Story 8.5 AC 2, public part: MCP `uxui_tokens` on this checkout alone, as shipped and after `init --apply`.

`tests/test_runtime_slim_alpha1.py` compares the result with the alpha.1 CLI (history gate only). The assertions it
makes on this checkout's side need no history and run here: the Runtime installed by `init` holds no
`tokens/tokens.bundle.json`, `runtimeTrust` names the fixture state, `bundleKeys` are the resolved-mode keys and the
tool result is no error. Only the equality with the alpha.1 result stays in the history gate.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tests.test_runtime_slim_alpha1 import (EXPECTED_BUNDLE_KEYS, REFERENCE_CONSUMERS, ROOT, RUNTIME_TRUST_KEY,
                                            TRUST_AFTER_INIT, TRUST_WITHOUT_LOCK, VENDOR_RUNTIME, _init, _tokens_result)


@pytest.mark.parametrize("installed", [False, True], ids=["shipped", "after-init"])
@pytest.mark.parametrize("consumer", REFERENCE_CONSUMERS)
def test_uxui_tokens_of_this_checkout_without_the_bundle_file(tmp_path: Path, consumer: str, installed: bool) -> None:
    project = Path(shutil.copytree(ROOT / "consumers" / consumer, tmp_path / "story" / consumer))
    if installed:
        _init(project, None)
        assert (project / VENDOR_RUNTIME).is_dir()
        assert not (project / VENDOR_RUNTIME / "tokens/tokens.bundle.json").exists()
    story = _tokens_result(project, None)
    assert story.pop(RUNTIME_TRUST_KEY) == (TRUST_AFTER_INIT if installed else TRUST_WITHOUT_LOCK)
    assert story["bundleKeys"] == EXPECTED_BUNDLE_KEYS
