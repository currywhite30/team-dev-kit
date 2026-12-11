# SPDX-License-Identifier: Apache-2.0
"""Check models and CASE.md frontmatter catalog loader."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
from pathlib import Path
from typing import Any


class Verdict(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DEFERRED = "deferred"
    PASSED = "passed"
    FAILED = "failed"
    UNVERIFIED = "unverified"
    SKIPPED = "skipped"


class Attribution(str, Enum):
    TARGET = "target"
    PREREQUISITE = "prerequisite"
    EXECUTION = "execution"
    EVIDENCE = "evidence"


TERMINAL_VERDICTS = frozenset(
    {Verdict.PASSED, Verdict.FAILED, Verdict.UNVERIFIED, Verdict.SKIPPED}
)


@dataclass(frozen=True)
class CheckSpec:
    """Immutable definition of an acceptance or regression check."""

    id: str
    name: str
    group: str = "general"
    resources: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    provides: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()
    cleanup_for: tuple[str, ...] = ()
    start_early: bool = False
    expected_wait_seconds: float = 0.0
    instructions: str = ""
    source_path: str = ""


@dataclass
class CheckRunState:
    """Mutable execution state for one frozen check in an inspection run."""

    spec: CheckSpec
    verdict: Verdict = Verdict.PENDING
    attribution: Attribution | None = None
    summary: str = ""
    evidence: list[str] = field(default_factory=list)
    outputs: dict[str, Any] = field(default_factory=dict)
    handle: dict[str, Any] | None = None
    occupied_resources: tuple[str, ...] = ()
    next_observation_at: float | None = None
    attempts: int = 0

    def display_verdict(self) -> str:
        """Project unattributed FAILED checks to UNVERIFIED in human reports."""
        if self.verdict == Verdict.FAILED and self.attribution != Attribution.TARGET:
            return Verdict.UNVERIFIED.value
        return self.verdict.value


def _parse_simple_scalar(raw: str) -> Any:
    val = raw.strip()
    if val in ("true", "True"):
        return True
    if val in ("false", "False"):
        return False
    if val.startswith("[") and val.endswith("]"):
        inner = val[1:-1].strip()
        if not inner:
            return []
        return [item.strip().strip("'\"") for item in inner.split(",") if item.strip()]
    if (val.startswith('"') and val.endswith('"')) or (
        val.startswith("'") and val.endswith("'")
    ):
        return val[1:-1]
    try:
        if "." in val:
            return float(val)
        return int(val)
    except ValueError:
        return val


def parse_case_markdown(path: Path) -> CheckSpec:
    """Parse CASE.md YAML frontmatter and body without requiring external packages."""
    text = path.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}
    body = text
    if text.startswith("---\n"):
        parts = text.split("\n---\n", 1)
        if len(parts) == 2:
            header_text, body = parts[0][4:], parts[1]
            try:
                import yaml  # type: ignore

                loaded = yaml.safe_load(header_text)
                if isinstance(loaded, dict):
                    meta = loaded
            except ImportError:
                current_key: str | None = None
                for raw_line in header_text.splitlines():
                    line = raw_line.rstrip()
                    if not line or line.lstrip().startswith("#"):
                        continue
                    if line.startswith("  - ") or line.startswith("- "):
                        if current_key and isinstance(meta.get(current_key), list):
                            meta[current_key].append(
                                line.split("- ", 1)[1].strip().strip("'\"")
                            )
                        continue
                    if ":" in line:
                        key, val = line.split(":", 1)
                        key = key.strip()
                        val = val.strip()
                        if val == "":
                            meta[key] = []
                            current_key = key
                        else:
                            meta[key] = _parse_simple_scalar(val)
                            current_key = key

    def _tup(key: str) -> tuple[str, ...]:
        raw = meta.get(key) or ()
        if isinstance(raw, str):
            return (raw,)
        return tuple(str(x) for x in raw)

    case_id = str(meta.get("id") or path.parent.name)
    return CheckSpec(
        id=case_id,
        name=str(meta.get("name") or case_id),
        group=str(meta.get("group") or "general"),
        resources=_tup("resources"),
        depends_on=_tup("depends_on"),
        provides=_tup("provides"),
        requires=_tup("requires"),
        cleanup_for=_tup("cleanup_for"),
        start_early=bool(meta.get("start_early", False)),
        expected_wait_seconds=float(meta.get("expected_wait_seconds", 0.0)),
        instructions=body.strip(),
        source_path=str(path),
    )


def load_catalog(cases_dir: Path) -> list[CheckSpec]:
    """Discover all CASE.md definitions sorted by id and assert unique IDs."""
    specs: list[CheckSpec] = []
    seen: set[str] = set()
    for case_file in sorted(cases_dir.rglob("CASE.md")):
        spec = parse_case_markdown(case_file)
        if spec.id in seen:
            raise ValueError(f"Duplicate check id detected: {spec.id}")
        seen.add(spec.id)
        specs.append(spec)
    return specs
