# RBAC and Tenant Isolation — Final Execution Gate

## Role matrix

| Role | Scope | Core read | Core write | Finance | Platform webhook administration |
|---|---|---:|---:|---:|---:|
| viewer | own tenant | Yes | No | No | No |
| user | own tenant | Yes | Yes | No | No |
| admin / LABEL_ADMIN | own tenant | Yes | Yes | Read/write | No |
| super_admin / SYSTEM_ADMIN | platform duty | Yes | Yes | Yes | Yes |

## 338-route adjudication

`ROUTE_INVENTORY.csv` contains 338 declarations and one header. Every row now has an explicit `launch_disposition`: `public by design`, `authenticated`, `tenant scoped`, `owner scoped`, `platform-admin only`, `integration/webhook`, or `deprecated/unmounted`. Authentication, role, tenant, and ownership dispositions are populated for every row. Regeneration asserts that no `REVIEW`, `NONE`, unknown, or ambiguous value exists.

This static adjudication is complete, but it is not runtime authorization proof. The generated evidence identifies global middleware, handler dependencies, resource filters, platform exceptions, and unmounted legacy modules.

## Runtime proof

`test_launch_gate_integration.py` defines real-Mongo two-tenant denial checks for artists, projects, memberships, documents, private-file metadata, subscriptions, Stripe events, finance, royalty events, releases, and tracks. It also exercises private object cross-tenant access. The test is included in `ops/launch-gate/run.sh`.

**Result: NOT EXECUTED.** Docker is unavailable and Python dependencies cannot be installed through the registry proxy. Therefore the six-role/two-tenant API requirement is not proven, and launch remains blocked.
