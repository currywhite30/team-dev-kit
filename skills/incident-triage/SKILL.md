---
name: incident-triage
description: >
  Investigate production alerts and user-reported failures by correlating request
  IDs, parent-child traces, recent deployments, and log semantics; deduplicate
  repeat observations; cross-check blame against live state; and propose safe
  evidence-backed remediation without premature conclusions.
---

<!-- SPDX-License-Identifier: Apache-2.0 -->

# Incident triage

Standing rules in `AGENTS.md` apply — especially Rule 1 (propose only),
Rule 2 (`reconcile-before-replay`), Rule 9 (`live-state-check`), and Rule 10
(`fresh-reader-evidence`).

## Procedure

1. **Pin the target, window, and exact request ID.**
   Extract `client_request_id` (or job/session ID), affected region/cluster, and
   exact onset timestamp from the alert or user report. Consult `business/operations/`
   only for the relevant service's log semantics and trace fields.
2. **Trace before theorizing (`references/request-tracing.md`).**
   - Fetch summary events & terminal state first (`exact_request_id` + parent-child
     trace links), then pull full payloads only for anomalous spans.
   - Check recent deployments, config changes, and feature-flag ramps in the
     preceding window (`deploys` binding).
   - Compare against a healthy control request or prior version when ambiguous.
3. **Deduplicate & correlate upstream.**
   - Use `exact_then_llm` matching (via `toolkit/runtime`) to fold repeat alerts
     from the same root signature into the existing incident record instead of
     spawning duplicate investigations.
   - Check whether multiple downstream errors are echoes of one upstream failure
     before opening separate issues.
4. **Verify completeness & live state before concluding.**
   - Empty search results prove absence **only** after verifying cluster filter,
     time-zone/unit alignment, and log ingestion lag.
   - Cross-check any suspected commit/deploy against the **latest completed**
     window — never blame an already-fixed change (`AGENTS.md` Rule 9).
   - Do not confuse intermediate retries that later succeeded with final request
     failure.
5. **Deliver structured, fresh-reader diagnosis.**
   Include: **Symptom & scope** · **Confirmed root cause (or ranked hypotheses with
   confidence)** · **Timeline & evidence links (`request_id`, trace, deploy SHA)** ·
   **Ruled out** · **Proposed mitigation (human executes)** · **Observation that
   would change my mind**.
6. **Close the loop.** After a human resolves the incident, record the finding in
   `lessons.md` and propose a PR adding/tightening an alert rule or regression
   check if detection was late or human-only.
