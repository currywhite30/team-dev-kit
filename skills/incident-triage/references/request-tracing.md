<!-- SPDX-License-Identifier: Apache-2.0 -->

# Triage reference: request tracing & premature-conclusion traps

> Distilled from production alert diagnostics and on-call threads (roughly halving
> median time-to-valid-answer from ~25 min to 11–13 min).

## Three traps that caused early on-call misdiagnoses

1. **The incomplete-window illusion ("no record found").**
   An early triage reported "the request never reached service B." In reality, the
   query filtered only the default region/cluster or used UTC vs. local timestamps.
   *Rule:* Confirm index keys, region scope, and ingestion delay before claiming absence.
2. **Splitting a single cascade into multiple incidents.**
   Downstream timeout alerts fired 30 seconds after an upstream control-plane stall.
   Without following `client_request_id` / parent-child trace IDs, separate responders
   chased echoes.
   *Rule:* Always walk upstream from the earliest anomalous span first.
3. **Treating transient retry errors as final user failures.**
   A gateway logged `HTTP 429` or `503` on attempt 1 while attempt 2 succeeded and
   delivered the user's result.
   *Rule:* Join retry logs with the **final terminal state** of the request before
   counting SLA impact or paging.

## Correlation checklist

- [ ] Exact `client_request_id` / `trace_id` terminal status verified
- [ ] All regions / clusters in blast radius queried (not just primary)
- [ ] Recent deploys / config applies within `onset - 2h` checked
- [ ] Retry attempts reconciled against final user-visible outcome
- [ ] Proposed fix preserves existing working paths & leaves original handles intact
