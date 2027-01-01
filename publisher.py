"""Write subscription files and optionally publish them to Git."""

from __future__ import annotations

import base64
import json
import logging
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import quote

from tester import TestResult

LOGGER = logging.getLogger(__name__)


def _clean_display_name(name: str) -> str:
    name = (name or "").replace("\r", " ").replace("\n", " ")
    name = re.sub(r"[\x00-\x1f\x7f]", "", name)
    name = name.replace("|", "-").replace("#", "")
    name = re.sub(r"\s+", " ", name).strip()
    return name[:90]


def format_name(result: TestResult, rank: int, network_label: str | None = None) -> str:
    config = result.config
    latency = f"{result.latency_ms:.0f}ms" if result.latency_ms is not None else "n/a"
    speed = f"{result.speed_mbps:.1f}Mbps" if result.speed_mbps else "n/a"
    original = _clean_display_name(config.name)
    base = f"{rank:02d} | {config.protocol.upper()} | {latency} | {speed}"
    if network_label:
        base = f"{rank:02d} | {network_label} | {config.protocol.upper()} | {latency} | {speed}"
    return f"{base} | {original}" if original else base


def rewrite_uri(uri: str, name: str) -> str:
    base = uri.split("#", 1)[0]
    if base.lower().startswith("vmess://"):
        # Most clients display the "ps" field from the VMess JSON payload, not
        # the URI fragment.  Rewrite the payload so the rank/speed/network is
        # visible in the client as well.
        payload = base[len("vmess://") :].strip()
        try:
            compact = re.sub(r"\s+", "", payload).replace("-", "+").replace("_", "/")
            compact += "=" * (-len(compact) % 4)
            obj = json.loads(base64.b64decode(compact, validate=False).decode("utf-8"))
            if isinstance(obj, dict):
                obj["ps"] = name
                encoded = base64.b64encode(
                    json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                ).decode("ascii")
                return f"vmess://{encoded}"
        except Exception:
            # Fall through to the fragment form; the original link is still valid.
            pass
    return f"{base}#{quote(name, safe='')}"


def build_links(results: Iterable[TestResult], network_label: str | None = None) -> list[str]:
    links: list[str] = []
    for rank, result in enumerate(results, start=1):
        links.append(
            rewrite_uri(result.config.uri, format_name(result, rank, network_label))
        )
    return links


def _atomic_write(path: Path, text: str) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def _network_info(network: dict | None, egress_ip: str | None = None) -> dict | None:
    if not network:
        return None
    return {
        "id": network.get("id"),
        "label": network.get("label") or network.get("id"),
        "label_fa": network.get("label_fa"),
        "folder": network.get("folder") or network.get("id"),
        "policy": network.get("policy"),
        "interface": network.get("interface"),
        "transport": network.get("transport"),
        "egress_ip": egress_ip,
    }


def _result_entry(result: TestResult, rank: int, network_label: str | None = None) -> dict:
    name = format_name(result, rank, network_label)
    return {
        "rank": rank,
        "protocol": result.config.protocol,
        "host": result.config.host,
        "port": result.config.port,
        "latency_ms": round(result.latency_ms, 1) if result.latency_ms else None,
        "speed_mbps": round(result.speed_mbps, 3) if result.speed_mbps else None,
        "score": round(result.score, 4),
        "name": name,
        "uri": rewrite_uri(result.config.uri, name),
    }


def _batch_name(index: int) -> str:
    return f"sub-{index:02d}"


def _batch_file(index: int) -> dict:
    name = _batch_name(index)
    return {
        "index": index,
        "base64": f"{name}-base64.txt",
        "plain": f"{name}.txt",
    }


def _metadata(
    results: list[TestResult],
    *,
    source_url: str,
    stats: dict[str, int],
    duration: float,
    generated_at: datetime,
    batch_size: int,
    network_info: dict | None = None,
) -> dict:
    network_label = network_info.get("label") if network_info else None
    entries = [
        _result_entry(result, rank, network_label)
        for rank, result in enumerate(results, start=1)
    ]
    batches = []
    for offset in range(0, len(entries), batch_size):
        chunk = entries[offset : offset + batch_size]
        index = len(batches) + 1
        batches.append(
            {
                "index": index,
                "count": len(chunk),
                "first_rank": chunk[0]["rank"],
                "last_rank": chunk[-1]["rank"],
                "files": _batch_file(index),
                "selected": chunk,
            }
        )
    metadata = {
        "generated_at": generated_at.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "source_url": source_url,
        "duration_seconds": round(duration, 1),
        "batch_size": batch_size,
        "stats": stats,
        "batches": batches,
        "selected": entries,
    }
    if network_info:
        metadata = {"network": network_info, **metadata}
    return metadata


