# Tests for PMS Core Module - API Tests
# Phase PMS: Task System, Alerts, Planning, Dashboard

import pytest
import requests
import os
from datetime import datetime, timezone, timedelta
import uuid
import time

# Use public URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://risk-simulation-hub.preview.emergentagent.com').rstrip('/')

# Test user data
ADMIN_EMAIL = "factorymaker.records@gmail.com"
ADMIN_PASSWORD = "LabelOS2025"

# Token cache to avoid rate limiting
_token_cache = {"token": None, "expires": 0}

# ============== HELPER FUNCTIONS ==============

def get_admin_token():
    """Get admin JWT token with caching"""
    global _token_cache
    
    # Return cached token if still valid
    if _token_cache["token"] and time.time() < _token_cache["expires"]:
        return _token_cache["token"]
    
    # Login to get new token
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": ADMIN_EMAIL,
        "password": ADMIN_PASSWORD
    }, timeout=30)
    
    if response.status_code == 429:
        pytest.skip("Rate limited - try again later")
    
    assert response.status_code == 200, f"Login failed: {response.text}"
    
    token = response.json()["access_token"]
    # Cache for 20 minutes
    _token_cache = {"token": token, "expires": time.time() + 1200}
    return token

def get_auth_headers():
    """Get authorization headers"""
    token = get_admin_token()
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

# ============== TASKS TESTS ==============

class TestTasksCRUD:
    """Test Task CRUD operations"""
    
    def test_list_tasks(self):
        """Test listing tasks"""
        response = requests.get(f"{BASE_URL}/api/pms/tasks", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} tasks")
    
    def test_create_task(self):
        """Test creating a task"""
        task_data = {
            "title": f"TEST_Task_{uuid.uuid4().hex[:8]}",
            "description": "Test description for PMS task",
            "priority": "medium",
            "deadline": (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")
        }
        response = requests.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200, f"Create task failed: {response.text}"
        data = response.json()
        assert data["title"] == task_data["title"]
        assert data["status"] == "todo"
        assert data["priority"] == "medium"
        assert "id" in data
        print(f"Created task: {data['id']}")
        return data["id"]
    
    def test_get_task(self):
        """Test getting a single task"""
        headers = get_auth_headers()
        
        # Create task first
        task_data = {"title": f"TEST_GetTask_{uuid.uuid4().hex[:8]}", "priority": "low"}
        create_response = requests.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers, timeout=30)
        assert create_response.status_code == 200
        task_id = create_response.json()["id"]
        
        # Get the task
        response = requests.get(f"{BASE_URL}/api/pms/tasks/{task_id}", headers=headers, timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == task_id
        assert data["title"] == task_data["title"]
        print(f"Retrieved task: {task_id}")
    
    def test_update_task_status(self):
        """Test updating a task status"""
        headers = get_auth_headers()
        
        # Create task
        task_data = {"title": f"TEST_UpdateTask_{uuid.uuid4().hex[:8]}", "priority": "low"}
        create_response = requests.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers, timeout=30)
        assert create_response.status_code == 200
        task_id = create_response.json()["id"]
        
        # Update task status
        update_data = {"status": "in_progress", "priority": "high"}
        response = requests.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json=update_data, headers=headers, timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["priority"] == "high"
        print(f"Updated task {task_id} to in_progress")
    
    def test_delete_task(self):
        """Test deleting a task"""
        headers = get_auth_headers()
        
        # Create task
        task_data = {"title": f"TEST_DeleteTask_{uuid.uuid4().hex[:8]}"}
        create_response = requests.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers, timeout=30)
        assert create_response.status_code == 200
        task_id = create_response.json()["id"]
        
        # Delete task
        response = requests.delete(f"{BASE_URL}/api/pms/tasks/{task_id}", headers=headers, timeout=30)
        assert response.status_code == 200
        
        # Verify deleted
        get_response = requests.get(f"{BASE_URL}/api/pms/tasks/{task_id}", headers=headers, timeout=30)
        assert get_response.status_code == 404
        print(f"Deleted task: {task_id}")
    
    def test_task_filters_by_status(self):
        """Test task listing with status filter"""
        headers = get_auth_headers()
        
        # Filter by status
        response = requests.get(f"{BASE_URL}/api/pms/tasks?status=todo", headers=headers, timeout=30)
        assert response.status_code == 200
        tasks = response.json()
        # All returned tasks should have status=todo
        for task in tasks:
            assert task["status"] == "todo", f"Task {task['id']} has status {task['status']}, expected todo"
        print(f"Found {len(tasks)} tasks with status=todo")
    
    def test_task_filters_by_priority(self):
        """Test task listing with priority filter"""
        headers = get_auth_headers()
        
        # Create a high priority task
        task_data = {"title": f"TEST_HighPriority_{uuid.uuid4().hex[:8]}", "priority": "high"}
        requests.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers, timeout=30)
        
        # Filter by priority
        response = requests.get(f"{BASE_URL}/api/pms/tasks?priority=high", headers=headers, timeout=30)
        assert response.status_code == 200
        tasks = response.json()
        for task in tasks:
            assert task["priority"] == "high"
        print(f"Found {len(tasks)} high priority tasks")

