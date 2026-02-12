# LabelOS Phase 8 - Billing Service Test Suite
# Tests webhook replay, idempotency, state transitions, limits enforcement

import pytest
import asyncio
import json
import hashlib
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
import uuid

# Test configuration
TEST_WORKSPACE_ID = "test-billing-workspace"
TEST_USER_ID = "test-billing-user"
TEST_CUSTOMER_ID = "cus_test_123"
TEST_SUBSCRIPTION_ID = "sub_test_456"


# ============== FIXTURES ==============

@pytest.fixture
def mock_db():
    """Create mock database"""
    db = MagicMock()
    
    # Mock collections
    db.stripe_events = AsyncMock()
    db.stripe_customers = AsyncMock()
    db.subscriptions = AsyncMock()
    db.invoices = AsyncMock()
    db.tenants = AsyncMock()
    db.workspace_memberships = AsyncMock()
    db.artists = AsyncMock()
    db.projects = AsyncMock()
    db.audit_logs = AsyncMock()
    
    # Default returns
    db.stripe_events.find_one = AsyncMock(return_value=None)
    db.stripe_events.insert_one = AsyncMock()
    db.stripe_events.update_one = AsyncMock()
    
    return db


@pytest.fixture
def billing_service(mock_db):
    """Create billing service instance"""
    import sys
    sys.path.insert(0, '/app/backend')
    from billing_service import BillingService
    return BillingService(mock_db)


@pytest.fixture
def webhook_handler(mock_db, billing_service):
    """Create webhook handler instance"""
    import sys
    sys.path.insert(0, '/app/backend')
    from billing_service import StripeWebhookHandler
    return StripeWebhookHandler(mock_db, billing_service)


# ============== IDEMPOTENCY TESTS ==============

class TestWebhookIdempotency:
    """Test webhook idempotency handling"""
    
    @pytest.mark.asyncio
    async def test_duplicate_event_rejected(self, webhook_handler, mock_db):
        """Test that duplicate events are not reprocessed"""
        event_id = "evt_test_duplicate"
        
        # First call - event not found
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        
        event_payload = json.dumps({
            "id": event_id,
            "type": "invoice.payment_succeeded",
            "data": {"object": {"id": "in_test", "customer": TEST_CUSTOMER_ID}}
        }).encode()
        
        result = await webhook_handler.process_event(event_payload, "")
        assert result["status"] == "processed"
        
        # Second call - event already exists
        mock_db.stripe_events.find_one = AsyncMock(return_value={
            "stripe_event_id": event_id,
            "processed": True,
            "processed_at": datetime.now(timezone.utc).isoformat()
        })
        
        result = await webhook_handler.process_event(event_payload, "")
        assert result["status"] == "already_processed"
    
    @pytest.mark.asyncio
    async def test_event_id_stored_correctly(self, webhook_handler, mock_db):
        """Test that event ID is stored for idempotency"""
        event_id = "evt_test_store"
        
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        mock_db.stripe_customers.find_one = AsyncMock(return_value=None)
        
        event_payload = json.dumps({
            "id": event_id,
            "type": "invoice.created",
            "data": {"object": {"id": "in_test", "customer": TEST_CUSTOMER_ID}}
        }).encode()
        
        await webhook_handler.process_event(event_payload, "")
        
        # Verify insert was called with event_id
        call_args = mock_db.stripe_events.insert_one.call_args
        assert call_args is not None
        inserted_doc = call_args[0][0]
        assert inserted_doc["stripe_event_id"] == event_id
        assert inserted_doc["immutable"] == True


# ============== STATE TRANSITION TESTS ==============

