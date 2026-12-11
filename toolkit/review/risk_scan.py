# SPDX-License-Identifier: Apache-2.0
"""Scan changed files against workspace risk rules to scale code-review depth."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fnmatch import fnmatch
import json
from pathlib import Path
import subprocess
import sys
from typing import Any


DEFAULT_RULES: list[dict[str, Any]] = [
    {
        "id": "db-migrations",
        "risk": "high",
        "patterns": ["*migration*", "*.sql", "*schema*"],
        "reason": "Database schema changes can fail in lagging regions or break N-1 runtime deploys.",
        "docs": ["business/release/deployment/README.md", "skills/code-review/references/cross-repo-contracts.md"],
    },
    {
        "id": "auth-and-permissions",
        "risk": "high",
        "patterns": ["*auth*", "*rbac*", "*acl*", "*permission*", "*token*", "*middleware*"],
        "reason": "Authorization and tenant boundary edits require tracing all callers and fallback paths.",
        "docs": ["business/development/review/README.md"],
    },
    {
        "id": "api-contracts",
        "risk": "high",
        "patterns": ["*api*", "*proto*", "*openapi*", "*router*", "*cli*"],
        "reason": "API or CLI contract edits often break companion clients or downstream callers.",
        "docs": ["business/resources/repositories.yaml", "skills/code-review/references/cross-repo-contracts.md"],
    },
    {
        "id": "concurrency-and-state",
        "risk": "medium",
        "patterns": ["*runtime*", "*scheduler*", "*worker*", "*queue*", "*lock*", "*store*"],
        "reason": "State transitions and background jobs need idempotency and timeout reconciliation checks.",
        "docs": ["skills/code-review/references/isolated-repro.md"],
    },
]

RISK_ORDER = {"low": 0, "medium": 1, "high": 2}


@dataclass(frozen=True)
class RiskReport:
    tier: str
    topology: str
    changed_files: list[str]
    matched_rules: list[dict[str, Any]]
    recommended_docs: list[str]


def _load_rules_file(rules_path: Path) -> list[dict[str, Any]]:
    if not rules_path.exists():
        return DEFAULT_RULES
    text = rules_path.read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(text)
        if isinstance(loaded, dict) and isinstance(loaded.get("rules"), list):
            return loaded["rules"]
    except ImportError:
        pass

    # Minimal stdlib YAML-subset parser for risk_rules.yaml (`rules:` list)
    rules: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    cur_list_key: str | None = None
    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped == "rules:":
            continue
        if line.startswith("  - ") and ":" in line:
            if cur:
                rules.append(cur)
            k, v = line[4:].split(":", 1)
            cur = {k.strip(): v.strip().strip("'\"")}
            cur_list_key = None
        elif cur is not None and line.startswith("      - "):
            if cur_list_key:
                cur.setdefault(cur_list_key, []).append(line[8:].strip().strip("'\""))
        elif cur is not None and line.startswith("    ") and ":" in line:
            k, v = stripped.split(":", 1)
            k, v = k.strip(), v.strip()
            if v == "":
                cur[k] = []
                cur_list_key = k
            elif v.startswith("[") and v.endswith("]"):
                cur[k] = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
                cur_list_key = None
            else:
                cur[k] = v.strip("'\"")
                cur_list_key = None
    if cur:
        rules.append(cur)
    return rules or DEFAULT_RULES


def git_changed_files(repo: Path, base: str, head: str) -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(repo), "diff", "--name-only", f"{base}..{head}"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def scan_risk(files: list[str], *, workspace: Path | None = None) -> RiskReport:
    rules = DEFAULT_RULES
    if workspace is not None:
        candidate = workspace / "business" / "development" / "review" / "risk_rules.yaml"
        if candidate.exists():
            rules = _load_rules_file(candidate)

    matched: list[dict[str, Any]] = []
    docs_seen: list[str] = []
    max_risk = "low"

    for rule in rules:
        patterns = [str(p) for p in rule.get("patterns", [])]
        hits = [f for f in files if any(fnmatch(f.lower(), pat.lower()) for pat in patterns)]
        if hits:
            r_tier = str(rule.get("risk", "medium")).lower()
            if RISK_ORDER.get(r_tier, 1) > RISK_ORDER.get(max_risk, 0):
                max_risk = r_tier
            rule_docs = [str(d) for d in rule.get("docs", [])]
            for d in rule_docs:
                if d not in docs_seen:
                    docs_seen.append(d)
            matched.append(
                {
                    "id": rule.get("id", "unnamed"),
                    "risk": r_tier,
                    "files": hits,
                    "reason": rule.get("reason", ""),
                    "docs": rule_docs,
                }
            )

    if max_risk == "high":
        topology = "fan-out investigators + single orchestrator cross-verification (optional isolated-repro)"
    elif max_risk == "medium":
        topology = "single pass + trace direct callers and defaults"
    else:
        topology = "single pass over changed functions and unit tests"

    return RiskReport(
        tier=max_risk,
        topology=topology,
        changed_files=list(files),
        matched_rules=matched,
        recommended_docs=docs_seen,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan changed files to determine code-review depth")
    parser.add_argument("--workspace", type=Path, default=None, help="Workspace root containing business/")
    parser.add_argument("--repo", type=Path, default=None, help="Git repo path for diff lookup")
    parser.add_argument("--base", default="HEAD~1", help="Base ref (default: HEAD~1)")
    parser.add_argument("--head", default="HEAD", help="Head ref (default: HEAD)")
    parser.add_argument("--files", nargs="*", default=None, help="Explicit changed file paths")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    if args.files is not None and len(args.files) > 0:
        files = args.files
    elif args.repo is not None:
        files = git_changed_files(args.repo, args.base, args.head)
    else:
        print("Provide either --files or --repo", file=sys.stderr)
        return 2

    report = scan_risk(files, workspace=args.workspace)
    if args.json:
        print(
            json.dumps(
                {
                    "tier": report.tier,
                    "topology": report.topology,
                    "changed_files": report.changed_files,
                    "matched_rules": report.matched_rules,
                    "recommended_docs": report.recommended_docs,
                },
                indent=2,
            )
        )
    else:
        print(f"Risk tier: {report.tier.upper()}")
        print(f"Recommended topology: {report.topology}")
        if report.matched_rules:
            print("Matched rules:")
            for m in report.matched_rules:
                print(f"  - [{m['risk'].upper()}] {m['id']}: {', '.join(m['files'])}")
                if m["reason"]:
                    print(f"    Why: {m['reason']}")
        else:
            print("Matched rules: none (localized change)")
        if report.recommended_docs:
            print("Read before deciding:")
            for doc in report.recommended_docs:
                print(f"  - {doc}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
