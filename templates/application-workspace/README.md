<!-- SPDX-License-Identifier: Apache-2.0 -->

# Application Workspace Template

Copy this entire directory into your product repository (or a dedicated ops/assistant
repo) to give your Coding Agent a clean, progressive-loading map of your system.
Replace placeholder descriptions with your real services, repos, rules, and E2E cases.

```text
application-workspace/
├── AGENTS.md                    # Task-driven index (read on demand, never preload all)
├── business/
│   ├── service/                 # Product goals, component responsibilities & intentional designs
│   ├── resources/               # Repos, clusters, environments & owner handles
│   ├── development/review/      # Compatibility, auth, data & concurrency review hazards
│   ├── release/deployment/      # Service pairing, migration order & rollback criteria
│   ├── testing/                 # Outcome-based E2E conventions, case authoring & cases/
│   └── operations/              # Alert rules, log/trace semantics, approval boundaries
└── runtime/
    └── artifacts/               # Per-run screenshots, receipts & reports (gitignored)
```

## Maintenance rules

1. **Progressive lookup:** Keep each `README.md` as a short index; load only the
   subdirectories touched by the current MR, release, or incident.
2. **Single source of truth:** Repos and clusters live in `business/resources/`;
   review constraints live in `development/review/`; release ordering lives in
   `release/deployment/`. Link rather than duplicate.
3. **Never mix snapshots or secrets into Git:** Ephemeral artifacts belong in
   `runtime/artifacts/`; OAuth grants, API tokens, and browser profiles belong in
   your host outside the workspace.
