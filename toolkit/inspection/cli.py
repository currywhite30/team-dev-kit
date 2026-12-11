# SPDX-License-Identifier: Apache-2.0
"""CLI entrypoint for inspecting CASE.md catalogs."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .models import load_catalog


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Team Dev Kit Inspection CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)
    list_p = sub.add_parser("list", help="List checks from a cases directory")
    list_p.add_argument("cases_dir", type=Path)

    args = parser.parse_args(argv)
    if args.cmd == "list":
        specs = load_catalog(args.cases_dir)
        payload = [
            {
                "id": s.id,
                "name": s.name,
                "group": s.group,
                "resources": list(s.resources),
                "provides": list(s.provides),
                "requires": list(s.requires),
                "depends_on": list(s.depends_on),
                "expected_wait_seconds": s.expected_wait_seconds,
            }
            for s in specs
        ]
        print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
