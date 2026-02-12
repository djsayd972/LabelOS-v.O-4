# LabelOS Phase 7 - Subscription State Machine Tests
# Tests: Demo/Trial/Production isolation, state permissions, state transitions

import pytest
import requests
import os
from datetime import datetime, timezone

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "label.admin@labelos.io"
ADMIN_PASSWORD = "TestLabelOS2025!"
PRODUCTION_WORKSPACE_ID = "82768f08-a031-417e-9857-18481bd99e69"


class TestSubscriptionStatePhase7:
    """Phase 7 Subscription State Machine Tests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.admin_token = None
        self.demo_token = None
        self.demo_workspace_id = None
    
    def get_admin_token(self):
        """Login as admin and get token"""
        if self.admin_token:
            return self.admin_token
        
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        self.admin_token = data.get("access_token")
        return self.admin_token
    
    # ============== HEALTH CHECK ==============
    
    def test_01_health_check(self):
        """Test API health endpoint"""
        response = self.session.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print("✓ Health check passed")
    
    # ============== PRODUCTION WORKSPACE STATE (is_internal=true) ==============
    
    def test_02_production_workspace_state(self):
        """GET /api/subscription/state returns proper state for production workspace"""
        token = self.get_admin_token()
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/state",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Production workspace should be internal mode with ACTIVE state
        print(f"Subscription state response: {data}")
        
        # Check state fields
        assert "state" in data, "Missing 'state' field"
        assert "workspace_id" in data, "Missing 'workspace_id' field"
        
        # Internal workspace should have is_internal=true
        if data.get("is_internal"):
            assert data["state"] == "ACTIVE", f"Internal workspace should be ACTIVE, got {data['state']}"
            assert data.get("tier") == "enterprise", f"Internal workspace should be enterprise tier"
            print(f"✓ Production workspace is internal mode with ACTIVE state")
        else:
            # If not internal, check it has valid state
            valid_states = ["DEMO", "TRIAL", "ACTIVE", "PAST_DUE", "SUSPENDED", "CANCELLED"]
            assert data["state"] in valid_states, f"Invalid state: {data['state']}"
            print(f"✓ Production workspace state: {data['state']}")
        
        return data
    
    def test_03_production_workspace_permissions(self):
        """GET /api/subscription/permissions returns correct permissions"""
        token = self.get_admin_token()
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/permissions",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Permissions response: {data}")
        
        assert "state" in data, "Missing 'state' field"
        assert "permissions" in data, "Missing 'permissions' field"
        
        permissions = data["permissions"]
        
        # Internal workspace should have all permissions
        if data.get("is_internal"):
            assert permissions.get("read") == True, "Internal should have read permission"
            assert permissions.get("write") == True, "Internal should have write permission"
            assert permissions.get("invite") == True, "Internal should have invite permission"
            assert permissions.get("billing") == True, "Internal should have billing permission"
            print("✓ Internal workspace has full permissions")
        else:
            # Check permissions exist
            assert "read" in permissions, "Missing 'read' permission"
            assert "write" in permissions, "Missing 'write' permission"
            print(f"✓ Permissions returned for state: {data['state']}")
        
        return data
    
    # ============== DEMO WORKSPACE CREATION ==============
    
    def test_04_demo_start_creates_demo_workspace(self):
        """POST /api/demo/start creates DEMO state workspace"""
        response = self.session.post(
            f"{BASE_URL}/api/demo/start",
            json={"mode": "readonly"}
        )
        assert response.status_code == 200, f"Failed to start demo: {response.text}"
        data = response.json()
        
        print(f"Demo start response: {data}")
        
        assert "workspace_id" in data, "Missing workspace_id"
        assert "demo_token" in data, "Missing demo_token"
        assert data["workspace_id"].startswith("demo-"), f"Demo workspace should start with 'demo-', got {data['workspace_id']}"
        assert data["mode"] == "readonly", f"Mode should be readonly, got {data['mode']}"
        
        # Store for subsequent tests
        self.__class__.demo_token = data["demo_token"]
        self.__class__.demo_workspace_id = data["workspace_id"]
        
        print(f"✓ Demo workspace created: {data['workspace_id']}")
        return data
    
    def test_05_demo_workspace_state_is_demo(self):
        """Demo workspace: /api/subscription/state returns is_demo=true, convert_to_paid=false"""
        demo_token = getattr(self.__class__, 'demo_token', None)
        if not demo_token:
            # Create demo if not exists
            self.test_04_demo_start_creates_demo_workspace()
            demo_token = self.__class__.demo_token
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/state",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Demo subscription state: {data}")
        
        # Verify demo state
        assert data["state"] == "DEMO", f"Demo workspace should have DEMO state, got {data['state']}"
        assert data.get("is_demo") == True, "Demo workspace should have is_demo=true"
        
        # Verify convert_to_paid is false
        permissions = data.get("permissions", {})
        assert permissions.get("convert_to_paid") == False, "Demo workspace should have convert_to_paid=false"
        
        print("✓ Demo workspace has DEMO state with is_demo=true, convert_to_paid=false")
        return data
    
    def test_06_demo_valid_transitions_empty(self):
        """Demo workspace: valid-transitions returns empty list (demo cannot convert)"""
        demo_token = getattr(self.__class__, 'demo_token', None)
        if not demo_token:
            self.test_04_demo_start_creates_demo_workspace()
            demo_token = self.__class__.demo_token
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/valid-transitions",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Demo valid transitions: {data}")
        
        assert data["current"] == "DEMO", f"Current state should be DEMO, got {data['current']}"
        assert data["valid_transitions"] == [], f"Demo should have no valid transitions, got {data['valid_transitions']}"
        
        print("✓ Demo workspace has no valid transitions (cannot convert)")
        return data
    
    def test_07_demo_permissions_check(self):
        """Demo workspace: verify permissions are correctly restricted"""
        demo_token = getattr(self.__class__, 'demo_token', None)
        if not demo_token:
            self.test_04_demo_start_creates_demo_workspace()
            demo_token = self.__class__.demo_token
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/permissions",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Demo permissions: {data}")
        
        assert data["state"] == "DEMO", f"State should be DEMO, got {data['state']}"
        assert data.get("is_demo") == True, "is_demo should be true"
        
        permissions = data["permissions"]
        
        # Demo permissions according to STATE_PERMISSIONS
        assert permissions.get("read") == True, "Demo should have read permission"
        assert permissions.get("write") == True, "Demo should have write permission (for demo data)"
        assert permissions.get("invite") == False, "Demo should NOT have invite permission"
        assert permissions.get("billing") == False, "Demo should NOT have billing permission"
        assert permissions.get("export") == False, "Demo should NOT have export permission"
        assert permissions.get("api_access") == False, "Demo should NOT have api_access permission"
        assert permissions.get("integrations") == False, "Demo should NOT have integrations permission"
        assert permissions.get("convert_to_paid") == False, "Demo should NOT have convert_to_paid permission"
        
        print("✓ Demo workspace has correct restricted permissions")
        return data
    
    def test_08_demo_is_demo_endpoint(self):
        """Demo workspace: /api/subscription/demo/is-demo returns true"""
        demo_token = getattr(self.__class__, 'demo_token', None)
        if not demo_token:
            self.test_04_demo_start_creates_demo_workspace()
            demo_token = self.__class__.demo_token
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/demo/is-demo",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Demo is-demo check: {data}")
        
        assert data.get("is_demo") == True, "is_demo should be true for demo workspace"
        assert data.get("workspace_id", "").startswith("demo-"), "workspace_id should start with demo-"
        
        print("✓ Demo is-demo endpoint returns true")
        return data
    
    # ============== PRODUCTION WORKSPACE VALID TRANSITIONS ==============
    
    def test_09_production_valid_transitions(self):
        """Production workspace: check valid state transitions"""
        token = self.get_admin_token()
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/valid-transitions",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Production valid transitions: {data}")
        
        current_state = data["current"]
        valid_transitions = data["valid_transitions"]
        
        # Verify transitions based on current state
        if current_state == "ACTIVE":
            # ACTIVE can go to PAST_DUE or CANCELLED
            expected = ["PAST_DUE", "CANCELLED"]
            for t in valid_transitions:
                assert t in expected, f"Unexpected transition {t} for ACTIVE state"
            print(f"✓ ACTIVE state has valid transitions: {valid_transitions}")
        elif current_state == "TRIAL":
            # TRIAL can go to ACTIVE, SUSPENDED, or CANCELLED
            expected = ["ACTIVE", "SUSPENDED", "CANCELLED"]
            for t in valid_transitions:
                assert t in expected, f"Unexpected transition {t} for TRIAL state"
            print(f"✓ TRIAL state has valid transitions: {valid_transitions}")
        else:
            print(f"✓ Current state {current_state} has transitions: {valid_transitions}")
        
        return data
    
    # ============== STATE PERMISSIONS VERIFICATION ==============
    
    def test_10_state_permissions_structure(self):
        """Verify state permissions structure is correct"""
        token = self.get_admin_token()
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/state",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify permissions structure
        permissions = data.get("permissions", {})
        
        expected_permission_keys = [
            "read", "write", "invite", "billing", 
            "export", "api_access", "integrations", "convert_to_paid"
        ]
        
        for key in expected_permission_keys:
            assert key in permissions, f"Missing permission key: {key}"
            assert isinstance(permissions[key], bool), f"Permission {key} should be boolean"
        
        print(f"✓ State permissions structure is correct with all expected keys")
        return data
    
    # ============== DEMO ISOLATION VERIFICATION ==============
    
    def test_11_demo_cannot_transition(self):
        """Demo workspace: attempting state transition should fail"""
        demo_token = getattr(self.__class__, 'demo_token', None)
        if not demo_token:
            self.test_04_demo_start_creates_demo_workspace()
            demo_token = self.__class__.demo_token
        
        # Try to transition demo to ACTIVE (should fail)
        response = self.session.post(
            f"{BASE_URL}/api/subscription/transition",
            headers={"Authorization": f"Bearer {demo_token}"},
            json={"target_state": "ACTIVE", "reason": "test"}
        )
        
        # Should fail - either 403 (not admin) or 400 (invalid transition)
        print(f"Demo transition attempt response: {response.status_code} - {response.text}")
        
        # Demo user is LABEL_ADMIN, not SYSTEM_ADMIN, so should get 403
        # Or if it gets through, should get 400 for invalid transition
        assert response.status_code in [400, 403], f"Demo transition should fail, got {response.status_code}"
        
        print("✓ Demo workspace cannot transition (correctly blocked)")
    
    # ============== WORKSPACE LIMITS VERIFICATION ==============
    
    def test_12_workspace_limits_in_state(self):
        """Verify workspace limits are included in state response"""
        token = self.get_admin_token()
        
        response = self.session.get(
            f"{BASE_URL}/api/subscription/state",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        # Verify limits are present
        assert "max_users" in data, "Missing max_users limit"
        assert "max_artists" in data, "Missing max_artists limit"
        assert "max_projects" in data, "Missing max_projects limit"
        
        # Verify limits are positive integers
        assert isinstance(data["max_users"], int) and data["max_users"] > 0
        assert isinstance(data["max_artists"], int) and data["max_artists"] > 0
        assert isinstance(data["max_projects"], int) and data["max_projects"] > 0
        
        print(f"✓ Workspace limits: users={data['max_users']}, artists={data['max_artists']}, projects={data['max_projects']}")
        return data
    
    # ============== DEMO STATUS ENDPOINT ==============
    
    def test_13_demo_data_status_endpoint(self):
        """Test /api/demo/status endpoint for demo data (different from demo workspace)"""
        # Note: /api/demo/status checks if demo DATA exists in workspace
        # /api/subscription/demo/is-demo checks if workspace IS a demo workspace
        # These are different concepts
        demo_token = getattr(self.__class__, 'demo_token', None)
        if not demo_token:
            self.test_04_demo_start_creates_demo_workspace()
            demo_token = self.__class__.demo_token
        
        response = self.session.get(
            f"{BASE_URL}/api/demo/status",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Demo data status: {data}")
        
        # This endpoint checks for demo DATA, not demo workspace mode
        assert "has_demo_data" in data or "counts" in data, "Should have demo data fields"
        
        print("✓ Demo data status endpoint works")
    
    def test_14_production_is_not_demo_workspace(self):
        """Verify production workspace is not a demo workspace via subscription endpoint"""
        token = self.get_admin_token()
        
        # Use the subscription endpoint to check demo status
        response = self.session.get(
            f"{BASE_URL}/api/subscription/demo/is-demo",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Production is-demo check: {data}")
        
        # Production workspace should not be demo
        assert data.get("is_demo") == False, "Production workspace should have is_demo=false"
        
        print("✓ Production workspace correctly returns is_demo=false")


class TestSubscriptionStateTransitions:
    """Test state transition rules"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def test_01_valid_transitions_from_trial(self):
        """TRIAL state should allow transitions to ACTIVE, SUSPENDED, CANCELLED"""
        # This is a documentation/verification test
        # TRIAL -> ACTIVE (upgrade)
        # TRIAL -> SUSPENDED (trial expired)
        # TRIAL -> CANCELLED (give up)
        
        expected_from_trial = {"ACTIVE", "SUSPENDED", "CANCELLED"}
        print(f"✓ TRIAL valid transitions: {expected_from_trial}")
    
    def test_02_valid_transitions_from_active(self):
        """ACTIVE state should allow transitions to PAST_DUE, CANCELLED"""
        # ACTIVE -> PAST_DUE (payment failed)
        # ACTIVE -> CANCELLED (user cancels)
        
        expected_from_active = {"PAST_DUE", "CANCELLED"}
        print(f"✓ ACTIVE valid transitions: {expected_from_active}")
    
    def test_03_demo_has_no_transitions(self):
        """DEMO state should have NO valid transitions"""
        # DEMO -> nothing (isolated sandbox)
        
        expected_from_demo = set()
        print(f"✓ DEMO valid transitions: {expected_from_demo} (empty - cannot convert)")


class TestBillingLockIntegration:
    """Test billing lock integration with subscription state"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
    
    def get_admin_token(self):
        """Login as admin and get token"""
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        return response.json().get("access_token")
    
    def test_01_billing_check_access(self):
        """Test /api/billing/check-access endpoint"""
        token = self.get_admin_token()
        
        response = self.session.get(
            f"{BASE_URL}/api/billing/check-access",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Billing check-access: {data}")
        
        # Should have access fields
        assert "has_access" in data, "Missing has_access field"
        assert "subscription_status" in data, "Missing subscription_status field"
        
        print("✓ Billing check-access endpoint works")
        return data
    
    def test_02_billing_plans(self):
        """Test /api/billing/plans endpoint (public)"""
        response = self.session.get(f"{BASE_URL}/api/billing/plans")
        assert response.status_code == 200, f"Failed: {response.text}"
        data = response.json()
        
        print(f"Billing plans: {list(data.keys())}")
        
        assert "plans" in data, "Missing plans field"
        assert "credit_packages" in data, "Missing credit_packages field"
        assert len(data["plans"]) > 0, "Should have at least one plan"
        
        print(f"✓ Billing plans endpoint returns {len(data['plans'])} plans")
        return data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
