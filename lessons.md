<!-- SPDX-License-Identifier: Apache-2.0 -->

# lessons.md — Living Delivery & Incident Log

Append-only during reviews, acceptance runs, and incident triage (`AGENTS.md` Rule 11).
Humans prune and promote recurring entries into `business/` and `eval/cases/` via PR.

**Status:** Seeded with distilled production lessons (generalized from 9 months of multi-service AI delivery). Replace or append your team's own entries newest-first.

---

### [2026-11] #review #false-positive — Removed UI field ≠ deleted backend resource
- **Context:** A PR removed a legacy field from the configuration UI. Review blocked the MR claiming resource deletion broke downstream consumers.
- **What actually happened:** Storage schema and legacy read paths intentionally retained the field for backward compatibility with older clients.
- **Rule graduated:** Check persistence + all active read paths before claiming a UI removal breaks compatibility (`AGENTS.md` Rule 5; `eval/cases/review-evidence.yaml`).

### [2026-11] #acceptance #false-positive — Outcome achieved via alternate valid path
- **Context:** 37 E2E checks were rejected because the agent marked runs `FAILED` when an intermediate button/API call differed from the documented script, even though the final user output succeeded.
- **What actually happened:** Acceptance criteria mixed *tool choreography* with *user outcome*.
- **Rule graduated:** Grade observable end-user outcomes with direct readback evidence (`AGENTS.md` Rule 7; `eval/cases/acceptance-outcomes.yaml`).

### [2026-10] #recovery #idempotency — Local disconnect masked remote completion after 45m
- **Context:** A long-running deployment verification lost its client connection and timed out locally; an unguarded retry risked triggering a duplicate release mutation.
- **What actually happened:** The remote execution had accepted the request and completed 45 minutes later.
- **Rule graduated:** `TaskRuntime` and `Inspection` persist original request handles and enforce **reconcile-before-replay** (`AGENTS.md` Rule 2; `toolkit/runtime/store.py`).

### [2026-09] #release #cross-repo — Runtime shipped ahead of control-plane DB migration
- **Context:** Online rollout caused HTTP 500s in one region and forced a rollback.
- **What actually happened:** Runtime code referenced a newly added column whose migration had only been applied in the staging/primary control plane.
- **Rule graduated:** Cross-service schema additions require explicit migration order in `business/release/deployment/` and backward-compatible tolerant reads during rollout (`skills/code-review/references/cross-repo-contracts.md`).

### [2026-08] #triage #tracing — Incomplete time window & cascade errors disguised root cause
- **Context:** Initial triage concluded "no matching request in logs" and filed three separate incidents for downstream errors.
- **What actually happened:** Query omitted one cluster filter, and all three alerts shared a single upstream timeout traceable via `client_request_id`.
- **Rule graduated:** Require complete scope verification before claiming absence, and link parent-child traces before splitting incidents (`skills/incident-triage/references/request-tracing.md`).
