"""Forward package/CLI evidence; only compare exact checksums for identical inputs."""
import json
from pathlib import Path

from paired_host_contracts import seed_consumer

BUILD_SHARED = """
import sys
from pathlib import Path
from uxui_cli.release import build_release_bundle
source,out,version,commit=sys.argv[1:]
build_release_bundle(Path(source),Path(out),version=version,commit_sha=commit)
"""
KINDS = {"source", "consumer", "adapter-claude", "adapter-codex", "adapter-gemini", "adapter-mcp", "wheel", "sbom"}


def _verify_delta(old, new):
    # Exact review of this pinned change: 5 ARC rules and documented link/Markdown additions.
    for path, delta in [(("rules",), 5), (("levels", "SHOULD"), 5), (("assets", "markdown"), 3),
                        (("assets", "local"), 6), (("assets", "external"), 12)]:
        a, b = old, new
        for key in path[:-1]:
            a, b = a[key], b[key]
        assert b[path[-1]] - a[path[-1]] == delta
        a[path[-1]] += delta
    assert old == new


def _verify(s, import_from=None):
    report = s.cli("verify", "--package", cwd=s.source if not import_from else s.work, import_from=import_from)
    assert (report["status"], report["exitCode"], report["mode"]) == ("PASS", 0, "package")
    return s.normalize(report)


def _bundle(s, output, run, files, digest):
    doc = json.loads((output / "release-manifest.json").read_text(encoding="utf-8"))
    assert (doc["commitSha"], doc["version"]) == (s.commit, s.version)
    assert doc["artifacts"] == run["artifacts"] and {a["kind"] for a in doc["artifacts"].values()} == KINDS
    sums = {}
    for line in (output / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        sha, name = line.split("  ", 1)
        assert name == Path(name).name and name not in sums
        sums[name] = sha
    actual = files(output)
    assert {**sums, "SHA256SUMS.txt": digest(output / "SHA256SUMS.txt")} == actual
    assert set(sums) == set(doc["artifacts"]) | {"release-manifest.json"}
    for name, entry in doc["artifacts"].items():
        assert (entry["sha256"], entry["bytes"]) == (sums[name], (output / name).stat().st_size)
    assert run["releaseManifestSha256"] == sums["release-manifest.json"]
    for kind in ("consumer", "source"):
        name, meta = next((n, m) for n, m in doc["artifacts"].items() if m["kind"] == kind)
        assert "manifestSha256" in meta
        if kind == "consumer":
            assert run["consumerManifestSha256"] == meta["manifestSha256"]
        assert run[kind + "ZipSha256"] == meta["sha256"] and Path(run[kind + "Zip"]) == output / name
    return {**s.normalize(doc), "artifacts": {
        s.normalize(n): sorted(m) for n, m in doc["artifacts"].items()
    }, "commitSha": "<verified commit>"}, sums


def package_contracts(sides, uv, files, digest, agents):
    old, new = sides
    results, package_views, statuses, shapes, fixtures = {}, [], [], [], []
    for s in sides:
        project = seed_consumer(s.work / "cli")
        fixtures.append(project)
        statuses.append(s.normalize(s.cli("status", "--project", project), project=project))
        package_views.append(_verify(s))
        wrapped = s.normalize(json.loads(s.tool("verify", "--mode", "package")))
        assert wrapped == package_views[-1]["result"]
        outputs, hashes = [], []
        for num in (1, 2):
            wheel = Path(s.tool("build_release_wheel", "--out", s.work / f"wheel-{num}"))
            dest = s.work / f"bundle-{num}"
            run = s.cli("release", "build", "--wheel", wheel, "--out", dest, cwd=s.source)
            shape, sums = _bundle(s, dest, run, files, digest)
            outputs.append((dest, wheel))
            hashes.append(sums)
        assert hashes[0] == hashes[1] and files(outputs[0][0]) == files(outputs[1][0])
        shapes.append(shape)
        neutral = s.work / "installed"
        s.run(uv, "pip", "install", "--offline", "--no-deps", "--target", neutral, outputs[0][1])
        assert Path(s.python("-c", "import uxui_cli; print(uxui_cli.__file__)", import_from=neutral)).is_relative_to(neutral)
        assert s.python("-c", "from uxui_cli.kernel import VERSION; print(VERSION)", import_from=neutral) == s.version
        installed = _verify(s, import_from=neutral)
        assert installed["result"]["rules"] == package_views[-1]["result"]["rules"]
        assert installed["result"]["levels"] == package_views[-1]["result"]["levels"]
        results[s.version] = hashes[0]

    assert statuses[0] == statuses[1] and statuses[0]["initialized"] is False
    _verify_delta(*(v["result"] for v in package_views))
    assert package_views[0] == package_views[1] and shapes[0] == shapes[1]
    # Same source/version/commit fed to both versions of the lower-level builder.
    built = []
    for s in sides:
        output = s.work / "shared-old-input"
        s.python("-c", BUILD_SHARED, old.source, output, old.version, old.commit)
        built.append(files(output))
    assert built[0] == built[1] and "SHA256SUMS.txt" in built[0]
    old_zip = old.work / "bundle-1" / f"uxui-engineering-{old.version}-consumer.zip"
    old_sha = results[old.version][old_zip.name]
    dry, catalogs = [], []
    for s, project in zip(sides, fixtures):
        before = files(project)
        plan = s.cli("init", "--project", project, "--agents", agents, "--artifact", old_zip, "--sha256", old_sha, "--dry-run")
        assert plan["applied"] is False and files(project) == before
        dry.append(s.normalize(plan, project=project, stamp=False))
        catalog = s.normalize(s.cli("skills", "list", "--project", project), project=project)
        audit, = [row for row in catalog["skills"] if row["name"] == "uxui-audit"]
        catalog["audit-description"] = audit.pop("description")
        catalogs.append(catalog)
    assert dry[0] == dry[1]
    assert "frontend architecture" not in catalogs[0].pop("audit-description")
    assert "frontend architecture" in catalogs[1].pop("audit-description")
    assert catalogs[0] == catalogs[1]
    return {
        "package-status-verified-exact-delta": "OBSERVED",
        "package-wrapper-equals-cli-result": "OBSERVED",
        "release-envelope-and-two-builds-per-tree": {"status": "OBSERVED", "sums": results},
        "two-builders-identical-public-input": {"status": "OBSERVED", "checksums": built[0]["SHA256SUMS.txt"]},
        "cli-init-preview-and-skills-delta": "OBSERVED",
    }, old_zip, old_sha
