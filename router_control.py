"""Control the scanner PC's egress WAN through mwan3 on the OpenWrt router.

The router has one mwan3 source-IP rule for the Windows scanner host
(``pin_host_112`` by default).  Changing the policy of that rule lets the
scanner test every configuration through an individual WAN link (ADSL, MCI or
Irancell) without touching other LAN clients or the default mwan3 policy.

SSH key authentication is required so the scheduled task can switch policies
non-interactively.  Every switch is paired with a restore to the default policy
by the caller, normally in a ``finally`` block.
"""

from __future__ import annotations

import ipaddress
import logging
import os
import re
import shutil
import subprocess
import time
import urllib.request
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)

NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
STATUS_MARKER = "---MWAN3-STATUS---"


class RouterControlError(RuntimeError):
    """The router could not be reached or its mwan3 policy could not be verified."""


@dataclass
class RouterConfig:
    enabled: bool = True
    host: str = "192.168.31.1"
    port: int = 22
    user: str = "root"
    key_path: str = "~/.ssh/configscaner_router"
    ssh_path: str = "ssh"
    rule: str = "pin_host_112"
    default_policy: str = "adsl_failover"
    settle_seconds: float = 2.0
    verify_attempts: int = 8
    verify_delay_seconds: float = 1.5
    verify_urls: list[str] = field(
        default_factory=lambda: [
            "https://icanhazip.com",
            "https://ipv4.icanhazip.com",
        ]
    )
    verify_timeout: float = 8.0
    connect_timeout: int = 10
    command_timeout: float = 30.0
    strict_host_key_checking: str = "accept-new"
    restore_retries: int = 3

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "RouterConfig":
        config = cls()
        if not isinstance(data, dict):
            return config
        known = {item.name for item in fields(cls)}
        for key, value in data.items():
            if key not in known:
                LOGGER.debug("Ignoring unknown router setting: %s", key)
                continue
            if key == "verify_urls":
                if isinstance(value, str):
                    value = [value]
                if isinstance(value, (list, tuple)):
                    value = [str(item).strip() for item in value if str(item).strip()]
            setattr(config, key, value)
        return config


def _validate_name(value: Any, what: str) -> str:
    text = str(value or "").strip()
    if not text or not NAME_RE.fullmatch(text):
        raise RouterControlError(f"invalid {what} name: {value!r}")
    return text


def _find_ssh(preferred: str) -> str:
    candidate = Path(str(preferred)).expanduser()
    if candidate.is_file():
        return str(candidate)
    found = shutil.which(str(preferred))
    if found:
        return found
    for fallback in (
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh.exe",
        Path("/usr/bin/ssh"),
    ):
        if fallback.is_file():
            return str(fallback)
    raise RouterControlError(
        "ssh executable not found; set router.ssh_path in config.json"
    )


def probe_public_ip(
    urls: list[str] | tuple[str, ...],
    *,
    timeout: float = 8.0,
) -> str:
    """Return the current public IPv4/IPv6 as seen by an external echo service."""
    candidates = [str(url).strip() for url in urls if str(url).strip()]
    if not candidates:
        raise RouterControlError("no egress verification URL configured")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    errors: list[str] = []
    for url in candidates:
        try:
            request = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) configscaner/1.0",
                    "Cache-Control": "no-cache",
                    "Pragma": "no-cache",
                },
            )
            with opener.open(request, timeout=timeout) as response:
                raw = response.read(2048).decode("utf-8", "replace")
            for line in raw.splitlines():
                text = line.strip()
                if not text:
                    continue
                try:
                    ipaddress.ip_address(text)
                    return text
                except ValueError:
                    continue
            errors.append(f"{url}: no IP address in response")
        except Exception as exc:  # pragma: no cover - network diagnostic path
            errors.append(f"{url}: {type(exc).__name__}: {exc}")
    raise RouterControlError("; ".join(errors))


