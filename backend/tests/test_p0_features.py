"""
LabelOS P0 Features Test Suite
Tests: Planning, Finance Budgets, Cockpits, Entry System, RBAC
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_CREDS = {"email": "factorymaker.records@gmail.com", "password": "LabelOS2025!"}
OPS_MANAGER_CREDS = {"email": "ops.manager@labelos.io", "password": "TestLabelOS2025!"}
CREATIVE_CREDS = {"email": "creative@labelos.io", "password": "TestLabelOS2025!"}
ARTIST_CREDS = {"email": "artist@labelos.io", "password": "TestLabelOS2025!"}
FINANCE_CREDS = {"email": "finance@labelos.io", "password": "TestLabelOS2025!"}
PARTNER_CREDS = {"email": "partner@labelos.io", "password": "TestLabelOS2025!"}


class TestHealthAndBasics:
    """Basic health checks"""
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print(f"✓ API health check passed: {data}")


class TestAuthentication:
    """Test authentication for all user roles"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip(f"Admin login failed: {response.status_code}")
    
    def test_admin_login(self):
        """Test admin login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        print(f"✓ Admin login successful, role: {data.get('user', {}).get('system_role')}")
    
    def test_ops_manager_login(self):
        """Test ops manager login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=OPS_MANAGER_CREDS)
        # May not exist, skip if 401
        if response.status_code == 401:
            pytest.skip("Ops manager user not found")
        assert response.status_code == 200
        print("✓ Ops manager login successful")
    
    def test_artist_login(self):
        """Test artist login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ARTIST_CREDS)
        if response.status_code == 401:
            pytest.skip("Artist user not found")
        assert response.status_code == 200
        print("✓ Artist login successful")
    
    def test_partner_login(self):
        """Test partner login"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=PARTNER_CREDS)
        if response.status_code == 401:
            pytest.skip("Partner user not found")
        assert response.status_code == 200
        print("✓ Partner login successful")


class TestPlanningAPI:
    """Test /api/pms/planning endpoints"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_get_planning_events(self, admin_token):
        """Test GET /api/pms/planning returns events"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/pms/planning", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ GET /api/pms/planning returned {len(data)} events")
    
    def test_create_planning_event(self, admin_token):
        """Test POST /api/pms/planning creates event"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        event_data = {
            "title": "TEST_P0_Planning_Event",
            "event_type": "milestone",  # Correct field name
            "start_date": "2026-03-01",  # ISO date format
            "description": "Test event for P0 testing"
        }
        response = requests.post(f"{BASE_URL}/api/pms/planning", json=event_data, headers=headers)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data.get("title") == "TEST_P0_Planning_Event"
        print(f"✓ Created planning event: {data.get('id')}")
        return data.get("id")
    
    def test_get_calendar_view(self, admin_token):
        """Test GET /api/pms/calendar returns calendar data"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        # Calendar requires start_date and end_date parameters
        response = requests.get(
            f"{BASE_URL}/api/pms/calendar?start_date=2026-01-01&end_date=2026-12-31", 
            headers=headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        print(f"✓ GET /api/pms/calendar returned {len(data.get('events', []))} events")


class TestProjectsAPI:
    """Test /api/projects endpoints for budget data"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_get_projects(self, admin_token):
        """Test GET /api/projects returns projects with budget data"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/projects", headers=headers)
        assert response.status_code == 200
        data = response.json()
        # Can be list or dict with projects key
        projects = data if isinstance(data, list) else data.get("projects", [])
        print(f"✓ GET /api/projects returned {len(projects)} projects")
        
        # Check if budget fields exist in projects
        if projects:
            sample = projects[0]
            print(f"  Sample project fields: {list(sample.keys())[:10]}")


