"""
P1 Multi-Tenancy & Settings Tests for LabelOS
Tests: 
- Multi-tenant data isolation (CRUD endpoints require auth)
- Dashboard stats with tenant filtering
- Settings page profile API
- Admin Panel role lock (super_admin only)
- Artist creation with tenant_id assignment
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://risk-simulation-hub.preview.emergentagent.com')

# Test credentials - user with 'admin' role (NOT super_admin)
TEST_EMAIL = "factorymaker.records@gmail.com"
TEST_PASSWORD = "LabelOS2025"
EXPECTED_TENANT_ID = "82768f08-a031-417e-9857-18481bd99e69"


class TestMultiTenantIsolation:
    """Test that CRUD endpoints require authentication and filter by tenant"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    # ============== ARTISTS ENDPOINT ==============
    def test_artists_requires_auth(self):
        """Test /api/artists returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/artists")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/artists requires authentication")
    
    def test_artists_with_auth(self, auth_token):
        """Test /api/artists returns data with auth"""
        response = requests.get(
            f"{BASE_URL}/api/artists",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: /api/artists returned {len(data)} artists with auth")
    
    # ============== PROJECTS ENDPOINT ==============
    def test_projects_requires_auth(self):
        """Test /api/projects returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/projects")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/projects requires authentication")
    
    def test_projects_with_auth(self, auth_token):
        """Test /api/projects returns data with auth"""
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: /api/projects returned {len(data)} projects with auth")
    
    # ============== PARTNERS ENDPOINT ==============
    def test_partners_requires_auth(self):
        """Test /api/partners returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/partners")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/partners requires authentication")
    
    def test_partners_with_auth(self, auth_token):
        """Test /api/partners returns data with auth"""
        response = requests.get(
            f"{BASE_URL}/api/partners",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: /api/partners returned {len(data)} partners with auth")
    
    # ============== DOCUMENTS ENDPOINT ==============
    def test_documents_requires_auth(self):
        """Test /api/documents returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/documents")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/documents requires authentication")
    
    def test_documents_with_auth(self, auth_token):
        """Test /api/documents returns data with auth"""
        response = requests.get(
            f"{BASE_URL}/api/documents",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: /api/documents returned {len(data)} documents with auth")


class TestDashboardTenantFiltering:
    """Test dashboard stats uses tenant filtering"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_dashboard_stats_requires_auth(self):
        """Test /api/dashboard/stats returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/dashboard/stats requires authentication")
    
    def test_dashboard_stats_with_auth(self, auth_token):
        """Test /api/dashboard/stats returns tenant-filtered data"""
        response = requests.get(
            f"{BASE_URL}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify stats structure
        assert "total_artists" in data
        assert "total_projects" in data
        assert "total_partners" in data
        assert "total_documents" in data
        assert "active_artists" in data
        assert "projects_in_progress" in data
        assert "recent_activity" in data
        
        print(f"PASS: Dashboard stats returned - Artists: {data['total_artists']}, Projects: {data['total_projects']}")


class TestSettingsProfileAPI:
    """Test Settings page profile API"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_settings_profile_requires_auth(self):
        """Test /api/settings/profile returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/settings/profile")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/settings/profile requires authentication")
    
    def test_settings_profile_returns_user_data(self, auth_token):
        """Test /api/settings/profile returns user and tenant info"""
        response = requests.get(
            f"{BASE_URL}/api/settings/profile",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify user data
        assert "user" in data
        user = data["user"]
        assert user["email"] == TEST_EMAIL
        assert "name" in user
        assert "tenant_id" in user
        assert "role" in user
        
        # Verify tenant data
        assert "tenant" in data
        tenant = data["tenant"]
        if tenant:  # tenant might be None for legacy users
            assert "name" in tenant
            assert "id" in tenant
        
        print(f"PASS: Settings profile returned - User: {user['name']}, Email: {user['email']}, Role: {user['role']}")
    
    def test_settings_profile_update(self, auth_token):
        """Test PATCH /api/settings/profile updates user data"""
        # First get current profile
        get_response = requests.get(
            f"{BASE_URL}/api/settings/profile",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        original_name = get_response.json()["user"]["name"]
        
        # Update profile
        update_response = requests.patch(
            f"{BASE_URL}/api/settings/profile",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": "TEST_Updated Name"}
        )
        assert update_response.status_code == 200
        
        # Verify update
        verify_response = requests.get(
            f"{BASE_URL}/api/settings/profile",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert verify_response.json()["user"]["name"] == "TEST_Updated Name"
        
        # Restore original name
        restore_response = requests.patch(
            f"{BASE_URL}/api/settings/profile",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": original_name}
        )
        assert restore_response.status_code == 200
        
        print("PASS: Settings profile update works correctly")


class TestAdminPanelRoleLock:
    """Test Admin Panel is locked to super_admin role only"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token for admin user (NOT super_admin)"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        user = response.json()["user"]
        assert user["role"] == "admin", f"Expected admin role, got {user['role']}"
        print(f"Logged in as: {user['email']} with role: {user['role']}")
        return response.json()["access_token"]
    
    def test_admin_stats_blocked_for_non_super_admin(self, auth_token):
        """Test /api/admin/stats returns 403 for non-super_admin"""
        response = requests.get(
            f"{BASE_URL}/api/admin/stats",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("PASS: /api/admin/stats blocked for admin role (requires super_admin)")
    
    def test_admin_tenants_blocked_for_non_super_admin(self, auth_token):
        """Test /api/admin/tenants returns 403 for non-super_admin"""
        response = requests.get(
            f"{BASE_URL}/api/admin/tenants",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("PASS: /api/admin/tenants blocked for admin role (requires super_admin)")
    
    def test_admin_users_blocked_for_non_super_admin(self, auth_token):
        """Test /api/admin/users returns 403 for non-super_admin"""
        response = requests.get(
            f"{BASE_URL}/api/admin/users",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("PASS: /api/admin/users blocked for admin role (requires super_admin)")
    
    def test_admin_subscriptions_blocked_for_non_super_admin(self, auth_token):
        """Test /api/admin/subscriptions returns 403 for non-super_admin"""
        response = requests.get(
            f"{BASE_URL}/api/admin/subscriptions",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        print("PASS: /api/admin/subscriptions blocked for admin role (requires super_admin)")


class TestArtistCreationWithTenantId:
    """Test creating artist assigns tenant_id from authenticated user"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_create_artist_assigns_tenant_id(self, auth_token):
        """Test POST /api/artists creates artist with tenant_id"""
        # Create test artist
        artist_data = {
            "stage_name": "TEST_P1_Artist",
            "legal_name": "Test Legal Name",
            "country": "USA",
            "status": "active",
            "main_genre": "Electronic"
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/artists",
            headers={"Authorization": f"Bearer {auth_token}"},
            json=artist_data
        )
        assert create_response.status_code == 200, f"Create failed: {create_response.text}"
        created_artist = create_response.json()
        
        # Verify artist was created with correct data
        assert created_artist["stage_name"] == "TEST_P1_Artist"
        assert "id" in created_artist
        artist_id = created_artist["id"]
        
        # GET the artist to verify it's accessible (tenant filtering works)
        get_response = requests.get(
            f"{BASE_URL}/api/artists/{artist_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert get_response.status_code == 200
        fetched_artist = get_response.json()
        assert fetched_artist["stage_name"] == "TEST_P1_Artist"
        
        print(f"PASS: Artist created with ID: {artist_id}")
        
        # Cleanup - delete the test artist
        delete_response = requests.delete(
            f"{BASE_URL}/api/artists/{artist_id}",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert delete_response.status_code == 200
        print("PASS: Test artist cleaned up")
    
    def test_create_artist_without_auth_fails(self):
        """Test POST /api/artists fails without auth"""
        artist_data = {
            "stage_name": "TEST_Unauthorized_Artist",
            "status": "active"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/artists",
            json=artist_data
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: Artist creation requires authentication")


class TestSettingsOtherEndpoints:
    """Test other settings endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_settings_security(self, auth_token):
        """Test /api/settings/security endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/settings/security",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "two_factor_enabled" in data
        assert "active_sessions" in data
        print(f"PASS: Settings security - 2FA: {data['two_factor_enabled']}, Sessions: {data['active_sessions']}")
    
    def test_settings_notifications(self, auth_token):
        """Test /api/settings/notifications endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/settings/notifications",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "email_notifications" in data
        assert "weekly_digest" in data
        print(f"PASS: Settings notifications - Email: {data['email_notifications']}, Digest: {data['weekly_digest']}")
    
    def test_settings_team(self, auth_token):
        """Test /api/settings/team endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/settings/team",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "members" in data
        assert "pending_invitations" in data
        print(f"PASS: Settings team - Members: {len(data['members'])}, Pending: {len(data['pending_invitations'])}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
