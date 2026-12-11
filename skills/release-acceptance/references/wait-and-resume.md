<!-- SPDX-License-Identifier: Apache-2.0 -->

# Acceptance reference: async waits, resource locks & reconciliation

## 1. Never block a worker slot on an external wait

In a multi-region release (~200 checks), wave barriers and idle polling waste hours.
Instead:
1. Priority order in `toolkit/inspection`:
   - Due observations (`next_observation_at <= now`)
   - Producers (`provides`) or `start_early` preparation checks
   - Checks declaring long `expected_wait_seconds` (descending)
   - Remaining checks in plan order
2. Once a slow async job is accepted, save its original `request_id` / handle and
   call `defer(next_observation_at=...)`. The worker slot frees immediately for
   other checks while retaining only the occupied external resource lock.

## 2. Independent request clocks

Never apply a single blanket 1-hour timer to a whole check. Track
`request_timeout_seconds` from **actual remote acceptance** of each inspected
request. Local model latency or queue wait before submission does not eat into the
product's SLA budget, and observing a timely completion 2 minutes late is **not**
a product timeout.

## 3. Reconcile before replay

If the browser drops, an SSE stream closes, or the worker restarts mid-check:
- **Unknown writes are never auto-replayed.** Query the original handle/record
  on the target system first.
- If the browser session/generation changed, re-read the live page state before
  clicking again.
- Only confirm a timeout or failure after reading the target's actual state.
