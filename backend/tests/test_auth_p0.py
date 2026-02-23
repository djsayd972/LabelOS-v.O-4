"""
P0 Authentication Tests for LabelOS
Tests: Login, Forgot Password, Token validation, Navigation APIs
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://risk-simulation-hub.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = "factorymaker.records@gmail.com"
TEST_PASSWORD = "LabelOS2025"


class TestHealthCheck:
    """Health check tests - run first"""
    
    def test_api_health(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "service" in data
        print(f"Health check passed: {data}")


class TestLogin:
    """Login flow tests with tenant support"""
    
    def test_login_success(self):
        """Test successful login with valid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify token structure
        assert "access_token" in data
        assert "refresh_token" in data
        assert "token_type" in data
        assert data["token_type"] == "bearer"
        
        # Verify user data
        assert "user" in data
        user = data["user"]
        assert user["email"] == TEST_EMAIL
        assert "tenant_id" in user  # Critical: tenant_id must be present
        assert user["tenant_id"] is not None
        assert "role" in user
        assert "subscription_status" in user
        print(f"Login successful for user: {user['name']}, tenant_id: {user['tenant_id']}")
    
    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": "wrongpassword"}
        )
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print(f"Invalid login correctly rejected: {data['detail']}")
    
    def test_login_nonexistent_user(self):
        """Test login with non-existent user"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "nonexistent@example.com", "password": "anypassword"}
        )
        assert response.status_code == 401


class TestForgotPassword:
    """Forgot password flow tests"""
    
    def test_password_reset_request(self):
        """Test password reset request for existing user"""
        response = requests.post(
            f"{BASE_URL}/api/auth/password-reset",
            json={"email": TEST_EMAIL}
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        # Should not reveal if email exists (security)
        print(f"Password reset response: {data['message']}")
    
    def test_password_reset_nonexistent_email(self):
        """Test password reset for non-existent email (should still return 200)"""
        response = requests.post(
            f"{BASE_URL}/api/auth/password-reset",
            json={"email": "nonexistent@example.com"}
        )
        # Should return 200 to prevent email enumeration
        assert response.status_code == 200
        data = response.json()
        assert "message" in data


class TestAuthenticatedEndpoints:
    """Tests for authenticated endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_get_current_user(self, auth_token):
        """Test /api/auth/me endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == TEST_EMAIL
        assert "tenant_id" in data
        assert data["tenant_id"] is not None
        assert "role" in data
        print(f"Current user: {data['name']}, role: {data['role']}")
    
    def test_get_user_without_token(self):
        """Test /api/auth/me without token"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401


class TestDashboardAPIs:
    """Tests for dashboard data APIs"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        return response.json()["access_token"]
    
    def test_dashboard_stats(self, auth_token):
        """Test dashboard stats endpoint"""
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
        print(f"Dashboard stats: {data}")
    
    def test_get_artists(self, auth_token):
        """Test artists list endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/artists",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Artists count: {len(data)}")
    
    def test_get_projects(self, auth_token):
        """Test projects list endpoint"""
        response = requests.get(
            f"{BASE_URL}/api/projects",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Projects count: {len(data)}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
