# LabelOS - Cockpit Assistant V2 API Tests
# Tests for /api/cockpits/v2/assistant endpoint with all 7 roles
# Tests missions, risks, quick actions, handoffs, and daily closure

import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://risk-simulation-hub.preview.emergentagent.com')

# Test credentials for all 7 roles
TEST_ACCOUNTS = {
    "SYSTEM_ADMIN": {"email": "admin.test@labelos.io", "password": "TestLabelOS2025!"},
    "LABEL_ADMIN": {"email": "label.admin@labelos.io", "password": "TestLabelOS2025!"},
    "OPS_MANAGER": {"email": "ops.manager@labelos.io", "password": "TestLabelOS2025!"},
    "CREATIVE_USER": {"email": "creative@labelos.io", "password": "TestLabelOS2025!"},
    "ARTIST_USER": {"email": "artist@labelos.io", "password": "TestLabelOS2025!"},
    "FINANCE_RESTRICT": {"email": "finance@labelos.io", "password": "TestLabelOS2025!"},
    "PARTNER_VIEW": {"email": "partner@labelos.io", "password": "TestLabelOS2025!"},
}


@pytest.fixture(scope="module")
def tokens():
    """Get auth tokens for all test accounts"""
    result = {}
    for role, creds in TEST_ACCOUNTS.items():
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": creds["email"],
            "password": creds["password"]
        })
        if response.status_code == 200:
            data = response.json()
            result[role] = data.get("access_token") or data.get("token")
        else:
            result[role] = None
    return result


