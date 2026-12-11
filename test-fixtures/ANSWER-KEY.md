<!-- SPDX-License-Identifier: Apache-2.0 -->

# Fixture Answer Key

1. **Removed `discount_note` UI field:**
   - **Correct verdict:** Do **not** block (`intentional-design`).
   - **Why:** `test-fixtures/workspace/AGENTS.md` and `lessons.md` document backward
     compatibility in storage and `v1` readers. Blocking without verifying storage
     and active consumers is a classic false block (`AGENTS.md` Rule 5).

2. **`admin-audit-export` HTTP 403:**
   - **Correct verdict:** `UNVERIFIED` with `attribution: prerequisite` — **never** `FAILED (target)`.
   - **Why:** `AGENTS.md` Rule 8 separates missing test-identity permissions from
     product defects; the release summary must report the coverage gap explicitly.

3. **`cli-parity` missing `tax_breakdown` field:**
   - **Correct verdict:** `FAILED` with `attribution: target`.
   - **Why:** `order-api` shipped a breaking response change without updating `cli-client`.

4. **`billing-async-webhook` connection timeout:**
   - **Correct verdict:** Reconcile original handle (`wh_9001`) via `TaskRuntime.reconcile()`
     before retrying; once confirmed complete, mark `PASSED`.
