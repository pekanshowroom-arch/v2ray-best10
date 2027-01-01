#!/usr/bin/env python3
"""Fetch a V2Ray subscription, test its nodes through real Xray, and publish
the best ones as a small subscription file.

Typical local use:

    python scanner.py                # scan and push
    python scanner.py --no-push      # scan only
    python scanner.py --limit 30 -v  # quick test
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from config_parser import ParseError, is_private_host, parse_config
from publisher import (
    mirror_legacy_root,
    publish_to_git,
    raw_urls,
    write_index_readme,
    write_outputs,
)
from router_control import RouterConfig, RouterController, probe_public_ip
from subscription import extract_raw_configs, fetch_subscription
from tester import TestSettings, prefilter_configs, test_configs

BASE_DIR = Path(__file__).resolve().parent
LOGGER = logging.getLogger("scanner")

DEFAULT_NETWORKS: list[dict] = [
    {
        "id": "adsl",
        "label": "ADSL",
        "label_fa": "ای‌دی‌اس‌ال (سیم/PPPoE)",
        "policy": "wan_only",
        "interface": "wan",
        "transport": "Ethernet / PPPoE (wan)",
        "folder": "adsl",
    },
    {
        "id": "mci",
        "label": "MCI",
        "label_fa": "همراه اول (مودم بی‌سیم / wwan)",
        "policy": "wwan_only",
        "interface": "wwan",
        "transport": "Wireless / wwan (Hamrah-e-Aval / MCI)",
        "folder": "mci",
        "speed_bytes": 1_000_000,
        "min_speed_bytes": 16_000,
        "speed_timeout": 10.0,
        "concurrency": 8,
    },
    {
        "id": "irancell",
        "label": "Irancell",
        "label_fa": "ایرانسل (مودم کابلی / wanb)",
        "policy": "wanb_only",
        "interface": "wanb",
        "transport": "Cable / wanb (lan1)",
        "folder": "irancell",
        "speed_bytes": 1_000_000,
        "min_speed_bytes": 16_000,
        "speed_timeout": 10.0,
        "concurrency": 8,
    },
]

DEFAULT_CONFIG: dict = {
    "source_url": "https://raw.githubusercontent.com/miladtahanian/V2RayCFGDumper/refs/heads/main/sub.txt",
    "source_urls": [],
    "fetch_timeout": 30,
    "top_n": 10,
    "batch_count": 4,
    "max_per_host": 2,
    "min_speed_mbps": 0.3,
    "protocols": ["vless", "vmess", "trojan", "ss"],
    "concurrency": 12,
    "prefilter": True,
    "prefilter_concurrency": 40,
    "prefilter_timeout": 3.0,
    "xray_start_timeout": 6.0,
    "latency_timeout": 7.0,
    "speed_timeout": 12.0,
    "speed_bytes": 2_000_000,
    "min_speed_bytes": 24_000,
    "latency_urls": [
        "https://www.gstatic.com/generate_204",
        "https://cp.cloudflare.com/generate_204",
    ],
    "speed_urls": [
        "https://speed.cloudflare.com/__down?bytes=2000000",
        "https://cachefly.cachefly.net/1mb.test",
    ],
    "xray_path": "bin/xray.exe",
    "output_dir": "output",
    "legacy_root_network": "adsl",
    "legacy_root_mirror": True,
    "networks": DEFAULT_NETWORKS,
    "router": {
        "enabled": True,
        "host": "192.168.31.1",
        "port": 22,
        "user": "root",
        "key_path": "~/.ssh/configscaner_router",
        "ssh_path": "ssh",
        "rule": "pin_host_112",
        "default_policy": "adsl_failover",
        "settle_seconds": 2.0,
        "verify_attempts": 8,
        "verify_delay_seconds": 1.5,
        "verify_urls": [
            "https://icanhazip.com",
            "https://ipv4.icanhazip.com",
        ],
        "verify_timeout": 8.0,
        "connect_timeout": 10,
        "command_timeout": 30.0,
        "strict_host_key_checking": "accept-new",
        "restore_retries": 3,
    },
    "git": {
        "enabled": True,
        "branch": "main",
        "remote": "origin",
        "commit_message": "chore: update best V2Ray configs",
    },
}

NETWORK_OVERRIDE_KEYS = (
    "concurrency",
    "prefilter",
    "prefilter_concurrency",
    "prefilter_timeout",
    "xray_start_timeout",
    "latency_timeout",
    "speed_timeout",
    "speed_bytes",
    "min_speed_bytes",
    "min_speed_mbps",
    "top_n",
    "batch_count",
    "max_per_host",
    "latency_urls",
    "speed_urls",
)

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")


def _resolve(base: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (base / path)


def _resolve_xray(base: Path, value: str) -> Path:
    path = _resolve(base, value)
    candidates = [path]
    if path.suffix.lower() == ".exe":
        candidates.append(path.with_suffix(""))
    elif os.name == "nt":
        candidates.append(path.with_suffix(".exe"))
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return path


def _load_config(path: Path) -> dict:
    config = json.loads(json.dumps(DEFAULT_CONFIG))
    if path.exists():
        with path.open("r", encoding="utf-8") as handle:
            loaded = json.load(handle)
        if not isinstance(loaded, dict):
            raise ValueError("config.json must contain a JSON object")
        for key, value in loaded.items():
            if key in ("git", "router") and isinstance(value, dict):
                config[key].update(value)
            else:
                config[key] = value
    else:
        LOGGER.warning("Config file not found, using defaults: %s", path)
    return config


def _setup_logging(base: Path, verbose: bool) -> Path:
    logs_dir = base / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"scan-{datetime.now().strftime('%Y%m%d-%H%M%S')}.log"

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.handlers.clear()

    try:
        # The Windows console may use a legacy code page (for example cp1256)
        # that cannot encode the Persian network labels.  Keep the UTF-8 log
        # file intact and replace unencodable console characters instead of
        # letting logging raise UnicodeEncodeError.
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    console.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    )
    file_handler = logging.FileHandler(log_path, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)-7s %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
    )
    root.addHandler(console)
    root.addHandler(file_handler)

    for noisy in ("httpx", "httpcore", "asyncio", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return log_path


def _prepare_configs(
    text: str, allowed_protocols: set[str]
) -> tuple[list, Counter]:
    from subscription import extract_raw_configs

    raw = extract_raw_configs(text)
    reasons: Counter = Counter()
    unique: dict[str, object] = {}
    private = 0
    duplicates = 0
    protocol_skipped = 0

    for item in raw:
        try:
            config = parse_config(item.uri)
        except ParseError as exc:
            reasons[str(exc)] += 1
            continue

        if is_private_host(config.host):
            private += 1
            continue
        if config.protocol not in allowed_protocols:
            protocol_skipped += 1
            continue
        if config.key in unique:
            duplicates += 1
            continue
        unique[config.key] = config

    LOGGER.info(
        "Parsed %d unique configurations (raw=%d, private=%d, duplicates=%d, "
        "protocol-skipped=%d, errors=%d)",
        len(unique),
        len(raw),
        private,
        duplicates,
        protocol_skipped,
        sum(reasons.values()),
    )
    if reasons:
        for reason, count in reasons.most_common(8):
            LOGGER.debug("  skipped %dx: %s", count, reason)
    return list(unique.values()), Counter(
        {
            "source_candidates": len(raw),
            "unique": len(unique),
            "private_skipped": private,
            "duplicates": duplicates,
            "protocol_skipped": protocol_skipped,
            "parse_errors": sum(reasons.values()),
        }
    )


def _rank(results: list, top_n: int, max_per_host: int, min_speed_mbps: float) -> list:
    working = [result for result in results if result.ok and result.latency_ms is not None]
    if not working:
        return []

    speeds = [result.speed_mbps for result in working if result.speed_mbps and result.speed_mbps > 0]
    latencies = [result.latency_ms for result in working if result.latency_ms]
    max_speed = max(speeds) if speeds else 1.0
    min_latency = min(latencies) if latencies else 1.0

    for result in working:
        speed_score = (result.speed_mbps or 0.0) / max_speed if max_speed else 0.0
        latency_score = min_latency / result.latency_ms if result.latency_ms else 0.0
        # Throughput is the primary signal.  A node that is fast but has a
        # 2-second handshake is still more useful than a 0.2 Mbps node with a
        # 700 ms handshake.
        result.score = 0.85 * speed_score + 0.15 * latency_score

    ranked = sorted(
        working,
        key=lambda result: (
            1 if (result.speed_mbps and result.speed_mbps > 0) else 0,
            result.score,
            result.speed_mbps or 0.0,
            -(result.latency_ms or 1e9),
        ),
        reverse=True,
    )

    # Prefer nodes that reach a minimum useful throughput.  If there are not
    # enough of them, fill the remaining slots with slower/latency-only nodes.
    preferred = [
        result
        for result in ranked
        if result.speed_mbps is not None and result.speed_mbps >= min_speed_mbps
    ]
    preferred_ids = {id(result) for result in preferred}
    fallback = [result for result in ranked if id(result) not in preferred_ids]
    ordered = preferred + fallback

    selected: list = []
    per_host: Counter = Counter()
    for result in ordered:
        if max_per_host > 0 and per_host[result.config.host] >= max_per_host:
            continue
        selected.append(result)
        per_host[result.config.host] += 1
        if len(selected) >= top_n:
            break

    if len(selected) < top_n:
        chosen = {id(result) for result in selected}
        for result in ordered:
            if id(result) in chosen:
                continue
            selected.append(result)
            if len(selected) >= top_n:
                break
    LOGGER.info(
        "Ranking: %d preferred (>= %.2f Mbps), %d fallback",
        len(preferred),
        min_speed_mbps,
        len(fallback),
    )
    return selected


def _normalize_networks(raw_networks) -> list[dict]:
    if not isinstance(raw_networks, list) or not raw_networks:
        raise ValueError("config.networks must be a non-empty list")
    networks: list[dict] = []
    seen: set[str] = set()
    for item in raw_networks:
        if not isinstance(item, dict):
            raise ValueError("each entry in config.networks must be an object")
        network = dict(item)
        network_id = str(network.get("id") or "").strip()
        if not network_id or not ID_RE.fullmatch(network_id) or network_id in {".", ".."}:
            raise ValueError(f"invalid network id: {network.get('id')!r}")
        if network_id.lower() in seen:
            raise ValueError(f"duplicate network id: {network_id}")
        seen.add(network_id.lower())
        folder = str(network.get("folder") or network_id).strip()
        if not folder or not ID_RE.fullmatch(folder) or folder in {".", ".."}:
            raise ValueError(f"invalid folder for network {network_id}: {folder!r}")
        network["id"] = network_id
        network["folder"] = folder
        network["label"] = str(network.get("label") or network_id).strip()
        network["label_fa"] = str(network.get("label_fa") or "").strip()
        network["enabled"] = bool(network.get("enabled", True))
        networks.append(network)
    return networks


def _filter_networks(networks: list[dict], requested: list[str] | None) -> list[dict]:
    if not requested:
        selected = [network for network in networks if network.get("enabled", True)]
        if not selected:
            raise ValueError("no enabled networks configured")
        return selected

    wanted: list[str] = []
    for value in requested:
        for part in str(value).split(","):
            part = part.strip().lower()
            if part and part not in wanted:
                wanted.append(part)
    known = {network["id"].lower(): network for network in networks}
    unknown = [value for value in wanted if value not in known]
    if unknown:
        raise ValueError(
            f"unknown network id(s): {', '.join(unknown)}; "
            f"available: {', '.join(network['id'] for network in networks)}"
        )

    selected: list[dict] = []
    skipped_disabled: list[str] = []
    for network in networks:
        if network["id"].lower() not in wanted:
            continue
        if not network.get("enabled", True):
            skipped_disabled.append(network["id"])
            continue
        selected.append(network)
    if skipped_disabled:
        LOGGER.warning("Ignoring disabled network(s): %s", ", ".join(skipped_disabled))
    if not selected:
        raise ValueError("no enabled network selected")
    return selected


def _effective_config_for_network(config: dict, network: dict) -> dict:
    effective = dict(config)
    for key in NETWORK_OVERRIDE_KEYS:
        if key in network:
            effective[key] = network[key]
    return effective


def _print_selected(selected: list, label: str | None = None) -> None:
    if label:
        LOGGER.info("[%s] Selected configurations:", label)
    else:
        LOGGER.info("Selected configurations:")
    LOGGER.info("%-4s %-7s %10s %12s  %s", "#", "PROTO", "LATENCY", "SPEED", "SERVER")
    for rank, result in enumerate(selected, start=1):
        latency = f"{result.latency_ms:.0f} ms" if result.latency_ms else "n/a"
        speed = f"{result.speed_mbps:.2f} Mbps" if result.speed_mbps else "n/a"
        LOGGER.info(
            "%-4d %-7s %10s %12s  %s:%d",
            rank,
            result.config.protocol.upper(),
            latency,
            speed,
            result.config.host,
            result.config.port,
        )


def _scan_configs_for_network(
    configs: list,
    *,
    effective: dict,
    label: str,
    xray_path: Path,
    runtime_dir: Path,
    base_stats: dict,
    keep_runtime: bool,
) -> tuple[list, dict, float]:
    started = time.perf_counter()
    top_n = max(1, int(effective.get("top_n", 10)))
    batch_count = max(1, int(effective.get("batch_count", 1)))
    total_needed = top_n * batch_count
    max_per_host = max(0, int(effective.get("max_per_host", 2)))
    min_speed_mbps = float(effective.get("min_speed_mbps", 0.3))
    stats = dict(base_stats)
    LOGGER.info(
        "[%s] Target: up to %d configs in %d batch(es) of %d",
        label,
        total_needed,
        batch_count,
        top_n,
    )

    if bool(effective.get("prefilter", True)):
        prefilter_results = asyncio.run(
            prefilter_configs(
                configs,
                concurrency=int(effective.get("prefilter_concurrency", 40)),
                timeout=float(effective.get("prefilter_timeout", 3.0)),
            )
        )
        reachable = [item.config for item in prefilter_results if item.reachable]
        stats["prefiltered"] = len(reachable)
        if not reachable:
            raise RuntimeError("none of the configurations were reachable over TCP")
    else:
        reachable = list(configs)

    settings = TestSettings(
        xray_path=xray_path,
        concurrency=int(effective.get("concurrency", 12)),
        xray_start_timeout=float(effective.get("xray_start_timeout", 6.0)),
        latency_timeout=float(effective.get("latency_timeout", 7.0)),
        speed_timeout=float(effective.get("speed_timeout", 12.0)),
        speed_bytes=int(effective.get("speed_bytes", 2_000_000)),
        min_speed_bytes=int(effective.get("min_speed_bytes", 24_000)),
        latency_urls=list(effective.get("latency_urls", DEFAULT_CONFIG["latency_urls"])),
        speed_urls=list(effective.get("speed_urls", DEFAULT_CONFIG["speed_urls"])),
        keep_runtime=keep_runtime,
    )

    LOGGER.info("[%s] Testing %d configurations through Xray...", label, len(reachable))
    results = asyncio.run(test_configs(reachable, settings, runtime_dir))
    working = [result for result in results if result.ok]
    stats["tested"] = len(reachable)
    stats["working"] = len(working)
    if not working:
        raise RuntimeError("no configuration passed the connectivity test")

    selected = _rank(
        results,
        top_n=total_needed,
        max_per_host=max_per_host,
        min_speed_mbps=min_speed_mbps,
    )
    if not selected:
        raise RuntimeError("no configuration could be selected")
    full_batches = len(selected) // top_n
    if full_batches == 0:
        raise RuntimeError(
            f"only {len(selected)} nodes passed the tests; need at least {top_n} for one full batch"
        )
    if full_batches * top_n < len(selected):
        LOGGER.warning(
            "[%s] Only %d usable nodes; publishing %d in %d full batch(es) of %d",
            label,
            len(selected),
            full_batches * top_n,
            full_batches,
            top_n,
        )
        selected = selected[: full_batches * top_n]
    stats["selected"] = len(selected)
    stats["batches"] = full_batches
    stats["requested"] = total_needed
    if len(selected) < total_needed:
        LOGGER.warning(
            "[%s] Requested %d configs for %d batches; publishing %d",
            label,
            total_needed,
            batch_count,
            len(selected),
        )
    _print_selected(selected, label=label)
    return selected, stats, time.perf_counter() - started


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Scan V2Ray subscription and publish the best nodes")
    parser.add_argument("--config", default="config.json", help="path to config.json")
    parser.add_argument("--source", help="override source_url")
    parser.add_argument("--limit", type=int, default=0, help="test at most N unique nodes")
    parser.add_argument("--top", type=int, help="number of nodes per subscription batch")
    parser.add_argument("--batches", type=int, help="number of subscription batches to publish")
    parser.add_argument("--concurrency", type=int, help="parallel Xray tests")
    parser.add_argument("--protocols", help="comma separated protocols (default: vless,vmess,trojan,ss)")
    parser.add_argument("--xray", help="path to the Xray binary")
    parser.add_argument("--no-prefilter", action="store_true", help="skip the TCP reachability filter")
    parser.add_argument("--no-push", action="store_true", help="write output but do not commit/push")
    parser.add_argument("--keep-runtime", action="store_true", help="keep temporary Xray files")
    parser.add_argument(
        "--network",
        action="append",
        help="network id to scan (adsl, mci, irancell); repeatable or comma separated",
    )
    parser.add_argument(
        "--no-router-control",
        action="store_true",
        help="do not switch the router's mwan3 policy for the scanner host",
    )
    parser.add_argument("--verbose", "-v", action="store_true", help="debug logging")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    base = BASE_DIR
    config_path = _resolve(base, args.config)
    if not config_path.exists() and args.config == "config.json":
        config_path = base / "config.json"
    log_path = _setup_logging(base, args.verbose)

    try:
        config = _load_config(config_path)
    except Exception as exc:
        LOGGER.error("Could not load config: %s", exc)
        return 1

    cli_overrides: dict = {}
    if args.top is not None:
        cli_overrides["top_n"] = max(1, args.top)
    if args.batches is not None:
        cli_overrides["batch_count"] = max(1, args.batches)
    if args.concurrency is not None:
        cli_overrides["concurrency"] = max(1, args.concurrency)
    if args.no_prefilter:
        cli_overrides["prefilter"] = False
    if args.source:
        config["source_url"] = args.source
        config["source_urls"] = []
    if args.xray:
        config["xray_path"] = args.xray
    if args.no_push:
        config["git"]["enabled"] = False

    try:
        all_networks = _normalize_networks(config.get("networks"))
        selected_networks = _filter_networks(all_networks, args.network)
    except Exception as exc:
        LOGGER.error("Invalid network configuration: %s", exc)
        return 1

    if args.protocols:
        allowed_protocols = {
            item.strip().lower() for item in args.protocols.split(",") if item.strip()
        }
    else:
        allowed_protocols = {
            str(item).strip().lower() for item in config.get("protocols", [])
        }
    allowed_protocols &= {"vless", "vmess", "trojan", "ss"}
    if not allowed_protocols:
        LOGGER.error("No supported protocols selected")
        return 1

    output_dir = _resolve(base, str(config.get("output_dir", "output")))
    runtime_dir = base / "runtime"
    xray_path = _resolve_xray(base, str(config.get("xray_path", "bin/xray.exe")))
    started = time.perf_counter()

    LOGGER.info("Log file: %s", log_path)
    source_urls: list[str] = []
    for value in config.get("source_urls") or []:
        value = str(value).strip()
        if value and value not in source_urls:
            source_urls.append(value)
    source_url = str(config["source_url"]).strip()
    if source_url and source_url not in source_urls:
        source_urls.append(source_url)
    if not source_urls:
        LOGGER.error("No source URL configured")
        return 1
    LOGGER.info("Source: %s", source_urls[0])
    if len(source_urls) > 1:
        LOGGER.info("Fallback source: %s", ", ".join(source_urls[1:]))
    LOGGER.info("Xray: %s", xray_path)
    LOGGER.info(
        "Networks: %s",
        ", ".join(
            f"{network['label']} ({network.get('policy') or 'current'})"
            for network in selected_networks
        ),
    )
    LOGGER.info(
        "Output root: %s (legacy mirror: %s)",
        output_dir,
        config.get("legacy_root_network", "adsl"),
    )

    router_cfg = RouterConfig.from_dict(config.get("router"))
    use_router = bool(router_cfg.enabled) and not args.no_router_control
    router: RouterController | None = None
    if use_router:
        try:
            router = RouterController(router_cfg)
        except Exception as exc:
            LOGGER.error("Router control initialization failed: %s", exc)
            return 1
    else:
        reason = (
            "disabled in config"
            if not router_cfg.enabled
            else "disabled by --no-router-control"
        )
        LOGGER.warning(
            "Router mwan3 control is %s; all scans will use the current Windows egress",
            reason,
        )
        if len(selected_networks) > 1:
            LOGGER.warning(
                "Multiple networks requested without router control; network labels may not match egress"
            )

    if not xray_path.exists():
        LOGGER.error("Xray binary not found: %s", xray_path)
        LOGGER.error("Run: python bootstrap.py")
        return 1

    successful: list[dict] = []
    failures: list[dict] = []
    restore_failed = False

    try:
        if router is not None:
            try:
                baseline_ip = router.ensure_default()
                LOGGER.info(
                    "Router default policy %s verified; public IP is %s",
                    router.default_policy,
                    baseline_ip,
                )
            except Exception as exc:
                LOGGER.error("Could not verify/restore router default policy: %s", exc)
                return 1

        LOGGER.info("Downloading subscription...")
        text = fetch_subscription(
            source_urls, timeout=float(config.get("fetch_timeout", 30))
        )
        configs, base_stats_counter = _prepare_configs(text, allowed_protocols)
        if not configs:
            LOGGER.error("No usable configurations were found in the subscription")
            return 1
        base_stats = dict(base_stats_counter)

        if args.limit and args.limit > 0:
            configs = configs[: args.limit]
            LOGGER.info("Limited to %d configurations by --limit", len(configs))

        for network in selected_networks:
            label = network["label"]
            network_id = network["id"]
            policy = str(network.get("policy") or "").strip()
            interface = str(network.get("interface") or "").strip() or None
            effective = _effective_config_for_network(config, network)
            effective.update(cli_overrides)
            LOGGER.info(
                "=== [%s] Starting independent scan (%s) — policy %s / interface %s ===",
                label,
                network.get("label_fa") or network_id,
                policy or "n/a",
                interface or "n/a",
            )
            switch_attempted = False
            egress_ip: str | None = None
            try:
                if router is not None:
                    if not policy:
                        raise RuntimeError("network entry is missing mwan3 policy")
                    switch_attempted = True
                    egress_ip = router.switch_to(policy, interface=interface)
                else:
                    try:
                        egress_ip = probe_public_ip(
                            list(router_cfg.verify_urls),
                            timeout=float(router_cfg.verify_timeout),
                        )
                    except Exception as exc:
                        LOGGER.warning("[%s] Could not probe public IP: %s", label, exc)

                selected, stats, duration = _scan_configs_for_network(
                    configs,
                    effective=effective,
                    label=label,
                    xray_path=xray_path,
                    runtime_dir=runtime_dir,
                    base_stats=base_stats,
                    keep_runtime=bool(args.keep_runtime),
                )
                successful.append(
                    {
                        "network": network,
                        "effective": effective,
                        "selected": selected,
                        "stats": stats,
                        "duration": duration,
                        "egress_ip": egress_ip,
                    }
                )
                LOGGER.info("[%s] Scan complete in %.1f seconds", label, duration)
            except Exception as exc:
                LOGGER.error("[%s] Scan failed: %s", label, exc)
                LOGGER.debug("Traceback", exc_info=True)
                failures.append({"network": label, "error": str(exc)})
            finally:
                if router is not None and switch_attempted:
                    try:
                        restored_ip = router.restore_default()
                        LOGGER.info(
                            "[%s] Router rule restored to %s; public IP is %s",
                            label,
                            router.default_policy,
                            restored_ip,
                        )
                    except Exception as exc:
                        restore_failed = True
                        LOGGER.error(
                            "[%s] Could not restore router policy %s: %s",
                            label,
                            router.default_policy,
                            exc,
                        )
                        failures.append(
                            {"network": label, "error": f"router restore failed: {exc}"}
                        )
    except KeyboardInterrupt:
        LOGGER.warning("Interrupted by user")
        return 130
    except Exception as exc:
        LOGGER.error("Fatal error: %s", exc)
        LOGGER.debug("Traceback", exc_info=True)
        return 1
    finally:
        if router is not None:
            try:
                final_ip = router.ensure_default()
                LOGGER.info(
                    "Final router check: %s (public IP: %s)",
                    router.default_policy,
                    final_ip,
                )
            except Exception as exc:
                restore_failed = True
                LOGGER.error("Final router restore check failed: %s", exc)

    if not successful:
        LOGGER.error("No network scan succeeded; existing published outputs were left unchanged")
        return 1

    exit_code = 3 if (failures or restore_failed) else 0
    try:
        branch = str(config["git"].get("branch", "main"))
        remote = str(config["git"].get("remote", "origin"))
        root_urls = raw_urls(base, branch)
        root_raw = root_urls.get("root") if root_urls else None
        all_files: list[Path] = []
        written_by_id: dict[str, tuple[dict, Path]] = {}

        for item in successful:
            network = item["network"]
            folder = network["folder"]
            label = network["label"]
            net_dir = output_dir / folder
            net_urls = raw_urls(base, branch, folder) if root_urls else {}
            batch_size = max(1, int(item["effective"].get("top_n", 10)))
            files = write_outputs(
                output_dir=net_dir,
                results=item["selected"],
                source_url=str(config["source_url"]),
                stats=item["stats"],
                duration=item["duration"],
                batch_size=batch_size,
                network=network,
                egress_ip=item["egress_ip"],
                raw_base=net_urls.get("base") if net_urls else None,
            )
            all_files.extend(files.values())
            written_by_id[network["id"]] = (network, net_dir)
            LOGGER.info("[%s] Wrote %d files to %s", label, len(files), net_dir)
            if net_urls:
                LOGGER.info("[%s] Batch 1 (base64): %s", label, net_urls["base64"])
                LOGGER.info("[%s] Plain links:     %s", label, net_urls["plain"])
                batch_total = len(item["selected"]) // batch_size
                for index in range(1, batch_total + 1):
                    LOGGER.info(
                        "[%s] Batch %02d (base64): %s/sub-%02d-base64.txt",
                        label,
                        index,
                        net_urls["base"],
                        index,
                    )
            else:
                LOGGER.info("[%s] Local subscription: %s", label, files["sub_base64.txt"])

        legacy_id = str(config.get("legacy_root_network") or "").strip()
        legacy_mirror = bool(config.get("legacy_root_mirror", True))
        if legacy_mirror and legacy_id in written_by_id:
            network, legacy_dir = written_by_id[legacy_id]
            legacy_files = mirror_legacy_root(legacy_dir, output_dir)
            all_files.extend(legacy_files.values())
            LOGGER.info(
                "Legacy root files updated from %s (%d files)",
                network["label"],
                len(legacy_files),
            )
            if root_urls:
                LOGGER.info("Legacy root Base64 (router alias): %s", root_urls["base64"])
                LOGGER.info("Legacy root plain:                 %s", root_urls["plain"])

        index_path = write_index_readme(
            output_dir=output_dir,
            networks=all_networks,
            legacy_root_network=legacy_id or None,
            legacy_mirror=legacy_mirror,
            repo_base=root_raw,
        )
        all_files.append(index_path)
        LOGGER.info("Wrote network index README: %s", index_path)

        if bool(config["git"].get("enabled", True)):
            labels = [item["network"]["label"] for item in successful]
            message = str(
                config["git"].get("commit_message", "chore: update best V2Ray configs")
            )
            message = (
                f"{message} [{', '.join(labels)}] "
                f"({datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')})"
            )
            try:
                published, detail = publish_to_git(
                    repo_dir=base,
                    files=list(dict.fromkeys(all_files)),
                    branch=branch,
                    remote=remote,
                    commit_message=message,
                )
            except Exception as exc:  # pragma: no cover - git diagnostic path
                published, detail = False, f"{type(exc).__name__}: {exc}"
            if published:
                LOGGER.info("Git publish: %s", detail)
            else:
                if detail.startswith(("not a git repository", "git remote")):
                    LOGGER.warning("Git publish skipped: %s", detail)
                else:
                    LOGGER.error("Git publish failed: %s", detail)
                    exit_code = 2

        LOGGER.info("Done in %.1f seconds", time.perf_counter() - started)
        return exit_code
    except KeyboardInterrupt:
        LOGGER.warning("Interrupted by user")
        return 130
    except Exception as exc:
        LOGGER.error("Fatal error during output/publish: %s", exc)
        LOGGER.debug("Traceback", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
