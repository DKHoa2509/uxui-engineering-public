"""`init_project` stack inputs as `cli` builds them (Story 5.3; AD-6): `context.detect_stack` and its config seed."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from uxui_cli.context import detect_stack, seed_config


def stack_inputs(repo: Path) -> dict[str, Any]:
    stack = detect_stack(repo)
    return {"detected_stack": stack, "config_seed": seed_config(stack)}
