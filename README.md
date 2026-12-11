<!-- SPDX-License-Identifier: Apache-2.0 -->

# Team Dev Kit

[English](README.md) · [简体中文](README.zh-CN.md)

![The AI-Native Team Delivery Loop: risk-scaled review → outcome-based acceptance → correlation triage → rules and evals feed back](assets/hero-loop.svg)

When every engineer on your team adopts a Coding Agent, individual throughput skyrockets — and team delivery quality quietly breaks. Personal agents optimize for *their own branch*; they don't know about someone else's concurrent refactor, the companion service that has to ship with yours, or the intentional design quirk that broke last month.

**Team Dev Kit** is a practical, out-of-the-box framework and runnable toolkit that adds a shared **team delivery control plane** across code review, staged release acceptance, and production triage — without locking you into a vendor, chat platform, or bloated global prompt.

Two properties worth knowing up front:

- **Workspace rules, portable skills, durable state, and host auth stay strictly separate.** Service contracts, review gotchas, and acceptance criteria live in version-controlled Markdown/YAML (`templates/application-workspace/`), never baked into agent code or unreviewed chat memory.
- **Built from 9 months of production battle scars, not toy demos.** Every rule, attribution guard, and scheduler primitive in this kit was forged across **1,061 reviewed MRs, 9,954 release checks, 676 alert diagnoses, and 214 on-call threads** — including the exact postmortems of 62 false-positive judgements humans rejected.

## What it is (30 seconds)

- **Before deploy (`code-review`):** Scales depth by risk (single-agent for local diffs; parallel investigators + single cross-verifying orchestrator for cross-repo/auth/concurrency changes). Read-only by default; runs minimal reproductions in an isolated micro-VM/container only when static analysis leaves material uncertainty.
- **During release (`release-acceptance` + `toolkit/inspection`):** Runs DAG-scheduled E2E checks across environments with shared resource locks, deferred waits for slow async jobs (`next_observation_at` frees worker slots without losing handles), and **outcome-based verification** that separates real target defects from missing prerequisites or execution gaps.
- **After deploy (`incident-triage` + `toolkit/runtime`):** Links request IDs, traces, recent deploys, and log semantics; deduplicates alerts (`exact_then_llm`); and persists durable task state in SQLite WAL with **reconcile-before-replay** so crashes or timeouts never blindly resubmit non-idempotent actions.
- **Division of labor (`AGENTS.md`):** The agent investigates, isolates, verifies, and proposes. **Humans own every merge, production deploy, rollback, and incident closure.**

## Why individual Coding Agents break team delivery

In our 9-month production study of a multi-service AI platform (March–November 2026), individual Coding Agents lifted daily commits **2.5×** (`10.7 → 26.4/day`) and cut median feature lead time from **23.8 days to 6.1 days**. Yet over the exact same window, monthly production upgrade rollbacks climbed from **6.0% → 9.2% → 20.4%** (peaking at **28.9%** in overseas clusters).

Auditing **41 documented team collaboration failures** revealed why personal AI speed creates team fragility:

| Failure Class | Share (n=41) | What actually went wrong |
|---|---|---|
| **Shared-code & merge collisions** | **29 (70.7%)** | Parallel agents modified shared modules or configs, silently overwriting prior fixes or resolving conflicts without knowing the other branch's intent. |
| **Release scope & version drift** | **7 (17.1%)** | Shipping a runtime service without its companion control-plane DB schema migration, leaving multi-branch hotfixes un-reconciled, or losing acceptance status. |
| **Cross-surface regression gaps** | **5 (12.2%)** | Web path updated while CLI stayed stale; AI refactors silently dropped legacy paths; test environment diverged from production dependencies. |

![The AI-Native Delivery Paradox and Empirical Impact](assets/delivery-paradox.svg)

## Try it in 10 minutes (zero connections)

No API keys, no Slack/Lark bot, no cloud credentials required. Clone the repo and run the self-contained `order-platform` fixture (`test-fixtures/RUNBOOK.md`):

```sh
git clone https://github.com/currywhite30/team-dev-kit.git
cd team-dev-kit
python3 -m unittest discover -s tests
python3 test-fixtures/demo.py
```

`demo.py` executes the real `toolkit/inspection` DAG scheduler and `toolkit/runtime` SQLite WAL engine against synthetic data:

