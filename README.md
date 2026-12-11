<!-- SPDX-License-Identifier: Apache-2.0 -->

# Team Dev Kit

[English](README.md) · [简体中文](README.zh-CN.md)

![Team Dev Kit collaboration flow connecting individual Coding Agents to shared review, acceptance, and triage](assets/delivery-flow.svg)

When engineers on a team start using Coding Agents in parallel, writing code speeds up quickly — and team coordination becomes the bottleneck. Each developer's agent only sees its own branch and task. Without shared project context, it easily misses someone else's concurrent edit to a shared module, a companion service or database migration that has to ship together, or a compatibility path kept around intentionally for older clients.

**Team Dev Kit** is a lightweight, repo-first starter kit and Python toolkit for closing that gap across **code review**, **release acceptance**, and **incident triage**. You keep your existing Coding Agent, Git host, test runner, and chat tool.

Two design choices shape everything here:

- **Start small, adopt only what you need.** You can run a single command to initialize just the Code Review rules in 5 minutes with zero database or chat-bot setup, then add acceptance scheduling or persistent task recovery later.
- **Keep business rules in versioned files, not in a growing system prompt.** Service boundaries, compatibility notes, release ordering, and E2E pass criteria live in a structured workspace (`templates/application-workspace/`) and evolve through normal PRs.

## What it gives you (30 seconds)

- **Before merge (`code-review` + `toolkit/review`):** Scans changed files in a real Git diff (`risk_scan`) to estimate blast radius, points reviewers to the matching service/compatibility docs, scales review depth by risk, and runs minimal isolated reproductions (`toolkit/sandbox`) only when static inspection leaves real uncertainty.
- **During release (`release-acceptance` + `toolkit/inspection`):** Coordinates E2E checks using a DAG scheduler with resource locks and `next_observation_at` async waits (freeing worker slots instead of blocking on slow jobs), and separates confirmed product defects (`FAILED · target`) from missing permissions or environment issues (`UNVERIFIED · prerequisite`).
- **In production (`incident-triage` + `toolkit/runtime`):** Links request IDs, traces, and recent deployments; deduplicates repeat alerts (`exact_then_llm`); and persists task state in SQLite WAL with **reconcile-before-replay** so timeouts or restarts never blindly re-submit non-idempotent writes.
- **Clear human boundaries (`AGENTS.md`):** The agent gathers evidence, isolates checks, and proposes fixes. **Engineers always decide merges, production deployments, rollbacks, and incident closures.**

## Why faster individual coding still breaks team releases

On a multi-service platform we worked on, daily code commits more than doubled and median feature delivery time dropped to roughly a quarter after everyone adopted Coding Agents. Yet during the same period, production rollout rollbacks climbed sharply before we put shared team checks in place.

Looking closely at dozens of collaboration failures over those months, most issues fell into three buckets:

| Failure category | Approximate share | What actually happened |
|---|---|---|
| **Shared-code & merge collisions** | **~70%** | Parallel agents modified shared modules or configs; later merges accidentally overwrote earlier fixes or dropped invariants during conflict resolution. |
| **Release scope & migration skew** | **~17%** | Service runtime code shipped while a companion control-plane database migration or dependent service was left behind, or parallel hotfix branches were confused. |
| **Cross-surface regression gaps** | **~12%** | Web changes landed without matching CLI updates, large refactors removed legacy paths, or staging dependencies differed from production. |

![Breakdown of team collaboration failures and directional improvements](assets/collab-gaps.svg)

## Minimum-cost quickstart (5–10 minutes)

### Option A — Try the local fixture right now (zero setup)

No API keys, chat bots, or cloud credentials needed. Clone and run the self-contained tests, diff risk scanner, and acceptance/recovery demo:

```sh
git clone https://github.com/currywhite30/team-dev-kit.git
cd team-dev-kit
python3 -m unittest discover -s tests
python3 test-fixtures/demo.py
python3 -m toolkit.review.risk_scan --workspace test-fixtures/workspace --files src/order_api.py db/migrations/002_add_col.sql
```

### Option B — Drop it into your real repo in 1 minute

Use `toolkit.init` to copy only the rules, skills, and workspace skeleton you want into an existing repository (existing `AGENTS.md` / `CLAUDE.md` files are never overwritten blindly):

```sh
# 1. Start minimal: Code Review rules + review workspace only
python3 -m toolkit.init /path/to/your-repo --mode review-only

# Or install the full workspace (review + release acceptance + incident triage)
python3 -m toolkit.init /path/to/your-repo --mode full
```

Then fill in just three things to make your next MR review useful immediately:
1. `business/service/README.md` — components and any **intentional designs** reviewers should not mistake for bugs.
2. `business/development/review/README.md` — compatibility contracts, auth checks, and `risk_rules.yaml` path patterns.
3. `STACK.md` — which tools your agent uses (`code`, `logs`, `deploys`, `browser`, `sandbox`, `chat`).

From there, any Coding Agent (Claude Code, Codex, Antigravity) reading `AGENTS.md` in your repo can run `python3 -m toolkit.review.risk_scan` on a real diff and follow `skills/code-review/SKILL.md`.

## Four separated layers

![Four separated layers: Workspace, Skills, TaskRuntime, and Host](assets/four-layers.svg)

