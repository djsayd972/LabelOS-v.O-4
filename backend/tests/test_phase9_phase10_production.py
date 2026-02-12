"""
LabelOS Phase 9 (Onboarding System) + Phase 10 (Production Readiness) API Tests

Phase 9 Endpoints:
- GET /api/onboarding/status - Returns workspace onboarding progress
- GET /api/onboarding/checklist - Returns full onboarding checklist
- GET /api/onboarding/first-day-guide - Returns role-based guidance
- POST /api/onboarding/complete - Marks onboarding as complete

Phase 10 Endpoints:
- GET /api/health - Full health check with all components
- GET /api/health/live - Kubernetes liveness probe
- GET /api/health/ready - Kubernetes readiness probe
- GET /api/admin/recovery/check - Lists incomplete operations
- GET /api/admin/errors - Lists recent error logs
- POST /api/admin/cleanup/demos - Cleans expired demos
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials - Admin user with workspace
ADMIN_EMAIL = "label.admin@labelos.io"
ADMIN_PASSWORD = "TestLabelOS2025!"
WORKSPACE_ID = "82768f08-a031-417e-9857-18481bd99e69"


class TestPhase10HealthEndpoints:
    """
    Phase 10: Health Check Endpoints (No Auth Required)
    These are operational endpoints for Kubernetes probes
    """
    
    def test_health_full_check(self):
        """GET /api/health - Full health check with all components"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "status" in data, "Missing 'status' field"
        assert "timestamp" in data, "Missing 'timestamp' field"
        assert "uptime_seconds" in data, "Missing 'uptime_seconds' field"
        assert "version" in data, "Missing 'version' field"
        assert "checks" in data, "Missing 'checks' field"
        
        # Verify checks structure
        checks = data["checks"]
        assert "database" in checks, "Missing 'database' check"
        assert "memory" in checks, "Missing 'memory' check"
        assert "disk" in checks, "Missing 'disk' check"
        
        # Verify database check
        db_check = checks["database"]
        assert "status" in db_check, "Missing database status"
        
        # Verify memory check
        mem_check = checks["memory"]
        assert "status" in mem_check, "Missing memory status"
        
        # Verify disk check
        disk_check = checks["disk"]
        assert "status" in disk_check, "Missing disk status"
        
        print(f"PASS: /api/health - Status: {data['status']}, Uptime: {data['uptime_seconds']}s")
        print(f"  Database: {db_check['status']}, Memory: {mem_check['status']}, Disk: {disk_check['status']}")
    
    def test_health_liveness_probe(self):
        """GET /api/health/live - Kubernetes liveness probe"""
        response = requests.get(f"{BASE_URL}/api/health/live")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "status" in data, "Missing 'status' field"
        assert data["status"] == "alive", f"Expected status 'alive', got '{data['status']}'"
        assert "timestamp" in data, "Missing 'timestamp' field"
        
        print(f"PASS: /api/health/live - Status: {data['status']}")
    
    def test_health_readiness_probe(self):
        """GET /api/health/ready - Kubernetes readiness probe"""
        response = requests.get(f"{BASE_URL}/api/health/ready")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "status" in data, "Missing 'status' field"
        assert data["status"] in ["ready", "not_ready"], f"Unexpected status: {data['status']}"
        assert "timestamp" in data, "Missing 'timestamp' field"
        
        print(f"PASS: /api/health/ready - Status: {data['status']}")