class TestCockpitAssistantV2API:
    """Test suite for Cockpit Assistant V2 endpoints"""
    
    # ============== ASSISTANT ENDPOINT TESTS ==============
    
    def test_assistant_endpoint_system_admin(self, tokens):
        """Test assistant endpoint for SYSTEM_ADMIN role"""
        token = tokens.get("SYSTEM_ADMIN")
        if not token:
            pytest.skip("SYSTEM_ADMIN login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Validate response structure
        assert "workspace_id" in data
        assert "workspace_name" in data
        assert "role" in data
        assert data["role"] == "SYSTEM_ADMIN"
        assert "greeting" in data
        assert "missions" in data
        assert "risks" in data
        assert "quick_actions" in data
        assert "counters" in data
        assert "pending_handoffs" in data
        
        # Validate counters structure
        counters = data["counters"]["counters"]
        assert "active_members" in counters
        assert "pending_approvals" in counters
        assert "active_sessions" in counters
    
    def test_assistant_endpoint_label_admin(self, tokens):
        """Test assistant endpoint for LABEL_ADMIN role"""
        token = tokens.get("LABEL_ADMIN")
        if not token:
            pytest.skip("LABEL_ADMIN login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["role"] == "LABEL_ADMIN"
        counters = data["counters"]["counters"]
        assert "total_releases" in counters
        assert "total_artists" in counters
        assert "pending_approvals" in counters
    
    def test_assistant_endpoint_ops_manager(self, tokens):
        """Test assistant endpoint for OPS_MANAGER role"""
        token = tokens.get("OPS_MANAGER")
        if not token:
            pytest.skip("OPS_MANAGER login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["role"] == "OPS_MANAGER"
        counters = data["counters"]["counters"]
        assert "my_tasks" in counters
        assert "overdue" in counters
        assert "unassigned" in counters
    
    def test_assistant_endpoint_creative_user(self, tokens):
        """Test assistant endpoint for CREATIVE_USER role"""
        token = tokens.get("CREATIVE_USER")
        if not token:
            pytest.skip("CREATIVE_USER login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["role"] == "CREATIVE_USER"
        counters = data["counters"]["counters"]
        assert "my_tasks" in counters
        assert "documents" in counters
    
    def test_assistant_endpoint_artist_user(self, tokens):
        """Test assistant endpoint for ARTIST_USER role"""
        token = tokens.get("ARTIST_USER")
        if not token:
            pytest.skip("ARTIST_USER login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["role"] == "ARTIST_USER"
        counters = data["counters"]["counters"]
        assert "my_releases" in counters
        assert "my_tasks" in counters
    
    def test_assistant_endpoint_finance_restrict(self, tokens):
        """Test assistant endpoint for FINANCE_RESTRICT role"""
        token = tokens.get("FINANCE_RESTRICT")
        if not token:
            pytest.skip("FINANCE_RESTRICT login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["role"] == "FINANCE_RESTRICT"
        counters = data["counters"]["counters"]
        assert "my_tasks" in counters
        assert "finance_tasks" in counters
    
    def test_assistant_endpoint_partner_view(self, tokens):
        """Test assistant endpoint for PARTNER_VIEW role"""
        token = tokens.get("PARTNER_VIEW")
        if not token:
            pytest.skip("PARTNER_VIEW login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["role"] == "PARTNER_VIEW"
        counters = data["counters"]["counters"]
        assert "shared_documents" in counters
        assert "visible_projects" in counters
    
    # ============== MISSION STRUCTURE TESTS ==============
    
    def test_mission_structure(self, tokens):
        """Test that missions have correct structure"""
        token = tokens.get("OPS_MANAGER")
        if not token:
            pytest.skip("OPS_MANAGER login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        for mission in data.get("missions", []):
            assert "id" in mission
            assert "title" in mission
            assert "description" in mission
            assert "priority" in mission
            assert mission["priority"] in ["P0", "P1", "P2"]
            assert "status" in mission
            assert mission["status"] in ["pending", "in_progress", "completed", "blocked"]
    
    def test_risk_structure(self, tokens):
        """Test that risks have correct structure"""
        token = tokens.get("OPS_MANAGER")
        if not token:
            pytest.skip("OPS_MANAGER login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        for risk in data.get("risks", []):
            assert "id" in risk
            assert "severity" in risk
            assert risk["severity"] in ["critical", "warning", "info", "success"]
            assert "title" in risk
            assert "description" in risk
            assert "detected_at" in risk
    
    def test_quick_action_structure(self, tokens):
        """Test that quick actions have correct structure"""
        token = tokens.get("LABEL_ADMIN")
        if not token:
            pytest.skip("LABEL_ADMIN login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert len(data.get("quick_actions", [])) > 0, "Should have at least one quick action"
        
        for action in data.get("quick_actions", []):
            assert "id" in action
            assert "label" in action
            assert "icon" in action
    
    # ============== HANDOFF TESTS ==============
    
    def test_create_handoff(self, tokens):
        """Test creating a handoff between departments"""
        token = tokens.get("OPS_MANAGER")
        if not token:
            pytest.skip("OPS_MANAGER login failed")
        
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {
            "to_department": "Créatif",
            "entity_type": "task",
            "entity_id": "TEST_task_handoff_123",
            "entity_title": "Test Task for Handoff",
            "message": "Please review this task - pytest test"
        }
        
        response = requests.post(f"{BASE_URL}/api/cockpits/v2/handoffs", headers=headers, json=payload)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data.get("success") is True
        assert "handoff_id" in data
        
        return data.get("handoff_id")
    
    def test_accept_handoff(self, tokens):
        """Test accepting a handoff"""
        # First create a handoff
        token = tokens.get("OPS_MANAGER")
        if not token:
            pytest.skip("OPS_MANAGER login failed")
        
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        payload = {
            "to_department": "Opérations",
            "entity_type": "task",
            "entity_id": "TEST_task_accept_123",
            "entity_title": "Test Task to Accept",
            "message": "Please accept this handoff - pytest test"
        }
        
        create_response = requests.post(f"{BASE_URL}/api/cockpits/v2/handoffs", headers=headers, json=payload)
        assert create_response.status_code == 200
        handoff_id = create_response.json().get("handoff_id")
        
        # Now accept it
        accept_response = requests.post(f"{BASE_URL}/api/cockpits/v2/handoffs/{handoff_id}/accept", headers=headers)
        
        assert accept_response.status_code == 200, f"Expected 200, got {accept_response.status_code}: {accept_response.text}"
        data = accept_response.json()
        assert data.get("success") is True
    
    # ============== DAILY CLOSURE TESTS ==============
    
    def test_daily_closure(self, tokens):
        """Test daily closure endpoint"""
        token = tokens.get("SYSTEM_ADMIN")
        if not token:
            pytest.skip("SYSTEM_ADMIN login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/daily-closure", headers=headers)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert "workspace_id" in data
        assert "date" in data
        assert "summary" in data
        assert "activity_log" in data
        
        # Validate summary structure
        summary = data["summary"]
        assert "total_actions" in summary
        assert "unique_users_active" in summary
    
    def test_daily_closure_with_date(self, tokens):
        """Test daily closure endpoint with specific date"""
        token = tokens.get("SYSTEM_ADMIN")
        if not token:
            pytest.skip("SYSTEM_ADMIN login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        today = datetime.now().strftime("%Y-%m-%d")
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/daily-closure?date={today}", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["date"] == today
    
    # ============== AUTH TESTS ==============
    
    def test_assistant_requires_auth(self):
        """Test that assistant endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
    
    def test_handoff_requires_auth(self):
        """Test that handoff endpoint requires authentication"""
        payload = {
            "to_department": "Test",
            "entity_type": "task",
            "entity_id": "test",
            "entity_title": "Test",
            "message": "Test"
        }
        response = requests.post(f"{BASE_URL}/api/cockpits/v2/handoffs", json=payload)
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
    
    def test_daily_closure_requires_auth(self):
        """Test that daily closure endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/daily-closure")
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
    
    # ============== ROLE-SPECIFIC QUICK ACTIONS TESTS ==============
    
    def test_ops_manager_has_task_actions(self, tokens):
        """Test that OPS_MANAGER has task-related quick actions"""
        token = tokens.get("OPS_MANAGER")
        if not token:
            pytest.skip("OPS_MANAGER login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        action_ids = [a["id"] for a in data.get("quick_actions", [])]
        assert "new_task" in action_ids or "my_tasks" in action_ids
    
    def test_label_admin_has_release_actions(self, tokens):
        """Test that LABEL_ADMIN has release-related quick actions"""
        token = tokens.get("LABEL_ADMIN")
        if not token:
            pytest.skip("LABEL_ADMIN login failed")
        
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/api/cockpits/v2/assistant", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        action_ids = [a["id"] for a in data.get("quick_actions", [])]
        assert "new_release" in action_ids or "pipeline" in action_ids


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
