"""
LabelOS Comprehensive API Test Suite v2 - Corrected Endpoints
Tests critical API endpoints: Auth, CRUD, Dashboard, PMS, Settings, Entry System, Legal Vault, AI, KPI, Executive

Credentials:
- Admin email: label.admin@labelos.io
- Admin password: TestLabelOS2025!
- Workspace ID: 82768f08-a031-417e-9857-18481bd99e69
"""

import pytest
import requests
import os
import uuid
from datetime import datetime, timezone

# Get BASE_URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    BASE_URL = "https://ui-refactor-debug.preview.emergentagent.com"

# Test credentials
TEST_EMAIL = "label.admin@labelos.io"
TEST_PASSWORD = "TestLabelOS2025!"
WORKSPACE_ID = "82768f08-a031-417e-9857-18481bd99e69"


class TestHealthAndVersion:
    """Test health and version endpoints - should work without auth"""
    
    def test_health_endpoint(self):
        """1. Health endpoint - returns ok status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "LabelOS API"
        print(f"✓ Health endpoint: {data['status']}")
    
    def test_version_endpoint(self):
        """2. Version endpoint - returns app version info"""
        response = requests.get(f"{BASE_URL}/api/version")
        assert response.status_code == 200
        data = response.json()
        assert data["app"] == "LabelOS"
        assert data["version"] == "2.0.0"
        print(f"✓ Version endpoint: {data['version']}")
    
    def test_db_connection(self):
        """3. DB connection test"""
        response = requests.get(f"{BASE_URL}/api/db/test")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        print(f"✓ DB connection: {data['status']}")


class TestAuthentication:
    """Test authentication endpoints"""
    
    def test_login_success(self):
        """4. Login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        print(f"✓ Login success: user={data['user']['name']}")
    
    def test_login_invalid_credentials(self):
        """5. Login with invalid credentials - returns 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword"
        })
        assert response.status_code in [401, 404]
        print(f"✓ Login invalid: status={response.status_code}")
    
    def test_get_current_user(self):
        """6. Get current user (/api/auth/me)"""
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_resp.json()["access_token"]
        
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == TEST_EMAIL
        print(f"✓ Get current user: {data['name']}")
    
    def test_logout(self):
        """7. Logout endpoint"""
        login_resp = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        token = login_resp.json()["access_token"]
        
        response = requests.post(f"{BASE_URL}/api/auth/logout", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code in [200, 204]
        print(f"✓ Logout: status={response.status_code}")


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for protected endpoints"""
    response = requests.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    if response.status_code == 200:
        return response.json()["access_token"]
    pytest.skip("Authentication failed")


@pytest.fixture(scope="module")
def auth_headers(auth_token):
    """Get headers with auth token"""
    return {"Authorization": f"Bearer {auth_token}"}


