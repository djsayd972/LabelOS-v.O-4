# BILLING_SPEC.md — LabelOS Phase 8 Billing Contract

## Philosophy

**SINGLE SOURCE OF TRUTH: STRIPE**

```
┌─────────────────────────────────────────────────────────┐
│                      STRIPE                              │
│  (subscriptions, invoices, customers, payment methods)  │
└─────────────────────────┬───────────────────────────────┘
                          │ webhooks
                          ▼
┌─────────────────────────────────────────────────────────┐
│                   LABELOS BACKEND                        │
│     (state machine, limits enforcement, audit log)      │
└─────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────┐
│                    MONGODB (CACHE)                       │
│    (subscription_status, limits, last_event_id, hash)   │
└─────────────────────────────────────────────────────────┘
```

**INVARIANTS:**
1. Our DB NEVER decides billing state — Stripe events do
2. Every state change MUST have a corresponding Stripe event
3. All webhook events are idempotent (event_id is unique key)
4. Internal workspaces (`is_internal=true`) bypass ALL billing
5. Demo workspaces have NO billing whatsoever

---

## Data Model

### `stripe_customers` collection
```javascript
{
  "id": "uuid",
  "user_id": "uuid",                    // LabelOS user
  "workspace_id": "uuid",               // LabelOS workspace/tenant
  "stripe_customer_id": "cus_xxx",      // Stripe customer ID
  "email": "user@example.com",
  "name": "Company Name",
  "created_at": "ISO8601",
  "updated_at": "ISO8601"
}
```

### `subscriptions` collection (cache of Stripe)
```javascript
{
  "id": "uuid",
  "workspace_id": "uuid",
  "stripe_subscription_id": "sub_xxx",  // Stripe subscription ID
  "stripe_customer_id": "cus_xxx",
  "status": "active|trialing|past_due|canceled|unpaid|paused",
  "plan_id": "starter|pro|enterprise",
  "current_period_start": "ISO8601",
  "current_period_end": "ISO8601",
  "cancel_at_period_end": false,
  "canceled_at": null,
  "trial_end": "ISO8601|null",
  "last_stripe_event_id": "evt_xxx",    // Idempotency
  "created_at": "ISO8601",
  "updated_at": "ISO8601"
}
```

### `stripe_events` collection (audit log)
```javascript
{
  "id": "uuid",
  "stripe_event_id": "evt_xxx",         // UNIQUE - idempotency key
  "event_type": "invoice.payment_failed",
  "workspace_id": "uuid|null",
  "stripe_customer_id": "cus_xxx|null",
  "payload_hash": "sha256",             // Integrity verification
  "processed": true,
  "processed_at": "ISO8601",
  "actions_taken": ["state_transition:PAST_DUE", "notification:sent"],
  "created_at": "ISO8601",
  "immutable": true                     // Cannot be modified
}
```

### `invoices` collection (cache of Stripe invoices)
```javascript
{
  "id": "uuid",
  "workspace_id": "uuid",
  "stripe_invoice_id": "in_xxx",
  "stripe_customer_id": "cus_xxx",
  "number": "INV-0001",
  "status": "draft|open|paid|uncollectible|void",
  "amount_due": 7900,                   // cents
  "amount_paid": 7900,
  "currency": "eur",
  "period_start": "ISO8601",
  "period_end": "ISO8601",
  "hosted_invoice_url": "https://...",  // Stripe-hosted page
  "invoice_pdf": "https://...",         // Direct PDF download
  "paid_at": "ISO8601|null",
  "created_at": "ISO8601",
  "updated_at": "ISO8601"
}
```

---

## Plan Definitions

| Plan | Price (EUR) | Period | max_users | max_artists | max_projects | api_access | export | support |
|------|-------------|--------|-----------|-------------|--------------|------------|--------|---------|
| trial | 0 | 14 days | 3 | 5 | 10 | ❌ | ❌ | email |
| starter | 29/mo | monthly | 5 | 25 | 50 | ❌ | ✅ | email |
| pro | 79/mo | monthly | 20 | 100 | 200 | ✅ | ✅ | priority |
| enterprise | 790/yr | annual | unlimited | unlimited | unlimited | ✅ | ✅ | dedicated |

### Stripe Price IDs (to be configured)
```
STRIPE_PRICE_STARTER = price_starter_monthly
STRIPE_PRICE_PRO = price_pro_monthly
STRIPE_PRICE_ENTERPRISE = price_enterprise_annual
```

