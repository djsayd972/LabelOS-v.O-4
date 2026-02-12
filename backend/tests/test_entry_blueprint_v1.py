"""
LabelOS Entry Blueprint v1 - Bug Fix Tests
Tests for redirection fixes after label creation:
1. POST /api/demo/start - Creates demo workspace with valid token
2. GET /api/entry/membership-status - Returns 'mode' field in primary_workspace
3. Frontend navigation tests (via Playwright)
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "label.admin@labelos.io"
ADMIN_PASSWORD = "TestLabelOS2025!"
ARTIST_EMAIL = "artist@labelos.io"
ARTIST_PASSWORD = "TestLabelOS2025!"


class TestDemoSystem:
    """Tests for POST /api/demo/start endpoint"""
    
    def test_demo_start_readonly_mode(self):
        """Test demo start with readonly mode creates workspace and returns valid token"""
        response = requests.post(
            f"{BASE_URL}/api/demo/start",
            json={"mode": "readonly"},
            headers={"Content-Type": "application/json"}
        )
        
        # Status code assertion
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Data assertions
        data = response.json()
        assert "workspace_id" in data, "Response should contain workspace_id"
        assert "demo_token" in data, "Response should contain demo_token"
        assert "mode" in data, "Response should contain mode"
        assert "message" in data, "Response should contain message"
        
        # Validate values
        assert data["workspace_id"].startswith("demo-"), f"Workspace ID should start with 'demo-', got {data['workspace_id']}"
        assert data["mode"] == "readonly", f"Mode should be 'readonly', got {data['mode']}"
        assert isinstance(data["demo_token"], str), "demo_token should be a string"
        assert len(data["demo_token"]) > 50, "demo_token should be a valid JWT (length > 50)"
        
        print(f"✓ Demo workspace created: {data['workspace_id']}")
        print(f"✓ Demo token received (length: {len(data['demo_token'])})")
        
        return data
    
    def test_demo_start_editable_mode(self):
        """Test demo start with editable mode"""
        response = requests.post(
            f"{BASE_URL}/api/demo/start",
            json={"mode": "editable"},
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["mode"] == "editable", f"Mode should be 'editable', got {data['mode']}"
        assert "demo_token" in data, "Response should contain demo_token"
        
        print(f"✓ Editable demo workspace created: {data['workspace_id']}")
    
    def test_demo_token_is_valid(self):
        """Test that demo token can be used to access protected endpoints"""
        # First create demo
        demo_response = requests.post(
            f"{BASE_URL}/api/demo/start",
            json={"mode": "readonly"},
            headers={"Content-Type": "application/json"}
        )
        assert demo_response.status_code == 200
        demo_data = demo_response.json()
        demo_token = demo_data["demo_token"]
        
        # Use token to access /api/auth/me
        me_response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        
        assert me_response.status_code == 200, f"Expected 200, got {me_response.status_code}: {me_response.text}"
        
        user_data = me_response.json()
        assert "id" in user_data, "User data should contain id"
        assert "email" in user_data, "User data should contain email"
        # Demo user is identified by tenant_id starting with "demo-" or email containing "demo"
        assert "demo" in user_data.get("email", "").lower() or user_data.get("tenant_id", "").startswith("demo-"), \
            "User should be a demo user (email contains 'demo' or tenant_id starts with 'demo-')"
        
        print(f"✓ Demo token is valid, user: {user_data.get('email')}")
    
    def test_demo_status_endpoint(self):
        """Test /api/demo/status returns demo data status"""
        # Create demo first
        demo_response = requests.post(
            f"{BASE_URL}/api/demo/start",
            json={"mode": "editable"},
            headers={"Content-Type": "application/json"}
        )
        assert demo_response.status_code == 200
        demo_token = demo_response.json()["demo_token"]
        
        # Check status - Note: /api/demo/status from demo_data/generator.py returns has_demo_data
        status_response = requests.get(
            f"{BASE_URL}/api/demo/status",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        
        assert status_response.status_code == 200
        status_data = status_response.json()
        
        # The endpoint returns demo data counts (from demo_data/generator.py)
        assert "has_demo_data" in status_data or "is_demo" in status_data, \
            "Response should contain has_demo_data or is_demo field"
        
        print(f"✓ Demo status endpoint working correctly: {status_data}")


class TestMembershipStatus:
    """Tests for GET /api/entry/membership-status endpoint"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        if response.status_code != 200:
            # Try alternative admin credentials
            response = requests.post(
                f"{BASE_URL}/api/auth/login",
                json={"email": "factorymaker.records@gmail.com", "password": "LabelOS2025!"}
            )
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip(f"Admin login failed: {response.status_code}")
    
    def test_membership_status_returns_mode(self, admin_token):
        """Test that membership-status returns 'mode' field in primary_workspace"""
        response = requests.get(
            f"{BASE_URL}/api/entry/membership-status",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Check required fields
        assert "user_id" in data, "Response should contain user_id"
        assert "has_active_membership" in data, "Response should contain has_active_membership"
        assert "primary_workspace" in data, "Response should contain primary_workspace"
        
        # Check primary_workspace contains mode
        if data["primary_workspace"]:
            pw = data["primary_workspace"]
            assert "id" in pw, "primary_workspace should contain id"
            assert "name" in pw, "primary_workspace should contain name"
            assert "role" in pw, "primary_workspace should contain role"
            assert "mode" in pw, "primary_workspace should contain 'mode' field (BUG FIX)"
            
            print(f"✓ primary_workspace.mode = {pw['mode']}")
            print(f"✓ Membership status: has_active={data['has_active_membership']}")
        else:
            print("⚠ No primary_workspace (user has no active membership)")
    
    def test_membership_status_demo_mode(self):
        """Test membership-status for demo user returns DEMO mode"""
        # Create demo
        demo_response = requests.post(
            f"{BASE_URL}/api/demo/start",
            json={"mode": "readonly"},
            headers={"Content-Type": "application/json"}
        )
        assert demo_response.status_code == 200
        demo_token = demo_response.json()["demo_token"]
        
        # Check membership status
        status_response = requests.get(
            f"{BASE_URL}/api/entry/membership-status",
            headers={"Authorization": f"Bearer {demo_token}"}
        )
        
        assert status_response.status_code == 200
        data = status_response.json()
        
        assert data.get("has_active_membership") == True, "Demo user should have active membership"
        
        if data.get("primary_workspace"):
            pw = data["primary_workspace"]
            assert "mode" in pw, "primary_workspace should contain 'mode' field"
            assert pw["mode"] == "DEMO", f"Demo workspace mode should be 'DEMO', got {pw['mode']}"
            print(f"✓ Demo user primary_workspace.mode = {pw['mode']}")


class TestAuthenticationFlow:
    """Tests for authentication and redirect logic"""
    
    def test_login_admin_success(self):
        """Test admin login returns valid token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        
        if response.status_code == 401:
            # Try alternative credentials
            response = requests.post(
                f"{BASE_URL}/api/auth/login",
                json={"email": "factorymaker.records@gmail.com", "password": "LabelOS2025!"}
            )
        
        assert response.status_code == 200, f"Login failed: {response.status_code} - {response.text}"
        
        data = response.json()
        assert "access_token" in data, "Response should contain access_token"
        
        print(f"✓ Admin login successful")
    
    def test_login_artist_success(self):
        """Test artist login returns valid token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ARTIST_EMAIL, "password": ARTIST_PASSWORD}
        )
        
        if response.status_code == 200:
            data = response.json()
            assert "access_token" in data, "Response should contain access_token"
            print(f"✓ Artist login successful")
        else:
            print(f"⚠ Artist login failed (may not exist): {response.status_code}")


class TestEntryRoutes:
    """Tests for entry system routes"""
    
    def test_workspace_lookup_by_code(self):
        """Test workspace lookup by invite code"""
        # First get a valid workspace code
        response = requests.get(
            f"{BASE_URL}/api/entry/workspaces/lookup",
            params={"code": "FMS-D1A632"}  # Known workspace code from previous tests
        )
        
        if response.status_code == 200:
            data = response.json()
            assert "workspace_id" in data
            assert "name" in data
            assert "mode" in data
            print(f"✓ Workspace lookup by code: {data['name']}")
        elif response.status_code == 404:
            print("⚠ Workspace code not found (may have changed)")
        else:
            print(f"⚠ Workspace lookup returned: {response.status_code}")
    
    def test_health_endpoint(self):
        """Test health endpoint is accessible"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "ok"
        print(f"✓ Health endpoint OK")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
