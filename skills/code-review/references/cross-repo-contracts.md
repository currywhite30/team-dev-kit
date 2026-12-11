<!-- SPDX-License-Identifier: Apache-2.0 -->

# Code review reference: cross-repo contracts & compatibility (worked example)

> Distilled from real production review catches and 25 overturned false-block
> reviews. Keep this file's structure — **Symptoms → First checks → Correlation
> table → Worked case → Expensive rules** — for every high-risk domain your team
> adds under `business/development/review/`.

## When this applies

- Modifying shared schemas, RPC/HTTP payloads, event envelopes, or CLI flags
- Splitting a deployment across runtime and control-plane services
- Deprecating or hiding legacy fields in UI/config while existing records exist

## First checks (in order)

1. **Who actually consumes this symbol or field?** Search every downstream repo
   pinned to its *currently deployed* version, not just tests inside the changed repo.
2. **Does deployment order matter?** Check `business/release/deployment/` for
   whether consumers or DB migrations can lag behind this service across regions.
3. **Trace both write AND read paths.** Before calling a removed config field
   "dead" or "broken deletion", inspect DB persistence, fallback defaults, and
   legacy API versions.
4. **Verify concurrency & overwrite windows.** Check git blame / recent MRs on
   the same shared file to spot concurrent refactors silently clobbering fixes.

## Correlation table

| If the diff shows | And | What it usually means | Review action |
|---|---|---|---|
| New non-null column or required API field | Consumer/control-plane deploys independently | Rollout skew will cause HTTP 500s in lagging regions | **Block (`High`)**: require nullable/defaulted field + deploy-order note *(seen 7× in release drift audit)* |
| Field removed from UI / config form | Storage schema & read path still parse the field | Intentional backward compatibility, **not** broken deletion | **Do not block**: verify read path & confirm intent *(learned from 25 overturned review blocks)* |
| Shared helper signature or default changed | Callers exist across Web, CLI, and async workers | One surface updated while CLI/worker callers silently break | **Block (`High`)**: verify all entrypoints or preserve shim *(seen 5× in surface-gap audit)* |
| Merge conflict resolved in shared module | Another recent MR fixed an edge case in those lines | One branch's fix was silently dropped during resolution | **Block (`High`)**: diff against both parents & restore invariant *(seen 29× in collision audit)* |
| "Missing" validation in handler | Middleware or gateway upstream enforces it | Validation lives at boundary, not missing | Read full request pipeline before reporting `Risk` |

## Worked case: the "harmless" column rename across two repos

- **Surface diff:** Runtime repo added `execution_mode` read in hot request path.
  All unit tests in the runtime repo passed because test fixtures migrated SQLite/DB
  at startup.
- **What cross-repo tracing caught:** Control-plane repo owned the production DB
  migration and shipped on a separate weekly cadence. Deploying runtime first to a
  secondary region caused immediate `HTTP 500` on every request until rolled back.
- **Why static single-repo review misses it:** Unit tests mock or auto-migrate the
  schema locally; only checking `business/release/deployment/` + the control-plane
  migration commit reveals the cross-repo coupling.

## Expensive rules this class taught us

- **Never judge cross-service compatibility from inside one repo's unit tests.**
  Mocks and local test schemas lie about production rollout skew.
- **Never block on "removed from UI" without checking storage and read paths.**
  Hiding a knob from new users while honoring old records is standard compatibility.
- **Pin external dependency checks to the exact lockfile/SHA.** Comparing against
  downstream `main` invents bugs that don't exist in deployed artifacts.
