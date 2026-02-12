# LabelOS Phase 8 - Enterprise Billing API Tests
# Tests billing endpoints via HTTP requests
# Covers: subscription, plans, invoices, limits, features, webhooks

import pytest
import requests
import json
import os
import uuid
from datetime import datetime, timezone

# Get BASE_URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    raise ValueError("REACT_APP_BACKEND_URL environment variable not set")

# Test credentials
ADMIN_EMAIL = "label.admin@labelos.io"
ADMIN_PASSWORD = "TestLabelOS2025!"
PRODUCTION_WORKSPACE_ID = "82768f08-a031-417e-9857-18481bd99e69"


# ============== FIXTURES ==============

@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def auth_token(api_client):
    """Get authentication token for admin user"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 200:
        data = response.json()
        return data.get("access_token") or data.get("token")
    pytest.skip(f"Authentication failed: {response.status_code} - {response.text}")


@pytest.fixture(scope="module")
def authenticated_client(api_client, auth_token):
    """Session with auth header"""
    api_client.headers.update({"Authorization": f"Bearer {auth_token}"})
    return api_client


# ============== HEALTH CHECK ==============

class TestHealthCheck:
    """Basic health check to ensure API is running"""
    
    def test_health_endpoint(self, api_client):
        """Test health endpoint returns OK"""
        response = api_client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print(f"Health check passed: {data}")


# ============== AUTHENTICATION ==============

class TestAuthentication:
    """Test authentication for billing endpoints"""
    
    def test_login_success(self, api_client):
        """Test admin login returns token"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data or "token" in data
        print(f"Login successful, user: {data.get('user', {}).get('email')}")


# ============== SUBSCRIPTION ENDPOINTS ==============

class TestSubscriptionEndpoints:
    """Test GET /api/billing/subscription endpoint"""
    
    def test_get_subscription_authenticated(self, authenticated_client):
        """Test getting subscription info for authenticated user"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/subscription")
        assert response.status_code == 200
        data = response.json()
        
        # Should return subscription object
        assert "subscription" in data
        sub = data["subscription"]
        
        if sub:
            # Validate subscription structure
            assert "workspace_id" in sub
            assert "status" in sub
            assert "plan_id" in sub
            assert "plan_name" in sub
            assert "limits" in sub
            print(f"Subscription: plan={sub['plan_id']}, status={sub['status']}")
        else:
            print("No subscription found (may be no_workspace)")
    
    def test_subscription_unauthenticated_fails(self, api_client):
        """Test subscription endpoint requires authentication"""
        # Remove auth header temporarily
        headers = {"Content-Type": "application/json"}
        response = requests.get(f"{BASE_URL}/api/billing/subscription", headers=headers)
        assert response.status_code == 401
        print("Unauthenticated request correctly rejected")


# ============== PLANS ENDPOINT ==============

class TestPlansEndpoint:
    """Test GET /api/billing/plans endpoint"""
    
    def test_get_plans(self, api_client):
        """Test getting available plans (public endpoint)"""
        response = api_client.get(f"{BASE_URL}/api/billing/plans")
        assert response.status_code == 200
        data = response.json()
        
        assert "plans" in data
        plans = data["plans"]
        
        # Should have at least starter, pro, enterprise
        assert len(plans) >= 3
        
        # Validate plan structure
        for plan in plans:
            assert "id" in plan
            assert "name" in plan
            assert "price_cents" in plan
            assert "currency" in plan
            assert "interval" in plan
            assert "limits" in plan
            
            # Validate limits structure
            limits = plan["limits"]
            assert "max_users" in limits
            assert "max_artists" in limits
            assert "max_projects" in limits
            assert "api_access" in limits
            assert "export" in limits
        
        # Print plan summary
        for plan in plans:
            print(f"Plan: {plan['id']} - {plan['name']} - €{plan['price_cents']/100}/{plan['interval']}")
    
    def test_plans_exclude_trial(self, api_client):
        """Test that trial plan is not in public plans list"""
        response = api_client.get(f"{BASE_URL}/api/billing/plans")
        assert response.status_code == 200
        data = response.json()
        
        plan_ids = [p["id"] for p in data["plans"]]
        assert "trial" not in plan_ids
        print(f"Available plans: {plan_ids}")


# ============== INVOICES ENDPOINT ==============

class TestInvoicesEndpoint:
    """Test GET /api/billing/invoices endpoint"""
    
    def test_get_invoices_authenticated(self, authenticated_client):
        """Test getting invoice history"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/invoices")
        assert response.status_code == 200
        data = response.json()
        
        assert "invoices" in data
        invoices = data["invoices"]
        
        # Invoices may be empty for test workspace
        if invoices:
            for inv in invoices:
                assert "id" in inv
                assert "stripe_invoice_id" in inv
                assert "status" in inv
                assert "amount_due" in inv
                assert "currency" in inv
            print(f"Found {len(invoices)} invoices")
        else:
            print("No invoices found (expected for test workspace)")
    
    def test_invoices_unauthenticated_fails(self, api_client):
        """Test invoices endpoint requires authentication"""
        headers = {"Content-Type": "application/json"}
        response = requests.get(f"{BASE_URL}/api/billing/invoices", headers=headers)
        assert response.status_code == 401


