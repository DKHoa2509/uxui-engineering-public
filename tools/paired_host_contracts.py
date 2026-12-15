"""Public Host config, generators, and all-Host init. No native Host app is launched."""
import json
from pathlib import Path

INSTRUCTIONS = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
MARKER_START = '<!-- uxui:managed:start id="uxui-core" -->'
COLLISION = ".claude/skills/uxui-audit/SKILL.md"
AUDIT_FILE = "uxui-audit/SKILL.md"
AUDIT_SKILL = f"skills/{AUDIT_FILE}"
DISCOVER = """
import json
from uxui_cli import frameworkdata, hosts
print(json.dumps(dict(
    agents=list(hosts.HOST_DISPLAY_NAMES),
    adapterSkillDirs=list(hosts.ADAPTER_HOST_SKILL_DIRS.values()),
    runtime=str(frameworkdata.bundled_runtime_dir()),
)))
"""
DRIVER = """
import json, sys
from pathlib import Path
from uxui_cli import config, hosts
p = Path(sys.argv[1]); selected=sys.argv[2].split(',')
cfg=config.build_default_config(product='Fixture',owner='QA',hosts=selected)
out={}
for host in selected:
    out[host]={k:v.hex() for k,v in sorted(hosts.plan_host_projections([host],p).items())}
print(json.dumps([cfg,config.validate_design_config(cfg),config.validate_design_config({'schemaVersion':99}),
                  config.config_hosts(cfg),hosts.HOST_INSTRUCTION_FILES,hosts.HOST_SKILL_READ_DIRS,out,
                  hosts.managed_instruction_body('4.0.0-alpha.3',selected,['landing-content'])]))
"""


def host_inputs(sides):
    """Read each anchored Framework facade, not the private layout or a duplicate registry."""
    old, new = sides
    prior, current = [json.loads(side.python("-c", DISCOVER)) for side in sides]
    agents = prior["agents"]
    adapter_dirs = prior["adapterSkillDirs"]
    assert agents == current["agents"] and len(agents) == len(set(agents)) == 4
    assert adapter_dirs == current["adapterSkillDirs"] and len(adapter_dirs) == len(set(adapter_dirs)) == 3
    for side, view in zip(sides, (prior, current)):
        runtime = Path(view["runtime"]).resolve()
        assert runtime.is_dir() and runtime.is_relative_to(side.source.resolve()), (side.version, runtime)
    return ",".join(agents), adapter_dirs, Path(prior["runtime"])


def _projection(s, files):
    before = {d: files(s.source / d) for d in ("skills", "adapters")}
    s.tool("build_skills")
    s.tool("build_adapters")
    assert before == {d: files(s.source / d) for d in before} and not s.git("status", "--porcelain")
    out = {}
    for d, entries in before.items():
        for rel in entries:
            p = f"{d}/{rel}"
            out[p] = (s.source / p).read_bytes().replace(s.version.encode(), b"<version>")
    return out


def seed_consumer(directory: Path) -> Path:
    project = directory / "fixture"
    (project / "src").mkdir(parents=True)
    (project / "src/index.html").write_bytes(b"<main>Fixture</main>\n")
    for name in INSTRUCTIONS:
        (project / name).write_bytes(("# Custom " + name + "\n\nKeep this team rule.\n").encode())
    return project


def host_contracts(sides, files, old_zip, old_sha, host_config):
    old, new = sides
    agents, adapter_skill_dirs, runtime = host_config
    output = [json.loads(s.python("-c", DRIVER, runtime, agents)) for s in sides]
    assert output[0] == output[1]
    _, valid, invalid, selected, instructions, read_dirs, per_host, body = output[0]
    assert valid == [] and invalid and selected == agents.split(",") and set(instructions) == set(read_dirs) == set(per_host)
    assert all(len([p for p in per_host[h] if p.endswith("/SKILL.md")]) == 18 for h in per_host) and "Managed Block" in body
    pre, post = [_projection(s, files) for s in sides]
    assert pre.keys() == post.keys()
    changed = [p for p in pre if pre[p] != post[p]]
    assert set(changed) == {AUDIT_SKILL, *(f"{directory}/{AUDIT_FILE}" for directory in adapter_skill_dirs)}
    assert all(post[p] == post[AUDIT_SKILL] for p in changed)
    assert b'ARC-001 through ARC-005' in post[AUDIT_SKILL] and b'mode: "read-only"' in post[AUDIT_SKILL]
    installed = []
    for s in sides:
        project = seed_consumer(s.work / "all-hosts")
        before = files(project)
        args = ("init", "--project", project, "--agents", agents, "--artifact", old_zip, "--sha256", old_sha)
        planned = s.cli(*args, "--dry-run")
        assert planned["applied"] is False and files(project) == before
        assert s.cli(*args, "--apply")["applied"] is True
        status = s.cli("status", "--project", project)
        assert status["pinMatch"] is True and status["installedVersion"] == old.version
        after = files(project)
        assert after["src/index.html"] == before["src/index.html"]
        for name in INSTRUCTIONS:
            assert (project / name).read_text().startswith(f"# Custom {name}\n\nKeep this team rule.\n")
        assert {p.split("/")[0] for p in after if "/skills/" in p and p.endswith("/SKILL.md") and p.startswith(".")} == {".claude", ".agents"}
        lock = project / ".uxui/lock.json"
        data = json.loads(lock.read_text())
        # Keep all stable pin fields; the observed timestamp alone is volatile.
        installed.append({**after, ".uxui/lock.json": s.normalize(data, stamp=False)})
        for rel, text, reason in (
            ("CLAUDE.md", MARKER_START + "\nstray\n", "AMBIGUOUS_MANAGED_BLOCK"),
            (COLLISION, "Team skill that must survive.\n", "UNMANAGED_COLLISION"),
        ):
            case = seed_consumer(s.work / reason)
            bad = case / rel
            bad.parent.mkdir(parents=True, exist_ok=True)
            bad.write_bytes(text.encode())
            snapshot = files(case)
            for mode in ("--dry-run", "--apply"):
                env = s.cli("init", "--project", case, "--agents", agents, "--artifact", old_zip,
                            "--sha256", old_sha, mode, code=4)
                assert env["reasonCode"] == reason and env["paths"] == [rel] and files(case) == snapshot
        edited = project / COLLISION
        edited.write_bytes(edited.read_bytes() + b"\nTeam edit inside managed file.\n")
        snapshot = files(project)
        env = s.cli("init", "--project", project, "--artifact", old_zip, "--sha256", old_sha, "--apply", code=4)
        assert env["reasonCode"] == "MODIFIED_MANAGED_FILE" and COLLISION in env["paths"] and files(project) == snapshot
    assert installed[0] == installed[1], [p for p in installed[0] if installed[0][p] != installed[1].get(p)]
    return {"host-config-shared-pin": "OBSERVED", "host-generator-exact-reviewed-delta": "OBSERVED",
            "all-host-init-shared-pin-and-refusals": "OBSERVED"}
