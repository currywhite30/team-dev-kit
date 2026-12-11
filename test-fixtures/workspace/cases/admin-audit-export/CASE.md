---
id: admin-audit-export
name: Admin audit log export downloads CSV
group: admin
resources:
  - role:admin
---
## Preconditions
Test account requires `audit:export` scope.
## Action
Request audit log export for the past 24h.
## Pass Criteria
CSV exported with matching event count; missing `audit:export` reports `UNVERIFIED (prerequisite)`.
## Cleanup
Delete temporary export file.
