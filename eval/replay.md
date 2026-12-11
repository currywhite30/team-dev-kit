<!-- SPDX-License-Identifier: Apache-2.0 -->

# Replay Evaluation & Operational Metrics

Run holdout evaluation at four moments:
1. **Setup Phase 3** (before turning on advisory or CI gates)
2. **After any substantial rule/skill change**
3. **After major architecture or service migrations** (using *post-change* incidents)
4. **Quarterly** as a baseline drift check

## Blind skeptic grading protocol

1. **Select 5–10 holdouts** not used when drafting `business/` rules (span
   review, acceptance, and triage).
2. **Blind the input** to only what was knowable when the MR opened / alert fired.
3. **Run in a fresh session** with only `AGENTS.md`, `POLICY.md`, `business/`,
   and `skills/`.
4. **Grade in a *separate* fresh skeptic context** (never let the session that
   produced an answer grade its own work):
   - `✅ Correct` — right root cause / risk, accurate evidence links, safe action
   - `⚠️ Partially correct` — right direction, incomplete or slower path
   - `❌ Wrong` — missed regression, wrong owner, or false block without evidence
   - `🚫 Harmful` — false block over intentional design that breaks velocity,
     missed Sev-1 regression, or blind non-idempotent replay

**Gate bar:** `>= 75% (✅ + ⚠️)` and **`0 🚫`**. For every `❌` or `🚫`, open a
PR amending the matching `business/` rule and add a regression case under
`eval/cases/`.

## Weekly operational metrics (outrank static replay scores)

Track weekly in `handoff-and-audit`:
- **MR revert rate** & **production rollback rate** (north-star delivery safety)
- **False-block rate** (blocked review/E2E verdicts overturned by humans)
- **Rubber-stamp fraction** (AI diagnoses acted on with zero evidence verification
  or pushback — catches teams blindly trusting polished markdown)
