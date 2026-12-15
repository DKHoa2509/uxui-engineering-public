"""One-release planning checks. No GitHub client, publisher, or policy activation."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from rehearse_public_alpha4 import NEW, REPO, sha, verified_bundle

OWNER = "DKHoa2509"
OWNER_ID = 211655512
REPO_ID = 1496612992
TAG = "v4.0.0-alpha.4"
WORKFLOW_REF = f"{REPO}/.github/workflows/publish-alpha4.yml@refs/heads/main"
VERIFY_RUN, VERIFY_ATTEMPT, SM1_JOB = 49595505999, 2, 152768156901
HOST_RUN = 49595505996
REHEARSAL_RUN, REHEARSAL_ATTEMPT, REHEARSAL_JOB = 49626046568, 1, 152833995126
CONTROL = "eb37622c46390a805b6568e15e34ea801d6dcdb8"
ARTIFACT_ID, SIZE = 16919473188, 3910181
ARTIFACT_NAME = "uxui-alpha4-rehearsal-49626046568-1"
ARCHIVE_SHA = "aafb9407b3b574496204de9a1dc41385ac7c34429e981053df2106e2266d778b"
SUMS_SHA = "3b0874954213992e95a3c70114cf55635ff3f5941a00821fa309ece4e0c953b9"
MAX_AGE = timedelta(days=7)
MATRIX_JOB_NAMES = {"browser-and-negative"} | {
    f"{job} ({system}-latest, {py})"
    for job in ("verify", "wheel-install")
    for system in ("ubuntu", "macos", "windows")
    for py in ("3.11", "3.13")
}


class Denied(ValueError):
    """This scoped publication plan must stop."""


def check(ok: bool, reason: str) -> None:
    if not ok:
        raise Denied(reason)


def check_dispatch(context: dict, approved_control: str) -> None:
    """Use only real Actions context plus protected settings, not payload inputs."""
    check(bool(re.fullmatch(r"[0-9a-f]{40}", approved_control)), "approved control SHA missing")
    check(context.get("event_name") == "workflow_dispatch" and context.get("run_attempt") == "1",
          "event or replay denied")
    check((context.get("repository"), context.get("repository_id"), context.get("ref"),
           context.get("workflow_ref"), context.get("sha"), context.get("workflow_sha")) ==
          (REPO, str(REPO_ID), "refs/heads/main", WORKFLOW_REF, approved_control, approved_control),
          "unapproved control revision")
    check((context.get("actor"), context.get("actor_id"), context.get("triggering_actor")) ==
          (OWNER, str(OWNER_ID), OWNER), "actor is not the allowlisted repository owner")


def review_binding() -> dict:
    """The immutable facts a distinct, designated reviewer must approve."""
    return {"repository": REPO, "repository_id": REPO_ID, "tag": TAG, "commit": NEW.commit,
            "tree": NEW.tree, "runtime": NEW.runtime, "artifact_id": ARTIFACT_ID, "archive_sha256": ARCHIVE_SHA,
            "manifest_sha256": NEW.manifest, "checksums_sha256": SUMS_SHA, "historical": "NOT_REPRODUCED"}


def check_approval(approval: dict, designated_reviewer: int) -> None:
    """A plan check, not proof of who produced approval; caller must fetch GitHub's protection verdict."""
    check(type(designated_reviewer) is int and designated_reviewer > 0 and designated_reviewer != OWNER_ID,
          "independent environment reviewer is not configured")
    check(approval.get("decision") == "approved" and approval.get("reviewer_id") == designated_reviewer and
          approval.get("binding") == review_binding(), "missing protected approval for these exact bytes")
    check(approval.get("prevent_self_review") is True and approval.get("admin_bypass") is False,
          "release environment is not protected")


def _utc(value: str) -> datetime:
    check(isinstance(value, str) and value.endswith("Z"), "missing or unsupported GitHub timestamp")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise Denied("invalid GitHub timestamp") from exc


