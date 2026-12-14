"""Hosts and Channel come from `design.config.json` only (Story 2.12; FR-8; AD-9; audit LC-11, LC-13).

Pure functions over a config already converted in memory (`convert_config`). Once the config exists it is the one
place to change the Host list and the Channel: a write command given `--agents` or `--channel` stops with
`CONFIG_IS_SOURCE` and names the config key to edit.
"""
from __future__ import annotations

from typing import Any, Mapping

from ..kernel import InvalidError
from .defaults import DEFAULT_CHANNEL, DEFAULT_HOSTS

AGENT_INTEGRATION_KEY = "agentIntegration"
HOSTS_CONFIG_KEY = "agentIntegration.hosts"
CHANNEL_CONFIG_KEY = "agentIntegration.channel"
CONFIG_IS_SOURCE = "CONFIG_IS_SOURCE"


def config_hosts(cfg: Mapping[str, Any]) -> list[str]:
    """`agentIntegration.hosts` of a converted config; the alpha.1 default Hosts when the key is absent."""
    hosts = cfg.get(AGENT_INTEGRATION_KEY, {}).get("hosts")
    return list(hosts) if hosts is not None else list(DEFAULT_HOSTS)


def config_channel(cfg: Mapping[str, Any]) -> str:
    """`agentIntegration.channel` of a converted config: the Channel the planner's Channel check applies."""
    return str(cfg.get(AGENT_INTEGRATION_KEY, {}).get("channel", DEFAULT_CHANNEL))


def refuse_source_flags(*, hosts_given: bool, channel_given: bool, command: str) -> None:
    """`CONFIG_IS_SOURCE` (exit 2) when a write command on a repo with a config got a Host or Channel flag."""
    keys = [k for k, given in ((HOSTS_CONFIG_KEY, hosts_given), (CHANNEL_CONFIG_KEY, channel_given)) if given]
    if not keys:
        return
    flags = " and ".join(f for f, given in (("--agents", hosts_given), ("--channel", channel_given)) if given)
    raise InvalidError(
        f"design.config.json exists and is the only source of Hosts and Channel: `{command}` does not take {flags}. "
        f"Edit {', '.join(keys)} in design.config.json and run the command again without the flag; nothing was written",
        reason_code=CONFIG_IS_SOURCE, fields={"configKeys": keys})
