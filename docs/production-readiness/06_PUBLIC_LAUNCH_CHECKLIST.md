# Public Launch Checklist — Final Execution Gate

Legend: `[x]` executed/verified, `[ ]` blocking, `[~]` external deployment.

- [x] 338 route declarations have explicit launch dispositions; no review marker remains.
- [ ] Six-role/two-tenant database-backed API suite executed and passed.
- [x] Legacy billing routers are unmounted; Stripe v2 is canonical.
- [ ] Real-Mongo webhook concurrency tests executed and passed.
- [x] New finance writes use integer minor units; 11 primitive/config tests pass.
- [ ] Legacy money migration dry-run/apply/reconciliation executed on MongoDB.
- [x] Royalty capability truth is ingestion-only with no statement/payout claim.
- [ ] Critical indexes and dirty-data failure tested on MongoDB.
- [x] Private S3/MinIO and ClamAV live tests are defined in the isolated gate.
- [ ] MinIO tenant denial/encryption/deletion test executed and passed.
- [ ] Live ClamAV clean/EICAR/unavailable test executed and passed.
- [ ] `frontend/package-lock.json` committed.
- [ ] `npm ci`, production build, tests, and audit passed.
- [ ] Fresh backend manifest install and complete suite passed.
- [ ] Mongo backup/restore drill executed and passed.
- [~] Stripe test credentials and sandbox integration evidence.
