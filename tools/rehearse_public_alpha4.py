#!/usr/bin/env python3
"""Read-only publication rehearsal: verifies two exact bundles and exercises only temporary consumers."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

REPO = "DKHoa2509/uxui-engineering-public"
ENTRY = "import sys; from uxui_cli.main import main; raise SystemExit(main(sys.argv[1:]))"
NS = "uxui-engineering"
ARC = {f"ARC-{i:03d}" for i in range(1, 6)}
PRESERVE = ("AGENTS.md", "design.config.json", "src/index.html", "brand.css", "exceptions.json")


@dataclass(frozen=True)
class Anchor:
    version: str
    commit: str
    tree: str
    manifest: str
    runtime: str

    def names(self):
        suffixes = ("source", "consumer", "adapter-claude", "adapter-codex", "adapter-gemini", "adapter-mcp")
        return {**{f"{NS}-{self.version}-{s}.zip": s for s in suffixes},
                f"{NS}-{self.version}-sbom.cdx.json": "sbom",
                f"uxui_engineering-{self.version.replace('-alpha.', 'a')}-py3-none-any.whl": "wheel"}


OLD = Anchor("4.0.0-alpha.3", "39f90254783b71681509bc3da743abca681ae501", "07d398da42218ee70e44c2d2599768c0a0ad0433",
             "65af64187740a5d407aa392ff8e6d6e2ab35a80050adc4330588eaee578f8cc1",
             "fca6a4e056b3c72be64830d0f545fda2b1857c561536876ce7124a6bb47d2fd2")
NEW = Anchor("4.0.0-alpha.4", "cbb4ce1ea68f175e192d730f434ad77d321ae824", "7064b8775424ba1bd7714d5410f17a818a2bde45",
             "4364bde5a43bad2c22f9f52c25c00bc8ba038d067565542d29bc012622c43fdf",
             "5e438f10b3f0e2fbec88c06d52be8f2466afe68831419ec2e7f1808af650aab5")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root):
    return {f.relative_to(root).as_posix(): sha(f) for f in root.rglob("*") if f.is_file()}


def verified_bundle(folder: Path, ref: Anchor) -> dict:
    folder = folder.resolve()
    expected = ref.names()
    manifest = folder / "release-manifest.json"
    require({p.name for p in folder.iterdir()} == set(expected) | {manifest.name, "SHA256SUMS.txt"},
            "Incorrect or extra bundle members")
    require(all(p.is_file() and not p.is_symlink() for p in folder.iterdir()), "Expected regular bundle files")
    require(sha(manifest) == ref.manifest, "Not the reviewed release manifest")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    fields = ("schemaVersion", "product", "version", "channel", "commitSha", "runtimeApiVersion")
    require(tuple(data[k] for k in fields) == (1, NS, ref.version, "preview", ref.commit, 1),
            "Incorrect manifest identity")
    artifacts = data["artifacts"]
    require(set(artifacts) == set(expected), "Missing or unexpected artifacts in manifest")
    checks = folder / "SHA256SUMS.txt"
    expected_checks = []
    for name in sorted(expected):
        entry, path = artifacts[name], folder / name
        require((entry["kind"], entry["bytes"], entry["sha256"]) == (expected[name], path.stat().st_size, sha(path)),
                f"Artifact identity or bytes changed: {name}")
        expected_checks.append(f'{entry["sha256"]}  {name}\n')
    expected_checks.append(f"{ref.manifest}  {manifest.name}\n")
    require(checks.read_bytes() == "".join(expected_checks).encode("utf-8"), "Incorrect SHA256SUMS")
    return {**asdict(ref), "checksumsSha256": sha(checks), "artifacts": artifacts}


def command(args, *, cwd, env, code=0) -> str:
    p = subprocess.run([str(a) for a in args], cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                       encoding="utf-8", timeout=180, check=False)
    require(p.returncode == code, f"Unexpected exit {p.returncode}: {p.stdout[:3000]} {p.stderr[:3000]}")
    return p.stdout


def install(folder, receipt, work, ref):
    wheel, = [folder / n for n, d in receipt["artifacts"].items() if d["kind"] == "wheel"]
    site = work / ref.version
    home = work / "home"
    home.mkdir(exist_ok=True)
    env = {"PATH": os.defpath, "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
           "PYTHONPATH": str(site), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "PIP_DISABLE_PIP_VERSION_CHECK": "1"}
    uv = shutil.which("uv")
    installer = [uv, "pip", "install", "--offline", "--python", sys.executable] if uv else [
        sys.executable, "-m", "pip", "install", "--no-index"]
    command([*installer, "--no-deps", "--target", site, wheel], cwd=work, env=env)

    env["UXUI_BIN"] = str(site / "bin/uxui")
    require((site / "bin/uxui").is_file(), "Installed executable is missing")

    def cli(*args, code=0):
        text = command([sys.executable, "-B", "-c", ENTRY, *args, "--json"], cwd=work, env=env, code=code)
        return json.loads(text)

    info = command([sys.executable, "-B", "-c",
                    "import uxui_cli; from uxui_cli.kernel import VERSION; print(uxui_cli.__file__); print(VERSION)"],
                   cwd=work, env=env).splitlines()
    require(len(info) == 2 and Path(info[0]).resolve().is_relative_to(site) and info[1] == ref.version,
            "CLI was not imported from the installed wheel")
    package = cli("verify", "--package")
    require(package["status"] == "PASS" and package["version"] == ref.version, "Wheel smoke failed")
    return cli


def chosen(folder, receipt):
    name, = [n for n, m in receipt["artifacts"].items() if m["kind"] == "consumer"]
    return ("--artifact", folder / name, "--sha256", receipt["artifacts"][name]["sha256"])


def observed_context(cli, project, target, expected_arc):
    result = cli("context", "--project", project, "--task", "audit")
    lock = json.loads((project / ".uxui/lock.json").read_text(encoding="utf-8"))
    require((lock["runtimeVersion"], lock["runtimeDigest"]) == (target.version, target.runtime), "Wrong installed pin")
    require(result["pinStatus"] == "PINNED_OK" and result["runtimeTrust"] == "catalog", "Pin is not trusted")
    found = {row["id"] for row in result["rules"] if re.fullmatch(r"ARC-[0-9]+", row["id"])}
    require(found == expected_arc, "Audit changed under an unexpected pin")
    status = cli("status", "--project", project)
    require(status["pinMatch"] and not status["incompleteTransaction"] and not any(status["managedDrift"].values()),
            "Status reports drift or incomplete lifecycle operation")


def lifecycle(old_dir, new_dir, old, new, scratch):
    a, b = install(old_dir, old, scratch, OLD), install(new_dir, new, scratch, NEW)
    project = scratch / "synthetic-project"
    (project / "src").mkdir(parents=True)
    (project / "src/index.html").write_bytes(b"<main>Customer-owned</main>\n")
    (project / "AGENTS.md").write_bytes(b"# My team\n\nKeep this note.\n")
    (project / "brand.css").write_bytes(b"/* Customer brand */\n")
    (project / "exceptions.json").write_bytes(b'{"notes":["customer-owned fixture"]}\n')
    p = ("--project", project)
    require(a("init", *p, "--agents", "codex", *chosen(old_dir, old), "--apply")["applied"], "Initial install failed")
    observed_context(b, project, OLD, set())
    before = snapshot(project)
    update = ("update", *p, "--to", NEW.version, *chosen(new_dir, new))
    refusal = b(*update[:-1], "0" * 64, "--apply", code=4)
    require(refusal["reasonCode"] == "ARTIFACT_DIGEST_MISMATCH" and before == snapshot(project),
            "Bad consumer artifact hash must refuse unchanged")
    edited = project / ".agents/skills/uxui-audit/SKILL.md"
    original = edited.read_bytes()
    edited.write_bytes(original + b"\nKeep my edit.\n")
    dirty = snapshot(project)
    refusal = b(*update, "--apply", code=4)
    require(refusal["reasonCode"] == "MODIFIED_MANAGED_FILE" and edited.relative_to(project).as_posix() in refusal["paths"]
            and dirty == snapshot(project), "Managed ownership conflict must refuse unchanged")
    edited.write_bytes(original)
    require(not b(*update, "--dry-run")["applied"] and before == snapshot(project), "Update preview wrote files")
    require(b(*update, "--apply")["applied"], "Update did not apply")
    observed_context(b, project, NEW, ARC)
    doctor = b("doctor", *p, code=1)
    require({f["code"] for f in doctor["findings"]} == {"HOST_NOT_AVAILABLE"}, "Unexpected doctor findings")
    updated = snapshot(project)
    require(all(updated[n] == before[n] for n in PRESERVE[1:]), "Customer files changed")
    require((project / "AGENTS.md").read_bytes().startswith(b"# My team\n\nKeep this note.\n"), "Team instructions changed")
    require(not b(*update, "--dry-run")["applied"] and updated == snapshot(project), "Repeat preview changed files")
    rollback = ("rollback", *p, "--to", OLD.version)
    require(not b(*rollback, "--dry-run")["applied"] and updated == snapshot(project), "Rollback preview wrote files")
    require(b(*rollback, "--apply")["applied"], "Rollback did not apply")
    observed_context(b, project, OLD, set())
    after = snapshot(project)
    protected = {f for f in before if f.startswith(("vendor/rulebook/", ".agents/skills/"))} | set(PRESERVE)
    require(all(after[f] == before[f] for f in protected), "Rollback did not restore original protected bytes")
    return ["old-wheel-install", "new-wheel-install", "old-pin-isolation", "wrong-hash-refusal", "edited-managed-file-refusal",
            "update-preview-no-write", "update-apply-trusted", "repeat-preview-no-write",
            "rollback-preview-no-write", "rollback-exact-bytes"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior_bundle", type=Path)
    parser.add_argument("candidate_bundle", type=Path)
    args = parser.parse_args()
    paths = args.prior_bundle.resolve(), args.candidate_bundle.resolve()
    receipts = [verified_bundle(directory, anchor) for directory, anchor in zip(paths, (OLD, NEW))]
    with TemporaryDirectory(prefix="uxui-alpha4-rehearsal-") as work:
        results = lifecycle(*paths, *receipts, Path(work))
    print(json.dumps({"kind": "UXUI_EXACT_ARTIFACT_REHEARSAL_ONLY", "repository": REPO, "bundles": receipts,
                      "cases": dict.fromkeys(results, "OBSERVED"), "legacyHistoryStatus": "NOT_REPRODUCED",
                      "legacyBaselineStatus": "NOT_REPRODUCED", "nativeHost": "NOT_RUN",
                      "releaseEligibility": "NOT_EVALUATED"}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
