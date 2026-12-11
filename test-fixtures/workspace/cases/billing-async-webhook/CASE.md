---
id: billing-async-webhook
name: Async billing settlement completes on original webhook handle
group: billing
requires:
  - order_id
expected_wait_seconds: 300
---
## Preconditions
`order_id` provided by `order-checkout`.
## Action
Trigger billing settlement and record the accepted `wh_*` handle. Defer
observation until webhook settles instead of holding a worker slot.
## Pass Criteria
Invoice status reaches `settled` on the original handle without duplicate charges.
## Cleanup
None (idempotent test invoice).