class RouterController:
    """Switch and verify the scanner host's mwan3 policy over SSH."""

    def __init__(self, config: RouterConfig) -> None:
        self.config = config
        self.rule = _validate_name(config.rule, "mwan3 rule")
        self.default_policy = _validate_name(config.default_policy, "default policy")
        self.key_path = Path(str(config.key_path)).expanduser()
        if not self.key_path.is_file():
            raise RouterControlError(
                f"SSH key not found: {self.key_path}. "
                "Create and authorize it for root on the router first."
            )
        self.ssh_bin = _find_ssh(str(config.ssh_path))

    def _ssh_command(self, remote_command: str) -> list[str]:
        return [
            self.ssh_bin,
            "-i",
            str(self.key_path),
            "-p",
            str(int(self.config.port)),
            "-o",
            "BatchMode=yes",
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "PasswordAuthentication=no",
            "-o",
            f"ConnectTimeout={int(self.config.connect_timeout)}",
            "-o",
            f"StrictHostKeyChecking={self.config.strict_host_key_checking}",
            "-o",
            "LogLevel=ERROR",
            f"{self.config.user}@{self.config.host}",
            remote_command,
        ]

    def _run_remote(self, remote_command: str, *, timeout: float | None = None) -> str:
        command = self._ssh_command(remote_command)
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout if timeout is not None else float(self.config.command_timeout),
            )
        except subprocess.TimeoutExpired as exc:
            raise RouterControlError(
                f"SSH command timed out after {timeout or self.config.command_timeout}s: {remote_command}"
            ) from exc
        except OSError as exc:
            raise RouterControlError(f"could not run SSH: {exc}") from exc
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            raise RouterControlError(
                f"SSH command failed (exit {completed.returncode}): {remote_command}: {detail}"
            )
        return completed.stdout or ""

    def get_policy(self) -> str:
        output = self._run_remote(
            f"uci -q get mwan3.{self.rule}.use_policy",
            timeout=float(self.config.connect_timeout) + 5.0,
        )
        policy = output.strip()
        if not policy:
            raise RouterControlError(
                f"mwan3 rule {self.rule} has no use_policy value"
            )
        return policy

    def set_policy(self, policy: str) -> None:
        policy = _validate_name(policy, "mwan3 policy")
        command = (
            f"uci set mwan3.{self.rule}.use_policy='{policy}' && "
            "uci commit mwan3 && "
            "/etc/init.d/mwan3 reload"
        )
        self._run_remote(command)

    def _query_state(self) -> tuple[str, dict[str, str]]:
        command = (
            f"uci -q get mwan3.{self.rule}.use_policy; "
            f"echo '{STATUS_MARKER}'; "
            "mwan3 status 2>&1"
        )
        output = self._run_remote(command)
        if STATUS_MARKER in output:
            head, status = output.split(STATUS_MARKER, 1)
        else:
            head, status = output, ""
        policy_lines = [line.strip() for line in head.splitlines() if line.strip()]
        policy = policy_lines[-1] if policy_lines else ""
        states: dict[str, str] = {}
        for match in re.finditer(r"interface\s+(\S+)\s+is\s+(\S+)", status):
            states[match.group(1)] = match.group(2).lower().rstrip(".,")
        return policy, states

    def wait_ready(self, policy: str, interface: str | None = None) -> str:
        attempts = max(1, int(self.config.verify_attempts))
        last_error = "unknown error"
        for attempt in range(1, attempts + 1):
            try:
                current, states = self._query_state()
                if current != policy:
                    raise RouterControlError(
                        f"rule {self.rule} uses policy {current!r}, expected {policy!r}"
                    )
                if interface:
                    state = states.get(interface)
                    if state != "online":
                        raise RouterControlError(
                            f"interface {interface} is {state or 'unknown'}, expected online"
                        )
                egress_ip = probe_public_ip(
                    self.config.verify_urls, timeout=float(self.config.verify_timeout)
                )
                LOGGER.debug(
                    "Verified mwan3 policy %s on attempt %d/%d (egress IP %s)",
                    policy,
                    attempt,
                    attempts,
                    egress_ip,
                )
                return egress_ip
            except Exception as exc:
                last_error = str(exc)
                LOGGER.debug(
                    "Policy %s verification attempt %d/%d failed: %s",
                    policy,
                    attempt,
                    attempts,
                    exc,
                )
                if attempt < attempts:
                    time.sleep(max(0.2, float(self.config.verify_delay_seconds)))
        raise RouterControlError(
            f"policy {policy} was not ready after {attempts} attempts: {last_error}"
        )

    def switch_to(self, policy: str, interface: str | None = None) -> str:
        policy = _validate_name(policy, "mwan3 policy")
        LOGGER.info(
            "Switching mwan3 rule %s to policy %s%s ...",
            self.rule,
            policy,
            f" (interface {interface})" if interface else "",
        )
        self.set_policy(policy)
        settle = max(0.0, float(self.config.settle_seconds))
        if settle:
            time.sleep(settle)
        egress_ip = self.wait_ready(policy, interface)
        LOGGER.info(
            "Router rule %s now uses policy %s; public IP is %s",
            self.rule,
            policy,
            egress_ip,
        )
        return egress_ip

    def restore_default(self) -> str:
        retries = max(1, int(self.config.restore_retries))
        last_error = "unknown error"
        for attempt in range(1, retries + 1):
            try:
                current = self.get_policy()
                if attempt > 1 or current != self.default_policy:
                    self.set_policy(self.default_policy)
                    settle = max(0.0, float(self.config.settle_seconds))
                    if settle:
                        time.sleep(settle)
                egress_ip = self.wait_ready(self.default_policy)
                LOGGER.info(
                    "Router rule %s restored to %s; public IP is %s",
                    self.rule,
                    self.default_policy,
                    egress_ip,
                )
                return egress_ip
            except Exception as exc:
                last_error = str(exc)
                LOGGER.warning(
                    "Restoring router policy %s failed (attempt %d/%d): %s",
                    self.default_policy,
                    attempt,
                    retries,
                    exc,
                )
                if attempt < retries:
                    time.sleep(2.0)
        raise RouterControlError(
            f"could not restore mwan3 rule {self.rule} to {self.default_policy}: {last_error}"
        )

    def ensure_default(self) -> str:
        return self.restore_default()
