"""Shape tests for the inactive guard; no live release permissions implied."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import public_alpha4_publish_guard as g  # noqa: E402

TEST_CONTROL = "1" * 40
CURRENT = datetime(2026, 12, 15, 19, 30, tzinfo=timezone.utc)


def context(**changes):
    return {"event_name": "workflow_dispatch", "run_attempt": "1", "repository": g.REPO,
            "repository_id": str(g.REPO_ID), "ref": "refs/heads/main", "workflow_ref": g.WORKFLOW_REF,
            "sha": TEST_CONTROL, "workflow_sha": TEST_CONTROL, "actor": g.OWNER,
            "actor_id": str(g.OWNER_ID), "triggering_actor": g.OWNER, **changes}


def artifact(**changes):
    return {"id": g.ARTIFACT_ID, "name": g.ARTIFACT_NAME, "size_in_bytes": g.SIZE,
            "digest": "sha256:" + g.ARCHIVE_SHA, "expired": False,
            "created_at": "2026-12-15T19:21:26Z", "expires_at": "2026-12-29T19:21:25Z",
            "workflow_run": {"id": g.REHEARSAL_RUN, "repository_id": g.REPO_ID,
                             "head_repository_id": g.REPO_ID, "head_sha": g.CONTROL}, **changes}


class PublicAlpha4GuardTest(unittest.TestCase):
    def test_only_exact_dispatch_is_allowed(self):
        g.check_dispatch(context(), TEST_CONTROL)
        for bad in ({"event_name": "issue_comment"}, {"event_name": "pull_request_target"},
                    {"run_attempt": "2"}, {"ref": "refs/heads/topic"}, {"sha": "a" * 40}):
            with self.subTest(bad=bad), self.assertRaises(g.Denied):
                g.check_dispatch(context(**bad), TEST_CONTROL)

    def test_maintainer_impostor_or_rerun_actor_is_denied(self):
        for bad in ({"actor_id": "211655513"}, {"actor": "lookalike"}, {"triggering_actor": "someone-else"},
                    {"repository_id": "123"}):
            with self.subTest(bad=bad), self.assertRaises(g.Denied):
                g.check_dispatch(context(**bad), TEST_CONTROL)

    def test_artifact_expiry_change_and_wrong_local_bytes_are_denied(self):
        with TemporaryDirectory() as tmpdir:
            downloaded = Path(tmpdir) / "proof.zip"
            downloaded.write_bytes(b"different archive")
            with self.assertRaisesRegex(g.Denied, "metadata"):
                g.check_artifact(artifact(expired=True), downloaded, CURRENT)
            with self.assertRaisesRegex(g.Denied, "metadata"):
                g.check_artifact(artifact(digest="sha256:" + "0" * 64), downloaded, CURRENT)
            with self.assertRaisesRegex(g.Denied, "stale"):
                g.check_artifact(artifact(), downloaded, datetime(2026, 12, 25, tzinfo=timezone.utc))
            with self.assertRaisesRegex(g.Denied, "different bytes"):
                g.check_artifact(artifact(), downloaded, CURRENT)

    def test_approved_review_must_bind_exact_target_and_not_be_self(self):
        approved = {"decision": "approved", "reviewer_id": 123, "binding": g.review_binding(),
                    "prevent_self_review": True, "admin_bypass": False}
        g.check_approval(approved, 123)
        with self.assertRaisesRegex(g.Denied, "independent"):
            g.check_approval({**approved, "reviewer_id": g.OWNER_ID}, g.OWNER_ID)
        with self.assertRaisesRegex(g.Denied, "missing protected approval"):
            g.check_approval({**approved, "binding": {**g.review_binding(), "artifact_id": 0}}, 123)

    def test_foreign_files_and_repeat_release_are_denied(self):
        with TemporaryDirectory() as tmpdir:
            bundle = Path(tmpdir)
            (bundle / "unknown.txt").write_text("extra file")
            with self.assertRaisesRegex(g.Denied, "members"):
                g.check_payload(bundle)
        g.check_new_release(404, [], complete_listing=True)
        for status, releases, complete in ((200, [], True), (403, [], True),
                                            (404, [{"tag_name": g.TAG, "draft": True}], True), (404, [], False)):
            with self.subTest(status=status, releases=releases), self.assertRaises(g.Denied):
                g.check_new_release(status, releases, complete_listing=complete)

    def test_missing_preflight_or_relabelled_history_denied(self):
        proof = {"commit": g.NEW.commit, "tree": g.NEW.tree, "version": g.NEW.version,
                 "manifest": g.NEW.manifest, "historical": "NOT_REPRODUCED",
                 "checks": {"check-input": "PASS", "trust-catalog": "PASS", "release-sm1": "PASS",
                            "protected-double-build": "PASS"}}
        g.check_release_job(proof)
        with self.assertRaisesRegex(g.Denied, "historical"):
            g.check_release_job({**proof, "historical": "PASS"})
        with self.assertRaisesRegex(g.Denied, "preflight"):
            g.check_release_job({k: v for k, v in proof.items() if k != "checks"})


if __name__ == "__main__":
    unittest.main()
