<!-- SPDX-License-Identifier: Apache-2.0 -->

# Service Architecture & Intentional Designs

Record *only* the architectural facts an engineer or review agent needs to avoid
false positives and catch real regressions. Link deep design docs rather than
copying them.

| Topic | Notes for this app |
|---|---|
| Primary users & core flows | `{{e.g. Web UI + CLI submit async jobs to runtime-api}}` |
| Component boundaries & data ownership | `{{e.g. control-plane owns DB migrations; runtime-api owns execution}}` |
| **Intentional designs (do not flag as bugs)** | `{{e.g. Legacy field X is hidden in UI v2 but preserved in storage/reader for v1 CLI compatibility}}` |
| Authoritative architecture docs | `{{links}}` |
