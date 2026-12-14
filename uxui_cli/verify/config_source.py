"""Which config file a verify run reads, and whether it is the project's own (Story 5.7; FR-55; AD-5, AD-9, AD-13).

`--config` names a file relative to the project root (alpha.1) or an absolute path anywhere, inside or outside the
repo. Both paths are resolved (symlinks followed) before they are compared: only a file that is
`<project root>/design.config.json` is the project config; any other file is external and the run carries the gap
`EXTERNAL_CONFIG` with the path used as `detail` (never `PASS`). An external file is read from disk as given, even in a
`--scope staged` run (it may be untracked or outside the repo); the project config of a staged run comes from the
index (review H-5). `sourceRoots` and the other roots the config declares stay relative to the project root, never
to the directory of the config file.

`paths.*` (owner decision 2026-12-13, Story 5.7): with the project config every seeded file and the Baseline stay
project-relative (R1: an absolute path is `PATH_TRAVERSAL`). With an external config they live next to it: a relative
`paths.<key>` (or its alpha.1 `*Ref` name, or the `<paths.root>/<default name>` default) is read from the directory of
the config file, and an absolute one is allowed and read as given. A missing file is still `MISSING_PATH`, and the run
still carries `EXTERNAL_CONFIG` (never `PASS`).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config import PROJECT_CONFIG_FILE, config_path, config_paths
from ..kernel import InvalidError, UxuiError, load_source_json, source_inside, warning_entry

# Envelope `configSource` values (Story 5.7).
CONFIG_SOURCE_PROJECT = "project"
CONFIG_SOURCE_EXTERNAL = "external"
# Warning code: the project's own `design.config.json` exists but an external `--config` replaced it.
PROJECT_CONFIG_IGNORED = "PROJECT_CONFIG_IGNORED"
CONFIG_PATH_FIELD = "configPath"
CONFIG_SOURCE_FIELD = "configSource"
WARNINGS_FIELD = "warnings"
MISSING_PATH = "MISSING_PATH"  # same code as `kernel.source_inside` gives a missing project file


@dataclass(frozen=True)
class ConfigSource:
    """`path`: the resolved file the run reads; `external`: it is not `<project root>/design.config.json`."""

    path: Path
    external: bool

    @property
    def source(self) -> str:
        return CONFIG_SOURCE_EXTERNAL if self.external else CONFIG_SOURCE_PROJECT


def resolve_config_source(root: Path, config_arg: str) -> ConfigSource:
    """The config file `config_arg` names: absolute as given, relative from the project root `root`."""
    root = Path(root).resolve()
    raw = Path(config_arg)
    path = (raw if raw.is_absolute() else root / raw).resolve()
    return ConfigSource(path, path != (root / PROJECT_CONFIG_FILE).resolve())


def seeded_file(root: Path, source: ConfigSource, cfg: Any, key: str, *, exists: bool = True) -> Path:
    """The file `paths.<key>` of `cfg` names (`exceptions`, `performanceBudget`, `supportMatrix`, `baseline`,
    `tokenBridge`): under the project root for the project config, next to an external config (see the module text).
    `exists`: a missing file is `MISSING_PATH`."""
    value = config_path(cfg, key)
    if not source.external:
        return source_inside(root, value, exists=exists)
    raw = Path(value)
    path = raw if raw.is_absolute() else source.path.parent / raw
    if exists and not path.is_file():
        raise InvalidError(f"Missing path: {value}", reason_code=MISSING_PATH)
    return path


def redaction_paths(root: Path, config_arg: str) -> list[Path]:
    """Paths `--redact-paths` hides besides the project root (Story 5.7): an external config, its directory (where its
    relative `paths.*` files live) and every absolute `paths.*` it declares. None for the project config."""
    source = resolve_config_source(root, config_arg)
    if not source.external:
        return []
    out = [source.path, source.path.parent]
    try:
        cfg = load_source_json(source.path)
    except (OSError, UxuiError):  # unreadable or invalid: the run reports it; nothing more to hide
        return out
    if isinstance(cfg, dict):
        out += [Path(v) for v in config_paths(cfg).values() if Path(v).is_absolute()]
    return out


def external_config_detail(root: Path, config_arg: str) -> str | None:
    """`detail` of the gap `EXTERNAL_CONFIG`: the resolved path of an external config; None for the project config."""
    source = resolve_config_source(root, config_arg)
    return str(source.path) if source.external else None


def place_config_fields(envelope: dict[str, Any], root: Path, config_arg: str) -> None:
    """Story 5.7: Envelope `configPath` and `configSource` (added fields, last), and the warning
    `PROJECT_CONFIG_IGNORED` when an external config replaced an existing project `design.config.json`."""
    source = resolve_config_source(root, config_arg)
    if source.external and (Path(root) / PROJECT_CONFIG_FILE).is_file():
        ignored = {**warning_entry(PROJECT_CONFIG_IGNORED, 1), "path": PROJECT_CONFIG_FILE}
        envelope[WARNINGS_FIELD] = [*envelope.get(WARNINGS_FIELD, []), ignored]
    envelope.setdefault(CONFIG_PATH_FIELD, str(source.path))
    envelope.setdefault(CONFIG_SOURCE_FIELD, source.source)