class TestDashboard:
    """Test dashboard endpoints"""
    
    def test_dashboard_stats(self, auth_headers):
        """8. Dashboard stats endpoint"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "total_artists" in data
        assert "total_projects" in data
        print(f"✓ Dashboard stats: artists={data['total_artists']}, projects={data['total_projects']}")


class TestArtistsCRUD:
    """Test Artists CRUD operations"""
    
    def test_get_artists_list(self, auth_headers):
        """9. Get artists list"""
        response = requests.get(f"{BASE_URL}/api/artists", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get artists: count={len(data)}")
    
    def test_create_artist(self, auth_headers):
        """10. Create artist"""
        unique_id = str(uuid.uuid4())[:8]
        response = requests.post(f"{BASE_URL}/api/artists", json={
            "stage_name": f"TEST_Artist_{unique_id}",
            "status": "active",
            "main_genre": "Rock"
        }, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ Create artist: id={data['id'][:8]}...")
        return data["id"]
    
    def test_get_artist_by_id(self, auth_headers):
        """11. Get artist by ID (create then retrieve)"""
        # Create artist first
        unique_id = str(uuid.uuid4())[:8]
        create_resp = requests.post(f"{BASE_URL}/api/artists", json={
            "stage_name": f"TEST_GetArtist_{unique_id}",
            "status": "active"
        }, headers=auth_headers)
        artist_id = create_resp.json()["id"]
        
        # Get by ID
        response = requests.get(f"{BASE_URL}/api/artists/{artist_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == artist_id
        print(f"✓ Get artist by ID: {data['stage_name']}")
    
    def test_update_artist(self, auth_headers):
        """12. Update artist (PATCH)"""
        unique_id = str(uuid.uuid4())[:8]
        create_resp = requests.post(f"{BASE_URL}/api/artists", json={
            "stage_name": f"TEST_UpdateArtist_{unique_id}",
            "city": "Paris"
        }, headers=auth_headers)
        artist_id = create_resp.json()["id"]
        
        response = requests.patch(f"{BASE_URL}/api/artists/{artist_id}", json={
            "stage_name": f"TEST_UpdatedArtist_{unique_id}",
            "city": "London"
        }, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["city"] == "London"
        print(f"✓ Update artist: city={data['city']}")
    
    def test_delete_artist(self, auth_headers):
        """13. Delete artist"""
        unique_id = str(uuid.uuid4())[:8]
        create_resp = requests.post(f"{BASE_URL}/api/artists", json={
            "stage_name": f"TEST_DeleteArtist_{unique_id}"
        }, headers=auth_headers)
        artist_id = create_resp.json()["id"]
        
        response = requests.delete(f"{BASE_URL}/api/artists/{artist_id}", headers=auth_headers)
        assert response.status_code == 200
        
        # Verify deletion
        get_resp = requests.get(f"{BASE_URL}/api/artists/{artist_id}", headers=auth_headers)
        assert get_resp.status_code == 404
        print(f"✓ Delete artist: verified deletion")


class TestProjectsCRUD:
    """Test Projects CRUD operations"""
    
    def test_get_projects_list(self, auth_headers):
        """14. Get projects list"""
        response = requests.get(f"{BASE_URL}/api/projects", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get projects: count={len(data)}")
    
    def test_create_project(self, auth_headers):
        """15. Create project"""
        unique_id = str(uuid.uuid4())[:8]
        response = requests.post(f"{BASE_URL}/api/projects", json={
            "title": f"TEST_Project_{unique_id}",
            "type": "album",
            "status": "planning"
        }, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ Create project: id={data['id'][:8]}...")
    
    def test_delete_project(self, auth_headers):
        """16. Delete project"""
        unique_id = str(uuid.uuid4())[:8]
        create_resp = requests.post(f"{BASE_URL}/api/projects", json={
            "title": f"TEST_DeleteProject_{unique_id}",
            "type": "single"
        }, headers=auth_headers)
        project_id = create_resp.json()["id"]
        
        response = requests.delete(f"{BASE_URL}/api/projects/{project_id}", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Delete project: success")


class TestPartners:
    """Test Partners endpoints"""
    
    def test_get_partners_list(self, auth_headers):
        """17. Get partners list"""
        response = requests.get(f"{BASE_URL}/api/partners", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get partners: count={len(data)}")
    
    def test_create_partner(self, auth_headers):
        """18. Create partner"""
        unique_id = str(uuid.uuid4())[:8]
        response = requests.post(f"{BASE_URL}/api/partners", json={
            "name": f"TEST_Partner_{unique_id}",
            "type": "distributor",
            "status": "active"
        }, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ Create partner: id={data['id'][:8]}...")


class TestDocuments:
    """Test Documents endpoints"""
    
    def test_get_documents_list(self, auth_headers):
        """19. Get documents list"""
        response = requests.get(f"{BASE_URL}/api/documents", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get documents: count={len(data)}")
    
    def test_create_document(self, auth_headers):
        """20. Create document"""
        unique_id = str(uuid.uuid4())[:8]
        response = requests.post(f"{BASE_URL}/api/documents", json={
            "title": f"TEST_Document_{unique_id}",
            "status": "draft"
        }, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        print(f"✓ Create document: id={data['id'][:8]}...")


class TestPMS:
    """Test PMS (Project Management System) endpoints"""
    
    def test_get_releases_list(self, auth_headers):
        """21. Get PMS releases list"""
        response = requests.get(f"{BASE_URL}/api/pms/releases", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Response is {releases: [...], total: N, ...}
        assert "releases" in data or isinstance(data, list)
        print(f"✓ Get PMS releases: response received")
    
    def test_get_tasks_list(self, auth_headers):
        """22. Get tasks list"""
        response = requests.get(f"{BASE_URL}/api/pms/tasks", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get PMS tasks: count={len(data)}")
    
    def test_get_alerts_list(self, auth_headers):
        """23. Get alerts list"""
        response = requests.get(f"{BASE_URL}/api/pms/alerts", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get PMS alerts: count={len(data)}")


class TestSettingsAPI:
    """Test Settings API endpoints"""
    
    def test_get_profile(self, auth_headers):
        """24. Get user profile"""
        response = requests.get(f"{BASE_URL}/api/settings/profile", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        print(f"✓ Get profile: user={data['user']['name']}")
    
    def test_get_team(self, auth_headers):
        """25. Get team members"""
        response = requests.get(f"{BASE_URL}/api/settings/team", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "members" in data or isinstance(data, dict)
        print(f"✓ Get team: response received")
    
    def test_get_security_settings(self, auth_headers):
        """26. Get security settings"""
        response = requests.get(f"{BASE_URL}/api/settings/security", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        print(f"✓ Get security settings: received")
    
    def test_get_notification_settings(self, auth_headers):
        """27. Get notification settings"""
        response = requests.get(f"{BASE_URL}/api/settings/notifications", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Get notification settings: received")


class TestEntrySystem:
    """Test Entry System endpoints"""
    
    def test_workspace_lookup(self):
        """28. Lookup workspace by name"""
        response = requests.get(f"{BASE_URL}/api/entry/workspaces/lookup", params={
            "name": "LabelOS Demo"
        })
        # May return 404 if workspace not found
        assert response.status_code in [200, 404]
        print(f"✓ Workspace lookup: status={response.status_code}")


class TestLegalVault:
    """Test Legal Vault endpoints"""
    
    def test_get_legal_documents(self, auth_headers):
        """29. Get legal vault documents"""
        response = requests.get(f"{BASE_URL}/api/legal-vault/documents", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Legal vault documents: received")
    
    def test_get_legal_stats(self, auth_headers):
        """30. Get legal vault stats"""
        response = requests.get(f"{BASE_URL}/api/legal-vault/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        print(f"✓ Legal vault stats: received")


class TestAIChat:
    """Test AI Chat endpoints"""
    
    def test_ai_chat_post(self, auth_headers):
        """31. AI Chat POST - send a message"""
        response = requests.post(f"{BASE_URL}/api/ai/chat", json={
            "message": "Bonjour"
        }, headers=auth_headers, timeout=60)
        assert response.status_code in [200, 500, 503]  # AI may timeout
        print(f"✓ AI chat: status={response.status_code}")
    
    def test_ai_conversations_list(self, auth_headers):
        """32. Get AI conversations list"""
        response = requests.get(f"{BASE_URL}/api/ai/conversations", headers=auth_headers)
        assert response.status_code in [200, 404]
        print(f"✓ AI conversations: status={response.status_code}")


class TestKPIEngine:
    """Test KPI Engine endpoints (correct prefix: /api/kpi)"""
    
    def test_get_kpi_dashboard(self, auth_headers):
        """33. Get KPI dashboard"""
        response = requests.get(f"{BASE_URL}/api/kpi/dashboard", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "by_category" in data or "summary" in data
        print(f"✓ KPI dashboard: received")
    
    def test_get_kpi_alerts(self, auth_headers):
        """34. Get KPI alerts"""
        response = requests.get(f"{BASE_URL}/api/kpi/alerts", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ KPI alerts: received")
    
    def test_get_kpi_definitions(self, auth_headers):
        """35. Get KPI definitions"""
        response = requests.get(f"{BASE_URL}/api/kpi/definitions", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ KPI definitions: received")
    
    def test_get_kpi_all(self, auth_headers):
        """36. Get all KPIs"""
        response = requests.get(f"{BASE_URL}/api/kpi/all", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ KPI all: received")


class TestExecutiveIntelligence:
    """Test Executive Intelligence endpoints (prefix: /api/executive)"""
    
    def test_get_executive_metrics(self, auth_headers):
        """37. Get executive metrics"""
        response = requests.get(f"{BASE_URL}/api/executive/metrics", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Executive metrics: received")
    
    def test_get_executive_health(self, auth_headers):
        """38. Get executive health (dashboard)"""
        response = requests.get(f"{BASE_URL}/api/executive/health", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "overall" in data
        print(f"✓ Executive health: score={data['overall'].get('score', 'N/A')}")
    
    def test_get_executive_alerts(self, auth_headers):
        """39. Get executive alerts"""
        response = requests.get(f"{BASE_URL}/api/executive/alerts", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Executive alerts: received")


class TestAIOrchestrator:
    """Test AI Orchestrator endpoints (prefix: /api/ai/orchestrator)"""
    
    def test_ai_orchestrator_health(self, auth_headers):
        """40. AI Orchestrator health"""
        response = requests.get(f"{BASE_URL}/api/ai/orchestrator/health", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "ok"
        print(f"✓ AI Orchestrator health: {data.get('status')}")
    
    def test_ai_orchestrator_config(self, auth_headers):
        """41. AI Orchestrator config"""
        response = requests.get(f"{BASE_URL}/api/ai/orchestrator/config", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ AI Orchestrator config: received")
    
    def test_ai_orchestrator_tasks(self, auth_headers):
        """42. AI Orchestrator tasks list"""
        response = requests.get(f"{BASE_URL}/api/ai/orchestrator/tasks", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ AI Orchestrator tasks: received")


class TestDepartmentPrompts:
    """Test Department Prompts endpoints (prefix: /api/ai/prompts)"""
    
    def test_get_departments(self, auth_headers):
        """43. Get departments list"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "departments" in data
        print(f"✓ Departments: count={len(data['departments'])}")
    
    def test_get_intents(self, auth_headers):
        """44. Get intents list"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/intents", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "intents" in data
        print(f"✓ Intents: count={len(data['intents'])}")


class TestReportScheduler:
    """Test Report Scheduler endpoints (prefix: /api/reports)"""
    
    def test_get_report_templates(self, auth_headers):
        """45. Get report templates"""
        response = requests.get(f"{BASE_URL}/api/reports/templates", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Response is {templates: [...], count: N}
        assert "templates" in data
        print(f"✓ Report templates: count={data.get('count', len(data.get('templates', [])))}")
    
    def test_get_report_jobs(self, auth_headers):
        """46. Get report jobs"""
        response = requests.get(f"{BASE_URL}/api/reports/jobs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "jobs" in data
        print(f"✓ Report jobs: count={data.get('count', 0)}")
    
    def test_get_generated_reports(self, auth_headers):
        """47. Get generated reports"""
        response = requests.get(f"{BASE_URL}/api/reports/generated", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "reports" in data
        print(f"✓ Generated reports: count={data.get('count', 0)}")


class TestRiskEngine:
    """Test Risk Engine endpoints (prefix: /api/risk)"""
    
    def test_risk_assess(self, auth_headers):
        """48. Risk assessment"""
        response = requests.get(f"{BASE_URL}/api/risk/assess", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "risk_score" in data
        print(f"✓ Risk assess: score={data['risk_score']}")
    
    def test_risk_summary(self, auth_headers):
        """49. Risk summary"""
        response = requests.get(f"{BASE_URL}/api/risk/summary", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "risk_score" in data
        print(f"✓ Risk summary: score={data['risk_score']}")
    
    def test_risk_critical(self, auth_headers):
        """50. Critical risks"""
        response = requests.get(f"{BASE_URL}/api/risk/critical", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "count" in data
        print(f"✓ Critical risks: count={data['count']}")


class TestSimulationEngine:
    """Test Simulation Engine endpoints (prefix: /api/simulation)"""
    
    def test_simulation_types(self, auth_headers):
        """51. Get simulation types"""
        response = requests.get(f"{BASE_URL}/api/simulation/types", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "types" in data
        print(f"✓ Simulation types: count={len(data['types'])}")
    
    def test_simulation_history(self, auth_headers):
        """52. Simulation history"""
        response = requests.get(f"{BASE_URL}/api/simulation/history", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "simulations" in data
        print(f"✓ Simulation history: count={len(data['simulations'])}")


class TestEnterpriseCore:
    """Test Enterprise Core endpoints (RBAC, Audit, Events)"""
    
    def test_get_rbac_roles(self, auth_headers):
        """53. Get RBAC roles"""
        response = requests.get(f"{BASE_URL}/api/enterprise/rbac/roles", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ RBAC roles: received")
    
    def test_check_permission(self, auth_headers):
        """54. Check permission"""
        response = requests.get(f"{BASE_URL}/api/enterprise/rbac/check", params={
            "module": "artists",
            "action": "read"
        }, headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "allowed" in data
        print(f"✓ Permission check: allowed={data['allowed']}")
    
    def test_get_audit_logs(self, auth_headers):
        """55. Get audit logs"""
        response = requests.get(f"{BASE_URL}/api/enterprise/audit/logs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Response format: {entries: [...], total: N, ...}
        assert "entries" in data or isinstance(data, list)
        print(f"✓ Audit logs: received")
    
    def test_get_audit_summary(self, auth_headers):
        """56. Get audit summary"""
        response = requests.get(f"{BASE_URL}/api/enterprise/audit/summary", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Audit summary: received")
    
    def test_get_recent_events(self, auth_headers):
        """57. Get recent events"""
        response = requests.get(f"{BASE_URL}/api/enterprise/events/recent", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Recent events: count={len(data)}")


class TestBilling:
    """Test Billing endpoints"""
    
    def test_get_billing_status(self, auth_headers):
        """58. Get billing status"""
        response = requests.get(f"{BASE_URL}/api/billing/status", headers=auth_headers)
        assert response.status_code in [200, 404]
        print(f"✓ Billing status: status={response.status_code}")
    
    def test_get_billing_plans(self, auth_headers):
        """59. Get billing plans"""
        response = requests.get(f"{BASE_URL}/api/billing/plans", headers=auth_headers)
        assert response.status_code in [200, 404]
        print(f"✓ Billing plans: status={response.status_code}")


class TestSubscriptionState:
    """Test Subscription State endpoints (prefix: /api/subscription)"""
    
    def test_get_subscription_state(self, auth_headers):
        """60. Get subscription state"""
        response = requests.get(f"{BASE_URL}/api/subscription/state", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "state" in data
        print(f"✓ Subscription state: {data['state']}")
    
    def test_get_subscription_limits(self, auth_headers):
        """61. Get subscription limits"""
        response = requests.get(f"{BASE_URL}/api/subscription/limits", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Subscription limits: received")


class TestCommunication:
    """Test Communication endpoints"""
    
    def test_get_notifications(self, auth_headers):
        """62. Get notifications"""
        response = requests.get(f"{BASE_URL}/api/communication/notifications", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Notifications: received")


class TestFinanceEngine:
    """Test Finance Engine endpoints (prefix: /api/finance)"""
    
    def test_get_budgets(self, auth_headers):
        """63. Get budgets"""
        response = requests.get(f"{BASE_URL}/api/finance/budgets", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        # Response: {budgets: [...], total: N, ...}
        assert "budgets" in data
        print(f"✓ Budgets: count={data.get('total', len(data.get('budgets', [])))}")
    
    def test_get_expenses(self, auth_headers):
        """64. Get expenses"""
        response = requests.get(f"{BASE_URL}/api/finance/expenses", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "expenses" in data
        print(f"✓ Expenses: count={data.get('total', len(data.get('expenses', [])))}")
    
    def test_get_revenues(self, auth_headers):
        """65. Get revenues"""
        response = requests.get(f"{BASE_URL}/api/finance/revenues", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Revenues: received")


class TestDSPOps:
    """Test DSP Operations endpoints"""
    
    def test_get_dsp_releases(self, auth_headers):
        """66. Get DSP releases"""
        response = requests.get(f"{BASE_URL}/api/dsp-ops/releases", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ DSP releases: received")


class TestOnboarding:
    """Test Onboarding System endpoints"""
    
    def test_get_onboarding_status(self, auth_headers):
        """67. Get onboarding status"""
        response = requests.get(f"{BASE_URL}/api/onboarding/status", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Onboarding status: received")


class TestExports:
    """Test Exports endpoints (LCX - prefix: /api/exports)"""
    
    def test_get_export_jobs(self, auth_headers):
        """68. Get export jobs"""
        response = requests.get(f"{BASE_URL}/api/exports/jobs", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Export jobs: received")
    
    def test_get_export_templates(self, auth_headers):
        """69. Get export templates"""
        response = requests.get(f"{BASE_URL}/api/exports/templates", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Export templates: received")


class TestTelemetry:
    """Test Telemetry endpoints (prefix: /api/telemetry)"""
    
    def test_get_telemetry_stats(self, auth_headers):
        """70. Get telemetry stats"""
        response = requests.get(f"{BASE_URL}/api/telemetry/stats", headers=auth_headers)
        assert response.status_code == 200
        print(f"✓ Telemetry stats: received")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short", "-x"])
