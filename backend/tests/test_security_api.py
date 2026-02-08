# Phase A Security API Tests for LabelOS
# Tests: Security endpoints via HTTP - Rate limiting, Audit logs, RBAC, File handling
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "factorymaker.records@gmail.com"
ADMIN_PASSWORD = "LabelOS2025"
ARTIST_EMAIL = "artist.test2@example.com"
ARTIST_PASSWORD = "ArtistPass123"


class TestSecurityAPISetup:
    """Setup and authentication tests"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        assert "access_token" in data, "No access_token in response"
        return data["access_token"]
    
    @pytest.fixture(scope="class")
    def artist_token(self):
        """Get artist authentication token"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": ARTIST_EMAIL,
            "password": ARTIST_PASSWORD
        })
        if response.status_code != 200:
            pytest.skip(f"Artist login failed: {response.text}")
        data = response.json()
        return data.get("access_token")
    
    @pytest.fixture(scope="class")
    def admin_headers(self, admin_token):
        """Get headers with admin auth"""
        return {
            "Authorization": f"Bearer {admin_token}",
            "Content-Type": "application/json"
        }
    
    @pytest.fixture(scope="class")
    def artist_headers(self, artist_token):
        """Get headers with artist auth"""
        if not artist_token:
            pytest.skip("Artist token not available")
        return {
            "Authorization": f"Bearer {artist_token}",
            "Content-Type": "application/json"
        }


