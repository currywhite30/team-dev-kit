---
name: release-acceptance
description: >
  Run outcome-based release acceptance and multi-check inspection batches:
  freeze check definitions and shared-resource locks, schedule independent checks
  in parallel, defer slow external waits without blocking worker slots, separate
  target defects from verification gaps, and produce evidence-linked reports.
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# Release acceptance

Standing rules in `AGENTS.md` apply — especially Rule 2 (`reconcile-before-replay`),
Rule 7 (`outcome-over-choreography`), and Rule 8 (`attribution-separation`).

## Procedure

1. **Fix the test subject first.** Record the exact target site, environment,
   release version/commit, and identity profile before starting any check. A pass
   from yesterday or another region proves nothing about this candidate.
2. **Select & freeze the inspection plan (`toolkit/inspection`).**
   - Pick applicable `CASE.md` specs from `business/testing/cases/` (read only
     summaries first, then load bodies of selected cases).
   - Freeze the plan snapshot so mid-run edits to case libraries never silently
     alter an in-flight verification round.
   - Declare **resource keys** (`resources`) for any shared mutable state and
     `provides` / `requires` for shared setup materials so independent checks run
     concurrently without stepping on each other.
3. **Schedule smartly across slots (`references/wait-and-resume.md`).**
   - Start preparation checks (`start_early`) and long external waits
     (`expected_wait_seconds`) first.
   - When a check triggers an async job, register its original request handle and
     **defer** with `next_observation_at` — releasing the worker slot immediately
     so independent checks keep flowing without a wave barrier.
   - Clean up shared materials (`cleanup_for`) only after the producer **and all
     declared consumers** finish.
4. **Verify user outcomes, not tool choreography (`references/outcome-verification.md`).**
   - Confirm the product actually processed the action via readback, artifact
     inspection, or downstream state — clicking a button or getting HTTP 202 is
     acceptance, not completion.
   - If the user/app achieved the exact valid outcome via a different valid UI/API
     path than scripted, mark `PASSED` (and optionally update the case doc).
5. **Separate verdicts and attribution cleanly.**
   - `PASSED`: criterion satisfied with direct verifiable evidence.
   - `FAILED` (`attribution: target`): valid completed execution proved the
     product missed its criterion.
   - `UNVERIFIED` (`attribution: prerequisite | execution | evidence`): missing
     test account/permission, expired OAuth, observer timeout, or unconfirmed
     evidence. **Never report verification gaps as product bugs.**
6. **Report `coverage` + `task_state` separately from `queue_settled`.**
   All items reaching terminal state (`queue_settled`) does not mean the release
   is verified if critical checks are `UNVERIFIED`. Attach direct links/screenshots
   inline — a local path buried in disk logs is not delivered evidence.
