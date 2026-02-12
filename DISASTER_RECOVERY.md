# DISASTER_RECOVERY.md — LabelOS Production Operations

## System Overview

LabelOS is a multi-tenant SaaS platform for music label management.

**Critical Services:**
- MongoDB (primary database)
- Redis (optional, for session cache)
- Stripe (billing - external)

---

## Health Monitoring

### Endpoints

| Endpoint | Purpose | Response |
|----------|---------|----------|
| `GET /api/health` | Full health check | `{status, checks{database, memory, disk}}` |
| `GET /api/health/live` | Kubernetes liveness | `{status: "alive"}` |
| `GET /api/health/ready` | Kubernetes readiness | `{status: "ready"}` or `{status: "not_ready"}` |

### Alert Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| Memory | > 500 MB | > 1 GB |
| Disk Free | < 5 GB | < 1 GB |
| Database Latency | > 100ms | > 500ms |
| Error Rate | > 1% | > 5% |

---

## Backup Strategy

### MongoDB Backup

```bash
# Daily backup (recommended)
mongodump --uri="$MONGO_URL" --out=/backups/$(date +%Y%m%d)

# Point-in-time recovery (requires oplog)
mongodump --oplog --uri="$MONGO_URL" --out=/backups/oplog_$(date +%Y%m%d_%H%M)
```

### Critical Collections (backup priority)

1. `tenants` - Workspace configurations
2. `users` - User accounts
3. `stripe_customers` - Billing relationships
4. `subscriptions` - Subscription state
5. `audit_logs` - Immutable audit trail (legal requirement)

### Restore Procedure

```bash
# Stop application
supervisorctl stop backend

# Restore from backup
mongorestore --uri="$MONGO_URL" --drop /backups/YYYYMMDD

# Verify data integrity
mongo $MONGO_URL --eval "db.tenants.countDocuments()"

# Restart application
supervisorctl start backend
```

---

## Failure Scenarios

### 1. Database Connection Lost

**Symptoms:**
- `/api/health/ready` returns `not_ready`
- All API calls return 500

**Recovery:**
1. Check MongoDB status: `systemctl status mongod`
2. Check connection string in `.env`
3. Verify network connectivity
4. Restart backend: `supervisorctl restart backend`

### 2. Payment Processing Failure

**Symptoms:**
- Stripe webhook errors in logs
- Users cannot complete checkout

**Recovery:**
1. Check Stripe dashboard for outages
2. Verify `STRIPE_API_KEY` is valid
3. Check webhook endpoint is accessible
4. Review `/api/admin/recovery/check` for stale transactions
5. Run transaction recovery: `POST /api/admin/recovery/transactions`

### 3. Memory Exhaustion

**Symptoms:**
- `/api/health` shows `memory > 1GB`
- Slow response times
- OOM kills in logs

**Recovery:**
1. Restart backend: `supervisorctl restart backend`
2. Check for memory leaks in recent deployments
3. Review background task queue
4. Consider horizontal scaling

### 4. Disk Full

**Symptoms:**
- `/api/health` shows `disk_free < 1GB`
- Database write failures

**Recovery:**
1. Clear old logs: `find /var/log -mtime +7 -delete`
2. Run demo cleanup: `POST /api/admin/cleanup/demos`
3. Archive old backups
4. Check for large temp files

---

## Crash Recovery

### On Application Restart

The system automatically:
1. Verifies database connectivity
2. Logs startup event to audit
3. Resumes webhook processing

### Manual Recovery Checklist

```bash
# 1. Check for incomplete operations
curl -X GET /api/admin/recovery/check -H "Authorization: Bearer $TOKEN"

# 2. Recover stale transactions
curl -X POST /api/admin/recovery/transactions -H "Authorization: Bearer $TOKEN"

# 3. Cleanup expired demos
curl -X POST /api/admin/cleanup/demos -H "Authorization: Bearer $TOKEN"

# 4. Check recent errors
curl -X GET /api/admin/errors?limit=50 -H "Authorization: Bearer $TOKEN"
```

---

## Data Integrity

### Tenant Isolation

All data is isolated by `tenant_id`. Cross-tenant data access is prevented by:
1. `TenantMiddleware` - Validates tenant context on every request
2. Query filters - All database queries include `tenant_id`
3. RBAC - Role-based access within tenant

### Audit Trail

All critical actions are logged to `audit_logs` collection:
- Immutable entries (`immutable: true`)
- Hash chain verification
- SOX-compliant retention

### Verification Query

```javascript
// Check tenant isolation
db.artists.aggregate([
  {$group: {_id: "$tenant_id", count: {$sum: 1}}},
  {$match: {_id: null}}  // Should return 0 results
])
```

---

## Rollback Procedures

### Application Rollback

1. Identify last known good version
2. Deploy previous container/build
3. Verify health endpoints
4. Monitor error rates

### Database Rollback

**WARNING: Data loss possible**

1. Stop application
2. Create current state backup
3. Restore from target backup
4. Run data integrity checks
5. Restart application

---

## Contact & Escalation

| Severity | Response Time | Escalation |
|----------|--------------|------------|
| P1 (Critical) | 15 min | On-call engineer |
| P2 (Major) | 1 hour | Team lead |
| P3 (Minor) | 24 hours | Support queue |

---

## Maintenance Windows

- **Preferred:** Sunday 02:00-06:00 UTC
- **Notification:** 48 hours advance
- **Duration:** Maximum 4 hours

### Pre-Maintenance Checklist

- [ ] Create full backup
- [ ] Notify active users
- [ ] Prepare rollback plan
- [ ] Test health endpoints
- [ ] Document expected changes

### Post-Maintenance Checklist

- [ ] Verify health endpoints
- [ ] Check error rates
- [ ] Run smoke tests
- [ ] Monitor for 30 minutes
- [ ] Update status page