def _readme(
    results: list[TestResult],
    *,
    source_url: str,
    stats: dict[str, int],
    generated_at: datetime,
    batch_size: int,
    network_info: dict | None = None,
    raw_base: str | None = None,
) -> str:
    title = "# Best V2Ray configs"
    if network_info and network_info.get("label"):
        title += f" — {network_info['label']}"
    lines = [title, ""]
    if network_info:
        label = network_info.get("label") or ""
        label_fa = network_info.get("label_fa")
        if label_fa:
            lines.append(f"Network: **{label}** — {label_fa}")
        else:
            lines.append(f"Network: **{label}**")
        transport = network_info.get("transport")
        policy = network_info.get("policy")
        interface = network_info.get("interface")
        if transport:
            lines.append(f"Link: {transport}")
        if policy:
            suffix = f" (interface `{interface}`)" if interface else ""
            lines.append(f"Router policy: `{policy}`{suffix}")
        if network_info.get("egress_ip"):
            lines.append(f"Public IP at scan time: `{network_info['egress_ip']}`")
        lines.append("")
    lines += [
        f"Last update: **{generated_at.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}**",
        "",
        f"Source: <{source_url}>",
        "",
        (
            f"Scanned **{stats.get('tested', 0)}** configs, "
            f"**{stats.get('working', 0)}** responded, "
            f"showing the best **{len(results)}** in batches of **{batch_size}**."
        ),
        "",
        "## Subscription batches",
        "",
        "| Batch | Configs | Ranks | Base64 file | Plain file |",
        "|---:|---:|---|---|---|",
    ]
    for index, offset in enumerate(range(0, len(results), batch_size), start=1):
        count = min(batch_size, len(results) - offset)
        lines.append(
            f"| {index:02d} | {count} | {offset + 1}-{offset + count} | "
            f"`{_batch_name(index)}-base64.txt` | `{_batch_name(index)}.txt` |"
        )

    lines += [
        "",
        "## Selected configs",
        "",
        "| # | Batch | Protocol | Latency | Speed | Server | Name |",
        "|---:|---:|---|---:|---:|---|---|",
    ]
    for rank, result in enumerate(results, start=1):
        batch_index = (rank - 1) // batch_size + 1
        latency = f"{result.latency_ms:.0f} ms" if result.latency_ms else "n/a"
        speed = f"{result.speed_mbps:.2f} Mbps" if result.speed_mbps else "n/a"
        name = _clean_display_name(result.config.name).replace("|", "-")
        lines.append(
            f"| {rank} | {batch_index:02d} | {result.config.protocol.upper()} | {latency} | {speed} | "
            f"`{result.config.host}:{result.config.port}` | {name} |"
        )

    lines += [
        "",
        "## Subscription URLs",
        "",
        "- `sub_base64.txt` / `sub-01-base64.txt` - batch 1 (best 10 configs, recommended for the router)",
        "- `sub-02-base64.txt`, `sub-03-base64.txt`, ... - the next batches, exactly 10 configs each",
        "- `sub-all-base64.txt` - every selected config in one subscription",
        "- `sub.txt`, `sub-01.txt`, `sub-02.txt`, ... - the same batches as plain links",
    ]
    if raw_base:
        lines += [
            "",
            f"- Batch 1 (Base64, raw): <{raw_base}/sub_base64.txt>",
            f"- Batch 1 (plain, raw): <{raw_base}/sub.txt>",
            f"- All selected (Base64, raw): <{raw_base}/sub-all-base64.txt>",
            "",
            f"For networks where raw GitHub is blocked, use the `gh-proxy.org` mirror: "
            f"`https://gh-proxy.org/{raw_base}/sub_base64.txt`",
        ]
    lines += [
        "",
        "Use the **raw** GitHub URL of one of these files in your router. "
        "The repository is updated automatically by the scanner.",
        "",
        "> This file is generated automatically. Do not edit it by hand.",
        "",
    ]
    return "\n".join(lines)