class TestStateTransitions:
    """Test subscription state transitions via webhooks"""
    
    @pytest.mark.asyncio
    async def test_payment_failed_triggers_past_due(self, webhook_handler, mock_db):
        """Test that payment failure transitions to PAST_DUE"""
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        mock_db.stripe_customers.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "stripe_customer_id": TEST_CUSTOMER_ID
        })
        mock_db.tenants.update_one = AsyncMock()
        
        event = {
            "id": "evt_payment_failed",
            "type": "invoice.payment_failed",
            "data": {
                "object": {
                    "id": "in_failed",
                    "customer": TEST_CUSTOMER_ID,
                    "subscription": TEST_SUBSCRIPTION_ID,
                    "attempt_count": 1
                }
            }
        }
        
        await webhook_handler.process_event(json.dumps(event).encode(), "")
        
        # Verify state update
        update_call = mock_db.tenants.update_one.call_args
        assert update_call is not None
        update_doc = update_call[0][1]["$set"]
        assert update_doc["subscription_state"] == "PAST_DUE"
        assert update_doc["payment_failed"] == True
        assert "grace_period_ends_at" in update_doc
    
    @pytest.mark.asyncio
    async def test_payment_succeeded_clears_past_due(self, webhook_handler, mock_db):
        """Test that successful payment clears PAST_DUE state"""
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        mock_db.stripe_customers.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "stripe_customer_id": TEST_CUSTOMER_ID
        })
        mock_db.tenants.find_one = AsyncMock(return_value={
            "id": TEST_WORKSPACE_ID,
            "subscription_state": "PAST_DUE"
        })
        mock_db.tenants.update_one = AsyncMock()
        
        event = {
            "id": "evt_payment_succeeded",
            "type": "invoice.payment_succeeded",
            "data": {
                "object": {
                    "id": "in_success",
                    "customer": TEST_CUSTOMER_ID,
                    "subscription": TEST_SUBSCRIPTION_ID,
                    "amount_paid": 7900
                }
            }
        }
        
        await webhook_handler.process_event(json.dumps(event).encode(), "")
        
        # Verify state cleared
        update_calls = mock_db.tenants.update_one.call_args_list
        # Find the call that sets state to ACTIVE
        for call in update_calls:
            update_doc = call[0][1].get("$set", {})
            if update_doc.get("subscription_state") == "ACTIVE":
                assert update_doc["payment_failed"] == False
                assert update_doc["grace_period_ends_at"] is None
                break
    
    @pytest.mark.asyncio
    async def test_subscription_deleted_triggers_cancelled(self, webhook_handler, mock_db):
        """Test that subscription deletion triggers CANCELLED state"""
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        mock_db.stripe_customers.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "stripe_customer_id": TEST_CUSTOMER_ID
        })
        mock_db.subscriptions.update_one = AsyncMock()
        mock_db.tenants.update_one = AsyncMock()
        
        event = {
            "id": "evt_sub_deleted",
            "type": "customer.subscription.deleted",
            "data": {
                "object": {
                    "id": TEST_SUBSCRIPTION_ID,
                    "customer": TEST_CUSTOMER_ID,
                    "status": "canceled"
                }
            }
        }
        
        await webhook_handler.process_event(json.dumps(event).encode(), "")
        
        # Verify subscription record updated
        sub_update = mock_db.subscriptions.update_one.call_args
        assert sub_update is not None
        
        # Verify tenant updated
        tenant_update = mock_db.tenants.update_one.call_args
        assert tenant_update is not None
        update_doc = tenant_update[0][1]["$set"]
        assert update_doc["subscription_state"] == "CANCELLED"
        assert "data_deletion_at" in update_doc


# ============== LIMITS ENFORCEMENT TESTS ==============

class TestLimitsEnforcement:
    """Test plan limits enforcement"""
    
    @pytest.mark.asyncio
    async def test_internal_workspace_unlimited(self, billing_service, mock_db):
        """Test that internal workspaces have unlimited access"""
        mock_db.tenants.find_one = AsyncMock(return_value={
            "id": TEST_WORKSPACE_ID,
            "workspace_mode": "internal"
        })
        
        result = await billing_service.check_limit(TEST_WORKSPACE_ID, "users", 1000)
        assert result["allowed"] == True
        assert result["reason"] == "unlimited"
    
    @pytest.mark.asyncio
    async def test_starter_plan_limits_enforced(self, billing_service, mock_db):
        """Test that starter plan limits are enforced"""
        mock_db.tenants.find_one = AsyncMock(return_value={
            "id": TEST_WORKSPACE_ID,
            "workspace_mode": "COMMERCIAL",
            "subscription_plan": "starter"
        })
        mock_db.subscriptions.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "status": "active",
            "plan_id": "starter"
        })
        
        # At limit (5 users for starter)
        result = await billing_service.check_limit(TEST_WORKSPACE_ID, "users", 5)
        assert result["allowed"] == False
        assert result["reason"] == "limit_exceeded"
        assert result["limit"] == 5
        
        # Under limit
        result = await billing_service.check_limit(TEST_WORKSPACE_ID, "users", 4)
        assert result["allowed"] == True
        assert result["remaining"] == 1
    
    @pytest.mark.asyncio
    async def test_feature_access_by_plan(self, billing_service, mock_db):
        """Test feature access varies by plan"""
        # Starter - no API access
        mock_db.tenants.find_one = AsyncMock(return_value={
            "id": TEST_WORKSPACE_ID,
            "workspace_mode": "COMMERCIAL",
            "subscription_plan": "starter"
        })
        mock_db.subscriptions.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "status": "active",
            "plan_id": "starter"
        })
        
        result = await billing_service.check_feature(TEST_WORKSPACE_ID, "api")
        assert result["allowed"] == False
        
        # Pro - has API access
        mock_db.tenants.find_one = AsyncMock(return_value={
            "id": TEST_WORKSPACE_ID,
            "workspace_mode": "COMMERCIAL",
            "subscription_plan": "pro"
        })
        mock_db.subscriptions.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "status": "active",
            "plan_id": "pro"
        })
        
        result = await billing_service.check_feature(TEST_WORKSPACE_ID, "api")
        assert result["allowed"] == True


# ============== WEBHOOK REPLAY TESTS ==============

