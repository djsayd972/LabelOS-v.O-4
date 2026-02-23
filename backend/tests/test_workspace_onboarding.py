"""
Workspace & Onboarding API Tests for LabelOS Phase 1
Tests:
- Workspace current endpoint
- Workspace limits endpoint
- Onboarding progress endpoint
- Demo data seeding
- Onboarding step completion
- Onboarding skip functionality
- Resource limit checking
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://risk-simulation-hub.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = "factorymaker.records@gmail.com"
TEST_PASSWORD = "LabelOS2025"


class TestWorkspaceAPIs:
    """Test Workspace API endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    # ============== /api/workspace/current ==============
    def test_workspace_current_requires_auth(self):
        """Test /api/workspace/current returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/workspace/current")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/workspace/current requires authentication")
    
    def test_workspace_current_returns_workspace_details(self, auth_token):
        """Test /api/workspace/current returns workspace with limits"""
        response = requests.get(
            f"{BASE_URL}/api/workspace/current",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify workspace structure
        assert "id" in data
        assert "name" in data
        assert "owner_id" in data
        assert "subscription_status" in data
        assert "onboarding" in data
        assert "limits" in data
        assert "created_at" in data
        
        # Verify limits structure
        limits = data["limits"]
        assert "max_artists" in limits
        assert "max_projects" in limits
        assert "max_team_members" in limits
        assert "features" in limits
        
        # Verify onboarding structure
        onboarding = data["onboarding"]
        assert "workspace_created" in onboarding
        assert "first_artist_added" in onboarding
        assert "first_project_created" in onboarding
        assert "team_invited" in onboarding
        assert "onboarding_completed" in onboarding
        assert "current_step" in onboarding
        
        print(f"PASS: Workspace current - Name: {data['name']}, Status: {data['subscription_status']}")
    
    # ============== /api/workspace/limits ==============
    def test_workspace_limits_requires_auth(self):
        """Test /api/workspace/limits returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/workspace/limits")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/workspace/limits requires authentication")
    
    def test_workspace_limits_returns_usage_and_limits(self, auth_token):
        """Test /api/workspace/limits returns usage and plan limits"""
        response = requests.get(
            f"{BASE_URL}/api/workspace/limits",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "subscription_status" in data
        assert "limits" in data
        assert "usage" in data
        assert "can_create" in data
        
        # Verify usage structure
        usage = data["usage"]
        assert "artists" in usage
        assert "projects" in usage
        assert "team_members" in usage
        
        # Verify can_create structure
        can_create = data["can_create"]
        assert "artist" in can_create
        assert "project" in can_create
        assert "team_member" in can_create
        
        print(f"PASS: Workspace limits - Artists: {usage['artists']}/{data['limits']['max_artists']}, Projects: {usage['projects']}/{data['limits']['max_projects']}")


class TestOnboardingAPIs:
    """Test Onboarding API endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    # ============== /api/workspace/onboarding ==============
    def test_onboarding_requires_auth(self):
        """Test /api/workspace/onboarding returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/workspace/onboarding")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/workspace/onboarding requires authentication")
    
    def test_onboarding_returns_progress_status(self, auth_token):
        """Test /api/workspace/onboarding returns progress status"""
        response = requests.get(
            f"{BASE_URL}/api/workspace/onboarding",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "workspace_id" in data
        assert "workspace_name" in data
        assert "progress" in data
        assert "current_step" in data
        assert "total_steps" in data
        assert "stats" in data
        assert "can_skip" in data
        
        # Verify progress structure
        progress = data["progress"]
        assert "workspace_created" in progress
        assert "first_artist_added" in progress
        assert "first_project_created" in progress
        assert "team_invited" in progress
        assert "onboarding_completed" in progress
        
        # Verify stats structure
        stats = data["stats"]
        assert "artists" in stats
        assert "projects" in stats
        assert "team_members" in stats
        
        print(f"PASS: Onboarding progress - Step: {data['current_step']}/{data['total_steps']}, Can skip: {data['can_skip']}")
    
    # ============== /api/workspace/onboarding/seed-demo ==============
    def test_seed_demo_requires_auth(self):
        """Test /api/workspace/onboarding/seed-demo returns 401 without auth"""
        response = requests.post(f"{BASE_URL}/api/workspace/onboarding/seed-demo")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/workspace/onboarding/seed-demo requires authentication")
    
    def test_seed_demo_creates_sample_data(self, auth_token):
        """Test /api/workspace/onboarding/seed-demo creates sample artist + project"""
        response = requests.post(
            f"{BASE_URL}/api/workspace/onboarding/seed-demo",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        # Verify response - either creates new or returns existing
        assert "message" in data
        if "artist" in data:
            assert "id" in data["artist"]
            assert "name" in data["artist"]
            print(f"PASS: Demo data created - Artist: {data['artist']['name']}")
        else:
            # Demo data already exists
            print(f"PASS: Demo data already exists - {data['message']}")
    
    # ============== /api/workspace/onboarding/complete-step ==============
    def test_complete_step_requires_auth(self):
        """Test /api/workspace/onboarding/complete-step returns 401 without auth"""
        response = requests.post(f"{BASE_URL}/api/workspace/onboarding/complete-step?step=1")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/workspace/onboarding/complete-step requires authentication")
    
    def test_complete_step_marks_step_complete(self, auth_token):
        """Test /api/workspace/onboarding/complete-step marks step as complete"""
        response = requests.post(
            f"{BASE_URL}/api/workspace/onboarding/complete-step?step=4",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert "field" in data
        print(f"PASS: Step completed - {data['message']}, Field: {data['field']}")
    
    def test_complete_step_invalid_step(self, auth_token):
        """Test /api/workspace/onboarding/complete-step with invalid step"""
        response = requests.post(
            f"{BASE_URL}/api/workspace/onboarding/complete-step?step=99",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("PASS: Invalid step number returns 400")
    
    # ============== /api/workspace/onboarding/skip ==============
    def test_skip_onboarding_requires_auth(self):
        """Test /api/workspace/onboarding/skip returns 401 without auth"""
        response = requests.post(f"{BASE_URL}/api/workspace/onboarding/skip")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/workspace/onboarding/skip requires authentication")
    
    def test_skip_onboarding_marks_complete(self, auth_token):
        """Test /api/workspace/onboarding/skip marks onboarding as complete"""
        response = requests.post(
            f"{BASE_URL}/api/workspace/onboarding/skip",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert data["message"] == "Onboarding skipped"
        print("PASS: Onboarding skipped successfully")


class TestResourceLimitChecking:
    """Test resource limit checking endpoints"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_check_limit_artist(self, auth_token):
        """Test /api/workspace/check-limit/artist"""
        response = requests.get(
            f"{BASE_URL}/api/workspace/check-limit/artist",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "resource" in data
        assert data["resource"] == "artist"
        assert "allowed" in data
        assert "current" in data
        assert "max" in data
        
        print(f"PASS: Artist limit check - Current: {data['current']}/{data['max']}, Allowed: {data['allowed']}")
    
    def test_check_limit_project(self, auth_token):
        """Test /api/workspace/check-limit/project"""
        response = requests.get(
            f"{BASE_URL}/api/workspace/check-limit/project",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "resource" in data
        assert data["resource"] == "project"
        assert "allowed" in data
        assert "current" in data
        assert "max" in data
        
        print(f"PASS: Project limit check - Current: {data['current']}/{data['max']}, Allowed: {data['allowed']}")
    
    def test_check_limit_team(self, auth_token):
        """Test /api/workspace/check-limit/team"""
        response = requests.get(
            f"{BASE_URL}/api/workspace/check-limit/team",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "resource" in data
        assert data["resource"] == "team"
        assert "allowed" in data
        assert "current" in data
        assert "max" in data
        
        print(f"PASS: Team limit check - Current: {data['current']}/{data['max']}, Allowed: {data['allowed']}")
    
    def test_check_limit_invalid_resource(self, auth_token):
        """Test /api/workspace/check-limit with invalid resource"""
        response = requests.get(
            f"{BASE_URL}/api/workspace/check-limit/invalid",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("PASS: Invalid resource type returns 400")


class TestWorkspaceUpdate:
    """Test workspace update endpoint"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        return response.json()["access_token"]
    
    def test_workspace_update_requires_auth(self):
        """Test PATCH /api/workspace/current returns 401 without auth"""
        response = requests.patch(
            f"{BASE_URL}/api/workspace/current",
            json={"name": "Test Name"}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: PATCH /api/workspace/current requires authentication")
    
    def test_workspace_update_name(self, auth_token):
        """Test PATCH /api/workspace/current updates workspace name"""
        # Get current name
        get_response = requests.get(
            f"{BASE_URL}/api/workspace/current",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        original_name = get_response.json()["name"]
        
        # Update name
        update_response = requests.patch(
            f"{BASE_URL}/api/workspace/current",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": "TEST_Updated Workspace Name"}
        )
        assert update_response.status_code == 200
        
        # Verify update
        verify_response = requests.get(
            f"{BASE_URL}/api/workspace/current",
            headers={"Authorization": f"Bearer {auth_token}"}
        )
        assert verify_response.json()["name"] == "TEST_Updated Workspace Name"
        
        # Restore original name
        restore_response = requests.patch(
            f"{BASE_URL}/api/workspace/current",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"name": original_name}
        )
        assert restore_response.status_code == 200
        
        print("PASS: Workspace name update works correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
