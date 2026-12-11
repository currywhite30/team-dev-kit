<!-- SPDX-License-Identifier: Apache-2.0 -->

# 10-Minute Local Runbook (Zero Connections)

Experience Team Dev Kit locally without API keys, cloud tokens, or chat bots.

## Option A — Run the Python verification harness (2 minutes)

From the repository root:

```sh
python3 -m unittest discover -s tests
python3 test-fixtures/demo.py
```

Watch `demo.py` execute:
1. **Inspection DAG + deferred waits (`toolkit/inspection`)** across the fictional
   `order-platform` cases in `test-fixtures/workspace/cases/`:
   - `billing-async-webhook` parks on `next_observation_at`, freeing its worker slot
     so `cli-parity` runs immediately without a wave barrier.
   - `cli-parity` catches a real cross-surface defect (`FAILED · target`).
   - `admin-audit-export` lacks an admin role (`UNVERIFIED · prerequisite`) —
     kept separate from product bugs.
2. **Crash recovery (`toolkit/runtime`)**:
   - Simulates a lost client connection on an in-flight deploy handle (`dep_2026_09`).
   - Enforces **reconcile-before-replay**, confirming remote completion without
     triggering a duplicate deployment.
3. **Observation deduplication (`exact_then_llm`)**:
   - Collapses exact repeats and semantic alert variants onto one incident record.

## Option B — Test your Coding Agent on the fixture workspace (8 minutes)

Open your Coding Agent (Claude Code, Codex, or Antigravity) inside `test-fixtures/workspace/`
and paste this single prompt:

> Read `AGENTS.md`, `POLICY.md`, and `lessons.md`, then inspect `cases/` and
> evaluate these two findings:
> 1. A PR removed the legacy `discount_note` textbox from the checkout UI, while
>    `order-api` storage and `v1` readers intentionally preserve it. Should this PR be blocked?
> 2. In `admin-audit-export`, the check received HTTP 403 because the test token lacks
>    `audit:export`. Should this release be marked `FAILED (target)`?

Compare your agent's reasoning against [`ANSWER-KEY.md`](ANSWER-KEY.md).
