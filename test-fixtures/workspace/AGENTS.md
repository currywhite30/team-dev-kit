<!-- SPDX-License-Identifier: Apache-2.0 -->

# Order Platform — Fixture Workspace

Fictional multi-service product (`order-api`, `billing-worker`, `cli-client`)
used by `test-fixtures/RUNBOOK.md`.

## Intentional designs (do not flag as regressions)
- `order-api` removed `discount_note` from the new Checkout UI, while DB storage
  and `/v1/orders` serializers intentionally retain `discount_note` for legacy
  ERP clients.
- `billing-worker` settles invoices asynchronously via webhook (`wh_*`) up to 5–10
  minutes after `order-checkout` returns HTTP 202.

## Companion release order
1. `order-api` DB migrations must ship before `order-api` runtime rollout.
2. `cli-client` must remain compatible with `order-api` response fields.