class TestPhase10AdminEndpoints:
    """
    Phase 10: Admin Endpoints (Require LABEL_ADMIN or higher)
    """
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        return response.json()["access_token"]
    
    def test_admin_recovery_check_requires_auth(self):
        """GET /api/admin/recovery/check - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/recovery/check")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/admin/recovery/check requires authentication")
    
    def test_admin_recovery_check(self, admin_token):
        """GET /api/admin/recovery/check - Lists incomplete operations"""
        response = requests.get(
            f"{BASE_URL}/api/admin/recovery/check",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "needs_recovery" in data, "Missing 'needs_recovery' field"
        assert "incomplete_count" in data, "Missing 'incomplete_count' field"
        assert "operations" in data, "Missing 'operations' field"
        
        # Verify types
        assert isinstance(data["needs_recovery"], bool), "needs_recovery should be boolean"
        assert isinstance(data["incomplete_count"], int), "incomplete_count should be integer"
        assert isinstance(data["operations"], list), "operations should be list"
        
        print(f"PASS: /api/admin/recovery/check - Needs recovery: {data['needs_recovery']}, Count: {data['incomplete_count']}")
    
    def test_admin_errors_requires_auth(self):
        """GET /api/admin/errors - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/errors")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/admin/errors requires authentication")
    
    def test_admin_errors(self, admin_token):
        """GET /api/admin/errors - Lists recent error logs"""
        response = requests.get(
            f"{BASE_URL}/api/admin/errors",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "errors" in data, "Missing 'errors' field"
        assert "count" in data, "Missing 'count' field"
        
        # Verify types
        assert isinstance(data["errors"], list), "errors should be list"
        assert isinstance(data["count"], int), "count should be integer"
        
        print(f"PASS: /api/admin/errors - Error count: {data['count']}")
    
    def test_admin_errors_with_limit(self, admin_token):
        """GET /api/admin/errors?limit=10 - Lists recent error logs with limit"""
        response = requests.get(
            f"{BASE_URL}/api/admin/errors?limit=10",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert len(data["errors"]) <= 10, "Should respect limit parameter"
        
        print(f"PASS: /api/admin/errors with limit - Returned {len(data['errors'])} errors")
    
    def test_admin_cleanup_demos_requires_auth(self):
        """POST /api/admin/cleanup/demos - Requires authentication"""
        response = requests.post(f"{BASE_URL}/api/admin/cleanup/demos")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/admin/cleanup/demos requires authentication")
    
    def test_admin_cleanup_demos(self, admin_token):
        """POST /api/admin/cleanup/demos - Cleans expired demo workspaces"""
        response = requests.post(
            f"{BASE_URL}/api/admin/cleanup/demos",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "deleted_count" in data, "Missing 'deleted_count' field"
        assert isinstance(data["deleted_count"], int), "deleted_count should be integer"
        
        print(f"PASS: /api/admin/cleanup/demos - Deleted: {data['deleted_count']} expired demos")
    
    def test_admin_tasks_requires_auth(self):
        """GET /api/admin/tasks - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/tasks")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/admin/tasks requires authentication")
    
    def test_admin_tasks(self, admin_token):
        """GET /api/admin/tasks - Lists recent background task runs"""
        response = requests.get(
            f"{BASE_URL}/api/admin/tasks",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "tasks" in data, "Missing 'tasks' field"
        assert "count" in data, "Missing 'count' field"
        
        print(f"PASS: /api/admin/tasks - Task count: {data['count']}")


class TestPhase9OnboardingChecklist:
    """
    Phase 9: Onboarding Checklist Endpoint (No Auth Required)
    """
    
    def test_onboarding_checklist(self):
        """GET /api/onboarding/checklist - Returns full onboarding checklist definition"""
        response = requests.get(f"{BASE_URL}/api/onboarding/checklist")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "phases" in data, "Missing 'phases' field"
        assert isinstance(data["phases"], list), "phases should be list"
        assert len(data["phases"]) > 0, "phases should not be empty"
        
        # Verify phase structure
        for phase in data["phases"]:
            assert "id" in phase, "Phase missing 'id'"
            assert "title" in phase, "Phase missing 'title'"
            assert "description" in phase, "Phase missing 'description'"
            assert "order" in phase, "Phase missing 'order'"
            assert "milestones" in phase, "Phase missing 'milestones'"
            
            # Verify milestones structure
            for milestone in phase["milestones"]:
                assert "id" in milestone, "Milestone missing 'id'"
                assert "title" in milestone, "Milestone missing 'title'"
                assert "description" in milestone, "Milestone missing 'description'"
                assert "required" in milestone, "Milestone missing 'required'"
        
        phase_ids = [p["id"] for p in data["phases"]]
        print(f"PASS: /api/onboarding/checklist - Phases: {phase_ids}")


class TestPhase9OnboardingAuthenticatedEndpoints:
    """
    Phase 9: Onboarding Endpoints (Require Authentication)
    """
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        return response.json()["access_token"]
    
    def test_onboarding_status_requires_auth(self):
        """GET /api/onboarding/status - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/onboarding/status")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/onboarding/status requires authentication")
    
    def test_onboarding_status(self, admin_token):
        """GET /api/onboarding/status - Returns workspace onboarding progress"""
        response = requests.get(
            f"{BASE_URL}/api/onboarding/status",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "workspace_id" in data, "Missing 'workspace_id' field"
        assert "is_demo" in data, "Missing 'is_demo' field"
        assert "is_complete" in data, "Missing 'is_complete' field"
        assert "current_phase" in data, "Missing 'current_phase' field"
        assert "progress_percent" in data, "Missing 'progress_percent' field"
        assert "phases" in data, "Missing 'phases' field"
        
        # Verify types
        assert isinstance(data["is_demo"], bool), "is_demo should be boolean"
        assert isinstance(data["is_complete"], bool), "is_complete should be boolean"
        assert isinstance(data["progress_percent"], int), "progress_percent should be integer"
        assert isinstance(data["phases"], list), "phases should be list"
        
        # Verify phases structure
        for phase in data["phases"]:
            assert "id" in phase, "Phase missing 'id'"
            assert "title" in phase, "Phase missing 'title'"
            assert "is_complete" in phase, "Phase missing 'is_complete'"
            assert "milestones" in phase, "Phase missing 'milestones'"
        
        print(f"PASS: /api/onboarding/status - Progress: {data['progress_percent']}%, Phase: {data['current_phase']}, Complete: {data['is_complete']}")
    
    def test_onboarding_first_day_guide_requires_auth(self):
        """GET /api/onboarding/first-day-guide - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/onboarding/first-day-guide")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/onboarding/first-day-guide requires authentication")
    
    def test_onboarding_first_day_guide(self, admin_token):
        """GET /api/onboarding/first-day-guide - Returns role-based guidance"""
        response = requests.get(
            f"{BASE_URL}/api/onboarding/first-day-guide",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "title" in data, "Missing 'title' field"
        assert "steps" in data, "Missing 'steps' field"
        assert isinstance(data["steps"], list), "steps should be list"
        
        # Verify steps structure
        for step in data["steps"]:
            assert "title" in step, "Step missing 'title'"
            assert "action" in step, "Step missing 'action'"
            assert "description" in step, "Step missing 'description'"
        
        print(f"PASS: /api/onboarding/first-day-guide - Title: {data['title']}, Steps: {len(data['steps'])}")
    
    def test_onboarding_complete_requires_auth(self):
        """POST /api/onboarding/complete - Requires authentication"""
        response = requests.post(f"{BASE_URL}/api/onboarding/complete")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/onboarding/complete requires authentication")
    
    def test_onboarding_complete(self, admin_token):
        """POST /api/onboarding/complete - Marks onboarding as complete"""
        response = requests.post(
            f"{BASE_URL}/api/onboarding/complete",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "is_complete" in data, "Missing 'is_complete' field"
        assert "completed_at" in data, "Missing 'completed_at' field"
        assert "redirect_to" in data, "Missing 'redirect_to' field"
        
        # Verify values
        assert data["is_complete"] == True, "is_complete should be True"
        assert data["redirect_to"] == "/", "redirect_to should be '/'"
        
        print(f"PASS: /api/onboarding/complete - Completed at: {data['completed_at']}")
    
    def test_onboarding_skip_requires_auth(self):
        """POST /api/onboarding/skip - Requires authentication"""
        response = requests.post(f"{BASE_URL}/api/onboarding/skip")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/onboarding/skip requires authentication")
    
    def test_onboarding_skip(self, admin_token):
        """POST /api/onboarding/skip - Skip onboarding for experienced users"""
        response = requests.post(
            f"{BASE_URL}/api/onboarding/skip",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "status" in data, "Missing 'status' field"
        assert "redirect_to" in data, "Missing 'redirect_to' field"
        
        # Verify values
        assert data["status"] == "skipped", "status should be 'skipped'"
        assert data["redirect_to"] == "/", "redirect_to should be '/'"
        
        print(f"PASS: /api/onboarding/skip - Status: {data['status']}")
    
    def test_onboarding_milestone_update_requires_auth(self):
        """POST /api/onboarding/milestone - Requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/onboarding/milestone",
            json={"milestone_id": "workspace_name", "status": "completed"}
        )
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/onboarding/milestone requires authentication")
    
    def test_onboarding_milestone_update(self, admin_token):
        """POST /api/onboarding/milestone - Update a milestone status"""
        response = requests.post(
            f"{BASE_URL}/api/onboarding/milestone",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"milestone_id": "workspace_name", "status": "completed"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "status" in data, "Missing 'status' field"
        assert "milestone_id" in data, "Missing 'milestone_id' field"
        assert "new_status" in data, "Missing 'new_status' field"
        
        print(f"PASS: /api/onboarding/milestone - Milestone: {data['milestone_id']}, Status: {data['new_status']}")
    
    def test_onboarding_milestone_invalid_status(self, admin_token):
        """POST /api/onboarding/milestone - Invalid status returns 400"""
        response = requests.post(
            f"{BASE_URL}/api/onboarding/milestone",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={"milestone_id": "workspace_name", "status": "invalid_status"}
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("PASS: /api/onboarding/milestone with invalid status returns 400")
    
    def test_onboarding_department_missions(self):
        """GET /api/onboarding/department-missions/{department} - Get department missions"""
        # Test valid department
        response = requests.get(f"{BASE_URL}/api/onboarding/department-missions/DIRECTION")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "department" in data, "Missing 'department' field"
        assert "missions" in data, "Missing 'missions' field"
        assert data["department"] == "DIRECTION", "department should be 'DIRECTION'"
        assert isinstance(data["missions"], list), "missions should be list"
        
        print(f"PASS: /api/onboarding/department-missions/DIRECTION - Missions: {len(data['missions'])}")
    
    def test_onboarding_department_missions_unknown(self):
        """GET /api/onboarding/department-missions/{department} - Unknown department returns empty missions"""
        response = requests.get(f"{BASE_URL}/api/onboarding/department-missions/UNKNOWN")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "department" in data, "Missing 'department' field"
        assert "missions" in data, "Missing 'missions' field"
        assert data["missions"] == [], "Unknown department should return empty missions"
        
        print("PASS: /api/onboarding/department-missions/UNKNOWN returns empty missions")


class TestPhase10AdminRecoveryTransactions:
    """
    Phase 10: Admin Recovery Transactions Endpoint
    """
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, f"Login failed: {response.text}"
        return response.json()["access_token"]
    
    def test_admin_recovery_transactions_requires_auth(self):
        """POST /api/admin/recovery/transactions - Requires authentication"""
        response = requests.post(f"{BASE_URL}/api/admin/recovery/transactions")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("PASS: /api/admin/recovery/transactions requires authentication")
    
    def test_admin_recovery_transactions(self, admin_token):
        """POST /api/admin/recovery/transactions - Recover stale payment transactions"""
        response = requests.post(
            f"{BASE_URL}/api/admin/recovery/transactions",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "recovered" in data, "Missing 'recovered' field"
        assert "failed" in data, "Missing 'failed' field"
        assert "checked" in data, "Missing 'checked' field"
        
        # Verify types
        assert isinstance(data["recovered"], int), "recovered should be integer"
        assert isinstance(data["failed"], int), "failed should be integer"
        assert isinstance(data["checked"], int), "checked should be integer"
        
        print(f"PASS: /api/admin/recovery/transactions - Recovered: {data['recovered']}, Failed: {data['failed']}, Checked: {data['checked']}")


class TestHealthEndpointStatusValues:
    """
    Additional tests for health endpoint status values
    """
    
    def test_health_status_values(self):
        """Verify health status returns valid values"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        
        data = response.json()
        
        # Status should be one of: healthy, degraded, unhealthy
        valid_statuses = ["healthy", "degraded", "unhealthy"]
        assert data["status"] in valid_statuses, f"Invalid status: {data['status']}"
        
        # Check individual component statuses
        for check_name, check_data in data["checks"].items():
            if "status" in check_data:
                valid_component_statuses = ["healthy", "degraded", "unhealthy", "unknown"]
                assert check_data["status"] in valid_component_statuses, f"Invalid {check_name} status: {check_data['status']}"
        
        print(f"PASS: Health status values are valid - Overall: {data['status']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
