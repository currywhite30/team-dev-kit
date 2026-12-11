<!-- SPDX-License-Identifier: Apache-2.0 -->

# Acceptance reference: outcome verification & attribution separation

> Distilled from auditing overturned acceptance failures across multi-region E2E runs.

## Outcome over choreography

Early E2E instructions mixed *how the agent should click* with *what the user must
get*. Whenever the UI redesigned a button or the system completed work through a
cached/alternate route, the agent marked a working product `FAILED`.

**The rule:**
- `CASE.md` specifies **Preconditions**, **User Intent / Action**, **Observable
  Pass Criteria**, and **Cleanup**.
- Keep UI selectors and API mechanics in executor helpers or live observation;
  never fail a check because step 2 used a shortcut when step 4's readback
  proves the user's goal succeeded.

## Attribution taxonomy (`toolkit/inspection`)

| Verdict | Attribution | Meaning | Counts as product bug? |
|---|---|---|---|
| `PASSED` | — | Action executed & observable outcome verified | No |
| `FAILED` | `target` | Preconditions met; direct evidence proves subject broke criterion | **Yes** |
| `UNVERIFIED` | `prerequisite` | Missing test data, feature flag off, 403 account scope, or env down | **No** (surface gap) |
| `UNVERIFIED` | `execution` | Sandbox crash, browser disconnect, or worker killed mid-check | **No** (reconcile/retry) |
| `UNVERIFIED` | `evidence` | Action ran, but readback/log proof is missing or ambiguous | **No** (gather proof) |

**Human-facing report rule:** Any `FAILED` record lacking direct `target` attribution
must be projected to `UNVERIFIED` in the release summary so release owners never
waste hours triaging test-harness noise as product regressions.
