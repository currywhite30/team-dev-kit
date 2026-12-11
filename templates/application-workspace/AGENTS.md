<!-- SPDX-License-Identifier: Apache-2.0 -->

# Application Workspace — {{App Name}}

**Goal:** {{One or two sentences describing who this application serves and what it does.}}

**Assistant scope:** {{e.g. code review, merge conflict resolution, staged deployment, E2E verification, incident triage.}}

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
| Triage alerts & correlate request IDs / logs | [operations](business/operations/README.md) |

## Execution & escalation boundaries

- Execute reviews, conflict fixes, staged builds/deploys, and verification checks
  within the scope authorized in `../../POLICY.md` and `business/release/deployment/`.
- Escalate to the owner before overriding a failed gate, running irreversible
  data/schema mutations, or acting outside documented authorization.
- If a long-running deploy or test run times out or disconnects, query the status
  of the already-started job before starting another one.
- Save per-run reports, screenshots, and receipts under `runtime/artifacts/<task-id>/`
  (gitignored).