1. **Frozen run snapshot & resource locks:** Runs 4 multi-service checks (`order-checkout`, `billing-async-webhook`, `cli-parity`, `admin-audit-export`) across a reusable 2-worker pool.
2. **Deferred async wait without blocking slots:** `billing-async-webhook` triggers an async webhook, parks with `next_observation_at`, releases its worker slot so `cli-parity` runs immediately, then resumes and reconciles the *original* job handle.
3. **Target defect vs. verification gap separation:** `cli-parity` catches a real schema mismatch (`FAILED · attribution: target`), while `admin-audit-export` lacks an admin scope (`UNVERIFIED · attribution: prerequisite`) — never misclassified as a product bug.
4. **Crash recovery (`reconcile-before-replay`):** Simulates an interrupted deployment task with an uncertain external operation ID; on resume, `TaskRuntime` forces reconciliation against the original handle instead of re-running the mutation.

Want to test an AI Coding Agent (Claude Code, Codex, Antigravity) on the fixture too? Open `test-fixtures/workspace` and paste the prompt in [`test-fixtures/RUNBOOK.md`](test-fixtures/RUNBOOK.md).

## Words this kit uses

Nine terms, defined once:

- **Capability binding** — A line in [`STACK.md`](STACK.md) mapping an abstract capability (`code`, `metrics`, `logs`, `browser`, `sandbox`, `chat`, `tracker`, `deploys`) to the concrete tool your team uses. Swap GitLab for GitHub or Playwright for Chrome DevTools without editing a single skill.
- **Risk-scaled fan-out** — Matching review topology to blast radius: one agent for localized changes; parallel domain investigators + one cross-verifying orchestrator for cross-repo contracts, auth, or concurrency.
- **Isolated repro** — Running a minimal reproduction inside an ephemeral sandbox (`toolkit/sandbox`) with network disabled, no host env inheritance, and a strict time/resource budget — only when static inspection cannot settle a material risk.
- **Outcome-based acceptance** — Grading E2E verification on whether the *user achieved the observable goal*, never on whether the agent followed a prescribed click sequence.
- **Target defect vs. Verification gap** — Distinguishing `FAILED (target)` (verified product bug with direct evidence) from `UNVERIFIED (prerequisite | execution | evidence)` (missing permission, timeout, or stale probe).
- **Reconcile-before-replay** — Never treating a dropped connection, client timeout, or process crash as "the external action never ran." Always query the original request handle before retrying any write, deploy, or notification.
- **Durable task journal** — The SQLite WAL state store (`toolkit/runtime`) owning task identity, checkpoints, external wait timers, observation deduplication, and idempotent notification delivery across restarts.
- **Knowledge graduation** — Promoting confirmed MR review catches, E2E escapes, and outage root causes into scoped `business/` files and `eval/cases/` holdouts via PR — never piling one-off exceptions into a global prompt.
- **Rubber-stamp & false-block rates** — Paired operational guardrails: *rubber-stamp fraction* catches humans blindly approving AI findings without checking evidence; *false-block rate* catches the AI crying wolf over intentional design.

## How it works: the 4-stage delivery loop

```mermaid
sequenceDiagram
    participant D as Developer / MR
    participant K as Team Dev Kit
    participant S as Isolated Sandbox / Env
    participant H as Human Owner

    D->>K: Opens MR or triggers release
    K->>K: Load scoped workspace rules + risk-scale review
    opt Material uncertainty remains
        K->>S: Run minimal repro in isolated worktree/VM
        S-->>K: Exit status + bounded log evidence
    end
    K->>H: Post evidence-backed findings (High / Med / Gap)
    H->>H: Decides & merges; triggers staged deploy
    K->>S: Inspection DAG executes outcome checks (deferring slow waits)
    S-->>K: Separated report: Target Defects vs Verification Gaps
    H->>K: Approves rollout or triggers incident triage
    K->>K: Correlate request_id + trace + deploys; reconcile handles
    K->>K: Graduate confirmed lessons into business/ & eval/cases/
```

Every check and task moves through explicit verification states — **never conflating "queue finished" with "system verified"**:

```mermaid
stateDiagram-v2
    [*] --> pending: plan freezes snapshot & locks
    pending --> running: worker slot claimed
    running --> deferred: external wait / next_observation_at (slot freed)
    deferred --> running: due timer or external input resumes original handle
    running --> passed: user outcome observed with evidence
    running --> failed_target: verified product defect (attribution = target)
    running --> unverified_gap: missing prereq / timeout / auth gap
    failed_target --> [*]
    passed --> [*]
    unverified_gap --> [*]
```

## Architecture: four decoupled layers

![Four Decoupled Architecture Layers](assets/four-layers.svg)

| Layer | Lives where | Owns | Evolves when |
|---|---|---|---|
| **1. Project Workspace** | `templates/application-workspace/` (copied to your project) | Service boundaries, repo/env inventory, review gotchas, release order, E2E `CASE.md` specs, alert semantics, agent evals | A service ships, a new cluster is added, or a rule/lesson graduates by PR |
| **2. Portable Skills & Toolkit** | `skills/` + `toolkit/inspection/` + `toolkit/sandbox/` | Risk-scaled review, DAG check orchestration, deferred wait scheduling, attribution separation, isolated repro contracts | You improve engineering methodology across *all* team apps |
| **3. Durable Runtime** | `toolkit/runtime/` (`TaskRuntime`) | SQLite WAL journal, event admission, `exact_then_llm` observation dedup, crash reconciliation, idempotent delivery queue | You add long-running watches, async webhooks, or multi-turn continuity |
| **4. Host & Channels** | Your CI / Slack / Lark / CLI adapter | User OAuth & identity grants, card/thread presentation, model selection, OS process supervision | You change chat tools, model providers, or auth backends |

**Single source of truth per concern:** `business/resources/` holds repo/env maps once; `development/review/` holds review rules; `testing/` holds acceptance specs. Skills never hardcode vendor names (`STACK.md` binds them), and `TaskRuntime` never embeds business approval logic.

## Setting up on a real team: five gated phases

Copy `AGENTS.md` (or merge into `CLAUDE.md`), `skills/`, `eval/`, and `templates/application-workspace/` into your project repo, then run the `kit-setup` skill. Every yellow diamond is a **hard stop** waiting for human sign-off — nothing activates early:

```mermaid
flowchart TD
    P0["Phase 0 · Discover<br/>Probe read-only tools & build STACK.md"] --> G0{"Gate 0: Confirm capability<br/>map & missing gaps"}
    G0 -->|approved| P1["Phase 1 · Seed Workspace<br/>Mine recent MRs, postmortems & E2E flows<br/>into business/ with provenance tags"]
    P1 --> G1{"Gate 1: Review seeded<br/>rules & routing owners"}
    G1 -->|approved| P2["Phase 2 · Policy Interview<br/>Set risk tiers, approval boundaries,<br/>escalation & fallback paths in POLICY.md"]
    P2 --> G2{"Gate 2: Sign off POLICY.md"}
    G2 -->|approved| P3["Phase 3 · Validate (Holdouts)<br/>Replay blinded past MRs & incidents;<br/>grade in a fresh skeptic context"]
    G3{"Gate 3: >= 75% helpful<br/>and zero harmful misses"}
    P3 --> G3
    G3 -->|pass| P4["Phase 4 · Wire CI / Channel<br/>Start in shadow/advisory mode<br/>before blocking gates"]
    G3 -->|fail| P1

    style G0 fill:#fff3cd,stroke:#b8860b
    style G1 fill:#fff3cd,stroke:#b8860b
    style G2 fill:#fff3cd,stroke:#b8860b
    style G3 fill:#fff3cd,stroke:#b8860b
```

## Production benchmark & honest failure modes

Measured over 9 months (March–November 2026) across 12 engineers, 3 core service repos, 18 online clusters, and 1,492 production upgrades:

| Track | Volume | Risk Precision (Confirmed / Flagged) | Action Adoption (Acted / Confirmed) | Key Delivery Outcome |
|---|---|---|---|---|
| **MR Code Review** | 1,061 MRs | 72.1% (80 / 111) | 87.5% (70 / 80) | Formal pre-merge review coverage **27.1% → 60.1%**; explicit MR revert rate **1.93% → 0.74%** |
| **Release Acceptance** | 9,954 checks | 59.8% (113 / 189) | 41.6% (47 / 113) | ~200 multi-region checks in **7.9h** (vs. ~9–10h manual); prod rollback rate **7.4% → 3.3%** (`72/971 → 17/521`) |
| **Alert Diagnostics** | 676 runs | 94.6% (105 / 111) | 30.5% (32 / 105) | Surface silent failures (empty output, async stalls) before users report them |
| **On-Call & Helpdesk** | 214 threads | 74.5% (152 / 204) | 79.0% (120 / 152) | Median time to valid resolution **25.0 min → 11–13 min** (~2× faster) |
| **Total** | — | **73.2% (450 / 615)** | **59.8% (269 / 450)** | — |