def write_outputs(
    *,
    output_dir: Path,
    results: list[TestResult],
    source_url: str,
    stats: dict[str, int],
    duration: float,
    batch_size: int = 10,
    network: dict | None = None,
    egress_ip: str | None = None,
    raw_base: str | None = None,
) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now().astimezone()
    batch_size = max(1, int(batch_size))
    if not results:
        raise ValueError("cannot write outputs without selected configs")
    if len(results) % batch_size:
        raise ValueError(
            f"only complete batches may be published: {len(results)} configs "
            f"is not a multiple of {batch_size}"
        )
    network_info = _network_info(network, egress_ip)
    network_label = network_info.get("label") if network_info else None
    links = build_links(results, network_label)

    files: dict[str, Path] = {}
    for index, offset in enumerate(range(0, len(links), batch_size), start=1):
        chunk = links[offset : offset + batch_size]
        name = _batch_name(index)
        plain_path = output_dir / f"{name}.txt"
        base64_path = output_dir / f"{name}-base64.txt"
        _atomic_write(plain_path, "\n".join(chunk) + "\n")
        _atomic_write(
            base64_path,
            base64.b64encode("\n".join(chunk).encode("utf-8")).decode("ascii"),
        )
        files[f"{name}.txt"] = plain_path
        files[f"{name}-base64.txt"] = base64_path

    # A later scan can produce fewer batches than an earlier one.  Remove the
    # now-unused batch files so the repository does not keep advertising stale
    # nodes.  The removed paths stay in ``files`` so the git publisher stages
    # the deletions as well.
    batch_total = (len(links) + batch_size - 1) // batch_size
    for candidate in output_dir.iterdir():
        match = re.fullmatch(r"sub-(\d{2,})(?:-base64)?\.txt", candidate.name)
        if match and int(match.group(1)) > batch_total:
            candidate.unlink()
            files[f"removed-{candidate.name}"] = candidate

    # Backwards-compatible aliases: the router already points at sub_base64.txt,
    # so that file always contains the first (best) batch.
    first = links[:batch_size]
    all_plain = "\n".join(links) + "\n"
    all_base64 = base64.b64encode("\n".join(links).encode("utf-8")).decode("ascii")
    aliases = {
        "sub.txt": "\n".join(first) + "\n",
        "sub_base64.txt": base64.b64encode("\n".join(first).encode("utf-8")).decode("ascii"),
        "sub-all.txt": all_plain,
        "sub-all-base64.txt": all_base64,
    }
    for name, content in aliases.items():
        path = output_dir / name
        _atomic_write(path, content)
        files[name] = path

    metadata = _metadata(
        results,
        source_url=source_url,
        stats=stats,
        duration=duration,
        generated_at=generated_at,
        batch_size=batch_size,
        network_info=network_info,
    )
    readme = _readme(
        results,
        source_url=source_url,
        stats=stats,
        generated_at=generated_at,
        batch_size=batch_size,
        network_info=network_info,
        raw_base=raw_base,
    )
    for name, content in {
        "best10.json": json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        "README.md": readme,
    }.items():
        path = output_dir / name
        _atomic_write(path, content)
        files[name] = path
    return files


_LEGACY_MIRROR_RE = re.compile(
    r"^(?:sub(?:-\d{2,})?(?:-base64)?|sub-all(?:-base64)?|sub_base64)\.txt$"
)
_BATCH_FILE_RE = re.compile(r"^sub-\d{2,}(?:-base64)?\.txt$")


def mirror_legacy_root(network_dir: Path, root_dir: Path) -> dict[str, Path]:
    """Mirror one network's files into the legacy root output layout.

    The root ``sub_base64.txt`` URL is already configured on the router, so the
    legacy root remains a mirror of the primary (ADSL) network while each
    network also has its own labelled folder.
    """
    root_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, Path] = {}
    source_files: list[Path] = []
    for candidate in sorted(network_dir.iterdir()):
        if not candidate.is_file():
            continue
        if candidate.name == "best10.json" or _LEGACY_MIRROR_RE.fullmatch(candidate.name):
            source_files.append(candidate)

    source_batches = {
        candidate.name
        for candidate in source_files
        if _BATCH_FILE_RE.fullmatch(candidate.name)
    }
    for candidate in source_files:
        destination = root_dir / candidate.name
        _atomic_write_bytes(destination, candidate.read_bytes())
        files[candidate.name] = destination

    for candidate in root_dir.iterdir():
        if not candidate.is_file():
            continue
        if _BATCH_FILE_RE.fullmatch(candidate.name) and candidate.name not in source_batches:
            candidate.unlink()
            files[f"removed-{candidate.name}"] = candidate
    return files