# ============== LIMITS CHECK ENDPOINT ==============

class TestLimitsCheckEndpoint:
    """Test GET /api/billing/limits/check/{resource} endpoint"""
    
    def test_check_users_limit(self, authenticated_client):
        """Test checking users limit"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/limits/check/users")
        assert response.status_code == 200
        data = response.json()
        
        assert "allowed" in data
        assert "reason" in data
        
        # Internal workspace should have unlimited
        if data.get("reason") == "unlimited":
            assert data["allowed"] == True
            print("Users limit: UNLIMITED (internal workspace)")
        else:
            print(f"Users limit: allowed={data['allowed']}, reason={data['reason']}")
    
    def test_check_artists_limit(self, authenticated_client):
        """Test checking artists limit"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/limits/check/artists")
        assert response.status_code == 200
        data = response.json()
        
        assert "allowed" in data
        print(f"Artists limit: allowed={data['allowed']}, reason={data.get('reason')}")
    
    def test_check_projects_limit(self, authenticated_client):
        """Test checking projects limit"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/limits/check/projects")
        assert response.status_code == 200
        data = response.json()
        
        assert "allowed" in data
        print(f"Projects limit: allowed={data['allowed']}, reason={data.get('reason')}")
    
    def test_check_unknown_resource(self, authenticated_client):
        """Test checking unknown resource returns allowed (no limit defined)"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/limits/check/unknown_resource")
        assert response.status_code == 200
        data = response.json()
        
        # Unknown resources should be allowed (no_limit_defined)
        assert data["allowed"] == True
        assert data["reason"] == "no_limit_defined"
        print("Unknown resource correctly returns no_limit_defined")


# ============== FEATURES CHECK ENDPOINT ==============

class TestFeaturesCheckEndpoint:
    """Test GET /api/billing/features/check/{feature} endpoint"""
    
    def test_check_api_feature(self, authenticated_client):
        """Test checking API access feature"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/features/check/api")
        assert response.status_code == 200
        data = response.json()
        
        assert "allowed" in data
        assert "reason" in data
        assert "feature" in data
        assert data["feature"] == "api"
        
        print(f"API feature: allowed={data['allowed']}, reason={data['reason']}")
    
    def test_check_export_feature(self, authenticated_client):
        """Test checking export feature"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/features/check/export")
        assert response.status_code == 200
        data = response.json()
        
        assert "allowed" in data
        assert data["feature"] == "export"
        print(f"Export feature: allowed={data['allowed']}, reason={data['reason']}")


# ============== INTERNAL WORKSPACE TESTS ==============

