"""release barrel: Runtime payload generator, distribution trees, release bundle, SBOM, Verify gói (AD-1, AD-15; Story 1.2c).

Import only from here (`from uxui_cli.release import ...`); never from release submodules.
"""
from __future__ import annotations

from .bundle import ADAPTER_HOSTS, FIXED_ZIP_DATE, NO_COMMIT_SHA, WHEEL_SOURCE_DATE_EPOCH, build_release_bundle, check_release_version, zip_deterministic
from .distribution import (
    CONSUMER_DIRS,
    CONSUMER_TOP_FILES,
    EXCLUDED_TOP_DIRS,
    RUNTIME_CODE_SUFFIXES,
    RUNTIME_PAGE_SCRIPTS,
    SOURCE_ONLY_FILES,
    build_manifest,
    check_manifest,
    iter_repo_files,
    populate_distribution,
    runtime_code_files,
)
from .git_build import DEV_CHANNEL, DIRTY_SUFFIX, build_release_from_git, export_commit, export_wheel_source, require_framework_checkout
from .wheel import check_wheel_name, wheel_file_name, wheel_problems
from .wheel_metadata import WHEEL_DIST_NAME, dist_info_dir, dist_info_problems, read_wheel, requirement_key
from .docs_check import check_docs, check_link, md_parts, slug
from .payload import PAYLOAD_GENERATOR, RUNTIME_KIND, build_runtime_payload, build_runtime_tree, check_payload_current, generated_runtime_digest
from .package_verify import package_report, printable, run_package_verify, verify_package
from .sbom import RUNTIME_REQUIREMENTS_REL, build_sbom, parse_locked_requirements
from .svg_check import SAFE_ATTR, SAFE_TAG, SVG_NS, check_svg

__all__ = [
    "ADAPTER_HOSTS",
    "CONSUMER_DIRS",
    "CONSUMER_TOP_FILES",
    "DEV_CHANNEL",
    "DIRTY_SUFFIX",
    "EXCLUDED_TOP_DIRS",
    "FIXED_ZIP_DATE",
    "NO_COMMIT_SHA",
    "PAYLOAD_GENERATOR",
    "RUNTIME_CODE_SUFFIXES",
    "RUNTIME_PAGE_SCRIPTS",
    "RUNTIME_KIND",
    "RUNTIME_REQUIREMENTS_REL",
    "SOURCE_ONLY_FILES",
    "SAFE_ATTR",
    "SAFE_TAG",
    "SVG_NS",
    "WHEEL_DIST_NAME",
    "WHEEL_SOURCE_DATE_EPOCH",
    "build_manifest",
    "build_release_bundle",
    "build_release_from_git",
    "build_runtime_payload",
    "build_runtime_tree",
    "build_sbom",
    "check_docs",
    "check_link",
    "check_manifest",
    "check_payload_current",
    "check_release_version",
    "check_svg",
    "check_wheel_name",
    "dist_info_dir",
    "dist_info_problems",
    "export_commit",
    "export_wheel_source",
    "generated_runtime_digest",
    "iter_repo_files",
    "md_parts",
    "package_report",
    "parse_locked_requirements",
    "populate_distribution",
    "printable",
    "read_wheel",
    "require_framework_checkout",
    "requirement_key",
    "run_package_verify",
    "runtime_code_files",
    "slug",
    "verify_package",
    "wheel_file_name",
    "wheel_problems",
    "zip_deterministic",
]
