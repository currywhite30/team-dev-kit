<!-- SPDX-License-Identifier: Apache-2.0 -->

# Fixture POLICY.md

- Tier-1 `FAILED (target)` holds release; `UNVERIFIED (prerequisite)` surfaces as
  an explicit coverage gap.
- Never flag intentional backward-compatibility storage paths as broken deletion.
- Always reconcile original handles after a timeout before retrying.
