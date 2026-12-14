"""v4 real CLI subprocess across all subcommands (via tests.ledger.cli, never PATH)."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from tests.doctor_hosts import doctor_path, write_stub
from tests.ledger.cli import run_cli
from tests.conftest import _make_sample_web_repo
from uxui_cli.kernel import VERSION


def test_real_cli_subprocess_all_subcommands_and_mcp_css_finding(tmp_path: Path, two_releases: dict) -> None:
    """Execute the real `uxui` CLI (sys.executable + uxui_cli.main:main via tests.ledger.cli) across all subcommands + verify real CSS violation detected via CLI & MCP."""

    def cli(*args: str) -> subprocess.CompletedProcess[str]:
        # Story 3.3 (AD-4): read-only commands read only trusted Runtimes; the runner trusts the r1 release.
        return run_cli(*args, timeout=60, trust_zips=(two_releases["r1"]["consumerZip"],))

    r_ver = cli("--version")
    assert r_ver.returncode == 0 and f"uxui {VERSION}" in r_ver.stdout

    repo = _make_sample_web_repo(tmp_path)
    # 1. init --dry-run
    r_dry = cli("init", "--project", str(repo), "--agents", "claude,codex", "--profile", "saas-erp-crm", "--artifact", two_releases["r1"]["consumerZip"], "--sha256", two_releases["r1"]["consumerZipSha256"], "--dry-run", "--json")
    assert r_dry.returncode == 0 and json.loads(r_dry.stdout)["applied"] is False

    # 2. init --apply
    r_init = cli("init", "--project", str(repo), "--agents", "claude,codex", "--profile", "saas-erp-crm", "--artifact", two_releases["r1"]["consumerZip"], "--sha256", two_releases["r1"]["consumerZipSha256"], "--apply", "--json")
    assert r_init.returncode == 0 and json.loads(r_init.stdout)["applied"] is True

    # 3. status, doctor, context, rules, skills list, check-update, verify
    assert json.loads(cli("status", "--project", str(repo), "--json").stdout)["pinMatch"] is True
    # Story 8.6: doctor is healthy only when a uxui CLI outside the project resolves (here through UXUI_BIN).
    install = tmp_path / "install"
    fake_cli = write_stub(install, "uxui")

    def doctor() -> subprocess.CompletedProcess[str]:
        return run_cli("doctor", "--project", str(repo), "--json", timeout=60,
                       env={**doctor_path(install), "UXUI_BIN": str(fake_cli)},
                       trust_zips=(two_releases["r1"]["consumerZip"],))

    # Exercise both sides of host discovery without relying on the developer's or CI runner's PATH.
    missing = doctor()
    report = json.loads(missing.stdout)
    assert (missing.returncode, report["status"]) == (1, "ISSUES_FOUND"), report
    assert {f["host"] for f in report["findings"] if f["code"] == "HOST_NOT_AVAILABLE"} == {"claude", "codex"}
    for host in ("claude", "codex"):
        write_stub(install, host)
    r_doc = doctor()
    assert r_doc.returncode == 0, r_doc.stdout
    healthy = json.loads(r_doc.stdout)
    assert healthy["status"] == "HEALTHY"
    assert all(healthy["hosts"][host]["version"] == "fixture-host 1.0" for host in ("claude", "codex"))
    assert json.loads(cli("context", "--project", str(repo), "--task", "accessibility", "--json").stdout)["pinStatus"] == "PINNED_OK"
    assert json.loads(cli("rules", "--project", str(repo), "--profile", "saas-erp-crm", "--level", "MUST", "--json").stdout)["matchedCount"] > 0
    assert json.loads(cli("skills", "list", "--project", str(repo), "--json").stdout)["count"] == 18
    assert cli("check-update", "--project", str(repo), "--channel", "preview", "--json").returncode == 0
    assert cli("verify", "--project", str(repo), "--scope", "full", "--json").returncode == 0

    # 4. Inject raw hex literal into src/app.css -> CLI verify returns exit code 1 (FINDINGS) AND MCP catches FND-001
    css_file = repo / "src/app.css"
    orig_css = css_file.read_text(encoding="utf-8")
    css_file.write_text(orig_css + ".bad { color: #ff0000; }\n", encoding="utf-8")

    r_fail = cli("verify", "--project", str(repo), "--scope", "full", "--json")
    assert r_fail.returncode == 1
    fail_json = json.loads(r_fail.stdout)
    assert fail_json["status"] == "FAIL"
    assert any(i["ruleId"] == "FND-001" and "#ff0000" in i["value"] for i in fail_json["issues"])

    mcp_reqs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "e2e", "version": "1"}}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "uxui_verify", "arguments": {"scope": "full"}}},
    ]
    mcp_proc = run_cli("mcp", "serve", "--project", str(repo), input_text="\n".join(json.dumps(x) for x in mcp_reqs) + "\n", timeout=30,
                       trust_zips=(two_releases["r1"]["consumerZip"],))
    assert mcp_proc.returncode == 0
    m2 = [json.loads(l) for l in mcp_proc.stdout.splitlines() if l.strip()][1]
    assert m2["result"]["isError"] is False  # findings are a valid structured report
    m2_data = json.loads(m2["result"]["content"][0]["text"])
    assert m2_data["status"] == "FAIL" and any(i["ruleId"] == "FND-001" for i in m2_data["issues"])

    # Restore clean CSS, then test update -> rollback -> uninstall via real CLI
    css_file.write_text(orig_css, encoding="utf-8")
    r_upd = cli("update", "--project", str(repo), "--to", "4.0.0-alpha.2", "--artifact", two_releases["r2"]["consumerZip"], "--sha256", two_releases["r2"]["consumerZipSha256"], "--apply", "--json")
    assert r_upd.returncode == 0 and json.loads(r_upd.stdout)["toVersion"] == "4.0.0-alpha.2"
    r_rb = cli("rollback", "--project", str(repo), "--to", "4.0.0-alpha.1", "--apply", "--json")
    assert r_rb.returncode == 0 and json.loads(r_rb.stdout)["toVersion"] == "4.0.0-alpha.1"
    r_un = cli("uninstall", "--project", str(repo), "--apply", "--json")
    assert r_un.returncode == 0 and not (repo / "vendor/rulebook").exists()