def _read_json(path: Path) -> dict | None:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def write_index_readme(
    *,
    output_dir: Path,
    networks: list[dict],
    legacy_root_network: str | None = "adsl",
    legacy_mirror: bool = True,
    repo_base: str | None = None,
) -> Path:
    """Write the root output/README.md index for all configured networks."""
    output_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Best V2Ray configs — networks",
        "",
        "خروجی‌های مستقل برای هر شبکهٔ اینترنت روتر. هر بستهٔ اشتراک دقیقاً ۱۰ کانفیگ دارد "
        "و فقط بسته‌های کامل ۱۰تایی منتشر می‌شوند.",
        "",
        "Independent scan results for each router internet link. "
        "Every subscription batch contains exactly 10 configs.",
        "",
        "## Networks",
        "",
        "| Network | Folder | Last update (UTC) | Working / tested | Batches | Batch 1 | README |",
        "|---|---|---|---:|---|---|---|",
    ]

    labels: dict[str, str] = {}
    for network in networks:
        network_id = str(network.get("id") or network.get("folder") or "")
        folder = str(network.get("folder") or network_id)
        label = str(network.get("label") or network_id)
        label_fa = str(network.get("label_fa") or "")
        metadata = _read_json(output_dir / folder / "best10.json")
        if metadata:
            info = metadata.get("network") if isinstance(metadata.get("network"), dict) else {}
            label = str(info.get("label") or label)
            label_fa = str(info.get("label_fa") or label_fa)
            generated = str(metadata.get("generated_at") or "—")
            stats = metadata.get("stats") if isinstance(metadata.get("stats"), dict) else {}
            working = stats.get("working", "—")
            tested = stats.get("tested", "—")
            batches = stats.get("batches")
            if batches is None:
                batches = len(metadata.get("batches") or [])
            batch_size = metadata.get("batch_size") or 10
            batches_cell = f"{batches} × {batch_size}" if batches else "—"
            batch1_cell = (
                f"[Base64]({folder}/sub-01-base64.txt) · "
                f"[Plain]({folder}/sub-01.txt)"
            )
            readme_cell = f"[{label}]({folder}/README.md)"
            policy = str(info.get("policy") or network.get("policy") or "")
            egress_ip = str(info.get("egress_ip") or "")
        else:
            generated = "not scanned yet"
            working = "—"
            tested = "—"
            batches_cell = "—"
            batch1_cell = "—"
            readme_cell = "—"
            policy = str(network.get("policy") or "")
            egress_ip = ""

        name_cell = f"**{label}**"
        if label_fa:
            name_cell += f" — {label_fa}"
        details = []
        if policy:
            details.append(f"`{policy}`")
        if egress_ip:
            details.append(f"`{egress_ip}`")
        if details:
            name_cell += "<br>" + " · ".join(details)
        lines.append(
            f"| {name_cell} | `{folder}/` | {generated} | {working} / {tested} | "
            f"{batches_cell} | {batch1_cell} | {readme_cell} |"
        )
        labels[network_id] = label
        labels[folder] = label

    if legacy_mirror and legacy_root_network:
        legacy_label = labels.get(legacy_root_network, legacy_root_network.upper())
        lines += [
            "",
            f"> Legacy root files (`sub_base64.txt`, `sub.txt`, `sub-*.txt`, "
            f"`sub-all*.txt`, `best10.json`) mirror the **{legacy_label}** network "
            "for backward compatibility.",
        ]

    if repo_base:
        lines += [
            "",
            "## Raw subscription URLs (Base64)",
            "",
            "| Network | Batch 1 (router) | All selected | Folder |",
            "|---|---|---|---|",
        ]
        for network in networks:
            network_id = str(network.get("id") or network.get("folder") or "")
            folder = str(network.get("folder") or network_id)
            label = labels.get(network_id, network_id)
            folder_dir = output_dir / folder
            if not (folder_dir / "sub_base64.txt").is_file():
                continue
            base = f"{repo_base}/{folder}"
            lines.append(
                f"| {label} | <{base}/sub_base64.txt> | "
                f"<{base}/sub-all-base64.txt> | <{base}/> |"
            )

    lines += [
        "",
        "## Notes",
        "",
        "- Batch 1 (`sub_base64.txt` / `sub-01-base64.txt`) is the best 10 configs for that network.",
        "- Each batch file contains exactly 10 configs; only complete batches are published.",
        "- If raw GitHub is blocked, prefix a raw URL with `https://gh-proxy.org/`.",
        "- The repository is updated automatically by the scanner.",
        "",
        "> This file is generated automatically. Do not edit it by hand.",
        "",
    ]
    path = output_dir / "README.md"
    _atomic_write(path, "\n".join(lines))
    return path


