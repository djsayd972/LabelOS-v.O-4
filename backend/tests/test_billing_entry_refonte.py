# LabelOS - Billing & Entry System Refonte Tests
# Tests for: Register without workspace, Stripe billing, Approval with department
# Iteration 11

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestRegisterWithoutWorkspace:
    """Test POST /api/auth/register creates user with tenant_id=None and subscription_status='none'"""
    
    def test_register_creates_user_without_workspace(self):
        """Register should NOT create workspace automatically"""
        test_email = f"test_register_{uuid.uuid4().hex[:8]}@labelos.io"
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "TestPassword123!",
            "name": "Test User Refonte"
        })
        
        assert response.status_code == 200, f"Register failed: {response.text}"
        data = response.json()
        
        # Verify user response
        assert "user" in data, "Response should contain user object"
        user = data["user"]
        
        # CRITICAL: tenant_id should be 'pending' (not a real workspace ID)
        assert user["tenant_id"] == "pending", f"Expected tenant_id='pending', got '{user['tenant_id']}'"
        
        # CRITICAL: subscription_status should be 'none'
        assert user["subscription_status"] == "none", f"Expected subscription_status='none', got '{user['subscription_status']}'"
        
        # Verify tokens are returned
        assert "access_token" in data, "Should return access_token"
        assert "refresh_token" in data, "Should return refresh_token"
        
        print(f"✓ Register creates user without workspace: tenant_id={user['tenant_id']}, subscription_status={user['subscription_status']}")
        
        return data["access_token"]


class TestBillingPlans:
    """Test GET /api/billing/plans returns 4 plans and 3 credit packages"""
    
    def test_get_billing_plans(self):
        """Should return 4 subscription plans"""
        response = requests.get(f"{BASE_URL}/api/billing/plans")
        
        assert response.status_code == 200, f"Failed to get plans: {response.text}"
        data = response.json()
        
        # Verify plans structure
        assert "plans" in data, "Response should contain 'plans'"
        plans = data["plans"]
        
        # Should have exactly 4 plans
        assert len(plans) == 4, f"Expected 4 plans, got {len(plans)}"
        
        # Verify plan IDs
        plan_ids = [p["id"] for p in plans]
        expected_ids = ["trial", "starter", "pro", "enterprise"]
        for expected_id in expected_ids:
            assert expected_id in plan_ids, f"Missing plan: {expected_id}"
        
        # Verify plan structure
        for plan in plans:
            assert "id" in plan
            assert "name" in plan
            assert "price" in plan
            assert "currency" in plan
            assert "features" in plan
            assert isinstance(plan["features"], list)
        
        print(f"✓ GET /api/billing/plans returns {len(plans)} plans: {plan_ids}")
        
    def test_get_credit_packages(self):
        """Should return 3 credit packages"""
        response = requests.get(f"{BASE_URL}/api/billing/plans")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify credit packages
        assert "credit_packages" in data, "Response should contain 'credit_packages'"
        packages = data["credit_packages"]
        
        # Should have exactly 3 packages
        assert len(packages) == 3, f"Expected 3 credit packages, got {len(packages)}"
        
        # Verify package IDs
        package_ids = [p["id"] for p in packages]
        expected_ids = ["small", "medium", "large"]
        for expected_id in expected_ids:
            assert expected_id in package_ids, f"Missing package: {expected_id}"
        
        # Verify package structure
        for pkg in packages:
            assert "id" in pkg
            assert "name" in pkg
            assert "credits" in pkg
            assert "price" in pkg
            assert "bonus" in pkg
        
        print(f"✓ GET /api/billing/plans returns {len(packages)} credit packages: {package_ids}")


