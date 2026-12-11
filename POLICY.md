<!-- SPDX-License-Identifier: Apache-2.0 -->

# POLICY.md — Standing Team Delivery Policy

<!-- Drafted during kit-setup Phase 2 (Interview) and maintained by PR. -->

## 1. Review depth & merge authority

| Change Risk Tier | Trigger Conditions | Required Topology | Execution / Merge Authority |
|---|---|---|---|
| **Low (Single-Pass)** | Localized helper, docs, tests, or UI copy with no shared contract change | Single agent inspecting full diff + direct callers | Agent may resolve clean conflicts or auto-merge if repo policy allows |
| **Medium (Targeted)** | Single-service API, state machine, or config defaults | Single agent + `business/development/review/` checklist | Blocks merge on verified regression; escalates ambiguous intent to author |
| **High (Fan-Out)** | Cross-repo interface, auth/tenant check, DB schema/migration, concurrency, or shared runtime | Parallel domain investigators + orchestrator cross-verification; optional isolated repro if uncertainty remains | Requires active-consumer & deploy-order verification before merge/rollout |

**Non-blocking hygiene:** Style preferences and speculative concerns are labeled `nit` or `question` — never blocking findings.

## 2. Staged release & acceptance gates

- **Authorized rollout flow:** Agent may drive staged deployments (e.g., `staging -> canary -> production`) in the order defined in `business/release/deployment/`, running acceptance checks at each stage.
- **Pass standard:** Grade every check by **observable user outcome**, not intermediate tool choreography (`AGENTS.md` Rule 7).
- **Release go / no-go:**
  - `FAILED (target)` on a Tier-1 critical path → **Hold next rollout stage** and notify `{{@release-owner}}` (never override failed gates silently).
  - `UNVERIFIED (prerequisite | execution | evidence)` → **Surface gap explicitly**; do not misreport as either `PASSED` or `FAILED (target)`.
- **Cleanup:** Every check cleans only artifacts it created, after the last dependent consumer finishes.

## 3. Incident triage & escalation

| Severity | Definition | Response Posture | Owner Routing |
|---|---|---|---|
| **Page / Sev-1** | Core user path failing, silent data loss, or cross-region rollback trigger | Correlate request IDs/traces/deploys; notify immediately with evidence links | `{{@oncall-group}}` |
| **Business-Hours Ping** | Degraded non-critical job or elevated error rate with active fallback | Correlate and append to `lessons.md`; notify during work hours | `{{@service-owner}}` |
| **Digest** | Flaky test, non-urgent drift, or single recovered transient | Append to `lessons.md`; no immediate interruption | Weekly audit |

**Escalation timeout:** Wait `{{15 min}}` for acknowledgment on Sev-1 findings; escalate once to `{{@escalation-group}}`; never ping in a loop.

**Check-before-retry:** If a long-running deploy or verification job times out or disconnects, query the status of the original job ID before re-running it.
