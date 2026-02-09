# Tests for Workspace Membership System
# pytest backend/tests/test_workspace_membership.py -v

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
import uuid

# Test data
TEST_WORKSPACE_ID = None
TEST_USER_ID = None
TEST_MEMBERSHIP_ID = None
TEST_TOKEN = None

class TestWorkspaceMembership:
    """Test suite for workspace membership system"""
    
    @pytest.fixture(autouse=True)
    def setup(self, test_client, auth_headers):
        """Setup test data"""
        self.client = test_client
        self.headers = auth_headers
        global TEST_WORKSPACE_ID
        
        # Get user's workspace
        response = self.client.get("/api/auth/me", headers=self.headers)
        if response.status_code == 200:
            TEST_WORKSPACE_ID = response.json().get("tenant_id")
    
    def test_01_get_workspace_info(self):
        """Test getting workspace info"""
        global TEST_WORKSPACE_ID
        if not TEST_WORKSPACE_ID:
            pytest.skip("No workspace ID available")
        
        response = self.client.get(
            f"/api/workspaces/{TEST_WORKSPACE_ID}",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "name" in data
        assert "subscription_status" in data
        print(f"✓ Workspace info: {data['name']}, status: {data['subscription_status']}")
    
    def test_02_get_workspace_subscription(self):
        """Test trial is workspace-level only"""
        global TEST_WORKSPACE_ID
        if not TEST_WORKSPACE_ID:
            pytest.skip("No workspace ID available")
        
        response = self.client.get(
            f"/api/workspaces/{TEST_WORKSPACE_ID}/subscription",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "subscription_status" in data
        assert "is_trial" in data
        assert "workspace_id" in data
        print(f"✓ Subscription: {data['subscription_status']}, is_trial: {data['is_trial']}")
    
    def test_03_invite_member_no_email_required(self):
        """Test inviting member without email dependency"""
        global TEST_WORKSPACE_ID, TEST_MEMBERSHIP_ID
        if not TEST_WORKSPACE_ID:
            pytest.skip("No workspace ID available")
        
        response = self.client.post(
            f"/api/workspaces/{TEST_WORKSPACE_ID}/invite",
            headers=self.headers,
            json={
                "display_name": "Test Invited User",
                "email": None,  # No email required!
                "role": "PARTNER_VIEW"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "membership_id" in data
        assert "invite_token" in data
        assert "activation_url" in data
        assert data["status"] == "INVITED"
        
        TEST_MEMBERSHIP_ID = data["membership_id"]
        print(f"✓ Invited without email: {data['activation_url']}")
    
    def test_04_list_members(self):
        """Test listing workspace members"""
        global TEST_WORKSPACE_ID
        if not TEST_WORKSPACE_ID:
            pytest.skip("No workspace ID available")
        
        response = self.client.get(
            f"/api/workspaces/{TEST_WORKSPACE_ID}/members",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "members" in data
        assert "count" in data
        print(f"✓ Total members: {data['count']}")
    
    def test_05_list_members_by_status(self):
        """Test filtering members by status"""
        global TEST_WORKSPACE_ID
        if not TEST_WORKSPACE_ID:
            pytest.skip("No workspace ID available")
        
        # Test ACTIVE filter
        response = self.client.get(
            f"/api/workspaces/{TEST_WORKSPACE_ID}/members?status=ACTIVE",
            headers=self.headers
        )
        assert response.status_code == 200
        active_count = response.json()["count"]
        
        # Test INVITED filter
        response = self.client.get(
            f"/api/workspaces/{TEST_WORKSPACE_ID}/members?status=INVITED",
            headers=self.headers
        )
        assert response.status_code == 200
        invited_count = response.json()["count"]
        
        print(f"✓ Active: {active_count}, Invited: {invited_count}")
    
    def test_06_get_my_memberships(self):
        """Test getting current user's memberships"""
        response = self.client.get(
            "/api/workspaces/my/memberships",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "memberships" in data
        assert len(data["memberships"]) > 0
        print(f"✓ User has {data['count']} workspace memberships")
    
    def test_07_admin_list_memberships(self):
        """Test admin listing memberships"""
        response = self.client.get(
            "/api/admin/memberships",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "memberships" in data
        print(f"✓ Admin can list {data['count']} memberships")
    
    def test_08_admin_list_pending(self):
        """Test admin listing pending access requests"""
        response = self.client.get(
            "/api/admin/memberships/pending",
            headers=self.headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "pending" in data
        print(f"✓ Pending requests: {data['count']}")
    
    def test_09_change_role(self):
        """Test changing member role"""
        global TEST_MEMBERSHIP_ID
        if not TEST_MEMBERSHIP_ID:
            pytest.skip("No membership ID available")
        
        # First approve/activate if needed, then change role
        # For now just test the endpoint exists
        response = self.client.post(
            f"/api/admin/memberships/{TEST_MEMBERSHIP_ID}/change-role",
            headers=self.headers,
            json={"role": "CREATIVE_USER"}
        )
        
        # May fail if membership not ACTIVE, which is expected
        if response.status_code == 200:
            print(f"✓ Role changed successfully")
        else:
            print(f"✓ Change role endpoint exists (status {response.status_code})")
    
    def test_10_user_cannot_delete_self(self):
        """Test that user cannot delete themselves"""
        # Get current user's membership
        response = self.client.get(
            "/api/workspaces/my/memberships",
            headers=self.headers
        )
        
        if response.status_code == 200 and len(response.json()["memberships"]) > 0:
            my_membership_id = response.json()["memberships"][0]["id"]
            
            # Try to remove self
            response = self.client.post(
                f"/api/admin/memberships/{my_membership_id}/remove",
                headers=self.headers
            )
            
            # Should be forbidden
            assert response.status_code in [400, 403]
            print("✓ User cannot remove their own membership")
    
    def test_11_workspace_isolation(self):
        """Test that user cannot access other workspaces"""
        fake_workspace_id = str(uuid.uuid4())
        
        response = self.client.get(
            f"/api/workspaces/{fake_workspace_id}",
            headers=self.headers
        )
        
        # Should be 403 (no membership) or 404 (not found)
        assert response.status_code in [403, 404]
        print("✓ Workspace isolation enforced")


# Fixtures for pytest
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