| Layer | Lives where | Responsibility | When it changes |
|---|---|---|---|
| **1. Project Workspace** | `templates/application-workspace/` | Service facts, repo/env maps, review rules, release order, E2E `CASE.md` specs, log/trace conventions | When your app architecture, environments, or team rules change |
| **2. Portable Skills & Toolkit** | `skills/`, `toolkit/review/`, `toolkit/inspection/`, `toolkit/sandbox/` | Risk-scaled review, diff risk matching, DAG check scheduling, attribution separation, isolated repro contracts | When you refine general engineering practices across apps |
| **3. Durable Task Runtime** | `toolkit/runtime/` (`TaskRuntime`) | SQLite WAL task journal, async wait handles, `exact_then_llm` observation dedup, crash reconciliation, idempotent notices | When you run long-lived watches or webhook-triggered workflows |
| **4. Host & Tool Bindings** | `STACK.md` + your CI / chat / auth adapter | Git host, CI/CD, log store, browser profile, Slack / Lark / CLI notifications | When you swap tools or deploy in a different org |

## Words this kit uses

- **Capability binding** — An entry in [`STACK.md`](STACK.md) mapping an abstract slot (`code`, `logs`, `deploys`, `browser`, `sandbox`, `chat`) to whatever tool your team actually runs.
- **Risk-scaled review** — Matching review topology to blast radius (`Low`: single pass; `Medium`: single pass + caller trace; `High`: parallel investigators + one orchestrator checking callers and persistence).
- **Isolated repro** — Running a minimal test in an offline ephemeral workspace snapshot (`toolkit/sandbox`) with stripped host environment variables, only when reading code cannot settle a real doubt.
- **Outcome-based acceptance** — Checking whether the user achieved the intended observable result rather than asserting an exact intermediate UI click script.
- **Target defect vs. Verification gap** — Keeping confirmed product bugs (`FAILED · attribution: target`) separate from missing permissions, expired tokens, or environment outages (`UNVERIFIED · prerequisite | execution | evidence`).
- **Reconcile-before-replay** — Querying the original remote request handle after any timeout or crash before retrying a non-idempotent write, deploy, or notification.
- **Knowledge graduation** — Turning overturned review blocks, missed E2E paths, and resolved outages into scoped `business/` updates and `eval/cases/` holdouts via PR instead of piling ad-hoc exceptions into `AGENTS.md`.

## Observed impact & practical lessons learned

Across several months of multi-service production use (hundreds of MR reviews, thousands of acceptance checks, and hundreds of alert/on-call investigations):

- **Pre-merge review coverage** roughly doubled (from ~27% to ~60%), while **explicit MR reverts** dropped by more than half (from ~1.9% to ~0.7%).
- **Production rollout rollbacks** roughly halved (from ~7% to ~3%), with multi-region acceptance batches (~200 checks) completing in under 8 hours.
- **On-call median time to a valid answer** dropped from ~25 minutes to roughly 11–13 minutes, with over 70% of flagged risks confirmed valid by engineers.

Equally important were the **mistakes** uncovered when humans rejected early AI findings — those rejections shaped the guardrails in `AGENTS.md` and `eval/`:

1. **Hiding a field in the UI does not mean deletion broke.** Early reviews blocked MRs when legacy fields disappeared from a settings UI, even though storage and legacy read paths intentionally kept backward compatibility. *Fix:* Trace persistence and active consumers before blocking; document intentional designs in `business/service/`.
2. **Test the user outcome, not the scripted click sequence.** Dozens of early E2E failures came from an app succeeding through a valid alternate path while the check expected a fixed sequence of steps. *Fix:* Write `CASE.md` around preconditions, user intent, and observable end-state readback.
3. **Empty search results do not prove an event never happened.** Incomplete cluster filters or timezone/window mismatches caused premature "not found" conclusions or split one upstream failure into multiple incidents. *Fix:* Link `client_request_id` / parent-child traces and verify query completeness first.
4. **A dropped connection is not an unexecuted write.** Long-running checks timed out locally while the remote operation had already been accepted and finished much later. *Fix:* Enforce `reconcile-before-replay` in `TaskRuntime` and `InspectionPool`.

## Setting up on a real team (five gated phases)

When you are ready to go beyond local review (`skills/kit-setup/SKILL.md`), setup runs through five phases with a human sign-off gate after each phase:

```mermaid
flowchart TD
    P0["Phase 0 · Discover<br/>Probe read-only tools into STACK.md"] --> G0{"Gate 0: Confirm bindings"}
    G0 -->|approved| P1["Phase 1 · Seed Workspace<br/>Draft business/ from recent MRs & incidents"]
    P1 --> G1{"Gate 1: Review rules & owners"}
    G1 -->|approved| P2["Phase 2 · Policy Interview<br/>Set risk tiers & gates in POLICY.md"]
    P2 --> G2{"Gate 2: Sign off POLICY.md"}
    G2 -->|approved| P3["Phase 3 · Validate<br/>Blind replay on held-out MRs & incidents"]
    P3 --> G3{"Gate 3: >= 75% helpful & 0 harmful"}
    G3 -->|pass| P4["Phase 4 · Wire CI / Channel<br/>Start in advisory mode first"]
    G3 -->|fail| P1

    style G0 fill:#fff3cd,stroke:#b8860b
    style G1 fill:#fff3cd,stroke:#b8860b
    style G2 fill:#fff3cd,stroke:#b8860b
    style G3 fill:#fff3cd,stroke:#b8860b
```

## Explicit non-goals

- **No auto-merge or unapproved production deploys.** Humans always execute merges, rollouts, flag changes, and incident closures.
- **No blind retry of uncertain mutations.** Timeouts reconcile original handles first.
- **No bloated global rules.** Keep domain exceptions scoped inside `business/` with clear conditions.
- **No vendor lock-in.** Zero hardcoded SaaS SDKs in skills or runtime.

## License

[Apache-2.0](LICENSE)
