<!-- SPDX-License-Identifier: Apache-2.0 -->

# Development & Code Review Rules

Record project-specific hazards that generic static analysis cannot infer.
For every rule, state **applicability conditions** and **counterexamples** so
reviewers don't cry wolf.

| Hazard area | Project convention & evidence |
|---|---|
| Cross-repo contracts & API compatibility | `{{e.g. CLI and Web share /v2/jobs; keep new response fields optional until CLI >= 1.4 ships}}` |
| Auth, tenant & permission boundaries | `{{e.g. All workspace endpoints enforce tenant_id from JWT, never request body}}` |
| Configuration & feature flags | `{{e.g. Defaults must remain backward-compatible during canary}}` |
| Persistence & migrations | `{{e.g. Additive columns only; backfill before NOT NULL}}` |
| Companion release ordering | See [release/deployment](../../release/deployment/README.md) |
| Intentional designs | See [service](../../service/README.md) before flagging removed UI/config fields |
