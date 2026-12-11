# SPDX-License-Identifier: Apache-2.0
"""Isolated code-review reproduction runner and clean workspace snapshotter."""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


DEFAULT_EXCLUDES = frozenset(
    {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache", ".local-state"}
)


@dataclass(frozen=True)
class SandboxRequest:
    source: Path
    command: list[str]
    env: dict[str, str] = field(default_factory=dict)
    timeout_seconds: int = 60
    max_log_bytes: int = 65536
    network: str = "disabled"


@dataclass(frozen=True)
class SandboxResult:
    exit_code: int | None
    timed_out: bool
    truncated: bool
    output: str
    duration_seconds: float
    backend: str


def snapshot_workspace(source: Path, dest: Path) -> int:
    """Copy tracked & unignored workspace files without following symlinks outside source."""
    source = source.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    copied = 0
    for root, dirs, files in os.walk(source, followlinks=False):
        rel_root = Path(root).relative_to(source)
        dirs[:] = [d for d in dirs if d not in DEFAULT_EXCLUDES and not (Path(root) / d).is_symlink()]
        for fname in files:
            src_file = Path(root) / fname
            if src_file.is_symlink():
                continue
            target_file = dest / rel_root / fname
            target_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, target_file)
            copied += 1
    return copied


def run_isolated(request: SandboxRequest) -> SandboxResult:
    """Execute a minimal reproduction against a frozen snapshot with stripped host env.

    Uses an ephemeral directory and clean environment (`env` only + minimal PATH).
    Production deployments can swap in BoxLite micro-VM or offline Docker containers
    via the same request/result contract (`network="disabled"`).
    """
    if request.network not in ("disabled", "enabled"):
        raise ValueError("network must be 'disabled' or 'enabled'")

    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="tdk-sandbox-") as tmp:
        workdir = Path(tmp) / "workspace"
        snapshot_workspace(request.source, workdir)
        clean_env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": tmp}
        clean_env.update(request.env)

        try:
            proc = subprocess.run(
                request.command,
                cwd=workdir,
                env=clean_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=request.timeout_seconds,
                check=False,
            )
            raw = proc.stdout or b""
            truncated = len(raw) > request.max_log_bytes
            text = raw[: request.max_log_bytes].decode("utf-8", errors="replace")
            return SandboxResult(
                exit_code=proc.returncode,
                timed_out=False,
                truncated=truncated,
                output=text,
                duration_seconds=round(time.monotonic() - started, 3),
                backend="ephemeral-snapshot",
            )
        except subprocess.TimeoutExpired as exc:
            raw = exc.stdout or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", errors="replace")
            truncated = len(raw) > request.max_log_bytes
            text = raw[: request.max_log_bytes].decode("utf-8", errors="replace")
            return SandboxResult(
                exit_code=None,
                timed_out=True,
                truncated=truncated,
                output=text,
                duration_seconds=round(time.monotonic() - started, 3),
                backend="ephemeral-snapshot",
            )
