<!-- SPDX-License-Identifier: Apache-2.0 -->

# STACK.md — Capability Bindings

<!-- Generated or updated during kit-setup Phase 0 (Discover).
     Skills reference abstract capabilities below, never vendor names.
     Replace {{...}} placeholders with your actual read-only/scoped tools. -->

| Capability | Bound Tool / Connector | Access Posture | Probe Status | Notes |
|---|---|---|---|---|
| `code` | `{{e.g. GitHub MCP / git CLI}}` | read-only (PR comments optional) | `{{verified / unverified}}` | Must pin reads to commit SHA / base..head |
| `deploys` | `{{e.g. GitHub Actions / ArgoCD / internal CD}}` | read-only | `{{verified / unverified}}` | Release timeline & rollout status |
| `metrics` | `{{e.g. Grafana / Prometheus / Datadog}}` | read-only | `{{verified / unverified}}` | Error rates, latency, queue depth |
| `logs` | `{{e.g. Loki / OpenSearch / ClickHouse}}` | read-only | `{{verified / unverified}}` | Must support filtering by `request_id` & window |
| `browser` | `{{e.g. Chrome DevTools MCP / Playwright}}` | isolated browser profile | `{{verified / unverified}}` | Dedicated test profile; never personal browser |
| `sandbox` | `{{e.g. toolkit/sandbox (BoxLite / Docker)}}` | offline micro-VM / container | `{{verified / unverified}}` | Network disabled by default; ephemeral worktree |
| `chat` | `{{e.g. Slack / Lark / GitHub PR thread}}` | channel-scoped | `{{verified / unverified}}` | Delivery destination for reviews & triage |
| `tracker` | `{{e.g. Linear / Jira / GitHub Issues}}` | read / linked comments | `{{verified / unverified}}` | Optional work-item context |

## Known capability gaps

- `{{List any missing or read-restricted capability and what degrades gracefully, e.g. "No isolated micro-VM on Linux without KVM — code review stays static-only and reports execution gaps explicitly."}}`