# ============== ALERTS TESTS ==============

class TestAlerts:
    """Test Alert system"""
    
    def test_list_alerts(self):
        """Test listing alerts"""
        response = requests.get(f"{BASE_URL}/api/pms/alerts", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} alerts")
    
    def test_refresh_alerts(self):
        """Test triggering alert refresh"""
        response = requests.post(f"{BASE_URL}/api/pms/alerts/refresh", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"Alert refresh: {data['message']}")
    
    def test_mark_all_alerts_read(self):
        """Test marking all alerts as read"""
        response = requests.post(f"{BASE_URL}/api/pms/alerts/mark-all-read", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"Mark all read: {data['message']}")
    
    def test_alert_severity_filter(self):
        """Test filtering alerts by severity"""
        headers = get_auth_headers()
        
        # Filter by severity
        response = requests.get(f"{BASE_URL}/api/pms/alerts?severity=warning", headers=headers, timeout=30)
        assert response.status_code == 200
        alerts = response.json()
        for alert in alerts:
            assert alert["severity"] == "warning"
        print(f"Found {len(alerts)} warning alerts")

# ============== PLANNING TESTS ==============

class TestPlanning:
    """Test Planning/Calendar system"""
    
    def test_list_planning_events(self):
        """Test listing planning events"""
        response = requests.get(f"{BASE_URL}/api/pms/planning", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"Found {len(data)} planning events")
    
    def test_create_planning_event(self):
        """Test creating a planning event"""
        event_data = {
            "title": f"TEST_Event_{uuid.uuid4().hex[:8]}",
            "event_type": "milestone",
            "start_date": (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%Y-%m-%d"),
            "color_code": "#00E0C6"
        }
        response = requests.post(f"{BASE_URL}/api/pms/planning", json=event_data, headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == event_data["title"]
        assert data["event_type"] == "milestone"
        print(f"Created planning event: {data['id']}")
    
    def test_calendar_view(self):
        """Test calendar view endpoint"""
        start_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        end_date = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = requests.get(
            f"{BASE_URL}/api/pms/calendar?start_date={start_date}&end_date={end_date}", 
            headers=get_auth_headers(), 
            timeout=30
        )
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert "count" in data
        print(f"Calendar view: {data['count']} events")

# ============== DASHBOARD TESTS ==============

class TestDashboard:
    """Test Dashboard/Summary endpoints"""
    
    def test_pms_summary(self):
        """Test PMS dashboard summary"""
        response = requests.get(f"{BASE_URL}/api/pms/summary", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        # Verify all required fields
        assert "releases_pipeline" in data
        assert "critical_tasks" in data
        assert "recent_alerts" in data
        assert "upcoming_events" in data
        assert "overdue_tasks_count" in data
        assert "unread_alerts_count" in data
        
        print(f"Summary: {data['overdue_tasks_count']} overdue tasks, {data['unread_alerts_count']} unread alerts")
    
    def test_pms_stats(self):
        """Test PMS statistics"""
        response = requests.get(f"{BASE_URL}/api/pms/stats", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "tasks" in data
        assert "alerts" in data
        assert "releases" in data
        assert "total" in data["tasks"]
        assert "by_status" in data["tasks"]
        assert "overdue" in data["tasks"]
        
        print(f"Stats: {data['tasks']['total']} tasks, {data['alerts']['unread']} unread alerts, {data['releases']['total']} releases")
    
    def test_workspace_members(self):
        """Test getting workspace members"""
        response = requests.get(f"{BASE_URL}/api/pms/members", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        data = response.json()
        
        assert "members" in data
        assert "count" in data
        assert len(data["members"]) > 0
        
        # Verify member structure
        member = data["members"][0]
        assert "id" in member
        assert "email" in member
        
        print(f"Found {data['count']} workspace members")

# ============== TASK WORKFLOW TESTS ==============

class TestTaskWorkflow:
    """Test task status workflow and transitions"""
    
    def test_task_status_transitions(self):
        """Test valid status transitions"""
        headers = get_auth_headers()
        
        # Create task (starts as todo)
        task_data = {"title": f"TEST_Workflow_{uuid.uuid4().hex[:8]}"}
        response = requests.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers, timeout=30)
        assert response.status_code == 200
        task_id = response.json()["id"]
        assert response.json()["status"] == "todo"
        
        # todo -> in_progress
        response = requests.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json={"status": "in_progress"}, headers=headers, timeout=30)
        assert response.status_code == 200
        assert response.json()["status"] == "in_progress"
        
        # in_progress -> blocked
        response = requests.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json={"status": "blocked"}, headers=headers, timeout=30)
        assert response.status_code == 200
        assert response.json()["status"] == "blocked"
        
        # blocked -> done
        response = requests.patch(f"{BASE_URL}/api/pms/tasks/{task_id}", json={"status": "done"}, headers=headers, timeout=30)
        assert response.status_code == 200
        assert response.json()["status"] == "done"
        
        print(f"Task {task_id} workflow: todo -> in_progress -> blocked -> done")
    
    def test_task_with_linked_entity(self):
        """Test task linked to a release/entity"""
        headers = get_auth_headers()
        
        # Create task linked to a release type entity
        task_data = {
            "title": f"TEST_LinkedTask_{uuid.uuid4().hex[:8]}",
            "linked_entity_type": "release",
            "linked_entity_id": "test-release-123"
        }
        response = requests.post(f"{BASE_URL}/api/pms/tasks", json=task_data, headers=headers, timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert data["linked_entity_type"] == "release"
        assert data["linked_entity_id"] == "test-release-123"
        print(f"Created linked task: {data['id']}")

# ============== TENANT ISOLATION TESTS ==============

class TestTenantIsolation:
    """Test workspace/tenant isolation"""
    
    def test_tasks_workspace_scoped(self):
        """Tasks are scoped to workspace"""
        response = requests.get(f"{BASE_URL}/api/pms/tasks", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        tasks = response.json()
        
        if len(tasks) > 0:
            workspace_id = tasks[0]["workspace_id"]
            for task in tasks:
                assert task["workspace_id"] == workspace_id, f"Task {task['id']} has different workspace_id"
            print(f"All {len(tasks)} tasks belong to workspace {workspace_id}")
    
    def test_alerts_workspace_scoped(self):
        """Alerts are scoped to workspace"""
        response = requests.get(f"{BASE_URL}/api/pms/alerts", headers=get_auth_headers(), timeout=30)
        assert response.status_code == 200
        alerts = response.json()
        
        if len(alerts) > 0:
            workspace_id = alerts[0]["workspace_id"]
            for alert in alerts:
                assert alert["workspace_id"] == workspace_id
            print(f"All {len(alerts)} alerts belong to workspace {workspace_id}")

# ============== CLEANUP ==============

@pytest.fixture(scope="module", autouse=True)
def cleanup_test_data():
    """Cleanup TEST_ prefixed data after all tests"""
    yield
    
    # Cleanup tasks created during testing
    try:
        headers = get_auth_headers()
        response = requests.get(f"{BASE_URL}/api/pms/tasks", headers=headers, timeout=30)
        if response.status_code == 200:
            tasks = response.json()
            for task in tasks:
                if task["title"].startswith("TEST_"):
                    requests.delete(f"{BASE_URL}/api/pms/tasks/{task['id']}", headers=headers, timeout=30)
                    print(f"Cleaned up task: {task['id']}")
    except Exception as e:
        print(f"Cleanup error: {e}")

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])
