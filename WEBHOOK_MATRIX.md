# WEBHOOK_MATRIX.md — LabelOS Phase 8 Stripe Webhook Handling

## Webhook Endpoint

```
POST /api/webhook/stripe
Content-Type: application/json
Stripe-Signature: t=...,v1=...
```

---

## Event Processing Flow

```
┌──────────────────┐
│  Stripe Event    │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Verify Signature │──── FAIL ──→ 400 + Security Log
└────────┬─────────┘
         │ OK
         ▼
┌──────────────────┐
│ Check Idempotency│──── EXISTS ──→ 200 (already processed)
│ (event_id unique)│
└────────┬─────────┘
         │ NEW
         ▼
┌──────────────────┐
│ Extract Metadata │
│ (customer, sub)  │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Map to Workspace │──── NOT FOUND ──→ Log + 200
└────────┬─────────┘
         │ FOUND
         ▼
┌──────────────────┐
│ Process Event    │
│ (state + actions)│
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Log to Audit     │
│ (immutable)      │
└────────┬─────────┘
         │
         ▼
┌──────────────────┐
│ Return 200 OK    │
└──────────────────┘
```

---

## Webhook Matrix

| Event Type | Trigger | DB Updates | State Transition | Notifications | Idempotency Key |
|------------|---------|------------|------------------|---------------|-----------------|
| `checkout.session.completed` | User completes checkout | Create subscription, update user | NONE → TRIAL/ACTIVE | Welcome email | `session_id` |
| `customer.created` | New customer | Create stripe_customers record | — | — | `customer_id` |
| `customer.subscription.created` | New subscription | Create subscription record | NONE → TRIAL/ACTIVE | Subscription started | `subscription_id` |
| `customer.subscription.updated` | Plan change, status change | Update subscription cache | Depends on status | Plan changed / Status changed | `event_id` |
| `customer.subscription.deleted` | Subscription ends | Update subscription status | ANY → CANCELLED | Subscription cancelled | `subscription_id` |
| `customer.subscription.trial_will_end` | 3 days before trial end | — | — | Trial ending soon | `event_id` |
| `invoice.created` | New invoice | Create invoice record | — | — | `invoice_id` |
| `invoice.finalized` | Invoice ready | Update invoice record | — | Invoice ready | `invoice_id` |
| `invoice.payment_succeeded` | Payment success | Update invoice, clear flags | PAST_DUE → ACTIVE | Payment received | `invoice_id` |
| `invoice.payment_failed` | Payment failure | Update invoice, set flags | ACTIVE → PAST_DUE | Payment failed | `invoice_id` |
| `invoice.paid` | Invoice paid (any method) | Update invoice status | — | — | `invoice_id` |
| `payment_intent.succeeded` | Payment intent success | Log payment | — | — | `payment_intent_id` |
| `payment_intent.payment_failed` | Payment intent failure | Log failure | — | — | `payment_intent_id` |
| `charge.refunded` | Refund processed | Log refund | — | Refund processed | `charge_id` |

---

## Event Details

### `checkout.session.completed`

**Input:**
```json
{
  "type": "checkout.session.completed",
  "data": {
    "object": {
      "id": "cs_xxx",
      "customer": "cus_xxx",
      "subscription": "sub_xxx",
      "metadata": {
        "user_id": "uuid",
        "workspace_id": "uuid",
        "plan_id": "pro"
      }
    }
  }
}
```

**Actions:**
1. Create/update `stripe_customers` record
2. Create `subscriptions` record
3. Update workspace `subscription_state` → ACTIVE or TRIAL
4. Update workspace limits based on plan
5. Send welcome email
6. Log to audit

---

### `customer.subscription.updated`

**Input:**
```json
{
  "type": "customer.subscription.updated",
  "data": {
    "object": {
      "id": "sub_xxx",
      "customer": "cus_xxx",
      "status": "active|past_due|canceled",
      "plan": { "id": "price_xxx" },
      "current_period_end": 1234567890,
      "cancel_at_period_end": false
    },
    "previous_attributes": {
      "status": "trialing"
    }
  }
}
```

**Actions by status:**

