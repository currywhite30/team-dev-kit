<!-- SPDX-License-Identifier: Apache-2.0 -->

# STACK.md — Capability Bindings

<!-- Generated during kit-setup Phase 0 (Discover).
     Skills reference the abstract capabilities below instead of vendor names.
     Replace {{...}} placeholders with the tools your team actually uses. -->

| Capability | Bound Tool / Connector | Access Posture | Probe Status | Notes |
|---|---|---|---|---|
| `code` | `{{e.g. GitHub MCP / GitLab / git CLI}}` | read/write per policy | `{{verified / unverified}}` | Must pin reads to commit SHA / base..head |
| `deploys` | `{{e.g. GitHub Actions / ArgoCD / internal CD}}` | staged deploy per policy | `{{verified / unverified}}` | Build, rollout status & rollback controls |
| `metrics` | `{{e.g. Grafana / Prometheus / Datadog}}` | read-only | `{{verified / unverified}}` | Error rates, latency, queue depth |
| `logs` | `{{e.g. Loki / OpenSearch / ClickHouse}}` | read-only | `{{verified / unverified}}` | Must support filtering by `request_id` & window |
| `browser` | `{{e.g. Chrome DevTools MCP / Playwright}}` | dedicated test profile | `{{verified / unverified}}` | Isolated test profile; never personal browser |
| `sandbox` | `{{e.g. toolkit/sandbox (BoxLite / Docker)}}` | offline container / VM | `{{verified / unverified}}` | Network disabled by default; ephemeral snapshot |
| `messaging` | `{{e.g. Slack / Lark / Discord / PR comments}}` | channel or thread | `{{verified / unverified}}` | Where review notes, questions & alerts are posted |
| `tracker` | `{{e.g. Linear / Jira / GitHub Issues}}` | read / link status | `{{verified / unverified}}` | Optional work-item context |

## Known capability gaps

- `{{List any missing tool or restricted environment so checks degrade cleanly and report gaps instead of guessing.}}`
