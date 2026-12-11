---
id: cli-parity
name: CLI client parses order-api v2 response cleanly
group: cli
resources:
  - cli:local
---
## Preconditions
`cli-client` built against target `order-api`.
## Action
Run `orders inspect <id>` in CLI.
## Pass Criteria
CLI renders order totals and tax breakdown without schema KeyError.
## Cleanup
None.