| New Status | From Status | Action |
|------------|-------------|--------|
| `active` | `trialing` | State → ACTIVE, send "Trial converted" |
| `active` | `past_due` | State → ACTIVE, clear grace period, send "Payment received" |
| `past_due` | `active` | State → PAST_DUE, start grace period, send "Payment failed" |
| `canceled` | any | State → CANCELLED, send "Subscription cancelled" |
| `unpaid` | `past_due` | State → SUSPENDED, send "Account suspended" |

---

### `invoice.payment_failed`

**Input:**
```json
{
  "type": "invoice.payment_failed",
  "data": {
    "object": {
      "id": "in_xxx",
      "customer": "cus_xxx",
      "subscription": "sub_xxx",
      "attempt_count": 1,
      "next_payment_attempt": 1234567890
    }
  }
}
```

**Actions:**
1. Update invoice record with failure
2. If `attempt_count == 1`: State → PAST_DUE, start grace period
3. If `attempt_count >= 3`: Consider escalation
4. Send "Payment failed" notification
5. Log to audit

**Dunning Schedule (Stripe default):**
- Day 0: First attempt
- Day 3: Second attempt
- Day 5: Third attempt
- Day 7: Final attempt, then mark as `unpaid`

---

### `invoice.payment_succeeded`

**Input:**
```json
{
  "type": "invoice.payment_succeeded",
  "data": {
    "object": {
      "id": "in_xxx",
      "customer": "cus_xxx",
      "subscription": "sub_xxx",
      "amount_paid": 7900,
      "hosted_invoice_url": "https://...",
      "invoice_pdf": "https://..."
    }
  }
}
```

**Actions:**
1. Update invoice record (status=paid, urls)
2. If workspace was PAST_DUE: State → ACTIVE
3. Clear `payment_failed` flag
4. Clear `grace_period_ends_at`
5. Send "Payment received" notification
6. Log to audit

---

### `customer.subscription.deleted`

**Input:**
```json
{
  "type": "customer.subscription.deleted",
  "data": {
    "object": {
      "id": "sub_xxx",
      "customer": "cus_xxx",
      "status": "canceled"
    }
  }
}
```

**Actions:**
1. Update subscription record (status=canceled)
2. State → CANCELLED
3. Set `data_deletion_at` = now + 30 days
4. Send "Subscription cancelled" notification
5. Log to audit

---

## Idempotency Implementation

```python
async def process_webhook(event: dict) -> bool:
    event_id = event.get("id")
    
    # Check if already processed
    existing = await db.stripe_events.find_one({"stripe_event_id": event_id})
    if existing:
        logger.info(f"Event {event_id} already processed, skipping")
        return True  # Already processed, return success
    
    # Process event
    try:
        await handle_event(event)
        
        # Mark as processed
        await db.stripe_events.insert_one({
            "id": str(uuid.uuid4()),
            "stripe_event_id": event_id,
            "event_type": event["type"],
            "processed": True,
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "payload_hash": hashlib.sha256(json.dumps(event).encode()).hexdigest(),
            "immutable": True
        })
        
        return True
    except Exception as e:
        logger.error(f"Failed to process event {event_id}: {e}")
        return False
```

---

## Replay Endpoint (Admin Only)

```
POST /api/admin/billing/replay-webhook
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "stripe_event_id": "evt_xxx",
  "force": false  // If true, reprocess even if already processed
}
```

**Response:**
```json
{
  "status": "success",
  "event_id": "evt_xxx",
  "actions_taken": ["state_transition:ACTIVE", "notification:sent"],
  "processed_at": "2026-02-12T..."
}
```

---

## Test Scenarios

| Test | Input | Expected Output |
|------|-------|-----------------|
| Happy path: new subscription | checkout.session.completed | State = ACTIVE, subscription created |
| Payment failure | invoice.payment_failed | State = PAST_DUE, grace period started |
| Payment recovery | invoice.payment_succeeded (after failure) | State = ACTIVE, grace cleared |
| Trial expiry | subscription.updated (trial → expired) | State = SUSPENDED |
| Upgrade | subscription.updated (starter → pro) | Limits updated immediately |
| Downgrade | subscription.updated (pro → starter) | Limits updated at period_end |
| Cancellation | subscription.deleted | State = CANCELLED, 30-day retention |
| Duplicate event | Same event_id twice | Second call returns 200, no action |
| Invalid signature | Tampered payload | 400, security log |
| Unknown customer | Event for unknown customer | 200, logged, no action |
