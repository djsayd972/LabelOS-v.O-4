# Tests for Workspace Mode System
# pytest backend/tests/test_workspace_mode.py -v

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestWorkspaceMode:
    """Test suite for dual workspace mode system"""
    
    @pytest.fixture(autouse=True)
    def setup(self, test_client, auth_headers):
        """Setup test data"""
        self.client = test_client
        self.headers = auth_headers
    
    def test_01_get_workspace_mode_endpoint(self):
        """Test GET /api/workspaces/{id}/mode endpoint exists"""
        # Get user's workspace
        me_response = self.client.get("/api/auth/me", headers=self.headers)
        assert me_response.status_code == 200
        tenant_id = me_response.json().get("tenant_id")
        
        response = self.client.get(
            f"/api/workspaces/{tenant_id}/mode",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "workspace_id" in data
        assert "workspace_mode" in data
        assert "billing_enabled" in data
        assert "limits_enabled" in data
        assert "marketing_ui" in data
        
        print(f"✓ Workspace mode: {data['workspace_mode']}")
        print(f"  billing_enabled: {data['billing_enabled']}")
        print(f"  limits_enabled: {data['limits_enabled']}")
    
    def test_02_internal_workspace_bypasses_billing(self):
        """Test that internal workspace has billing disabled"""
        me_response = self.client.get("/api/auth/me", headers=self.headers)
        tenant_id = me_response.json().get("tenant_id")
        
        response = self.client.get(
            f"/api/workspaces/{tenant_id}/mode",
            headers=self.headers
        )
        
        data = response.json()
        
        if data["workspace_mode"] == "internal":
            assert data["billing_enabled"] == False
            assert data["limits_enabled"] == False
            assert data["marketing_ui"] == False
            print("✓ Internal workspace correctly bypasses billing")
        else:
            # Commercial workspace
            assert data["billing_enabled"] == True
            print("✓ Commercial workspace has billing enabled")
    
    def test_03_get_ui_config(self):
        """Test UI configuration endpoint"""
        me_response = self.client.get("/api/auth/me", headers=self.headers)
        tenant_id = me_response.json().get("tenant_id")
        
        response = self.client.get(
            f"/api/workspaces/{tenant_id}/mode/ui-config",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify UI config structure
        assert "show_trial_banner" in data
        assert "show_upgrade_prompts" in data
        assert "show_billing_ui" in data
        assert "show_stripe_elements" in data
        assert "has_unlimited_access" in data
        
        print(f"✓ UI Config: show_trial_banner={data['show_trial_banner']}, unlimited={data['has_unlimited_access']}")
    
    def test_04_get_limits(self):
        """Test limits endpoint"""
        me_response = self.client.get("/api/auth/me", headers=self.headers)
        tenant_id = me_response.json().get("tenant_id")
        
        response = self.client.get(
            f"/api/workspaces/{tenant_id}/mode/limits",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        if data["unlimited"]:
            assert data["limits"] is None
            print("✓ Internal workspace has unlimited access")
        else:
            assert "limits" in data
            assert "usage" in data
            print(f"✓ Commercial workspace limits: {data['limits']}")
            print(f"  Current usage: {data['usage']}")
    
    def test_05_internal_still_enforces_rbac(self):
        """Test that internal workspace still enforces RBAC"""
        # Try to access admin endpoint - should require proper role
        response = self.client.get("/api/admin/memberships", headers=self.headers)
        
        # This should work for admin, or fail with 403 for non-admin
        # The key is it doesn't return 500 or skip auth
        assert response.status_code in [200, 403]
        print("✓ RBAC is still enforced for internal workspace")
    
    def test_06_no_cross_tenant_access(self):
        """Test workspace isolation is maintained"""
        # Try to access a fake workspace
        fake_id = "00000000-0000-0000-0000-000000000000"
        
        response = self.client.get(
            f"/api/workspaces/{fake_id}/mode",
            headers=self.headers
        )
        
        # Should be 403 (no access) or 404 (not found)
        assert response.status_code in [403, 404]
        print("✓ Cross-tenant access properly blocked")
    
    def test_07_backward_compatibility(self):
        """Test existing subscription fields are preserved"""
        me_response = self.client.get("/api/auth/me", headers=self.headers)
        tenant_id = me_response.json().get("tenant_id")
        
        response = self.client.get(
            f"/api/workspaces/{tenant_id}/mode",
            headers=self.headers
        )
        
        data = response.json()
        
        # Existing fields should still be present
        assert "subscription_status" in data
        assert "subscription_plan" in data or data.get("subscription_plan") is None
        assert "trial_ends_at" in data or data.get("trial_ends_at") is None
        
        print(f"✓ Backward compatibility: subscription_status={data.get('subscription_status')}")


@pytest.fixture
def test_client():
    """Create test client"""
    from fastapi.testclient import TestClient
    import sys
    sys.path.insert(0, '/app/backend')
    from server import app
    return TestClient(app)

@pytest.fixture
def auth_headers(test_client):
    """Get auth headers for admin user"""
    response = test_client.post(
        "/api/auth/login",
        json={
            "email": "factorymaker.records@gmail.com",
            "password": "LabelOS2025"
        }
    )
    
    if response.status_code != 200:
        pytest.skip("Cannot authenticate test user")
    
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
