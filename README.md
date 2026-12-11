<!-- SPDX-License-Identifier: Apache-2.0 -->

# Team Dev Kit

[English](README.md) · [简体中文](README.zh-CN.md)

![Team Dev Kit collaboration flow connecting individual Coding Agents to shared review, staged rollout, and triage](assets/delivery-flow.svg)

When engineers on a team start using Coding Agents in parallel, writing code speeds up quickly — and team coordination becomes the bottleneck. Each developer's agent only sees its own branch and task. Without shared project context, it easily misses someone else's concurrent edit to a shared module, a companion service or database migration that has to ship together, or a compatibility path kept around intentionally for older clients.

**Team Dev Kit** is a repo-first starter kit and Python toolkit for closing that gap across **code review**, **staged release & acceptance**, and **production triage**. You keep your existing Coding Agent, Git host, test runner, and messaging tools.

Two design choices shape everything here:

- **Guided setup instead of starting from blank templates.** After copying the kit into a project, `skills/kit-setup` probes your available tools (`STACK.md`), reads recent MRs, rollbacks, and incident history to draft `business/` rules for your review, and confirms execution/escalation boundaries in `POLICY.md`.
- **Keep business rules in versioned files, not in a growing system prompt.** Service boundaries, compatibility notes, release ordering, and E2E pass criteria live in a structured workspace (`templates/application-workspace/`) and evolve through normal PRs.

## What it gives you (30 seconds)

