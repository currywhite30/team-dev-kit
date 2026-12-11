---
id: order-checkout
name: Checkout creates order and emits order_id
group: checkout
provides:
  - order_id
resources:
  - db:orders
start_early: true
---
## Preconditions
Valid customer cart in staging.
## Action
Submit checkout request via Web or API.
## Pass Criteria
HTTP 201/202 returns a persisted `order_id` readable from `GET /v2/orders/{id}`.
## Cleanup
Retain read-only order ID for downstream billing check.