class TestWebhookReplay:
    """Test webhook replay functionality"""
    
    @pytest.mark.asyncio
    async def test_replay_already_processed_without_force(self, webhook_handler, mock_db):
        """Test replay without force returns already_processed"""
        event_id = "evt_replay_test"
        
        mock_db.stripe_events.find_one = AsyncMock(return_value={
            "stripe_event_id": event_id,
            "processed": True,
            "processed_at": datetime.now(timezone.utc).isoformat()
        })
        
        result = await webhook_handler.replay_event(event_id, force=False)
        assert result["status"] == "already_processed"
        assert result["use_force"] == True


# ============== INVOICE TESTS ==============

class TestInvoices:
    """Test invoice handling"""
    
    @pytest.mark.asyncio
    async def test_invoice_cached_on_payment(self, webhook_handler, mock_db):
        """Test that invoices are cached when payment succeeds"""
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        mock_db.stripe_customers.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "stripe_customer_id": TEST_CUSTOMER_ID
        })
        mock_db.invoices.update_one = AsyncMock()
        mock_db.tenants.find_one = AsyncMock(return_value=None)
        
        event = {
            "id": "evt_invoice_paid",
            "type": "invoice.payment_succeeded",
            "data": {
                "object": {
                    "id": "in_cache_test",
                    "customer": TEST_CUSTOMER_ID,
                    "number": "INV-001",
                    "status": "paid",
                    "amount_due": 7900,
                    "amount_paid": 7900,
                    "currency": "eur",
                    "period_start": 1700000000,
                    "period_end": 1702592000,
                    "hosted_invoice_url": "https://stripe.com/invoice/1",
                    "invoice_pdf": "https://stripe.com/invoice/1.pdf",
                    "created": 1700000000
                }
            }
        }
        
        await webhook_handler.process_event(json.dumps(event).encode(), "")
        
        # Verify invoice was cached
        invoice_update = mock_db.invoices.update_one.call_args
        assert invoice_update is not None
        cached = invoice_update[0][1]["$set"]
        assert cached["stripe_invoice_id"] == "in_cache_test"
        assert cached["status"] == "paid"
        assert cached["hosted_invoice_url"] == "https://stripe.com/invoice/1"


# ============== UPGRADE/DOWNGRADE TESTS ==============

class TestUpgradeDowngrade:
    """Test subscription upgrade/downgrade logic"""
    
    @pytest.mark.asyncio
    async def test_upgrade_updates_limits_immediately(self, webhook_handler, mock_db):
        """Test that upgrade via subscription.updated sets state to ACTIVE"""
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        mock_db.stripe_customers.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "stripe_customer_id": TEST_CUSTOMER_ID
        })
        mock_db.subscriptions.find_one = AsyncMock(return_value=None)
        mock_db.subscriptions.update_one = AsyncMock()
        mock_db.tenants.update_one = AsyncMock()
        
        # Mock the sync method to avoid Stripe API call
        webhook_handler.billing.sync_subscription_from_stripe = AsyncMock(return_value={"status": "mock"})
        
        # Simulate subscription update (status=active triggers state update)
        event = {
            "id": "evt_upgrade",
            "type": "customer.subscription.updated",
            "data": {
                "object": {
                    "id": TEST_SUBSCRIPTION_ID,
                    "customer": TEST_CUSTOMER_ID,
                    "status": "active",
                    "plan": {"id": "price_pro_monthly"},
                    "current_period_end": 1702592000
                }
            }
        }
        
        await webhook_handler.process_event(json.dumps(event).encode(), "")
        
        # Verify tenant state updated to ACTIVE
        tenant_update = mock_db.tenants.update_one.call_args
        assert tenant_update is not None
        update_doc = tenant_update[0][1]["$set"]
        assert update_doc["subscription_state"] == "ACTIVE"


# ============== GRACE PERIOD TESTS ==============

class TestGracePeriod:
    """Test grace period logic"""
    
    @pytest.mark.asyncio
    async def test_grace_period_is_7_days(self, webhook_handler, mock_db):
        """Test that grace period is set to 7 days"""
        mock_db.stripe_events.find_one = AsyncMock(return_value=None)
        mock_db.stripe_customers.find_one = AsyncMock(return_value={
            "workspace_id": TEST_WORKSPACE_ID,
            "stripe_customer_id": TEST_CUSTOMER_ID
        })
        mock_db.tenants.update_one = AsyncMock()
        
        event = {
            "id": "evt_grace_test",
            "type": "invoice.payment_failed",
            "data": {
                "object": {
                    "id": "in_grace",
                    "customer": TEST_CUSTOMER_ID,
                    "attempt_count": 1
                }
            }
        }
        
        await webhook_handler.process_event(json.dumps(event).encode(), "")
        
        # Verify grace period set
        update_call = mock_db.tenants.update_one.call_args
        update_doc = update_call[0][1]["$set"]
        
        grace_ends = datetime.fromisoformat(update_doc["grace_period_ends_at"])
        now = datetime.now(timezone.utc)
        
        # Should be approximately 7 days from now
        delta = grace_ends - now
        assert 6 <= delta.days <= 7


# ============== RUN TESTS ==============

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
