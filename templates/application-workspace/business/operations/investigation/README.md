<!-- SPDX-License-Identifier: Apache-2.0 -->

# Request Tracing & Log Semantics

- **Primary correlation key:** `{{e.g. client_request_id / traceparent}}`
- **Timestamp & timezone conventions:** `{{e.g. UTC ISO-8601 across all services}}`
- **Known query traps:** `{{e.g. Regional logs require cluster=* filter; retries log intermediate 429s before final 200}}`