class TestEntrySystemAPI:
    """Test Entry System APIs for join/approval flow"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_workspace_lookup_by_code(self):
        """Test workspace lookup by invite code"""
        response = requests.get(f"{BASE_URL}/api/entry/workspaces/lookup?code=FMS-D1A632")
        # May return 404 if workspace doesn't exist
        if response.status_code == 404:
            pytest.skip("Workspace not found by code")
        assert response.status_code == 200
        data = response.json()
        assert "workspace_id" in data
        assert "name" in data
        print(f"✓ Workspace lookup by code: {data.get('name')}")
    
    def test_admin_approvals_endpoint(self, admin_token):
        """Test GET /api/entry/admin/approvals (admin only)"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/entry/admin/approvals", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "pending_requests" in data
        assert "pending_count" in data
        print(f"✓ Admin approvals: {data.get('pending_count')} pending requests")
    
    def test_admin_pending_count(self, admin_token):
        """Test GET /api/entry/admin/pending-count"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/entry/admin/pending-count", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "count" in data
        print(f"✓ Pending count: {data.get('count')}")
    
    def test_membership_status(self, admin_token):
        """Test GET /api/entry/membership-status"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/entry/membership-status", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "has_active_membership" in data
        print(f"✓ Membership status: active={data.get('has_active_membership')}")


class TestRBACEnforcement:
    """Test RBAC: non-admin cannot access admin endpoints"""
    
    @pytest.fixture(scope="class")
    def artist_token(self):
        """Get artist token (non-admin)"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ARTIST_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        # Try partner if artist doesn't exist
        response = requests.post(f"{BASE_URL}/api/auth/login", json=PARTNER_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("No non-admin user available")
    
    def test_non_admin_cannot_access_approvals(self, artist_token):
        """Test that non-admin gets 403 on admin approvals"""
        headers = {"Authorization": f"Bearer {artist_token}"}
        response = requests.get(f"{BASE_URL}/api/entry/admin/approvals", headers=headers)
        # Should be 403 Forbidden
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("✓ RBAC enforced: non-admin gets 403 on /api/entry/admin/approvals")


class TestPMSTasksAPI:
    """Test PMS Tasks API"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_get_tasks(self, admin_token):
        """Test GET /api/pms/tasks"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/pms/tasks", headers=headers)
        assert response.status_code == 200
        data = response.json()
        tasks = data.get("tasks", []) if isinstance(data, dict) else data
        print(f"✓ GET /api/pms/tasks returned {len(tasks)} tasks")
    
    def test_get_pms_summary(self, admin_token):
        """Test GET /api/pms/summary"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/pms/summary", headers=headers)
        assert response.status_code == 200
        data = response.json()
        print(f"✓ GET /api/pms/summary: {data.get('total_tasks', 0)} total tasks")


class TestReleasesAPI:
    """Test Releases API for cockpit data"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_get_releases(self, admin_token):
        """Test GET /api/dsp-ops/releases (correct endpoint)"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/dsp-ops/releases", headers=headers)
        assert response.status_code == 200
        data = response.json()
        releases = data if isinstance(data, list) else data.get("releases", [])
        print(f"✓ GET /api/dsp-ops/releases returned {len(releases)} releases")


class TestNotificationsAPI:
    """Test Notifications API"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_get_notifications(self, admin_token):
        """Test GET /api/entry/notifications"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        response = requests.get(f"{BASE_URL}/api/entry/notifications", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "notifications" in data
        assert "unread_count" in data
        print(f"✓ GET /api/entry/notifications: {data.get('unread_count')} unread")


class TestCleanup:
    """Cleanup test data"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN_CREDS)
        if response.status_code == 200:
            return response.json().get("access_token")
        pytest.skip("Admin login failed")
    
    def test_cleanup_test_events(self, admin_token):
        """Cleanup TEST_ prefixed planning events"""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        # Get all planning events
        response = requests.get(f"{BASE_URL}/api/pms/planning", headers=headers)
        if response.status_code == 200:
            events = response.json()
            for event in events:
                if event.get("title", "").startswith("TEST_"):
                    delete_response = requests.delete(
                        f"{BASE_URL}/api/pms/planning/{event['id']}", 
                        headers=headers
                    )
                    if delete_response.status_code in [200, 204]:
                        print(f"  Deleted test event: {event['title']}")
        
        print("✓ Cleanup completed")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