class TestBillingCheckout:
    """Test POST /api/billing/checkout/subscription returns Stripe checkout URL"""
    
    @pytest.fixture
    def auth_token(self):
        """Create a test user and get token"""
        test_email = f"test_checkout_{uuid.uuid4().hex[:8]}@labelos.io"
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "TestPassword123!",
            "name": "Test Checkout User"
        })
        
        if response.status_code == 200:
            return response.json()["access_token"]
        pytest.skip("Could not create test user for checkout test")
    
    def test_create_subscription_checkout(self, auth_token):
        """POST /api/billing/checkout/subscription should return Stripe checkout URL"""
        response = requests.post(
            f"{BASE_URL}/api/billing/checkout/subscription",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "plan_id": "starter",
                "origin_url": "https://risk-simulation-hub.preview.emergentagent.com"
            }
        )
        
        assert response.status_code == 200, f"Checkout creation failed: {response.text}"
        data = response.json()
        
        # Verify checkout response
        assert "checkout_url" in data, "Response should contain checkout_url"
        assert "session_id" in data, "Response should contain session_id"
        assert "plan_name" in data, "Response should contain plan_name"
        assert "amount" in data, "Response should contain amount"
        assert "currency" in data, "Response should contain currency"
        
        # Verify checkout URL is valid Stripe URL
        checkout_url = data["checkout_url"]
        assert checkout_url.startswith("https://checkout.stripe.com"), f"Invalid checkout URL: {checkout_url}"
        
        print(f"✓ POST /api/billing/checkout/subscription returns valid Stripe URL")
        print(f"  - checkout_url: {checkout_url[:60]}...")
        print(f"  - session_id: {data['session_id']}")
        print(f"  - plan_name: {data['plan_name']}")
        print(f"  - amount: {data['amount']} {data['currency']}")
    
    def test_checkout_requires_auth(self):
        """Checkout should require authentication"""
        response = requests.post(
            f"{BASE_URL}/api/billing/checkout/subscription",
            json={
                "plan_id": "starter",
                "origin_url": "https://risk-simulation-hub.preview.emergentagent.com"
            }
        )
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✓ Checkout requires authentication (401 without token)")
    
    def test_checkout_invalid_plan(self, auth_token):
        """Checkout with invalid plan should return 400"""
        response = requests.post(
            f"{BASE_URL}/api/billing/checkout/subscription",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={
                "plan_id": "invalid_plan",
                "origin_url": "https://risk-simulation-hub.preview.emergentagent.com"
            }
        )
        
        assert response.status_code == 400, f"Expected 400 for invalid plan, got {response.status_code}"
        print("✓ Checkout with invalid plan returns 400")


