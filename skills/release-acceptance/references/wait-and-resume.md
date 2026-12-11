<!-- SPDX-License-Identifier: Apache-2.0 -->

# Acceptance reference: async waits, resource locks & in-flight checks

## 1. Do not tie up a worker slot on a slow external wait

In a multi-region release (~200 checks), wave barriers and idle polling waste hours.
Instead:
1. Priority order in `toolkit/inspection`:
   - Due observations (`next_observation_at <= now`)
   - Producers (`provides`) or `start_early` preparation checks
   - Checks declaring long `expected_wait_seconds` (descending)
   - Remaining checks in plan order
2. Once a slow async job is accepted, save its job/request ID and defer with
   `next_observation_at`. The worker slot frees immediately for other checks
   while keeping only the occupied external resource lock.

## 2. Independent request clocks

Never apply a single blanket 1-hour timer to a whole check. Track
`request_timeout_seconds` from **actual remote acceptance** of each inspected
request. Local model latency or queue wait before submission does not eat into the
product's SLA budget, and observing a timely completion 2 minutes late is **not**
a product timeout.

## 3. Check the already-started job before retrying

If a long-running build, deploy, or browser session drops or times out mid-watch,
the remote job may still be running or already done. Query the status of the
original job ID before starting another run, and re-read the live page state if a
browser session reconnects.
