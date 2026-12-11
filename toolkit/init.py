# SPDX-License-Identifier: Apache-2.0
"""One-command initializer to drop Team Dev Kit into any existing repository."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys

KIT_ROOT = Path(__file__).resolve().parent.parent


def _copy_if_missing(src: Path, dst: Path) -> str:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return "skipped (exists)"
    if src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)
    return "created"


def init_workspace(target: Path, *, mode: str = "review-only") -> list[tuple[str, str]]:
    """Copy minimal or full Team Dev Kit scaffolding into target without clobbering."""
    if mode not in ("review-only", "full"):
        raise ValueError("mode must be 'review-only' or 'full'")

    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    actions: list[tuple[str, str]] = []

    def copy_file(rel_src: str, rel_dst: str | None = None) -> None:
        src = KIT_ROOT / rel_src
        dst = target / (rel_dst or rel_src)
        status = _copy_if_missing(src, dst)
        actions.append((str(dst.relative_to(target)), status))

    # Preserve any existing AGENTS.md by copying rules alongside if already present
    agents_dst = target / "AGENTS.md"
    if agents_dst.exists():
        dst_rules = target / "TEAM_DEV_KIT_RULES.md"
        status = _copy_if_missing(KIT_ROOT / "AGENTS.md", dst_rules)
        actions.append((dst_rules.name, f"{status} (preserved existing AGENTS.md)"))
    else:
        copy_file("AGENTS.md")
        copy_file("CLAUDE.md")

    for common in ("POLICY.md", "STACK.md", "lessons.md"):
        copy_file(common)

    if mode == "review-only":
        copy_file("skills/code-review/SKILL.md")
        copy_file("skills/code-review/references/cross-repo-contracts.md")
        copy_file("skills/code-review/references/isolated-repro.md")
        copy_file("templates/application-workspace/AGENTS.md", "business/README.md")
        copy_file("templates/application-workspace/business/service/README.md", "business/service/README.md")
        copy_file("templates/application-workspace/business/resources/repositories.yaml", "business/resources/repositories.yaml")
        copy_file("templates/application-workspace/business/development/review/README.md", "business/development/review/README.md")
        copy_file("templates/application-workspace/business/development/review/risk_rules.yaml", "business/development/review/risk_rules.yaml")
        copy_file("eval/cases/review-evidence.yaml")
    else:
        for skill_dir in sorted((KIT_ROOT / "skills").iterdir()):
            if skill_dir.is_dir():
                rel = f"skills/{skill_dir.name}"
                status = _copy_if_missing(skill_dir, target / rel)
                actions.append((rel, status))
        tpl_root = KIT_ROOT / "templates" / "application-workspace"
        for item in sorted(tpl_root.rglob("*")):
            if item.is_file():
                rel_inner = item.relative_to(tpl_root)
                if str(rel_inner) == "AGENTS.md":
                    dst = target / "business" / "INDEX.md"
                else:
                    dst = target / rel_inner
                status = _copy_if_missing(item, dst)
                actions.append((str(dst.relative_to(target)), status))
        for eval_item in sorted((KIT_ROOT / "eval").rglob("*")):
            if eval_item.is_file():
                rel = str(eval_item.relative_to(KIT_ROOT))
                copy_file(rel)

    return actions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Initialize Team Dev Kit in a project repository")
    parser.add_argument("target", type=Path, help="Target repository directory")
    parser.add_argument(
        "--mode",
        choices=("review-only", "full"),
        default="review-only",
        help="Install minimal code-review setup (default) or full delivery workspace",
    )
    args = parser.parse_args(argv)

    results = init_workspace(args.target, mode=args.mode)
    print(f"Initialized Team Dev Kit ({args.mode}) in {args.target.resolve()}:")
    for path, status in results:
        print(f"  - {path}: {status}")
    print("\nNext 3 quick edits:")
    print("  1. Fill intentional designs & component ownership in business/service/README.md")
    print("  2. Add compatibility & path hazards in business/development/review/risk_rules.yaml")
    print("  3. Bind your repo/log/deploy tools in STACK.md")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
