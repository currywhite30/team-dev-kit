<!-- SPDX-License-Identifier: Apache-2.0 -->

# Acceptance Conventions

1. **Verify the user outcome first**, then explain via traces/logs (`AGENTS.md` Rule 7).
2. **Pin target metadata** before execution: site/region, environment, commit/version, and test identity.
3. **Separate verdicts cleanly:**
   - `PASSED`: observed outcome satisfies all criteria with direct evidence.
   - `FAILED (target)`: preconditions met; direct evidence proves subject violated criterion.
   - `UNVERIFIED (prerequisite | execution | evidence)`: missing permissions, test data gaps, or interrupted execution — never classify as a product defect.
4. **Cleanup:** Clean only objects created by this run; shared fixtures clean up only after all dependent consumers complete (`cleanup_for`).