def check_artifact(meta: dict, archive: Path, now: datetime) -> None:
    """The caller obtains metadata directly from authenticated GitHub REST, never an arbitrary artifact."""
    expected = (ARTIFACT_ID, ARTIFACT_NAME, SIZE, f"sha256:{ARCHIVE_SHA}", False)
    check(tuple(meta.get(k) for k in ("id", "name", "size_in_bytes", "digest", "expired")) == expected,
          "changed or expired artifact metadata")
    run = meta.get("workflow_run", {})
    check(tuple(run.get(k) for k in ("id", "repository_id", "head_repository_id", "head_sha")) ==
          (REHEARSAL_RUN, REPO_ID, REPO_ID, CONTROL), "artifact is from another run or fork")
    created, expires = _utc(meta.get("created_at")), _utc(meta.get("expires_at"))
    check(timedelta(0) <= now.astimezone(timezone.utc) - created <= MAX_AGE and now < expires,
          "stale or future-dated proof")
    check(archive.is_file() and not archive.is_symlink() and archive.stat().st_size == SIZE and sha(archive) == ARCHIVE_SHA,
          "downloaded proof has different bytes")


def check_verify(verify: dict, jobs: list[dict], steps: list[dict], host: dict, rehearsal: dict) -> None:
    """Consume authenticated run metadata and non-skipped conclusions from the correct run attempt."""
    for run, ident, workflow, sha_, event, attempt in (
        (verify, VERIFY_RUN, 453857834, NEW.commit, "push", VERIFY_ATTEMPT),
        (host, HOST_RUN, 453857827, NEW.commit, "push", 1),
        (rehearsal, REHEARSAL_RUN, 455550750, CONTROL, "pull_request", REHEARSAL_ATTEMPT),
    ):
        check(tuple(run.get(k) for k in ("id", "workflow_id", "head_sha", "event", "run_attempt", "status", "conclusion")) ==
              (ident, workflow, sha_, event, attempt, "completed", "success") and
              run.get("repository", {}).get("id") == REPO_ID and
              run.get("head_repository", {}).get("id") == REPO_ID,
              "missing or changed verified hosted run")
    check(len(jobs) == len(MATRIX_JOB_NAMES) and {j.get("name") for j in jobs} == MATRIX_JOB_NAMES and
          all(j.get("conclusion") == "success" and j.get("run_id") == VERIFY_RUN for j in jobs),
          "verify matrix incomplete")
    check(any(j.get("id") == SM1_JOB and j.get("name") == "verify (ubuntu-latest, 3.13)" for j in jobs),
          "SM-1 Linux job missing")
    ok = [s for s in steps if s.get("name") == "SM-1 ledger gate (PR mode, milestones at or below pyproject version)"]
    check(len(ok) == 1 and ok[0].get("conclusion") == "success", "public SM-1 step did not pass")


def check_release_job(proof: dict) -> None:
    """Read-only runner receipt from original checks executed on exact cbb4ce1 export."""
    check(proof.get("commit") == NEW.commit and proof.get("tree") == NEW.tree and
          proof.get("version") == NEW.version and proof.get("manifest") == NEW.manifest and
          proof.get("checks") == {"check-input": "PASS", "trust-catalog": "PASS", "release-sm1": "PASS",
                                 "protected-double-build": "PASS"},
          "exact protected release preflight missing or incomplete")
    check(proof.get("historical") == "NOT_REPRODUCED", "historical evidence must not be relabeled")


def check_payload(bundle: Path) -> tuple[str, ...]:
    try:
        values = verified_bundle(bundle, NEW)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        raise Denied(f"bundle differs from the reviewed assets: {exc}") from exc
    check(values["checksumsSha256"] == SUMS_SHA, "SHA256SUMS changed")
    return tuple(sorted(NEW.names())) + ("release-manifest.json", "SHA256SUMS.txt")


def check_new_release(tag_state: int, releases_visible: list[dict], *, complete_listing: bool) -> None:
    """Caller must query tag and all releases including drafts with authenticated paginated REST."""
    check(complete_listing, "repeat check could not enumerate all releases and drafts")
    check(tag_state == 404 and not any(r.get("tag_name") == TAG for r in releases_visible),
          "tag or release already exists, or GitHub did not confirm absence")
