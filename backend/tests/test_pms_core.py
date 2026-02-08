# Tests for PMS Core Module
# Phase PMS: Task System, Alerts, Planning, Dashboard

import pytest
import httpx
from datetime import datetime, timezone, timedelta
import uuid

BASE_URL = "http://localhost:8001"

# Test user data
ADMIN_EMAIL = "factorymaker.records@gmail.com"
ADMIN_PASSWORD = "LabelOS2025"

# ============== HELPER FUNCTIONS ==============

def get_admin_token():
    """Get admin JWT token synchronously"""
    response = httpx.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    })
    if response.status_code == 429:
        pytest.skip("Rate limited")
    assert response.status_code == 200, f"Login failed: {response.text}"
    return response.json()["access_token"]

def get_auth_headers():
    """Get authorization headers"""
    token = get_admin_token()
    return {"Authorization": f"Bearer {token}"}

# ============== TASKS TESTS ==============

class TestTasksCRUD:
    """Test Task CRUD operations"""
    
    def test_list_tasks(self):
        """Test listing tasks"""
        response = httpx.get(f"{BASE_URL}/api/pms/tasks", headers=get_auth_headers())
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_create_task(self):
        """Test creating a task"""
        task_data = {
            "title": f"Test Task {uuid.uuid4().hex[:8]}",
            "description": "Test description",
            "priority": "medium",
            "deadline": (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")
        }
        response = httpx.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == task_data["title"]
        assert data["status"] == "todo"
        assert data["priority"] == "medium"
        return data["id"]
    
    def test_get_task(self):
        """Test getting a single task"""
        headers = get_auth_headers()
        # Create task first
        task_data = {
            "title": f"Get Test Task {uuid.uuid4().hex[:8]}",
            "priority": "low"
        }
        create_response = httpx.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers)
        assert create_response.status_code == 200
        task_id = create_response.json()["id"]
        
        # Get the task
        response = httpx.get(f"{BASE_URL}/api/pms/tasks/{task_id}", headers=headers)
        assert response.status_code == 200
        assert response.json()["id"] == task_id
    
    def test_update_task(self):
        """Test updating a task"""
        headers = get_auth_headers()
        # Create task
        task_data = {"title": f"Update Test Task {uuid.uuid4().hex[:8]}", "priority": "low"}
        create_response = httpx.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers)
        task_id = create_response.json()["id"]
        
        # Update task
        update_data = {"status": "in_progress", "priority": "high"}
        response = httpx.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json=update_data, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["priority"] == "high"
    
    def test_delete_task(self):
        """Test deleting a task"""
        headers = get_auth_headers()
        # Create task
        task_data = {"title": f"Delete Test Task {uuid.uuid4().hex[:8]}"}
        create_response = httpx.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers)
        task_id = create_response.json()["id"]
        
        # Delete task
        response = httpx.delete(f"{BASE_URL}/api/pms/tasks/{task_id}", headers=headers)
        assert response.status_code == 200
        
        # Verify deleted
        get_response = httpx.get(f"{BASE_URL}/api/pms/tasks/{task_id}", headers=headers)
        assert get_response.status_code == 404
    
    def test_task_filters(self):
        """Test task listing with filters"""
        headers = get_auth_headers()
        # Create tasks with different priorities
        httpx.post(f"{BASE_URL}/api/pms/tasks", json={"title": "High Priority Task", "priority": "high"}, headers=headers)
        httpx.post(f"{BASE_URL}/api/pms/tasks", json={"title": "Low Priority Task", "priority": "low"}, headers=headers)
        
        # Filter by priority
        response = httpx.get(f"{BASE_URL}/api/pms/tasks?priority=high", headers=headers)
        assert response.status_code == 200
        tasks = response.json()
        assert all(t["priority"] == "high" for t in tasks)

# ============== ALERTS TESTS ==============

