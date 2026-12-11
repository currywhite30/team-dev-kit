<!-- SPDX-License-Identifier: Apache-2.0 -->

# POLICY.md — Standing Team Delivery Policy

<!-- Set by humans during kit-setup Phase 2 (Interview). Changes go by PR. -->

## 1. Review depth & blocking policy

| Change Risk Tier | Trigger Conditions | Required Topology | May Recommend Block? |
|---|---|---|---|
| **Low (Single-Pass)** | Localized helper, docs, tests, or UI copy with no shared contract change | Single agent inspecting full diff + direct callers | Only on verified runtime crash or broken behavior |
| **Medium (Targeted)** | Single-service API, state machine, or config defaults | Single agent + `business/development/review/` checklist | Yes, with concrete trigger condition & code evidence |
| **High (Fan-Out)** | Cross-repo interface, auth/tenant check, DB schema/migration, concurrency, or shared runtime | Parallel domain investigators + orchestrator cross-verification; optional isolated repro if uncertainty remains | Yes, after confirming active consumers & backward compatibility |

**Non-blocking hygiene:** Style preferences and speculative concerns are labeled `nit` or `question` — never blocking findings.

## 2. Release acceptance gates

- **Pass standard:** Grade every check by **observable user outcome**, not intermediate tool choreography (`AGENTS.md` Rule 7).
- **Release go / no-go:**
  - `FAILED (target)` on a Tier-1 critical path → **Hold release** until fixed or explicitly waived by `{{@release-owner}}`.
  - `UNVERIFIED (prerequisite | execution | evidence)` → **Surface gap explicitly**; do not misreport as either `PASSED` or `FAILED (target)`.
- **Cleanup:** Every check restores or cleans test artifacts after the *last* dependent consumer finishes (`cleanup_for`).

## 3. Incident triage & escalation

| Severity | Definition | Response Posture | Owner Routing |
|---|---|---|---|
| **Page / Sev-1** | Core user path failing, silent data loss, or cross-region rollback trigger | Parallel trace/log/deploy correlation; notify immediately with evidence links | `{{@oncall-group}}` |
| **Business-Hours Ping** | Degraded non-critical job or elevated error rate with active fallback | Correlate and append to `lessons.md`; ping during work hours | `{{@service-owner}}` |
| **Morning Digest** | Flaky test, non-urgent drift, or single recovered transient | Append to `lessons.md`; no immediate interruption | Weekly audit |

**Acknowledgment & escalation timeout:** Wait `{{15 min}}` for explicit human acknowledgment (`ack` / `on it`); escalate once to `{{@escalation-group}}`; never ping in a loop.

**Reconcile-before-replay:** On any timeout, disconnected browser session, or interrupted deploy/task, query the original request handle (`client_request_id` / job ID) before proposing any retry.

## 4. Human ownership boundary

Humans exclusively own: PR merges, production deployments, feature-flag ramps, database migrations, alert silencing, and marking incidents resolved.
