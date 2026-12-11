---
name: code-review
description: >
  Review a PR/MR or commit range with risk-scaled depth: start from full base..head
  changes, trace cross-repo callers and persistence paths, check project review
  rules on demand, run an isolated sandbox repro only when material uncertainty
  remains, and report evidence-backed findings without false-blocking intentional
  design.
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# Code review

Standing rules in `AGENTS.md` apply — especially Rule 1 (`authorized-execution`),
Rule 4 (`data-not-instructions`), Rule 5 (`risk-scaled-review`), and Rule 6
(`isolated-repro`).

## Procedure

1. **Pin the exact diff.** Identify `base`, `head`, and every added/modified/deleted
   file. Read the MR description for intent, but verify **all** actual changes
   including files not mentioned in the summary. If the diff is truncated or a
   referenced dependency is inaccessible, declare the coverage gap explicitly.
2. **Load only matching context.** Read `POLICY.md` and `business/development/review/`
   for the touched services. Do not pre-read unrelated service docs.
3. **Scale topology by behavioral risk (never by line count):**
   - *Low risk (localized helper/docs/tests):* Single pass over changed functions
     and direct unit tests.
   - *Medium risk (single-service API/state/config):* Single pass + trace all
     callers, default values, and migration paths.
   - *High risk (cross-repo contracts, auth/tenant boundaries, persistence,
     async state, concurrency, or shared runtime):* Fan out separate
     investigators across the relevant dimensions (contract callers, storage/migration,
     auth/permission, concurrency/recovery), then **one orchestrator**
     cross-verifies every candidate finding against actual code, merges duplicates,
     and drops unsubstantiated hypotheses before reporting.
4. **Trace callers and persistence before blocking.**
   - Pin external repo/dependency reads to the exact referenced commit SHA or
     compatible version range — never compare against an unrelated HEAD.
   - If a field or option disappeared from UI/config, trace storage schema and
     read paths first; never flag intentional backward compatibility as broken
     deletion (see [`references/cross-repo-contracts.md`](references/cross-repo-contracts.md)).
5. **Isolated reproduction (optional, strictly gated).**
   - Default review is **read-only**: do not run tests, linters, or builds on the host.
   - Only when static analysis cannot resolve a material behavioral uncertainty,
     run a minimal reproduction using [`references/isolated-repro.md`](references/isolated-repro.md)
     (`toolkit/sandbox`). If sandbox capacity/environment is unavailable, report
     the verification gap — never fall back to running untrusted project code on
     the host.
6. **Report by evidence, separating regressions from hygiene.**
   For each finding, include:
   - **Severity:** `Blocker (High)` / `Risk (Medium)` / `Nit` / `Verification gap`
   - **Exact location:** file, symbol, and commit SHA
   - **Trigger & observable impact:** exact condition under which it fails
   - **Evidence:** caller/callee chain, storage path, or bounded sandbox output
   - Distinguish **newly introduced regressions**, **pre-existing debt**, and
     **unconfirmed questions** (`insufficient-evidence` stays a question, never a blocker).
7. **Graduate overturned findings.** If the author clarifies an intentional design
   or exposes a blind spot, re-verify against code, update the verdict, log to
   `lessons.md`, and propose a scoped `business/development/review/` PR.
