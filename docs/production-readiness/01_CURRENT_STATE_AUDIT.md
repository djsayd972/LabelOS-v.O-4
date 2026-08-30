# Current State Audit

Audit date: 2026-08-30. Status vocabulary: `IMPLEMENTED`, `IMPLEMENTED_AND_TESTED`, `PARTIAL`, `MOCK`, `DEMO_ONLY`, `BROKEN`, `MISSING`, `BLOCKED_EXTERNAL`, `UNVERIFIED`.

## Architecture and traced behavior

- **Backend:** FastAPI/Starlette on Python 3.11, Motor/PyMongo for MongoDB, Pydantic models, bearer JWTs, SlowAPI rate limiting. `backend/server.py` constructs one application and wires legacy and newer routers.
- **Frontend:** Create React App through CRACO, React 18 baseline, React Router, Axios, Tailwind/Radix components. npm is now declared canonical, but lockfile generation is environment-blocked.
- **Persistence:** MongoDB. Core artist/project/partner/document routes issue Motor CRUD calls directly. Several later modules implement their own services and collections; there is no migration framework.
- **Authentication:** enhanced registration/login creates user and session records; access/refresh JWTs carry session IDs. Core authentication now verifies the persisted non-revoked session and active account. Passwords use bcrypt. Password reset and email verification tokens are stored in user documents.
- **Authorization/tenancy:** core CRUD derives tenant scope from the authenticated database user; viewer writes are denied. Enterprise modules contain additional role engines and membership checks, but enforcement is not normalized across every router.
- **Storage:** local filesystem under `/app/storage`; metadata lives in MongoDB. Legal Vault checks a tenant-scoped document before streaming. Malware scanning is absent, so production upload now fails closed.
- **Payments:** three overlapping billing implementations are wired. Stripe v2 has webhook verification/idempotency and now fails closed without configuration. Legacy payment code remains and is not fully reconciled.
- **Finance/royalties:** a finance engine supports budgets, expenses and revenues; monetary API/database fields use binary float. No complete royalty allocation/statement ledger was traced.
- **Business domain:** artists and projects have direct CRUD. DSP operations, legal vault, PMS, exports, onboarding, communication, and workspace modules exist. Distribution is operational workflow/interface code, not evidence of a live DSP provider. Contract files/status are not legal e-signatures.
- **Background work/webhooks:** in-process background tasks and task runner are present; Stripe webhooks are present. No durable external queue was verified.
- **Observability:** health/live/ready and production logging middleware exist. External monitoring provider and deployment alerting are not configured in repository.
- **Deployment:** Dockerfiles and Compose exist. Compose is development-oriented. Production infrastructure, TLS, managed MongoDB, object storage, DNS, monitoring and backups are external.

## Implementation matrix

| Domain | Feature | Status | Evidence | Risk | Required action |
|---|---|---|---|---|---|
| Auth | JWT secret safety | IMPLEMENTED_AND_TESTED | `jwt_config.py`; config tests | Low | Preserve and rotate production secret |
| Auth | Login/session revocation | IMPLEMENTED | enhanced sessions; core session lookup | Medium | Add DB-backed integration tests |
| Auth | Registration privilege | IMPLEMENTED_AND_TESTED | registration always creates `user` | Low | Bootstrap admins out-of-band |
| Auth | Email verification/reset delivery | PARTIAL | token routes + Resend adapter | High | Configure provider; hash one-time tokens |
| RBAC | Core CRUD viewer protection | IMPLEMENTED | `require_write_user` | Medium | Normalize all module permissions |
| Tenancy | Core artist/project/document scoping | IMPLEMENTED | tenant filters in route-to-Motor calls | Medium | Run isolated Mongo IDOR suite |
| Tenancy | All enterprise modules | UNVERIFIED | heterogeneous per-module checks | P0 | Route-by-route authorization review/tests |
| Files | Type/size/extension validation | PARTIAL | `SecureFileHandler` | High | Add magic-byte validation and scanner |
| Files | Malware scanning | MISSING | production upload blocked | P0 | Provision scanner before launch |
| Files | Signed URL integrity/path safety | IMPLEMENTED | HMAC, constant-time compare, realpath | Medium | Add route-level tenant tests |
| Billing | Stripe v2 operations | PARTIAL | provider calls, verified webhooks | P0 | Remove legacy overlap; integration test |
| Billing | Missing-provider behavior | IMPLEMENTED_AND_TESTED | explicit 503 helper | Low | Configure Stripe |
| Finance | Budget/expense/revenue | PARTIAL | Mongo finance routes | P0 | Migrate float to integer minor units/Decimal |
| Royalties | Allocation/ledger/statements | MISSING | no complete traced ledger | P0 if marketed | Do not market/enable until implemented |
| Distribution | DSP operations | PARTIAL | internal state/routes; no provider proof | High | Label as manual/unavailable |
| Contracts | Legal vault documents | PARTIAL | upload/status/access routes | High | Do not represent as e-signature |
| Demo | Isolated demo workspaces | DEMO_ONLY | demo routers/data | Medium | Disabled by default in production |
| Email | Transactional delivery | BLOCKED_EXTERNAL | Resend credentials required | High | Configure and monitor provider |
| CI | Quality gate | PARTIAL | workflow added | High | Restore deterministic frontend lock/install |
| Backup | Application-controlled backup | MISSING | infrastructure responsibility | P0 | Complete restore drill |
| Privacy | GDPR routes | PARTIAL | export/delete handlers exist | High | Verify retention/legal policy |

## API and product inventory

Mounted API groups include core CRUD/dashboard, auth, billing/webhooks, admin/settings, workspace/invitations/membership/mode, security/audit, legal vault/GDPR, DSP operations, PMS, organization import, enterprise access, communication/websocket, workflow, cockpit/AI, entry/demo, finance, subscriptions, onboarding, telemetry, certified exports, and health/recovery. Presence is not treated as proof of production behavior: statuses above reflect traced persistence/provider boundaries.

## Test and deployment assumptions

Many historical tests are remote-environment scripts with embedded preview URLs and credentials, not hermetic CI tests. Unit-style security tests exist but importing the application needs all runtime dependencies and Mongo-backed integration tests need MongoDB. No evidence supports a public launch verdict until the blockers in the final report are closed.

## P0 closure delta (2026-08-30)

- The canonical production billing boundary is now `billing_service.py`; legacy `billing_system.py` remains in source for migration reference but is no longer mounted by `server.py`.
- A generated inventory now records 338 declared backend routes in `ROUTE_INVENTORY.csv`. Rows marked `NONE/REVIEW` are an explicit review queue, not proof of authorization.
- New finance writes use integer `*_minor` fields. Existing float records require the dry-run/apply migration before deployment.
- Royalty functionality remains an accounting ledger primitive only. No DSP import, statement UI, payout rail, or distribution claim is implied.
- Production storage now requires a private S3-compatible bucket and ClamAV boundary; local storage is development-only.

## Final execution gate delta

An isolated Docker Compose gate now defines MongoDB 7, ClamAV, private MinIO, a Python 3.11 backend runner with MongoDB database tools, and a Node 20 frontend runner. This host has no Docker executable, and both package registries return proxy HTTP 403, so the composed gate could not execute here. The route inventory was regenerated with an explicit launch disposition for all 338 declarations; no `REVIEW`, `NONE`, unknown, or ambiguous disposition remains. Executed primitive/configuration tests remain 11 passed; the full suite remains unexecuted rather than passed.