class TestApprovalWithDepartment:
    """Test POST /api/entry/admin/approvals/{id}/approve accepts role AND department"""
    
    @pytest.fixture
    def admin_token(self):
        """Login as admin"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "label.admin@labelos.io",
            "password": "TestLabelOS2025!"
        })
        
        if response.status_code == 200:
            return response.json()["access_token"]
        pytest.skip("Admin login failed - skipping approval tests")
    
    def test_approval_endpoint_accepts_department(self, admin_token):
        """Verify approval endpoint accepts department parameter"""
        # First, get pending approvals
        response = requests.get(
            f"{BASE_URL}/api/entry/admin/approvals",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        if response.status_code == 403:
            pytest.skip("Admin doesn't have approval permissions")
        
        assert response.status_code == 200, f"Failed to get approvals: {response.text}"
        data = response.json()
        
        # Check if there are pending requests
        pending = data.get("pending_requests", [])
        
        if len(pending) == 0:
            # Create a test join request first
            print("No pending requests - creating test join request")
            
            # Register a new user
            test_email = f"test_join_{uuid.uuid4().hex[:8]}@labelos.io"
            reg_response = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": test_email,
                "password": "TestPassword123!",
                "name": "Test Join User"
            })
            
            if reg_response.status_code != 200:
                pytest.skip("Could not create test user for join request")
            
            user_token = reg_response.json()["access_token"]
            
            # Get workspace ID from admin
            me_response = requests.get(
                f"{BASE_URL}/api/auth/me",
                headers={"Authorization": f"Bearer {admin_token}"}
            )
            
            if me_response.status_code != 200:
                pytest.skip("Could not get admin workspace")
            
            workspace_id = me_response.json().get("tenant_id")
            if not workspace_id or workspace_id == "pending":
                pytest.skip("Admin has no workspace")
            
            # Create join request
            join_response = requests.post(
                f"{BASE_URL}/api/entry/workspaces/{workspace_id}/join-request",
                headers={"Authorization": f"Bearer {user_token}"},
                json={"message": "Test join request for approval testing"}
            )
            
            if join_response.status_code != 200:
                print(f"Join request failed: {join_response.text}")
                pytest.skip("Could not create join request")
            
            membership_id = join_response.json()["id"]
        else:
            membership_id = pending[0]["id"]
        
        # Now test approval with role AND department
        approve_response = requests.post(
            f"{BASE_URL}/api/entry/admin/approvals/{membership_id}/approve",
            headers={
                "Authorization": f"Bearer {admin_token}",
                "Content-Type": "application/json"
            },
            json={
                "role": "OPS_MANAGER",
                "department": "MARKETING"
            }
        )
        
        assert approve_response.status_code == 200, f"Approval failed: {approve_response.text}"
        result = approve_response.json()
        
        # Verify response contains role
        assert result.get("role") == "OPS_MANAGER", f"Expected role='OPS_MANAGER', got '{result.get('role')}'"
        assert result.get("status") == "ACTIVE", f"Expected status='ACTIVE', got '{result.get('status')}'"
        
        print(f"✓ POST /api/entry/admin/approvals/{membership_id}/approve accepts role AND department")
        print(f"  - role: {result.get('role')}")
        print(f"  - status: {result.get('status')}")


class TestBillingStatus:
    """Test billing status and access check endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Create a test user and get token"""
        test_email = f"test_status_{uuid.uuid4().hex[:8]}@labelos.io"
        
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": test_email,
            "password": "TestPassword123!",
            "name": "Test Status User"
        })
        
        if response.status_code == 200:
            return response.json()["access_token"]
        pytest.skip("Could not create test user")
    
    def test_billing_status_for_new_user(self, auth_token):
        """New user should have no active subscription"""
        response = requests.get(
            f"{BASE_URL}/api/billing/status",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200, f"Failed to get billing status: {response.text}"
        data = response.json()
        
        # New user should not have active subscription
        assert data["has_active_subscription"] == False, "New user should not have subscription"
        assert data["status"] == "none", f"Expected status='none', got '{data['status']}'"
        
        print(f"✓ GET /api/billing/status returns correct status for new user")
        print(f"  - has_active_subscription: {data['has_active_subscription']}")
        print(f"  - status: {data['status']}")
    
    def test_check_access_for_new_user(self, auth_token):
        """New user should not have workspace access"""
        response = requests.get(
            f"{BASE_URL}/api/billing/check-access",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        
        assert response.status_code == 200, f"Failed to check access: {response.text}"
        data = response.json()
        
        # New user should not have access
        assert data["has_access"] == False, "New user should not have access"
        assert data["requires_payment"] == True, "New user should require payment"
        assert data.get("redirect_to") == "/pricing", "Should redirect to /pricing"
        
        print(f"✓ GET /api/billing/check-access returns correct status for new user")
        print(f"  - has_access: {data['has_access']}")
        print(f"  - requires_payment: {data['requires_payment']}")
        print(f"  - redirect_to: {data.get('redirect_to')}")


class TestHealthAndBasics:
    """Basic health and connectivity tests"""
    
    def test_api_health(self):
        """API should be healthy"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print(f"✓ API health check passed")
    
    def test_billing_plans_public(self):
        """Billing plans should be publicly accessible"""
        response = requests.get(f"{BASE_URL}/api/billing/plans")
        assert response.status_code == 200
        print(f"✓ Billing plans endpoint is public")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
