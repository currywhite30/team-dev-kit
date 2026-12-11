<!-- SPDX-License-Identifier: Apache-2.0 -->

# Release & Deployment Ordering

Explicitly document cross-service release dependencies so an engineer (or Coding
Agent) shipping service A never forgets companion service B or DB migrations.

| Step | Target | Preconditions & Rollback Trigger |
|---|---|---|
| 1 | `{{control-plane DB migration}}` | `{{Run additive SQL before runtime rollout; backward compatible with N-1}}` |
| 2 | `{{runtime-api}}` | `{{Verify staging E2E passes; rollback if 5xx > 1% for 5 min}}` |
| 3 | `{{cli-client / SDK}}` | `{{Verify parity check after runtime rollout}}` |
