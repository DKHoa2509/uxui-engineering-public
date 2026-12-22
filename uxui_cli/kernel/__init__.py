"""kernel barrel: version, errors, verify Envelope schema, Reason code enum, exit_code, atomic I/O, paths, git, HTML IDs, generated markers (AD-1, AD-5, AD-15).

Import only from here (`from uxui_cli.kernel import ...`); never from kernel submodules.
"""
from __future__ import annotations

from .errors import ConflictError, InvalidError, UnavailableError, UxuiError, require
from .envelope import (
    CONFORMANCE_GAPS_FIELD,
    REASON_CODES_FIELD,
    attach_envelope_fields,
    conformance_gap,
    error_envelope_fields,
    verify_envelope_errors,
    verify_envelope_schema,
)
from .exit_codes import EXIT_CONFLICT, EXIT_FINDINGS, EXIT_INTERNAL, EXIT_INVALID, EXIT_OK, EXIT_UNAVAILABLE
from .generated import (
    COMMENT_SYNTAX,
    DTCG_MARKER_KEY,
    GENERATED_MARKER_PREFIX,
    comment_marker_line,
    dtcg_marker,
    generated_marker_text,
)
from .git import git_head_sha, git_ls_files, git_marker_root, git_ls_tree, git_read_blobs, git_status_porcelain, git_toplevel, git_worktree_changes
# Story 3.5 (AD-13): Scope `changed` / `staged`.
from .git_ignore import git_check_ignore
from .git_index_file import git_hook_index_file
from .git import git_commit, git_diff_names, git_index, git_merge_base, git_untracked, git_upstream, git_version, git_work_tree_root
from .git_project import Submodule, git_project_files, git_submodules, git_tree_links
from .htmlparse import HtmlIdCollector, html_ids
# Story 8.6 (FR-28, AD-2): where a CLI may run from; the Host version probe of `doctor`.
from .cli_location import INSIDE_PROJECT, CliLocation, check_cli_location, project_roots, running_cli_location
from .host_probe import host_version
from .jsonio import (
    dump_json,
    fsync_dir,
    load_json,
    load_source_json,
    parse_json,
    parse_source_json,
    read_text,
    sha256_bytes,
    sha256_file,
    write_json,
    write_text,
)
from .paths import FRAMEWORK_ROOT, IGNORED_DIRS, find_repo_root, list_files, project_file, require_existing_project, safe_inside, source_inside
from .person_names import same_person
from .reason_codes import CONFORMANCE_GAP_CODES, RUN_CODE_EXITS, STATUS_FOR_RUN_EXIT, FileStatus, Level, ReasonCode, Status, is_reason_code, reason
from .request_args import (
    TRANSPORT_CLI_ONLY_FLAGS,
    RequestArg,
    arg_of,
    cli_flag_name,
    is_mcp_arg,
    mcp_arg_name,
    request_arg,
)
from .results import STATUS_ORDER, aggregate_status, decide_run, exit_code, run_reason_codes, warning_entry
from .runinfo import env_info, new_run_id, now_utc, platform_info
from .semver import SEMVER_RE, compare_semver, parse_semver, pep440_version, semver_channel
from .identity import MIN_SUPPORTED_RUNTIME, ORIGIN_REPO_DEFAULT, PRODUCT_NAME, RUNTIME_API_VERSION, SUPPORTED_API_RANGE
from .version import VERSION

__all__ = [
    "COMMENT_SYNTAX",
    "CONFORMANCE_GAP_CODES",
    "CONFORMANCE_GAPS_FIELD",
    "DTCG_MARKER_KEY",
    "EXIT_CONFLICT",
    "EXIT_FINDINGS",
    "EXIT_INTERNAL",
    "EXIT_INVALID",
    "EXIT_OK",
    "EXIT_UNAVAILABLE",
    "FRAMEWORK_ROOT",
    "GENERATED_MARKER_PREFIX",
    "HtmlIdCollector",
    "IGNORED_DIRS",
    "ORIGIN_REPO_DEFAULT",
    "PRODUCT_NAME",
    "REASON_CODES_FIELD",
    "RUN_CODE_EXITS",
    "MIN_SUPPORTED_RUNTIME",
    "RUNTIME_API_VERSION",
    "SEMVER_RE",
    "STATUS_FOR_RUN_EXIT",
    "STATUS_ORDER",
    "SUPPORTED_API_RANGE",
    "TRANSPORT_CLI_ONLY_FLAGS",
    "VERSION",
    "ConflictError",
    "FileStatus",
    "InvalidError",
    "Level",
    "ReasonCode",
    "RequestArg",
    "Status",
    "UnavailableError",
    "UxuiError",
    "aggregate_status",
    "arg_of",
    "attach_envelope_fields",
    "cli_flag_name",
    "comment_marker_line",
    "compare_semver",
    "conformance_gap",
    "decide_run",
    "dtcg_marker",
    "dump_json",
    "env_info",
    "error_envelope_fields",
    "exit_code",
    "find_repo_root",
    "fsync_dir",
    "generated_marker_text",
    "git_head_sha",
    "git_ls_files",
    "git_ls_tree",
    "git_marker_root",
    "git_read_blobs",
    "git_status_porcelain",
    "git_toplevel",
    "git_worktree_changes",
    # Story 3.5
    "git_check_ignore",
    "git_commit",
    "git_diff_names",
    "git_hook_index_file",
    "git_index",
    "Submodule",
    "same_person",
    "git_project_files",
    "git_submodules",
    "git_tree_links",
    "git_merge_base",
    "git_untracked",
    "git_upstream",
    "git_version",
    "git_work_tree_root",
    "html_ids",
    # Story 8.6
    "INSIDE_PROJECT",
    "CliLocation",
    "check_cli_location",
    "host_version",
    "project_roots",
    "running_cli_location",
    "is_mcp_arg",
    "is_reason_code",
    "list_files",
    "load_json",
    "load_source_json",
    "mcp_arg_name",
    "new_run_id",
    "now_utc",
    "parse_json",
    "parse_semver",
    "parse_source_json",
    "pep440_version",
    "platform_info",
    "read_text",
    "run_reason_codes",
    "reason",
    "request_arg",
    "require",
    "require_existing_project",
    "project_file",
    "safe_inside",
    "semver_channel",
    "source_inside",
    "sha256_bytes",
    "sha256_file",
    "verify_envelope_errors",
    "verify_envelope_schema",
    "warning_entry",
    "write_json",
    "write_text",
]
