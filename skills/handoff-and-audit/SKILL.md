---
name: handoff-and-audit
description: >
  Generate the weekly delivery health audit and shift handoff: track MR revert
  rate, production rollback rate, review false-block rate, rubber-stamp fraction,
  verification gaps, and stale playbooks requiring PR graduation.
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# Handoff & delivery health audit

Run weekly (or at shift boundaries) to keep both the software system **and** the
Team Dev Kit rules honest (`eval/replay.md`).

## Required metrics (track every week)

1. **Delivery stability:**
   - Explicit MR revert rate (`reverts / merged feature MRs`)
   - Production rollback rate (`rollbacks / executed upgrades`)
2. **Review & verification calibration:**
   - **False-block rate:** blocked review findings or failed E2E checks overturned
     by humans (any spike means `business/` rules drifted from intentional design
     or checks are testing choreography instead of outcomes)
   - **Rubber-stamp fraction:** AI findings accepted by humans with zero evidence
     verification or pushback (the early warning that humans stopped thinking)
   - **Unverified gap backlog:** recurring `UNVERIFIED (prerequisite | execution)`
     checks masking unmonitored paths
3. **On-call & triage health:**
   - Median time to valid diagnosis/resolution
   - Duplicate alerts / unmerged cascades
4. **Playbook drift check:**
   - Flag any `STACK.md` binding that 403'd or went stale this week
   - Flag `lessons.md` entries repeated >= 2× that haven't graduated via PR into
     `business/` and `eval/cases/`

## Output shape (lead with action)

1. **Exec summary** (3 lines: stability trend, top risk, single highest-priority PR to merge this week)
2. **Metrics table** (this week vs. last week)
3. **Top 3 patterns to watch** (with links to `lessons.md` / `business/`)
4. **Proposed graduation PRs** (rule diffs + holdout eval cases ready for human review)
