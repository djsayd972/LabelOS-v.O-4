# Tests for PMS Core Module
# Phase PMS: Task System, Alerts, Planning, Dashboard

import pytest
from httpx import AsyncClient
from datetime import datetime, timezone, timedelta
import uuid

BASE_URL = "http://localhost:8001"

# Test user data
ADMIN_EMAIL = "factorymaker.records@gmail.com"
ADMIN_PASSWORD = "LabelOS2025"
ARTIST_EMAIL = "artist.test2@example.com"
ARTIST_PASSWORD = "ArtistPass123"

# ============== FIXTURES ==============

@pytest.fixture
async def admin_token():
    """Get admin JWT token"""
    async with AsyncClient(base_url=BASE_URL) as client:
        response = await client.post("/api/auth/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 429:
            pytest.skip("Rate limited")
        assert response.status_code == 200
        return response.json()["access_token"]

@pytest.fixture
async def artist_token():
    """Get artist JWT token"""
    async with AsyncClient(base_url=BASE_URL) as client:
        response = await client.post("/api/auth/login", json={
            "email": ARTIST_EMAIL,
            "password": ARTIST_PASSWORD
        })
        if response.status_code == 429:
            pytest.skip("Rate limited")
        assert response.status_code == 200
        return response.json()["access_token"]

@pytest.fixture
async def admin_client(admin_token):
    """Authenticated admin client"""
    async with AsyncClient(base_url=BASE_URL) as client:
        client.headers["Authorization"] = f"Bearer {admin_token}"
        yield client

@pytest.fixture
async def artist_client(artist_token):
    """Authenticated artist client"""
    async with AsyncClient(base_url=BASE_URL) as client:
        client.headers["Authorization"] = f"Bearer {artist_token}"
        yield client

# ============== TASKS TESTS ==============

class TestTasksCRUD:
    """Test Task CRUD operations"""
    
    @pytest.mark.asyncio
    async def test_list_tasks(self, admin_client):
        """Test listing tasks"""
        response = await admin_client.get("/api/pms/tasks")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    @pytest.mark.asyncio
    async def test_create_task(self, admin_client):
        """Test creating a task"""
        task_data = {
            "title": f"Test Task {uuid.uuid4().hex[:8]}",
            "description": "Test description",
            "priority": "medium",
            "deadline": (datetime.now(timezone.utc) + timedelta(days=7)).strftime("%Y-%m-%d")
        }
        response = await admin_client.post("/api/pms/tasks", json=task_data)
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == task_data["title"]
        assert data["status"] == "todo"
        assert data["priority"] == "medium"
        return data["id"]
    
    @pytest.mark.asyncio
    async def test_get_task(self, admin_client):
        """Test getting a single task"""
        # Create task first
        task_data = {
            "title": f"Get Test Task {uuid.uuid4().hex[:8]}",
            "priority": "low"
        }
        create_response = await admin_client.post("/api/pms/tasks", json=task_data)
        assert create_response.status_code == 200
        task_id = create_response.json()["id"]
        
        # Get the task
        response = await admin_client.get(f"/api/pms/tasks/{task_id}")
        assert response.status_code == 200
        assert response.json()["id"] == task_id
    
    @pytest.mark.asyncio
    async def test_update_task(self, admin_client):
        """Test updating a task"""
        # Create task
        task_data = {"title": f"Update Test Task {uuid.uuid4().hex[:8]}", "priority": "low"}
        create_response = await admin_client.post("/api/pms/tasks", json=task_data)
        task_id = create_response.json()["id"]
        
        # Update task
        update_data = {"status": "in_progress", "priority": "high"}
        response = await admin_client.patch(f"/api/pms/tasks/{task_id}", json=update_data)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert data["priority"] == "high"
    
    @pytest.mark.asyncio
    async def test_delete_task(self, admin_client):
        """Test deleting a task"""
        # Create task
        task_data = {"title": f"Delete Test Task {uuid.uuid4().hex[:8]}"}
        create_response = await admin_client.post("/api/pms/tasks", json=task_data)
        task_id = create_response.json()["id"]
        
        # Delete task
        response = await admin_client.delete(f"/api/pms/tasks/{task_id}")
        assert response.status_code == 200
        
        # Verify deleted
        get_response = await admin_client.get(f"/api/pms/tasks/{task_id}")
        assert get_response.status_code == 404
    
    @pytest.mark.asyncio
    async def test_task_filters(self, admin_client):
        """Test task listing with filters"""
        # Create tasks with different statuses
        await admin_client.post("/api/pms/tasks", json={"title": "Filter Test 1", "priority": "high"})
        await admin_client.post("/api/pms/tasks", json={"title": "Filter Test 2", "priority": "low"})
        
        # Filter by priority
        response = await admin_client.get("/api/pms/tasks?priority=high")
        assert response.status_code == 200
        tasks = response.json()
        assert all(t["priority"] == "high" for t in tasks)

# ============== RBAC TESTS ==============

class TestTasksRBAC:
    """Test RBAC for tasks"""
    
    @pytest.mark.asyncio
    async def test_artist_cannot_create_task(self, artist_client):
        """Artists cannot create tasks"""
        task_data = {"title": "Artist Task", "priority": "medium"}
        response = await artist_client.post("/api/pms/tasks", json=task_data)
        assert response.status_code == 403
    
    @pytest.mark.asyncio
    async def test_artist_cannot_delete_task(self, admin_client, artist_client):
        """Artists cannot delete tasks"""
        # Admin creates task
        task_data = {"title": f"Admin Task {uuid.uuid4().hex[:8]}", "priority": "medium"}
        create_response = await admin_client.post("/api/pms/tasks", json=task_data)
        task_id = create_response.json()["id"]
        
        # Artist tries to delete
        response = await artist_client.delete(f"/api/pms/tasks/{task_id}")
        assert response.status_code in [403, 404]  # Either forbidden or not found due to scope
    
    @pytest.mark.asyncio
    async def test_artist_can_only_see_assigned_tasks(self, admin_client, artist_client, artist_token):
        """Artists can only see tasks assigned to them"""
        # Get artist user ID from token
        from auth_enhanced import decode_token
        payload = decode_token(artist_token)
        artist_id = payload["sub"]
        
        # Admin creates task assigned to artist
        task_data = {
            "title": f"Assigned Task {uuid.uuid4().hex[:8]}",
            "assigned_to": artist_id
        }
        create_response = await admin_client.post("/api/pms/tasks", json=task_data)
        assert create_response.status_code == 200
        
        # Artist should see this task
        response = await artist_client.get("/api/pms/tasks")
        assert response.status_code == 200
        tasks = response.json()
        assigned_tasks = [t for t in tasks if t.get("assigned_to") == artist_id]
        assert len(assigned_tasks) >= 1

# ============== ALERTS TESTS ==============

class TestAlerts:
    """Test Alert system"""
    
    @pytest.mark.asyncio
    async def test_list_alerts(self, admin_client):
        """Test listing alerts"""
        response = await admin_client.get("/api/pms/alerts")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    @pytest.mark.asyncio
    async def test_refresh_alerts(self, admin_client):
        """Test triggering alert refresh"""
        response = await admin_client.post("/api/pms/alerts/refresh")
        assert response.status_code == 200
        assert "message" in response.json()
    
    @pytest.mark.asyncio
    async def test_mark_alert_read(self, admin_client):
        """Test marking alert as read"""
        # Get alerts
        alerts_response = await admin_client.get("/api/pms/alerts?unread_only=true")
        alerts = alerts_response.json()
        
        if len(alerts) > 0:
            alert_id = alerts[0]["id"]
            response = await admin_client.patch(f"/api/pms/alerts/{alert_id}/read")
            assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_mark_all_alerts_read(self, admin_client):
        """Test marking all alerts as read"""
        response = await admin_client.post("/api/pms/alerts/mark-all-read")
        assert response.status_code == 200
        assert "message" in response.json()
    
    @pytest.mark.asyncio
    async def test_artist_cannot_refresh_alerts(self, artist_client):
        """Artists cannot trigger alert refresh"""
        response = await artist_client.post("/api/pms/alerts/refresh")
        assert response.status_code == 403

# ============== PLANNING TESTS ==============

class TestPlanning:
    """Test Planning/Calendar system"""
    
    @pytest.mark.asyncio
    async def test_list_planning_events(self, admin_client):
        """Test listing planning events"""
        response = await admin_client.get("/api/pms/planning")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
    
    @pytest.mark.asyncio
    async def test_create_planning_event(self, admin_client):
        """Test creating a planning event"""
        event_data = {
            "title": f"Test Event {uuid.uuid4().hex[:8]}",
            "event_type": "milestone",
            "start_date": (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%Y-%m-%d"),
            "color_code": "#00E0C6"
        }
        response = await admin_client.post("/api/pms/planning", json=event_data)
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == event_data["title"]
        assert data["event_type"] == "milestone"
    
    @pytest.mark.asyncio
    async def test_update_planning_event(self, admin_client):
        """Test updating a planning event"""
        # Create event
        event_data = {
            "title": f"Update Event {uuid.uuid4().hex[:8]}",
            "event_type": "milestone",
            "start_date": datetime.now(timezone.utc).strftime("%Y-%m-%d")
        }
        create_response = await admin_client.post("/api/pms/planning", json=event_data)
        event_id = create_response.json()["id"]
        
        # Update event
        update_data = {"title": "Updated Event Title", "color_code": "#FF5252"}
        response = await admin_client.patch(f"/api/pms/planning/{event_id}", json=update_data)
        assert response.status_code == 200
        assert response.json()["title"] == "Updated Event Title"
    
    @pytest.mark.asyncio
    async def test_delete_planning_event(self, admin_client):
        """Test deleting a planning event"""
        # Create event
        event_data = {
            "title": f"Delete Event {uuid.uuid4().hex[:8]}",
            "event_type": "external",
            "start_date": datetime.now(timezone.utc).strftime("%Y-%m-%d")
        }
        create_response = await admin_client.post("/api/pms/planning", json=event_data)
        event_id = create_response.json()["id"]
        
        # Delete event
        response = await admin_client.delete(f"/api/pms/planning/{event_id}")
        assert response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_calendar_view(self, admin_client):
        """Test calendar view endpoint"""
        start_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        end_date = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d")
        
        response = await admin_client.get(f"/api/pms/calendar?start_date={start_date}&end_date={end_date}")
        assert response.status_code == 200
        data = response.json()
        assert "events" in data
        assert "count" in data
    
    @pytest.mark.asyncio
    async def test_artist_cannot_create_planning_event(self, artist_client):
        """Artists cannot create planning events"""
        event_data = {
            "title": "Artist Event",
            "event_type": "milestone",
            "start_date": datetime.now(timezone.utc).strftime("%Y-%m-%d")
        }
        response = await artist_client.post("/api/pms/planning", json=event_data)
        assert response.status_code == 403

# ============== DASHBOARD TESTS ==============

class TestDashboard:
    """Test Dashboard/Summary endpoints"""
    
    @pytest.mark.asyncio
    async def test_pms_summary(self, admin_client):
        """Test PMS dashboard summary"""
        response = await admin_client.get("/api/pms/summary")
        assert response.status_code == 200
        data = response.json()
        assert "releases_pipeline" in data
        assert "critical_tasks" in data
        assert "recent_alerts" in data
        assert "upcoming_events" in data
        assert "overdue_tasks_count" in data
        assert "unread_alerts_count" in data
    
    @pytest.mark.asyncio
    async def test_pms_stats(self, admin_client):
        """Test PMS statistics"""
        response = await admin_client.get("/api/pms/stats")
        assert response.status_code == 200
        data = response.json()
        assert "tasks" in data
        assert "alerts" in data
        assert "releases" in data
        assert "total" in data["tasks"]
        assert "by_status" in data["tasks"]
    
    @pytest.mark.asyncio
    async def test_workspace_members(self, admin_client):
        """Test getting workspace members"""
        response = await admin_client.get("/api/pms/members")
        assert response.status_code == 200
        data = response.json()
        assert "members" in data
        assert "count" in data
        assert len(data["members"]) > 0

# ============== TENANT ISOLATION TESTS ==============

class TestTenantIsolation:
    """Test workspace/tenant isolation"""
    
    @pytest.mark.asyncio
    async def test_tasks_workspace_scoped(self, admin_client):
        """Tasks are scoped to workspace"""
        # All tasks should have workspace_id matching user's tenant
        response = await admin_client.get("/api/pms/tasks")
        assert response.status_code == 200
        tasks = response.json()
        
        if len(tasks) > 0:
            workspace_id = tasks[0]["workspace_id"]
            assert all(t["workspace_id"] == workspace_id for t in tasks)
    
    @pytest.mark.asyncio
    async def test_alerts_workspace_scoped(self, admin_client):
        """Alerts are scoped to workspace"""
        response = await admin_client.get("/api/pms/alerts")
        assert response.status_code == 200
        alerts = response.json()
        
        if len(alerts) > 0:
            workspace_id = alerts[0]["workspace_id"]
            assert all(a["workspace_id"] == workspace_id for a in alerts)

# ============== ALERT ENGINE TESTS ==============

class TestAlertEngine:
    """Test automated alert generation"""
    
    @pytest.mark.asyncio
    async def test_overdue_task_creates_alert(self, admin_client):
        """Creating an overdue task should generate an alert"""
        # Create task with past deadline
        past_date = (datetime.now(timezone.utc) - timedelta(days=3)).strftime("%Y-%m-%d")
        task_data = {
            "title": f"Overdue Task {uuid.uuid4().hex[:8]}",
            "priority": "high",
            "deadline": past_date
        }
        create_response = await admin_client.post("/api/pms/tasks", json=task_data)
        assert create_response.status_code == 200
        
        # Trigger alert refresh
        await admin_client.post("/api/pms/alerts/refresh")
        
        # Check for alert
        alerts_response = await admin_client.get("/api/pms/alerts?alert_type=TASK_OVERDUE")
        alerts = alerts_response.json()
        # Should have at least one overdue alert
        assert any("overdue" in a["message"].lower() for a in alerts)

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-x"])
