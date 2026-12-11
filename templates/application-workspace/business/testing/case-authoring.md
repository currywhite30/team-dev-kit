<!-- SPDX-License-Identifier: Apache-2.0 -->

# Case Authoring Spec (`CASE.md`)

Give each case a globally unique kebab-case `id` matching its directory name under
`cases/<group>/<id>/CASE.md`.

Required YAML frontmatter:
- `id`: unique case ID
- `name`: short human title
- `group`: logical area (never dictates execution order)
- `resources`: shared mutable keys (`["db:billing"]`) to prevent concurrent interference
- `provides` / `requires` / `depends_on` / `cleanup_for` (optional DAG metadata)
- `expected_wait_seconds` (optional scheduling hint for slow async jobs)

Required body sections:
1. **Preconditions** — environment, identity, seed data
2. **Action** — user intent or API boundary (avoid fragile UI selector scripts)
3. **Pass Criteria** — observable, verifiable end state
4. **Cleanup** — how test artifacts are restored without harming existing data
