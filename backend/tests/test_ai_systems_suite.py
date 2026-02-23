"""
LabelOS - Phase 11: AI Systems Suite Tests
Tests for AI Orchestrator, KPI Engine, Report Scheduler, and Department Prompts
Using class-level authentication to avoid rate limiting
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://risk-simulation-hub.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = "label.admin@labelos.io"
TEST_PASSWORD = "TestLabelOS2025!"


@pytest.fixture(scope="module")
def auth_session():
    """Module-level fixture: Login once and reuse token"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    
    # Login
    response = session.post(f"{BASE_URL}/api/auth/login", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    token = data.get("access_token")
    assert token, "No access_token received"
    
    session.headers.update({"Authorization": f"Bearer {token}"})
    yield session


class TestAIOrchestratorModule:
    """AI Orchestrator Tests"""
    
    def test_orchestrator_health(self):
        """Test AI Orchestrator health endpoint"""
        response = requests.get(f"{BASE_URL}/api/ai/orchestrator/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ok"
        assert data["configured"] == True
        assert "claude" in data["providers"]
        assert "chat" in data["intents"]
        assert len(data["departments"]) == 7
        assert "caching" in data["features"]
        print("✓ AI Orchestrator health check passed")
    
    def test_orchestrator_config(self):
        """Test AI Orchestrator config endpoint"""
        response = requests.get(f"{BASE_URL}/api/ai/orchestrator/config")
        assert response.status_code == 200
        
        data = response.json()
        assert "provider_routing" in data
        assert "cache_ttl" in data
        assert "timeouts" in data
        assert "chat" in data["provider_routing"]
        print("✓ AI Orchestrator config endpoint passed")
    
    def test_orchestrator_process_chat(self, auth_session):
        """Test AI Orchestrator process endpoint - chat intent"""
        response = auth_session.post(f"{BASE_URL}/api/ai/orchestrator/process", json={
            "message": "Bonjour, quel est le statut global?",
            "department": "general",
            "intent": "chat"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] in ["completed", "cached", "failed"]
        assert data["department"] == "general"
        assert data["intent"] == "chat"
        assert "task_id" in data
        assert "content" in data
        print(f"✓ AI Orchestrator chat - status: {data['status']}, provider: {data.get('provider')}")
    
    def test_orchestrator_process_ops_summary(self, auth_session):
        """Test AI Orchestrator - ops department summary"""
        response = auth_session.post(f"{BASE_URL}/api/ai/orchestrator/process", json={
            "message": "Résume les tâches en retard",
            "department": "ops",
            "intent": "summary"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "ops"
        assert data["intent"] == "summary"
        print(f"✓ AI Orchestrator ops summary - status: {data['status']}")
    
    def test_orchestrator_tasks_list(self, auth_session):
        """Test AI Orchestrator tasks list endpoint"""
        response = auth_session.get(f"{BASE_URL}/api/ai/orchestrator/tasks")
        assert response.status_code == 200
        
        data = response.json()
        assert "tasks" in data
        assert "count" in data
        print(f"✓ AI Orchestrator tasks list - count: {data['count']}")
    
    def test_orchestrator_cache_stats(self, auth_session):
        """Test AI Orchestrator cache stats"""
        response = auth_session.get(f"{BASE_URL}/api/ai/orchestrator/cache/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_entries" in data
        assert "total_hits" in data
        print(f"✓ AI Orchestrator cache stats - entries: {data['total_entries']}, hits: {data['total_hits']}")


class TestDepartmentPromptsModule:
    """Department Prompts Tests"""
    
    def test_departments_list(self):
        """Test Department Prompts - list all 7 departments"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments")
        assert response.status_code == 200
        
        data = response.json()
        assert "departments" in data
        assert len(data["departments"]) == 7
        
        dept_names = [d["department"] for d in data["departments"]]
        assert "finance" in dept_names
        assert "legal" in dept_names
        assert "ops" in dept_names
        assert "creative" in dept_names
        assert "artist" in dept_names
        assert "admin" in dept_names
        assert "general" in dept_names
        print(f"✓ Department Prompts - found {len(data['departments'])} departments")
    
    def test_department_config_finance(self):
        """Test get specific department config - finance"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments/finance")
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "finance"
        assert data["name_fr"] == "Finance"
        assert "default_prompt" in data
        assert "budget_analysis" in data["capabilities"]
        print("✓ Department finance config retrieved")
    
    def test_department_config_legal(self):
        """Test get department config - legal"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments/legal")
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "legal"
        assert "contract_analysis" in data["capabilities"]
        print("✓ Department legal config retrieved")
    
    def test_intents_list(self):
        """Test list available intents"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/intents")
        assert response.status_code == 200
        
        data = response.json()
        assert "intents" in data
        assert len(data["intents"]) == 6
        
        intent_codes = [i["code"] for i in data["intents"]]
        assert "chat" in intent_codes
        assert "analysis" in intent_codes
        assert "summary" in intent_codes
        print(f"✓ Intents list - found {len(data['intents'])} intents")
    
    def test_prompt_preview(self):
        """Test prompt preview functionality"""
        response = requests.post(f"{BASE_URL}/api/ai/prompts/preview", json={
            "department": "ops",
            "intent": "planning",
            "sample_context": {
                "workspace": "Test Label",
                "pending_tasks": 10,
                "upcoming_releases": 5
            }
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "ops"
        assert data["intent"] == "planning"
        assert "preview" in data
        assert len(data["preview"]) > 100
        print("✓ Prompt preview generated successfully")


class TestKPIEngineModule:
    """KPI Engine Tests"""
    
    def test_kpi_dashboard(self, auth_session):
        """Test KPI Dashboard - get complete dashboard"""
        response = auth_session.get(f"{BASE_URL}/api/kpi/dashboard")
        assert response.status_code == 200
        
        data = response.json()
        assert "workspace_id" in data
        assert "generated_at" in data
        assert "summary" in data
        assert "by_category" in data
        assert "alerts" in data
        
        summary = data["summary"]
        assert "total_kpis" in summary
        assert summary["total_kpis"] >= 17
        print(f"✓ KPI Dashboard - {summary['total_kpis']} KPIs, {len(data['alerts'])} alerts")
    
    def test_kpi_alerts(self, auth_session):
        """Test KPI Alerts endpoint"""
        response = auth_session.get(f"{BASE_URL}/api/kpi/alerts")
        assert response.status_code == 200
        
        data = response.json()
        assert "alerts" in data
        assert "count" in data
        
        for alert in data["alerts"]:
            assert "kpi_code" in alert
            assert "status" in alert
            assert alert["status"] in ["warning", "critical"]
        print(f"✓ KPI Alerts - {data['count']} alerts")
    
    def test_kpi_by_category(self, auth_session):
        """Test KPI grouped by category"""
        response = auth_session.get(f"{BASE_URL}/api/kpi/by-category")
        assert response.status_code == 200
        
        data = response.json()
        assert "categories" in data
        
        categories = data["categories"]
        assert "finance" in categories
        assert "ops" in categories
        assert "releases" in categories
        assert "artists" in categories
        assert "legal" in categories
        assert "team" in categories
        print(f"✓ KPI by category - {len(categories)} categories")
    
    def test_kpi_all(self, auth_session):
        """Test get all KPIs"""
        response = auth_session.get(f"{BASE_URL}/api/kpi/")
        assert response.status_code == 200
        
        data = response.json()
        assert "kpis" in data
        assert len(data["kpis"]) >= 17
        
        kpi = data["kpis"][0]
        assert "kpi_code" in kpi
        assert "name" in kpi
        assert "category" in kpi
        assert "value" in kpi
        print(f"✓ KPI all - {len(data['kpis'])} KPIs")
    
    def test_kpi_single(self, auth_session):
        """Test get single KPI value"""
        response = auth_session.get(f"{BASE_URL}/api/kpi/ops_tasks_open")
        assert response.status_code == 200
        
        data = response.json()
        assert data["kpi_code"] == "ops_tasks_open"
        assert data["category"] == "ops"
        assert "value" in data
        print(f"✓ KPI single - ops_tasks_open = {data['formatted_value']}")
    
    def test_kpi_definitions(self, auth_session):
        """Test list KPI definitions"""
        response = auth_session.get(f"{BASE_URL}/api/kpi/definitions/list")
        assert response.status_code == 200
        
        data = response.json()
        assert "definitions" in data
        assert len(data["definitions"]) >= 17
        print(f"✓ KPI definitions - {len(data['definitions'])} definitions")


class TestReportSchedulerModule:
    """Report Scheduler Tests"""
    
    def test_report_templates_list(self, auth_session):
        """Test list report templates"""
        response = auth_session.get(f"{BASE_URL}/api/reports/templates")
        assert response.status_code == 200
        
        data = response.json()
        assert "templates" in data
        assert "count" in data
        print(f"✓ Report templates - {data['count']} templates")
    
    def test_report_generate_json(self, auth_session):
        """Test generate report - JSON format"""
        response = auth_session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "kpi_dashboard_weekly",
            "output_format": "json"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
        assert "report_id" in data
        assert data["format"] == "json"
        print(f"✓ Report generate JSON - {data['file_size']} bytes, {data['duration_ms']}ms")
    
    def test_report_generate_html(self, auth_session):
        """Test generate report - HTML format"""
        response = auth_session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "task_report_overdue",
            "output_format": "html"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
        assert data["format"] == "html"
        
        # Verify download works
        report_id = data["report_id"]
        download_response = auth_session.get(f"{BASE_URL}/api/reports/download/{report_id}")
        assert download_response.status_code == 200
        assert "<!DOCTYPE html>" in download_response.text
        print(f"✓ Report generate HTML and download - {data['file_size']} bytes")
    
    def test_report_generate_finance(self, auth_session):
        """Test generate finance summary report"""
        response = auth_session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "finance_summary_monthly",
            "parameters": {"period": "mtd"}
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
        print(f"✓ Report generate finance - {data['file_size']} bytes")
    
    def test_report_jobs_list(self, auth_session):
        """Test list report generation jobs"""
        response = auth_session.get(f"{BASE_URL}/api/reports/jobs")
        assert response.status_code == 200
        
        data = response.json()
        assert "jobs" in data
        assert "count" in data
        print(f"✓ Report jobs list - {data['count']} jobs")
    
    def test_report_generated_list(self, auth_session):
        """Test list generated reports"""
        response = auth_session.get(f"{BASE_URL}/api/reports/generated")
        assert response.status_code == 200
        
        data = response.json()
        assert "reports" in data
        assert "count" in data
        print(f"✓ Generated reports list - {data['count']} reports")


class TestAISystemsEdgeCases:
    """Edge Cases and Error Handling"""
    
    def test_invalid_department(self):
        """Test non-existent department config"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments/invalid_dept")
        assert response.status_code == 404
        print("✓ Invalid department returns 404")
    
    def test_invalid_kpi_code(self, auth_session):
        """Test non-existent KPI"""
        response = auth_session.get(f"{BASE_URL}/api/kpi/invalid_kpi_code")
        assert response.status_code == 404
        print("✓ Invalid KPI returns 404")
    
    def test_invalid_template_code(self, auth_session):
        """Test generate report with invalid template"""
        response = auth_session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "non_existent_template"
        })
        assert response.status_code in [400, 404, 500]
        print(f"✓ Invalid template returns {response.status_code}")
    
    def test_invalid_report_download(self, auth_session):
        """Test download non-existent report"""
        response = auth_session.get(f"{BASE_URL}/api/reports/download/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404
        print("✓ Invalid report download returns 404")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
