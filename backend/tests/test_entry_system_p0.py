# LabelOS P0 - Entry System Comprehensive Tests
# Tests for: /welcome, /join, /requests, /admin/approvals routes
# API endpoints: workspace lookup, join request, my-requests, admin approvals, approve/reject

import pytest
import requests
import json
import uuid
from datetime import datetime

API_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001') + "/api"

# Test credentials
ADMIN_EMAIL = "factorymaker.records@gmail.com"
ADMIN_PASSWORD = "LabelOS2025!"
ARTIST_EMAIL = "artist@labelos.io"
ARTIST_PASSWORD = "TestLabelOS2025!"
JOINER_EMAIL = "joiner.test@labelos.io"
JOINER_PASSWORD = "TestJoin2025!"
WORKSPACE_ID = "82768f08-a031-417e-9857-18481bd99e69"
INVITE_CODE = "FMS-D1A632"


class TestWorkspaceLookup:
    """Tests for GET /api/entry/workspaces/lookup"""
    
    def test_lookup_by_code_success(self):
        """Test workspace lookup by invite code returns correct data"""
        response = requests.get(
            f"{API_URL}/entry/workspaces/lookup",
            params={"code": INVITE_CODE}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "workspace_id" in data
        assert "name" in data
        assert "mode" in data
        assert "member_count" in data
        
        # Verify data values
        assert data["workspace_id"] == WORKSPACE_ID
        assert data["name"] == "Factory Maker Studio"
        assert isinstance(data["member_count"], int)
    
    def test_lookup_by_name_success(self):
        """Test workspace lookup by name returns correct data"""
        response = requests.get(
            f"{API_URL}/entry/workspaces/lookup",
            params={"name": "Factory Maker Studio"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["workspace_id"] == WORKSPACE_ID
        assert data["name"] == "Factory Maker Studio"
    
    def test_lookup_not_found(self):
        """Test workspace lookup returns 404 for non-existent workspace"""
        response = requests.get(
            f"{API_URL}/entry/workspaces/lookup",
            params={"code": "INVALID-CODE-123"}
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_lookup_no_params(self):
        """Test workspace lookup returns 400 when no params provided"""
        response = requests.get(f"{API_URL}/entry/workspaces/lookup")
        assert response.status_code == 400
    
    def test_lookup_no_sensitive_data(self):
        """Test workspace lookup does not expose sensitive data"""
        response = requests.get(
            f"{API_URL}/entry/workspaces/lookup",
            params={"code": INVITE_CODE}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should NOT expose sensitive data
        assert "invite_code" not in data
        assert "billing" not in data
        assert "api_key" not in data
        assert "stripe" not in data


class TestMembershipStatus:
    """Tests for GET /api/entry/membership-status"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        response = requests.post(f"{API_URL}/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        self.admin_token = response.json()["access_token"]
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_membership_status_authenticated(self):
        """Test membership status returns correct info for authenticated user"""
        response = requests.get(
            f"{API_URL}/entry/membership-status",
            headers=self.admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "user_id" in data
        assert "has_active_membership" in data
        assert "has_pending_only" in data
        assert "has_demo" in data
        assert "no_memberships" in data
        assert "primary_workspace" in data
        assert "active_count" in data
        assert "pending_count" in data
        
        # Admin should have active membership
        assert data["has_active_membership"] == True
        assert data["active_count"] >= 1
    
    def test_membership_status_unauthenticated(self):
        """Test membership status requires authentication"""
        response = requests.get(f"{API_URL}/entry/membership-status")
        assert response.status_code == 401


class TestMyRequests:
    """Tests for GET /api/entry/memberships/my-requests"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        response = requests.post(f"{API_URL}/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        self.admin_token = response.json()["access_token"]
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_my_requests_structure(self):
        """Test my requests returns correct structure"""
        response = requests.get(
            f"{API_URL}/entry/memberships/my-requests",
            headers=self.admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "pending" in data
        assert "rejected" in data
        assert "active" in data
        assert "invited" in data
        assert "has_active" in data
        assert "has_pending" in data
        
        # All should be lists
        assert isinstance(data["pending"], list)
        assert isinstance(data["rejected"], list)
        assert isinstance(data["active"], list)
        assert isinstance(data["invited"], list)
    
    def test_my_requests_unauthenticated(self):
        """Test my requests requires authentication"""
        response = requests.get(f"{API_URL}/entry/memberships/my-requests")
        assert response.status_code == 401


class TestAdminApprovals:
    """Tests for admin approvals endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        # Login as admin
        response = requests.post(f"{API_URL}/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        self.admin_token = response.json()["access_token"]
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
        
        # Login as artist (non-admin)
        response = requests.post(f"{API_URL}/auth/login", json={
            "email": ARTIST_EMAIL,
            "password": ARTIST_PASSWORD
        })
        if response.status_code == 200:
            self.artist_token = response.json()["access_token"]
            self.artist_headers = {"Authorization": f"Bearer {self.artist_token}"}
        else:
            self.artist_token = None
            self.artist_headers = None
    
    def test_admin_approvals_center(self):
        """Test admin approvals center returns correct data"""
        response = requests.get(
            f"{API_URL}/entry/admin/approvals",
            headers=self.admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "workspace_id" in data
        assert "pending_requests" in data
        assert "pending_count" in data
        assert "invited_not_activated" in data
        assert "invited_count" in data
        assert "active_members_summary" in data
        
        # Verify data types
        assert isinstance(data["pending_requests"], list)
        assert isinstance(data["pending_count"], int)
        assert isinstance(data["invited_not_activated"], list)
        assert isinstance(data["active_members_summary"], dict)
    
    def test_admin_approvals_tenant_isolation(self):
        """Test that approvals only show requests for the same workspace"""
        response = requests.get(
            f"{API_URL}/entry/admin/approvals",
            headers=self.admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # All pending requests should be for the same workspace
        for request in data["pending_requests"]:
            assert request["workspace_id"] == WORKSPACE_ID
        
        # All invited should be for the same workspace
        for invite in data["invited_not_activated"]:
            assert invite["workspace_id"] == WORKSPACE_ID
    
    def test_admin_approvals_unauthorized_role(self):
        """Test that non-admin roles cannot access approvals"""
        if not self.artist_headers:
            pytest.skip("Artist account not available")
        
        response = requests.get(
            f"{API_URL}/entry/admin/approvals",
            headers=self.artist_headers
        )
        assert response.status_code == 403
        assert "admin" in response.json()["detail"].lower()
    
    def test_admin_approvals_unauthenticated(self):
        """Test admin approvals requires authentication"""
        response = requests.get(f"{API_URL}/entry/admin/approvals")
        assert response.status_code == 401


class TestAdminPendingCount:
    """Tests for GET /api/entry/admin/pending-count"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        response = requests.post(f"{API_URL}/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        self.admin_token = response.json()["access_token"]
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_pending_count_structure(self):
        """Test pending count returns correct structure"""
        response = requests.get(
            f"{API_URL}/entry/admin/pending-count",
            headers=self.admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "count" in data
        assert isinstance(data["count"], int)
        assert data["count"] >= 0


class TestApproveReject:
    """Tests for approve/reject endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        response = requests.post(f"{API_URL}/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        self.admin_token = response.json()["access_token"]
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_approve_not_found(self):
        """Test approve returns 404 for non-existent membership"""
        response = requests.post(
            f"{API_URL}/entry/admin/approvals/non-existent-id/approve",
            headers=self.admin_headers,
            json={"role": "PARTNER_VIEW"}
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_reject_not_found(self):
        """Test reject returns 404 for non-existent membership"""
        response = requests.post(
            f"{API_URL}/entry/admin/approvals/non-existent-id/reject",
            headers=self.admin_headers
        )
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_approve_unauthenticated(self):
        """Test approve requires authentication"""
        response = requests.post(
            f"{API_URL}/entry/admin/approvals/some-id/approve",
            json={"role": "PARTNER_VIEW"}
        )
        assert response.status_code == 401
    
    def test_reject_unauthenticated(self):
        """Test reject requires authentication"""
        response = requests.post(
            f"{API_URL}/entry/admin/approvals/some-id/reject"
        )
        assert response.status_code == 401


class TestNotifications:
    """Tests for notifications endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test fixtures"""
        response = requests.post(f"{API_URL}/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        self.admin_token = response.json()["access_token"]
        self.admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
    
    def test_notifications_structure(self):
        """Test notifications returns correct structure"""
        response = requests.get(
            f"{API_URL}/entry/notifications",
            headers=self.admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "notifications" in data
        assert "unread_count" in data
        assert isinstance(data["notifications"], list)
        assert isinstance(data["unread_count"], int)
    
    def test_notifications_unauthenticated(self):
        """Test notifications requires authentication"""
        response = requests.get(f"{API_URL}/entry/notifications")
        assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