### What went wrong (and shaped this kit)

Numbers look clean in retrospect; the real engineering value came from auditing **62 rejections** (**25 false review blocks** + **37 false acceptance failures**) plus early on-call misdiagnoses:

1. **Mistaking intentional design for a bug (Code Review):** The agent flagged a removed UI field as "resource deletion broken." In reality, the legacy config was hidden in the frontend while preserved in storage/read paths for backward compatibility. **Fix encoded in `AGENTS.md` Rule 5 & `eval/cases/review-evidence.yaml`:** Always trace both storage and active consumers before blocking; separate *intentional design* from *regression*.
2. **Grading tool steps instead of user outcomes (E2E Acceptance):** An acceptance check failed 37 times when the user actually got the right result via a valid alternate UI/API path, because the check asserted intermediate tool clicks. **Fix encoded in `AGENTS.md` Rule 7:** Criteria must define *observable user outcomes*, not prescribed click choreography.
3. **Partial query scope = "record doesn't exist" (On-Call Triage):** Incomplete time windows or missing cluster filters led the agent to conclude a request never happened, or to treat downstream cascade errors as independent outages. **Fix encoded in `skills/incident-triage/`:** Require `request_id` / parent-child trace linking and confirm query completeness before claiming absence.
4. **Conflating "connection dropped" with "action never executed" (Recovery):** Early long-running acceptance tasks timed out locally while the remote job had already been accepted and succeeded 45 minutes later — naive retries caused duplicate mutations. **Fix encoded in `toolkit/runtime/` & `AGENTS.md` Rule 2:** Never blindly replay an uncertain external write; **reconcile against the original request handle first**.

## What this kit deliberately does not do

- **No auto-merge, auto-deploy, or silent production writes.** The agent proposes diffs, runs read-only checks or isolated VM repros, and creates advisory PRs. Humans execute merges, rollouts, and incident closures.
- **No bloated global system prompt.** Adding one-off MR exceptions to `AGENTS.md` rots attention and causes false positives. Domain rules belong in `business/` with explicit applicability conditions and counterexamples.
- **No silent replay of uncertain operations.** Timeout ≠ failure. If an API call, deploy, or message send returns unknown state, reconcile the original handle before touching it again.
- **No vendor coupling.** Zero hardcoded SaaS SDKs in skills or runtime. All tools bind through `STACK.md` and caller-injected adapters.

## Repository layout

```text
team-dev-kit/
├── AGENTS.md / CLAUDE.md          # 11 non-negotiable standing rules + first-run greeting
├── ONBOARD.md                     # 1-page teammate guide (how to read & challenge outputs)
├── STACK.md                       # Capability → concrete tool binding template
├── POLICY.md                      # Team risk tiers, merge/release gates & escalation policy
├── lessons.md                     # Seeded living lessons log with provenance tags
├── assets/                        # Light/dark GitHub-native animated SVGs
├── skills/                        # Portable skills + deep worked references
│   ├── kit-setup/                 # 5 gated setup phases
│   ├── code-review/               # Risk-scaled review + cross-repo & sandbox references
│   ├── release-acceptance/        # Outcome E2E + wait/resume references
│   ├── incident-triage/           # Request tracing & alert correlation
│   └── handoff-and-audit/         # Weekly delivery audit & drift check
├── templates/application-workspace/ # Copy-ready project knowledge skeleton
├── eval/                          # Skeptic fresh-context replay protocol + YAML eval cases
├── toolkit/                       # Dependency-light Python inspection, WAL runtime & sandbox
├── tests/                         # Unit tests for inspection, runtime & sandbox
└── test-fixtures/                 # 10-minute zero-connection local demo & holdout suite
```

## Contributing & License

Licensed under [Apache-2.0](LICENSE). Fork it, replace `templates/application-workspace/` with your team's real architecture and E2E cases, and grow `lessons.md` + `eval/cases/` through PRs as your team ships.