class TestAlerts:
    """Test Alert system"""
    
    def test_list_alerts(self):
        """Test listing alerts"""
        response = httpx.get(f"{BASE_URL}/api/pms/alerts", headers=get_auth_headers())
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_refresh_alerts(self):
        """Test triggering alert refresh"""
        response = httpx.post(f"{BASE_URL}/api/pms/alerts/refresh", headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        assert "message" in data or "new_alerts" in data
    
    def test_mark_all_alerts_read(self):
        """Test marking all alerts as read"""
        response = httpx.post(f"{BASE_URL}/api/pms/alerts/mark-all-read", headers=get_auth_headers())
        assert response.status_code == 200
        assert "message" in response.json()

# ============== PLANNING TESTS ==============

class TestPlanning:
    """Test Planning/Calendar system"""
    
    def test_list_planning_events(self):
        """Test listing planning events"""
        response = httpx.get(f"{BASE_URL}/api/pms/planning", headers=get_auth_headers())
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    def test_create_planning_event(self):
        """Test creating a planning event"""
        event_data = {
            "title": f"Test Event {uuid.uuid4().hex[:8]}",
            "event_type": "milestone",
            "start_date": (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%Y-%m-%d"),
            "color_code": "#00E0C6"
        }
        response = httpx.post(f"{BASE_URL}/api/pms/planning", json=event_data, headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == event_data["title"]
        assert data["event_type"] == "milestone"
    
    def test_calendar_view(self):
        """Test calendar view endpoint"""
        start_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        end_date = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = httpx.get(f"{BASE_URL}/api/pms/calendar?start_date={start_date}&end_date={end_date}", headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert "count" in data

# ============== DASHBOARD TESTS ==============

class TestDashboard:
    """Test Dashboard/Summary endpoints"""
    
    def test_pms_summary(self):
        """Test PMS dashboard summary"""
        response = httpx.get(f"{BASE_URL}/api/pms/summary", headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        assert "releases_pipeline" in data
        assert "critical_tasks" in data
        assert "recent_alerts" in data
        assert "upcoming_events" in data
        assert "overdue_tasks_count" in data
        assert "unread_alerts_count" in data
    
    def test_pms_stats(self):
        """Test PMS statistics"""
        response = httpx.get(f"{BASE_URL}/api/pms/stats", headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        assert "tasks" in data
        assert "alerts" in data
        assert "releases" in data
        assert "total" in data["tasks"]
        assert "by_status" in data["tasks"]
    
    def test_workspace_members(self):
        """Test getting workspace members"""
        response = httpx.get(f"{BASE_URL}/api/pms/members", headers=get_auth_headers())
        assert response.status_code == 200
        data = response.json()
        assert "members" in data
        assert "count" in data
        assert len(data["members"]) > 0

# ============== TENANT ISOLATION TESTS ==============

class TestTenantIsolation:
    """Test workspace/tenant isolation"""
    
    def test_tasks_workspace_scoped(self):
        """Tasks are scoped to workspace"""
        # All tasks should have workspace_id matching user's tenant
        response = httpx.get(f"{BASE_URL}/api/pms/tasks", headers=get_auth_headers())
        assert response.status_code == 200
        tasks = response.json()
        
        if len(tasks) > 0:
            workspace_id = tasks[0]["workspace_id"]
            assert all(t["workspace_id"] == workspace_id for t in tasks)
    
    def test_alerts_workspace_scoped(self):
        """Alerts are scoped to workspace"""
        response = httpx.get(f"{BASE_URL}/api/pms/alerts", headers=get_auth_headers())
        assert response.status_code == 200
        alerts = response.json()
        
        if len(alerts) > 0:
            workspace_id = alerts[0]["workspace_id"]
            assert all(a["workspace_id"] == workspace_id for a in alerts)

# ============== TASK STATUS WORKFLOW TESTS ==============

class TestTaskWorkflow:
    """Test task status workflow and transitions"""
    
    def test_task_status_transitions(self):
        """Test valid status transitions"""
        headers = get_auth_headers()
        
        # Create task (starts as todo)
        task_data = {"title": f"Workflow Task {uuid.uuid4().hex[:8]}"}
        response = httpx.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers)
        assert response.status_code == 200
        task_id = response.json()["id"]
        assert response.json()["status"] == "todo"
        
        # todo -> in_progress
        response = httpx.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json={"status": "in_progress"}, headers=headers)
        assert response.status_code == 200
        assert response.json()["status"] == "in_progress"
        
        # in_progress -> blocked
        response = httpx.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json={"status": "blocked"}, headers=headers)
        assert response.status_code == 200
        assert response.json()["status"] == "blocked"
        
        # blocked -> done
        response = httpx.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json={"status": "done"}, headers=headers)
        assert response.status_code == 200
        assert response.json()["status"] == "done"
    
    def test_task_with_linked_entity(self):
        """Test task linked to a release/entity"""
        headers = get_auth_headers()
        
        # Create task linked to a release type entity
        task_data = {
            "title": f"Release Task {uuid.uuid4().hex[:8]}",
            "linked_entity_type": "release",
            "linked_entity_id": "test-release-123"
        }
        response = httpx.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["linked_entity_type"] == "release"
        assert data["linked_entity_id"] == "test-release-123"

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])