- **Before merge (`code-review` + `toolkit/review`):** Scans changed files in a real Git diff (`risk_scan`) to estimate blast radius, points reviewers to the matching service/compatibility docs, scales review depth by risk, resolves conflicts safely within policy, and runs minimal isolated reproductions (`toolkit/sandbox`) only when static inspection leaves real uncertainty.
- **During release (`release-acceptance` + `toolkit/inspection`):** Tracks or drives staged rollouts (`business/release/deployment/`), coordinates E2E checks using a DAG scheduler with resource locks and `next_observation_at` async waits (so slow jobs don't block other checks), and separates confirmed product defects (`FAILED · target`) from missing permissions or environment issues (`UNVERIFIED · prerequisite`).
- **In production (`incident-triage` + `toolkit/runtime`):** Links request IDs, traces, and recent deployments; groups repeated alerts before investigating; and persists long-running task state in SQLite WAL so if a deploy or verification run times out or disconnects, the agent checks the already-started job's status before retrying instead of triggering duplicate runs.
- **Authorized actions + clear escalation (`POLICY.md`):** Within team-approved boundaries, agents handle routine reviews, conflict fixes, staged builds/deploys, and checks; high-risk exceptions (overriding failed gates, irreversible data changes, or ambiguous trade-offs) stop and ask the responsible engineer.

## Why faster individual coding still breaks team releases

On a multi-service platform we worked on, daily code commits more than doubled and median feature delivery time dropped to roughly a quarter after everyone adopted Coding Agents. Yet during the same period, production rollout rollbacks climbed sharply before we put shared team checks in place.

Looking closely at dozens of collaboration failures over those months, most issues fell into three buckets:

| Failure category | Approximate share | What actually happened |
|---|---|---|
| **Shared-code & merge collisions** | **~70%** | Parallel agents modified shared modules or configs; later merges accidentally overwrote earlier fixes or dropped invariants during conflict resolution. |
| **Release scope & migration skew** | **~17%** | Service runtime code shipped while a companion control-plane database migration or dependent service was left behind, or parallel hotfix branches were confused. |
| **Cross-surface regression gaps** | **~12%** | Web changes landed without matching CLI updates, large refactors removed legacy paths, or staging dependencies differed from production. |

![Breakdown of team collaboration failures and directional improvements](assets/collab-gaps.svg)

## Quickstart (5–10 minutes)

### Option A — Try the local fixture right now

Clone the repo and run the self-contained tests, diff risk scanner, and acceptance/recovery demo:

```sh
git clone https://github.com/currywhite30/team-dev-kit.git
cd team-dev-kit
python3 -m unittest discover -s tests
python3 test-fixtures/demo.py
python3 -m toolkit.review.risk_scan --workspace test-fixtures/workspace --files src/order_api.py db/migrations/002_add_col.sql
```

### Option B — Guided setup in your real repo

Initialize the kit into your repository (`--mode review-only` for code review first, or `--mode full` for the complete delivery lifecycle; existing `AGENTS.md` / `CLAUDE.md` files are preserved):

```sh
python3 -m toolkit.init /path/to/your-repo --mode review-only
# or:
python3 -m toolkit.init /path/to/your-repo --mode full
```

Then open your Coding Agent (Claude Code, Codex, Antigravity) inside your repository and run the guided setup (`skills/kit-setup/SKILL.md`):

> Run `kit-setup` for this repository: probe my connected tools, inspect recent MRs and release history to draft `business/` and `risk_rules.yaml`, and stop at each gate for my confirmation.

Setup runs through five gated phases — stopping for your review after each step rather than making you write configuration files from scratch:

```mermaid
flowchart TD
    P0["Phase 0 · Discover<br/>Probe available tools into STACK.md"] --> G0{"Gate 0: Confirm bindings"}
    G0 -->|approved| P1["Phase 1 · Mine & Draft<br/>Draft business/ & risk_rules.yaml from MRs & history"]
    P1 --> G1{"Gate 1: Review drafted rules"}
    G1 -->|approved| P2["Phase 2 · Policy Interview<br/>Set execution authority & gates in POLICY.md"]
    P2 --> G2{"Gate 2: Sign off POLICY.md"}
    G2 -->|approved| P3["Phase 3 · Validate<br/>Replay held-out MRs & incidents"]
    P3 --> G3{"Gate 3: >= 75% helpful & 0 harmful"}
    G3 -->|pass| P4["Phase 4 · Enable Workflows<br/>Start in advisory mode, expand by policy"]
    G3 -->|fail| P1

    style G0 fill:#fff3cd,stroke:#b8860b
    style G1 fill:#fff3cd,stroke:#b8860b
    style G2 fill:#fff3cd,stroke:#b8860b
    style G3 fill:#fff3cd,stroke:#b8860b
```

## Four separated layers

![Four separated layers: Workspace, Skills, TaskRuntime, and Host](assets/four-layers.svg)

| Layer | Lives where | Responsibility | When it changes |
|---|---|---|---|
| **1. Project Workspace** | `templates/application-workspace/` | Service facts, repo/env maps, review rules, release order, E2E `CASE.md` specs, log/trace conventions | When your app architecture, environments, or team rules change |
| **2. Portable Skills & Toolkit** | `skills/`, `toolkit/review/`, `toolkit/inspection/`, `toolkit/sandbox/` | Risk-scaled review, diff risk matching, DAG check scheduling, attribution separation, isolated repro contracts | When you refine general engineering practices across apps |
| **3. Durable Task Runtime** | `toolkit/runtime/` (`TaskRuntime`) | SQLite WAL task journal, async wait handles, checking in-flight job status before retry, alert grouping | When you run long-lived jobs or webhook-triggered workflows |
| **4. Tool Bindings** | `STACK.md` + your CI / messaging adapter | Git host, CI/CD, log store, browser profile, Slack / Lark / PR notifications | When you swap tools or deploy in a different org |

## Words this kit uses

- **Capability binding** — An entry in [`STACK.md`](STACK.md) mapping an abstract slot (`code`, `deploys`, `metrics`, `logs`, `browser`, `sandbox`, `messaging`, `tracker`) to whatever tool your team actually runs (`messaging` means where review notes, questions, and alerts are delivered — such as Slack, Lark, Discord, or PR comments).
- **Risk-scaled review** — Matching review depth to blast radius (`Low`: single pass; `Medium`: single pass + caller trace; `High`: parallel investigators + one orchestrator checking callers and persistence).
- **Isolated repro** — Running a minimal test in an offline ephemeral workspace snapshot (`toolkit/sandbox`) with stripped host environment variables, only when reading code cannot settle a real doubt.
- **Outcome-based acceptance** — Checking whether the user achieved the intended observable result rather than asserting an exact intermediate UI click script.
- **Target defect vs. Verification gap** — Keeping confirmed product bugs (`FAILED · attribution: target`) separate from missing permissions, expired tokens, or environment outages (`UNVERIFIED · prerequisite | execution | evidence`).
- **Check-before-retry** — When a long-running deploy or verification job times out or disconnects, querying the status of the already-started job before starting a second one so non-idempotent steps are not duplicated.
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
4. **A timeout or disconnect does not mean a long job never started.** In long multi-region rollouts or async acceptance jobs, a client disconnect can mask an already-accepted remote execution — blindly retrying creates duplicate deploys or charges. *Fix:* Always query the original job's state before retrying.

## Explicit non-goals

- **No silent bypassing of failed gates.** Agents act within documented authorization and escalate broken gates or irreversible changes to owners.
- **No blind retry of timed-out mutations.** Always check the status of the job already started.
- **No bloated global rules.** Keep domain exceptions scoped inside `business/` with clear conditions.
- **No vendor lock-in.** Zero hardcoded SaaS SDKs in skills or runtime.

## License

[Apache-2.0](LICENSE)
