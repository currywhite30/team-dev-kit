<!-- SPDX-License-Identifier: Apache-2.0 -->

# Application Workspace — {{App Name}}

**Goal:** {{One or two sentences describing who this application serves and what it does.}}

**Assistant scope:** {{e.g. code review, staged release acceptance, production incident triage.}}

Start from the current request, commit diff, or live evidence — read only the
sections needed for this task rather than preloading the whole directory.
Query live versions, deployments, and instance state from actual tools.

| Task | Entry point |
|---|---|
| Understand components, boundaries & intentional quirks | [service](business/service/README.md) |
| Locate repos, regions, environments & owner groups | [resources](business/resources/README.md) |
| Review MRs for compatibility, auth & concurrency hazards | [development/review](business/development/review/README.md) |
| Coordinate build order, DB migrations & rollbacks | [release/deployment](business/release/deployment/README.md) |
| Run outcome-based E2E acceptance & author new cases | [testing](business/testing/README.md) |
| Triage alerts, correlate request IDs & check approval scope | [operations](business/operations/README.md) |

## Non-negotiable boundaries

- Mutations (merges, production deploys, flag flips, incident closures) require
  explicit human action per `../../POLICY.md`.
- Unknown timeouts or disconnects reconcile against the original handle before
  retrying (`../../AGENTS.md` Rule 2).
- Save per-run reports, screenshots, and receipts under `runtime/artifacts/<task-id>/`
  (gitignored).
