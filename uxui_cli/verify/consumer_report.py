"""The consumer report of one verify run (Story 3.1; moved out of `consumer_scan.py` by Story 6.9b for size):
`verify_consumer` turns `scan_consumer`'s result or error into the alpha.1 report plus `reasonCode` (Story 3.4a)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import CONFIG_PATHS_FIELD, DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, PROJECT_CONFIG_FILE
from ..kernel import VERSION, UnavailableError, UxuiError, now_utc, platform_info
from ..tokens import TOKEN_BRIDGE_ERRORS_FIELD
from .baseline import BASELINE_ERRORS_FIELD
from .consumer_scan import (APP_SCOPE_FILES, EXCLUDED_FILE_COUNT, EXCLUDED_FILE_COUNTS, EXCLUDED_UI, EXTERNAL_CONFIG,
                            SVG_ASSET_COUNT,
                            INVALID_INPUT, MISSING_PATH, OUT_OF_SCOPE_APP_SCOPES, REPORT_FAIL, REPORT_NOT_RUN,
                            SELECTED_APP_SCOPES, UI_FILES_FOUND, scan_consumer)
from .exceptions import INVALID_EXCEPTION_FIELD
from .index_view import IndexView
from .profile_report import DETECTED_PROFILES_FIELD, PROFILE_DETECTION_FIELD
from .scope import ScopeSelection
from .sweep import TokenFile


# Entries of an invalid input file: Token bridge (Story 7.1a), Baseline (Story 7.4). `run_verify` copies them.
# alpha.13: `configPaths`, the config keys a refused `--release` or Tailwind path names.
ERROR_DETAIL_FIELDS = (TOKEN_BRIDGE_ERRORS_FIELD, BASELINE_ERRORS_FIELD, CONFIG_PATHS_FIELD)


def _report_fields(e: UxuiError) -> dict[str, Any]:
    """Story 5.4: the App scope report keys an error raised after the selection carries (see `scan_consumer`)."""
    keys = (EXCLUDED_UI, EXTERNAL_CONFIG, SELECTED_APP_SCOPES, OUT_OF_SCOPE_APP_SCOPES, APP_SCOPE_FILES,
            UI_FILES_FOUND, DETECTED_PROFILES_FIELD, PROFILE_DETECTION_FIELD, EXCLUDED_FILE_COUNT, EXCLUDED_FILE_COUNTS,
            INVALID_EXCEPTION_FIELD,  # Story 6.9: `{id, condition}` of an `EXCEPTION_INVALID` entry
            SVG_ASSET_COUNT,  # Story 6.2 follow-up
            *ERROR_DETAIL_FIELDS)
    return {k: e.fields[k] for k in keys if k in e.fields}


def verify_consumer(root: Path | str, config_path: str = PROJECT_CONFIG_FILE, release: bool = False, *,
                    framework_root: Path, selection: ScopeSelection | None = None,
                    git_timeout: float = DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS, view: IndexView | None = None,
                    app_scope: str | None = None, token_file: TokenFile | None = None,
                    runtime_digest: str = "", baseline_filter: bool = True) -> dict[str, Any]:
    """The consumer report `tools/verify.py --mode consumer` prints: scan result or the alpha.1 error report.

    A `UxuiError` becomes the alpha.1 error report (`NOT RUN` for `UnavailableError`, else `FAIL`) plus its
    `reasonCode` (Story 3.4a), which alone decides the run status and exit code. A file of the repo or the
    Runtime that cannot be read (`OSError`, alpha.1 caught it too) is `MISSING_PATH` when absent, else
    `INVALID_INPUT` (ERROR, exit 2). Any other exception is a defect and propagates (`INTERNAL_ERROR`, exit 5).
    """
    try:
        r = scan_consumer(root, config_path, release, framework_root=framework_root, selection=selection,
                          git_timeout=git_timeout, view=view, app_scope=app_scope, token_file=token_file,
                          runtime_digest=runtime_digest,  # Story 6.10a: part of every verify cache key
                          baseline_filter=baseline_filter)  # Story 7.5a
    except UnavailableError as e:
        r = {"status": REPORT_NOT_RUN, "error": str(e), "reasonCode": e.reason_code, **_report_fields(e)}
    except UxuiError as e:
        r = {"status": REPORT_FAIL, "error": str(e), "reasonCode": e.reason_code, **_report_fields(e)}
    except OSError as e:
        code = MISSING_PATH if isinstance(e, FileNotFoundError) else INVALID_INPUT
        r = {"status": REPORT_FAIL, "error": str(e), "reasonCode": code}
    r.update(version=VERSION, environment=platform_info(), timestamp=now_utc())
    return r