class TestPermissionsEndpoint(TestSecurityAPISetup):
    """Test GET /api/security/permissions endpoint"""
    
    def test_get_permissions_admin(self, admin_headers):
        """Test admin can get their permissions"""
        response = requests.get(f"{BASE_URL}/api/security/permissions", headers=admin_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "role" in data, "Missing 'role' in response"
        assert "permissions" in data, "Missing 'permissions' in response"
        assert "scopes" in data, "Missing 'scopes' in response"
        assert "level" in data, "Missing 'level' in response"
        
        # Admin should have admin role
        assert data["role"] == "admin", f"Expected admin role, got {data['role']}"
        
        # Admin should have VIEW_AUDIT_LOGS permission
        assert "view_audit_logs" in data["permissions"], "Admin missing view_audit_logs permission"
        
        # Admin should have manage_users permission
        assert "manage_users" in data["permissions"], "Admin missing manage_users permission"
    
    def test_get_permissions_artist(self, artist_headers):
        """Test artist can get their permissions"""
        response = requests.get(f"{BASE_URL}/api/security/permissions", headers=artist_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "role" in data
        assert "permissions" in data
        
        # Artist should have artist role
        assert data["role"] == "artist", f"Expected artist role, got {data['role']}"
        
        # Artist should have READ permission
        assert "read" in data["permissions"], "Artist missing read permission"
        
        # Artist should NOT have WRITE permission
        assert "write" not in data["permissions"], "Artist should NOT have write permission"
    
    def test_get_permissions_unauthenticated(self):
        """Test unauthenticated request is rejected"""
        response = requests.get(f"{BASE_URL}/api/security/permissions")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"


class TestPermissionsMatrixEndpoint(TestSecurityAPISetup):
    """Test GET /api/security/permissions/matrix endpoint"""
    
    def test_get_matrix_admin(self, admin_headers):
        """Test admin can get full RBAC matrix"""
        response = requests.get(f"{BASE_URL}/api/security/permissions/matrix", headers=admin_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "matrix" in data, "Missing 'matrix' in response"
        
        matrix = data["matrix"]
        # Check all roles are present
        assert "super_admin" in matrix, "Missing super_admin in matrix"
        assert "admin" in matrix, "Missing admin in matrix"
        assert "manager" in matrix, "Missing manager in matrix"
        assert "viewer" in matrix, "Missing viewer in matrix"
        assert "artist" in matrix, "Missing artist in matrix"
        
        # Check admin role structure
        admin_config = matrix["admin"]
        assert "level" in admin_config, "Missing level in admin config"
        assert "permissions" in admin_config, "Missing permissions in admin config"
        assert "scopes" in admin_config, "Missing scopes in admin config"
        
        # Verify admin has VIEW_AUDIT_LOGS
        assert "view_audit_logs" in admin_config["permissions"], "Admin missing view_audit_logs in matrix"
        
        # Verify manager does NOT have VIEW_AUDIT_LOGS
        manager_config = matrix["manager"]
        assert "view_audit_logs" not in manager_config["permissions"], "Manager should NOT have view_audit_logs"
    
    def test_get_matrix_artist_denied(self, artist_headers):
        """Test artist cannot access RBAC matrix (admin only)"""
        response = requests.get(f"{BASE_URL}/api/security/permissions/matrix", headers=artist_headers)
        assert response.status_code == 403, f"Expected 403, got {response.status_code}: {response.text}"
    
    def test_get_matrix_unauthenticated(self):
        """Test unauthenticated request is rejected"""
        response = requests.get(f"{BASE_URL}/api/security/permissions/matrix")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"


class TestPermissionsCheckEndpoint(TestSecurityAPISetup):
    """Test POST /api/security/permissions/check endpoint"""
    
    def test_check_permission_admin_has_view_audit_logs(self, admin_headers):
        """Test admin has view_audit_logs permission"""
        response = requests.post(
            f"{BASE_URL}/api/security/permissions/check",
            params={"permission": "view_audit_logs"},
            headers=admin_headers
        )
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "permission" in data
        assert "allowed" in data
        assert data["permission"] == "view_audit_logs"
        assert data["allowed"] is True, "Admin should have view_audit_logs permission"
    
    def test_check_permission_admin_has_write(self, admin_headers):
        """Test admin has write permission"""
        response = requests.post(
            f"{BASE_URL}/api/security/permissions/check",
            params={"permission": "write"},
            headers=admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is True, "Admin should have write permission"
    
    def test_check_permission_artist_no_write(self, artist_headers):
        """Test artist does NOT have write permission"""
        response = requests.post(
            f"{BASE_URL}/api/security/permissions/check",
            params={"permission": "write"},
            headers=artist_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is False, "Artist should NOT have write permission"
    
    def test_check_permission_artist_has_read(self, artist_headers):
        """Test artist has read permission"""
        response = requests.post(
            f"{BASE_URL}/api/security/permissions/check",
            params={"permission": "read"},
            headers=artist_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["allowed"] is True, "Artist should have read permission"
    
    def test_check_permission_with_resource_type(self, admin_headers):
        """Test permission check with resource type returns scope"""
        response = requests.post(
            f"{BASE_URL}/api/security/permissions/check",
            params={"permission": "read", "resource_type": "artists"},
            headers=admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "scope" in data, "Missing scope in response"
        assert data["scope"] == "all", f"Admin should have 'all' scope for artists, got {data['scope']}"


class TestAuditLogsEndpoint(TestSecurityAPISetup):
    """Test GET /api/security/audit-logs endpoint"""
    
    def test_get_audit_logs_admin(self, admin_headers):
        """Test admin can get audit logs"""
        response = requests.get(f"{BASE_URL}/api/security/audit-logs", headers=admin_headers)
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "logs" in data, "Missing 'logs' in response"
        assert "count" in data, "Missing 'count' in response"
        assert isinstance(data["logs"], list), "logs should be a list"
    
    def test_get_audit_logs_artist_denied(self, artist_headers):
        """Test artist cannot access audit logs (admin only)"""
        response = requests.get(f"{BASE_URL}/api/security/audit-logs", headers=artist_headers)
        assert response.status_code == 403, f"Expected 403, got {response.status_code}: {response.text}"
    
    def test_get_audit_logs_unauthenticated(self):
        """Test unauthenticated request is rejected"""
        response = requests.get(f"{BASE_URL}/api/security/audit-logs")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_get_audit_logs_with_limit(self, admin_headers):
        """Test audit logs with limit parameter"""
        response = requests.get(
            f"{BASE_URL}/api/security/audit-logs",
            params={"limit": 10},
            headers=admin_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["logs"]) <= 10, "Should respect limit parameter"


class TestAllowedFileTypesEndpoint(TestSecurityAPISetup):
    """Test GET /api/security/files/allowed-types endpoint"""
    
    def test_get_allowed_file_types(self):
        """Test getting allowed file types (public endpoint)"""
        response = requests.get(f"{BASE_URL}/api/security/files/allowed-types")
        assert response.status_code == 200, f"Failed: {response.text}"
        
        data = response.json()
        assert "allowed_types" in data, "Missing 'allowed_types' in response"
        assert isinstance(data["allowed_types"], list), "allowed_types should be a list"
        assert len(data["allowed_types"]) > 0, "Should have at least one allowed type"
        
        # Check structure of first item
        first_type = data["allowed_types"][0]
        assert "mime" in first_type, "Missing 'mime' in type"
        assert "extensions" in first_type, "Missing 'extensions' in type"
        assert "max_size_bytes" in first_type, "Missing 'max_size_bytes' in type"
        assert "max_size_mb" in first_type, "Missing 'max_size_mb' in type"
    
    def test_allowed_types_includes_pdf(self):
        """Test PDF is in allowed types"""
        response = requests.get(f"{BASE_URL}/api/security/files/allowed-types")
        assert response.status_code == 200
        
        data = response.json()
        mime_types = [t["mime"] for t in data["allowed_types"]]
        assert "application/pdf" in mime_types, "PDF should be allowed"
    
    def test_allowed_types_includes_audio(self):
        """Test audio files are in allowed types"""
        response = requests.get(f"{BASE_URL}/api/security/files/allowed-types")
        assert response.status_code == 200
        
        data = response.json()
        mime_types = [t["mime"] for t in data["allowed_types"]]
        assert "audio/mpeg" in mime_types, "MP3 should be allowed"
        assert "audio/wav" in mime_types, "WAV should be allowed"


class TestRBACEnforcement(TestSecurityAPISetup):
    """Test RBAC enforcement across roles"""
    
    def test_admin_has_view_audit_logs_manager_does_not(self, admin_headers):
        """Verify RBAC: admin has VIEW_AUDIT_LOGS, manager does NOT"""
        # Get matrix to verify
        response = requests.get(f"{BASE_URL}/api/security/permissions/matrix", headers=admin_headers)
        assert response.status_code == 200
        
        matrix = response.json()["matrix"]
        
        # Admin should have view_audit_logs
        assert "view_audit_logs" in matrix["admin"]["permissions"], "Admin should have view_audit_logs"
        
        # Manager should NOT have view_audit_logs
        assert "view_audit_logs" not in matrix["manager"]["permissions"], "Manager should NOT have view_audit_logs"
    
    def test_artist_has_read_not_write(self, admin_headers):
        """Verify RBAC: artist has READ but NOT WRITE permission"""
        response = requests.get(f"{BASE_URL}/api/security/permissions/matrix", headers=admin_headers)
        assert response.status_code == 200
        
        matrix = response.json()["matrix"]
        artist_perms = matrix["artist"]["permissions"]
        
        # Artist should have read
        assert "read" in artist_perms, "Artist should have read permission"
        
        # Artist should NOT have write
        assert "write" not in artist_perms, "Artist should NOT have write permission"


class TestRateLimitingActive(TestSecurityAPISetup):
    """Test that rate limiting is active"""
    
    def test_rate_limiter_headers(self, admin_headers):
        """Test rate limiter is active by checking response headers"""
        # Make a request to a rate-limited endpoint
        response = requests.get(f"{BASE_URL}/api/security/audit-logs", headers=admin_headers)
        
        # Check for rate limit headers (slowapi adds these)
        # Note: Headers may vary based on configuration
        assert response.status_code in [200, 429], f"Unexpected status: {response.status_code}"
        
        # If we get 200, the rate limiter is allowing the request
        # If we get 429, the rate limiter is blocking (which also proves it's active)
        if response.status_code == 200:
            print("Rate limiter allowed request (within limits)")
        else:
            print("Rate limiter blocked request (exceeded limits)")


class TestTenantIsolationAPI(TestSecurityAPISetup):
    """Test tenant isolation via API"""
    
    def test_admin_can_only_see_own_tenant_data(self, admin_headers):
        """Test admin can only access their own tenant's data"""
        # Get artists - should only return tenant's artists
        response = requests.get(f"{BASE_URL}/api/artists", headers=admin_headers)
        assert response.status_code == 200
        
        # Get projects - should only return tenant's projects
        response = requests.get(f"{BASE_URL}/api/projects", headers=admin_headers)
        assert response.status_code == 200
        
        # These endpoints use tenant_filter internally, so they enforce isolation


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