---

## State Transitions (Billing → State Machine)

| Stripe Event | From State | To State | Action |
|--------------|------------|----------|--------|
| `customer.subscription.created` | NONE | TRIAL or ACTIVE | Create subscription record |
| `customer.subscription.updated` (status=active) | TRIAL/PAST_DUE | ACTIVE | Clear grace period |
| `customer.subscription.updated` (status=past_due) | ACTIVE | PAST_DUE | Start grace period (7 days) |
| `customer.subscription.deleted` | ANY | CANCELLED | Set data_deletion_at |
| `invoice.payment_succeeded` | PAST_DUE | ACTIVE | Clear payment_failed flag |
| `invoice.payment_failed` | ACTIVE | PAST_DUE | Start dunning sequence |
| `checkout.session.completed` | NONE | ACTIVE/TRIAL | Provision workspace |

---

## Grace Period Rules

```
Day 0: Payment fails
       → State: PAST_DUE
       → Permissions: write=true, invite=false
       → Action: Send email "Payment failed"

Day 3: Grace period reminder
       → Action: Send email "3 days remaining"

Day 7: Grace period expired
       → State: SUSPENDED
       → Permissions: write=false, read=true, export=true
       → Action: Send email "Account suspended"

Day 30: Data deletion warning
        → Action: Send email "Data will be deleted in 7 days"

Day 37: Data deletion
        → State: DELETED (soft delete)
        → Action: Archive data, remove workspace access
```

---

## Proration Rules

### Upgrades
- **Timing**: Immediate
- **Billing**: Prorated (Stripe `proration_behavior: create_prorations`)
- **Limits**: Updated immediately
- **Example**: Starter → Pro mid-month = charged difference immediately

### Downgrades
- **Timing**: End of current period (default)
- **Billing**: No refund, new price starts next period
- **Limits**: Remain at higher tier until period end
- **Example**: Pro → Starter = stays Pro until period_end

### Cancellation
- **End of period** (default): `cancel_at_period_end: true`
  - Access continues until `current_period_end`
  - No refund
- **Immediate**: `cancel_at_period_end: false` + immediate cancel
  - Access revoked immediately
  - Prorated refund possible (configurable)

---

## Limits Enforcement

### Enforcement Points
1. **User invite**: Check `current_users < max_users`
2. **Artist create**: Check `current_artists < max_artists`
3. **Project create**: Check `current_projects < max_projects`
4. **API call**: Check `api_access == true`
5. **Export action**: Check `export == true`

### Enforcement Response
```javascript
{
  "allowed": false,
  "reason": "limit_exceeded",
  "resource": "users",
  "current": 5,
  "limit": 5,
  "upgrade_path": "/pricing"
}
```

---

## API Contracts

### GET /api/billing/subscription
Returns current subscription state from Stripe (with DB cache).

### GET /api/billing/invoices
Returns list of invoices from Stripe.

### POST /api/billing/portal
Creates Stripe Customer Portal session for self-service billing management.

### POST /api/billing/upgrade
Initiates plan upgrade with proration.

### POST /api/billing/downgrade
Schedules plan downgrade at period end.

### POST /api/billing/cancel
Initiates subscription cancellation.

### POST /api/billing/reactivate
Reactivates cancelled subscription (within grace period).

### POST /api/webhook/stripe
Receives and processes Stripe webhook events.

---

## Security Constraints

1. **Authentication**: All billing endpoints require valid JWT
2. **Authorization**: Only workspace admins can manage billing
3. **Webhook verification**: All webhooks verified via Stripe signature
4. **Idempotency**: Event ID checked before processing
5. **Audit trail**: All billing actions logged to immutable audit log
6. **Internal bypass**: `is_internal=true` workspaces skip ALL billing checks

---

## Error Handling

| Scenario | Response | Action |
|----------|----------|--------|
| Stripe API error | 503 | Retry with exponential backoff |
| Invalid webhook signature | 400 | Log security event, reject |
| Duplicate event ID | 200 | Return success (already processed) |
| Customer not found | 404 | Create customer on next action |
| Subscription not found | 404 | Sync from Stripe |

---

## Monitoring & Alerts

| Metric | Threshold | Alert |
|--------|-----------|-------|
| Webhook processing time | > 5s | Warning |
| Failed webhook rate | > 5% | Critical |
| Payment failure rate | > 10% | Warning |
| Subscription churn | > 5%/month | Business alert |