def _run_git(repo_dir: Path, *args: str, timeout: float = 120.0) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", *args],
        cwd=repo_dir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=environment,
    )


def _git_output(repo_dir: Path, *args: str) -> str:
    completed = _run_git(repo_dir, *args)
    if completed.returncode != 0:
        return ""
    return (completed.stdout or "").strip()


def publish_to_git(
    *,
    repo_dir: Path,
    files: Iterable[Path],
    branch: str,
    remote: str,
    commit_message: str,
) -> tuple[bool, str]:
    if not (repo_dir / ".git").exists():
        return False, "not a git repository (run setup_repo.ps1 first)"
    if not _git_output(repo_dir, "remote", "get-url", remote):
        return False, f"git remote '{remote}' is not configured"

    if not _git_output(repo_dir, "config", "user.name"):
        _run_git(repo_dir, "config", "user.name", "Config Scanner")
    if not _git_output(repo_dir, "config", "user.email"):
        _run_git(repo_dir, "config", "user.email", "config-scanner@localhost")

    relative_files = list(
        dict.fromkeys(
            str(Path(path).relative_to(repo_dir)).replace("\\", "/") for path in files
        )
    )
    added = _run_git(repo_dir, "add", "--", *relative_files)
    if added.returncode != 0:
        return False, f"git add failed: {added.stderr.strip()}"

    diff = _run_git(repo_dir, "diff", "--cached", "--quiet")
    if diff.returncode == 0:
        return True, "no changes to commit"
    if diff.returncode not in (0, 1):
        return False, f"git diff failed: {diff.stderr.strip()}"

    commit = _run_git(repo_dir, "commit", "-m", commit_message)
    if commit.returncode != 0:
        return False, f"git commit failed: {(commit.stderr or commit.stdout).strip()}"

    upstream = _git_output(repo_dir, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if upstream:
        pull = _run_git(repo_dir, "pull", "--rebase", "--autostash")
        if pull.returncode != 0:
            _run_git(repo_dir, "rebase", "--abort")
            return False, f"git pull --rebase failed: {(pull.stderr or pull.stdout).strip()}"

    if upstream:
        push = _run_git(repo_dir, "push")
    else:
        push = _run_git(repo_dir, "push", "-u", remote, branch)
    if push.returncode != 0:
        return False, f"git push failed: {(push.stderr or push.stdout).strip()}"
    return True, "pushed"


def raw_urls(repo_dir: Path, branch: str, folder: str | None = None) -> dict[str, str]:
    remote_url = _git_output(repo_dir, "remote", "get-url", "origin")
    if not remote_url:
        return {}
    match = re.search(r"github\.com[:/](?P<owner>[^/]+)/(?P<repo>[^/]+?)(?:\.git)?$", remote_url)
    if not match:
        return {}
    owner = match.group("owner")
    repo = match.group("repo")
    root = f"https://raw.githubusercontent.com/{owner}/{repo}/refs/heads/{branch}/output"
    network_folder = str(folder or "").strip().strip("/")
    base = f"{root}/{network_folder}" if network_folder else root
    return {
        "base64": f"{base}/sub_base64.txt",
        "plain": f"{base}/sub.txt",
        "all_base64": f"{base}/sub-all-base64.txt",
        "all_plain": f"{base}/sub-all.txt",
        "base": base,
        "root": root,
        "readme": f"{base}/README.md",
        "metadata": f"{base}/best10.json",
    }