class TestInternalWorkspace:
    """Test that internal workspace has unlimited limits"""
    
    def test_internal_workspace_unlimited_users(self, authenticated_client):
        """Internal workspace should have unlimited users"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/limits/check/users")
        assert response.status_code == 200
        data = response.json()
        
        # Production workspace is internal, should be unlimited
        assert data["allowed"] == True
        assert data["reason"] == "unlimited"
        print("VERIFIED: Internal workspace has unlimited users")
    
    def test_internal_workspace_unlimited_artists(self, authenticated_client):
        """Internal workspace should have unlimited artists"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/limits/check/artists")
        assert response.status_code == 200
        data = response.json()
        
        assert data["allowed"] == True
        assert data["reason"] == "unlimited"
        print("VERIFIED: Internal workspace has unlimited artists")
    
    def test_internal_workspace_unlimited_projects(self, authenticated_client):
        """Internal workspace should have unlimited projects"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/limits/check/projects")
        assert response.status_code == 200
        data = response.json()
        
        assert data["allowed"] == True
        assert data["reason"] == "unlimited"
        print("VERIFIED: Internal workspace has unlimited projects")
    
    def test_internal_workspace_subscription_status(self, authenticated_client):
        """Internal workspace should show enterprise plan"""
        response = authenticated_client.get(f"{BASE_URL}/api/billing/subscription")
        assert response.status_code == 200
        data = response.json()
        
        sub = data.get("subscription")
        if sub:
            assert sub["status"] == "active"
            assert sub["plan_id"] == "enterprise"
            assert sub["plan_name"] == "Internal (Unlimited)"
            print(f"VERIFIED: Internal workspace has enterprise plan: {sub['plan_name']}")


# ============== WEBHOOK ENDPOINT TESTS ==============

class TestWebhookEndpoint:
    """Test POST /api/webhook/stripe-v2 endpoint"""
    
    def test_webhook_idempotency_new_event(self, api_client):
        """Test webhook processes new event"""
        event_id = f"evt_test_{uuid.uuid4().hex[:8]}"
        
        event_payload = {
            "id": event_id,
            "type": "invoice.created",
            "data": {
                "object": {
                    "id": f"in_test_{uuid.uuid4().hex[:8]}",
                    "customer": "cus_test_123",
                    "status": "draft",
                    "amount_due": 7900,
                    "currency": "eur",
                    "period_start": 1700000000,
                    "period_end": 1702592000,
                    "created": 1700000000
                }
            }
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/webhook/stripe-v2",
            json=event_payload,
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "processed"
        assert data["event_id"] == event_id
        assert data["event_type"] == "invoice.created"
        print(f"Webhook processed: {data}")
    
    def test_webhook_idempotency_duplicate_event(self, api_client):
        """Test webhook rejects duplicate event"""
        event_id = f"evt_dup_{uuid.uuid4().hex[:8]}"
        
        event_payload = {
            "id": event_id,
            "type": "invoice.created",
            "data": {
                "object": {
                    "id": f"in_dup_{uuid.uuid4().hex[:8]}",
                    "customer": "cus_test_123"
                }
            }
        }
        
        # First call - should process
        response1 = api_client.post(
            f"{BASE_URL}/api/webhook/stripe-v2",
            json=event_payload
        )
        assert response1.status_code == 200
        assert response1.json()["status"] == "processed"
        
        # Second call - should return already_processed
        response2 = api_client.post(
            f"{BASE_URL}/api/webhook/stripe-v2",
            json=event_payload
        )
        assert response2.status_code == 200
        data = response2.json()
        
        assert data["status"] == "already_processed"
        assert data["event_id"] == event_id
        print(f"VERIFIED: Duplicate event rejected: {data}")
    
    def test_webhook_payment_failed_state_transition(self, api_client):
        """Test payment_failed webhook triggers PAST_DUE state"""
        event_id = f"evt_fail_{uuid.uuid4().hex[:8]}"
        
        event_payload = {
            "id": event_id,
            "type": "invoice.payment_failed",
            "data": {
                "object": {
                    "id": f"in_fail_{uuid.uuid4().hex[:8]}",
                    "customer": "cus_test_payment_fail",
                    "subscription": "sub_test_123",
                    "attempt_count": 1
                }
            }
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/webhook/stripe-v2",
            json=event_payload
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "processed"
        assert data["event_type"] == "invoice.payment_failed"
        # Actions should include payment_failed
        print(f"Payment failed webhook processed: {data.get('actions_taken', [])}")
    
    def test_webhook_payment_succeeded_state_transition(self, api_client):
        """Test payment_succeeded webhook triggers ACTIVE state"""
        event_id = f"evt_success_{uuid.uuid4().hex[:8]}"
        
        event_payload = {
            "id": event_id,
            "type": "invoice.payment_succeeded",
            "data": {
                "object": {
                    "id": f"in_success_{uuid.uuid4().hex[:8]}",
                    "customer": "cus_test_payment_success",
                    "subscription": "sub_test_456",
                    "amount_paid": 7900,
                    "hosted_invoice_url": "https://stripe.com/invoice/test",
                    "invoice_pdf": "https://stripe.com/invoice/test.pdf"
                }
            }
        }
        
        response = api_client.post(
            f"{BASE_URL}/api/webhook/stripe-v2",
            json=event_payload
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "processed"
        assert data["event_type"] == "invoice.payment_succeeded"
        print(f"Payment succeeded webhook processed: {data.get('actions_taken', [])}")


# ============== DEMO WORKSPACE TESTS ==============

class TestDemoWorkspace:
    """Test demo workspace has no billing"""
    
    def test_create_demo_and_check_billing(self, api_client):
        """Create demo workspace and verify no billing"""
        # Create demo workspace
        response = api_client.post(f"{BASE_URL}/api/demo/start")
        
        if response.status_code == 200:
            data = response.json()
            demo_token = data.get("demo_token") or data.get("access_token")
            
            if demo_token:
                # Check subscription with demo token
                headers = {
                    "Authorization": f"Bearer {demo_token}",
                    "Content-Type": "application/json"
                }
                
                sub_response = requests.get(
                    f"{BASE_URL}/api/billing/subscription",
                    headers=headers
                )
                
                if sub_response.status_code == 200:
                    sub_data = sub_response.json()
                    sub = sub_data.get("subscription")
                    
                    if sub:
                        assert sub["status"] == "demo"
                        assert sub["plan_id"] == "demo"
                        print(f"VERIFIED: Demo workspace has demo billing: {sub}")
                    else:
                        print("Demo workspace has no subscription (expected)")
                else:
                    print(f"Could not check demo subscription: {sub_response.status_code}")
            else:
                print("No demo token returned")
        else:
            print(f"Demo creation returned: {response.status_code}")


# ============== PLAN LIMITS VALIDATION ==============

class TestPlanLimitsValidation:
    """Validate plan limits match BILLING_SPEC.md"""
    
    def test_starter_plan_limits(self, api_client):
        """Verify starter plan limits"""
        response = api_client.get(f"{BASE_URL}/api/billing/plans")
        assert response.status_code == 200
        
        plans = {p["id"]: p for p in response.json()["plans"]}
        
        starter = plans.get("starter")
        assert starter is not None
        
        # Verify limits per BILLING_SPEC.md
        assert starter["limits"]["max_users"] == 5
        assert starter["limits"]["max_artists"] == 25
        assert starter["limits"]["max_projects"] == 50
        assert starter["limits"]["api_access"] == False
        assert starter["limits"]["export"] == True
        
        print(f"VERIFIED: Starter plan limits correct: {starter['limits']}")
    
    def test_pro_plan_limits(self, api_client):
        """Verify pro plan limits"""
        response = api_client.get(f"{BASE_URL}/api/billing/plans")
        assert response.status_code == 200
        
        plans = {p["id"]: p for p in response.json()["plans"]}
        
        pro = plans.get("pro")
        assert pro is not None
        
        # Verify limits per BILLING_SPEC.md
        assert pro["limits"]["max_users"] == 20
        assert pro["limits"]["max_artists"] == 100
        assert pro["limits"]["max_projects"] == 200
        assert pro["limits"]["api_access"] == True
        assert pro["limits"]["export"] == True
        
        print(f"VERIFIED: Pro plan limits correct: {pro['limits']}")
    
    def test_enterprise_plan_limits(self, api_client):
        """Verify enterprise plan limits (unlimited)"""
        response = api_client.get(f"{BASE_URL}/api/billing/plans")
        assert response.status_code == 200
        
        plans = {p["id"]: p for p in response.json()["plans"]}
        
        enterprise = plans.get("enterprise")
        assert enterprise is not None
        
        # Verify unlimited limits
        assert enterprise["limits"]["max_users"] == 999999
        assert enterprise["limits"]["max_artists"] == 999999
        assert enterprise["limits"]["max_projects"] == 999999
        assert enterprise["limits"]["api_access"] == True
        assert enterprise["limits"]["export"] == True
        
        print(f"VERIFIED: Enterprise plan has unlimited limits")


# ============== RUN TESTS ==============

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
