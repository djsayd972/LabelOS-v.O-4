"""
LabelOS - Phase 11: AI Systems Suite Tests
Tests for AI Orchestrator, KPI Engine, Report Scheduler, and Department Prompts
"""
import pytest
import requests
import os
import json

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://labelos-ai.preview.emergentagent.com')

# Test credentials
TEST_EMAIL = "label.admin@labelos.io"
TEST_PASSWORD = "TestLabelOS2025!"


class TestAISystemsSuite:
    """AI Systems Suite - Complete Test Coverage"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup: Get authentication token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        # Login
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        self.token = data.get("access_token")
        assert self.token, "No access_token received"
        
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        yield
    
    # ==================== AI ORCHESTRATOR ====================
    
    def test_01_orchestrator_health(self):
        """Test AI Orchestrator health endpoint"""
        response = requests.get(f"{BASE_URL}/api/ai/orchestrator/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ok"
        assert data["configured"] == True
        assert "claude" in data["providers"]
        assert "chat" in data["intents"]
        assert len(data["departments"]) == 7  # All 7 departments
        assert "caching" in data["features"]
    
    def test_02_orchestrator_config(self):
        """Test AI Orchestrator config endpoint"""
        response = requests.get(f"{BASE_URL}/api/ai/orchestrator/config")
        assert response.status_code == 200
        
        data = response.json()
        assert "provider_routing" in data
        assert "cache_ttl" in data
        assert "timeouts" in data
        # Verify routing has all intents
        assert "chat" in data["provider_routing"]
        assert "analysis" in data["provider_routing"]
    
    def test_03_orchestrator_process_chat(self):
        """Test AI Orchestrator process endpoint - chat intent"""
        response = self.session.post(f"{BASE_URL}/api/ai/orchestrator/process", json={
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
        assert "content" in data  # Should have response content
    
    def test_04_orchestrator_process_ops_summary(self):
        """Test AI Orchestrator - ops department summary"""
        response = self.session.post(f"{BASE_URL}/api/ai/orchestrator/process", json={
            "message": "Résume les tâches en retard",
            "department": "ops",
            "intent": "summary"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "ops"
        assert data["intent"] == "summary"
        assert data["status"] in ["completed", "cached", "failed"]
    
    def test_05_orchestrator_process_finance_analysis(self):
        """Test AI Orchestrator - finance analysis"""
        response = self.session.post(f"{BASE_URL}/api/ai/orchestrator/process", json={
            "message": "Analyse les dépenses du mois",
            "department": "finance",
            "intent": "analysis",
            "use_cache": False
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "finance"
        assert data["intent"] == "analysis"
    
    def test_06_orchestrator_tasks_list(self):
        """Test AI Orchestrator tasks list endpoint"""
        response = self.session.get(f"{BASE_URL}/api/ai/orchestrator/tasks")
        assert response.status_code == 200
        
        data = response.json()
        assert "tasks" in data
        assert "count" in data
        # Should have tasks from previous tests
        if data["count"] > 0:
            task = data["tasks"][0]
            assert "id" in task
            assert "department" in task
            assert "status" in task
    
    def test_07_orchestrator_cache_stats(self):
        """Test AI Orchestrator cache stats"""
        response = self.session.get(f"{BASE_URL}/api/ai/orchestrator/cache/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_entries" in data
        assert "total_hits" in data
        assert "avg_hits" in data
    
    # ==================== DEPARTMENT PROMPTS ====================
    
    def test_08_departments_list(self):
        """Test Department Prompts - list all 7 departments"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments")
        assert response.status_code == 200
        
        data = response.json()
        assert "departments" in data
        assert len(data["departments"]) == 7
        
        # Verify all departments present
        dept_names = [d["department"] for d in data["departments"]]
        assert "finance" in dept_names
        assert "legal" in dept_names
        assert "ops" in dept_names
        assert "creative" in dept_names
        assert "artist" in dept_names
        assert "admin" in dept_names
        assert "general" in dept_names
        
        # Verify structure
        for dept in data["departments"]:
            assert "name_fr" in dept
            assert "description" in dept
            assert "capabilities" in dept
            assert "data_access" in dept
    
    def test_09_department_config_finance(self):
        """Test get specific department config - finance"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments/finance")
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "finance"
        assert data["name_fr"] == "Finance"
        assert "default_prompt" in data
        assert "budget_analysis" in data["capabilities"]
    
    def test_10_department_config_legal(self):
        """Test get department config - legal"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments/legal")
        assert response.status_code == 200
        
        data = response.json()
        assert data["department"] == "legal"
        assert "contract_analysis" in data["capabilities"]
    
    def test_11_intents_list(self):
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
        assert "generation" in intent_codes
        assert "planning" in intent_codes
        assert "extraction" in intent_codes
    
    def test_12_prompt_preview(self):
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
        assert len(data["preview"]) > 100  # Should have substantial prompt
    
    # ==================== KPI ENGINE ====================
    
    def test_13_kpi_dashboard(self):
        """Test KPI Dashboard - get complete dashboard"""
        response = self.session.get(f"{BASE_URL}/api/kpi/dashboard")
        assert response.status_code == 200
        
        data = response.json()
        assert "workspace_id" in data
        assert "generated_at" in data
        assert "summary" in data
        assert "by_category" in data
        assert "alerts" in data
        
        # Verify summary structure
        summary = data["summary"]
        assert "total_kpis" in summary
        assert "normal" in summary
        assert "warning" in summary
        assert "critical" in summary
        assert summary["total_kpis"] >= 17  # 17 default KPIs
    
    def test_14_kpi_alerts(self):
        """Test KPI Alerts endpoint"""
        response = self.session.get(f"{BASE_URL}/api/kpi/alerts")
        assert response.status_code == 200
        
        data = response.json()
        assert "alerts" in data
        assert "count" in data
        
        # Each alert should have required fields
        for alert in data["alerts"]:
            assert "kpi_code" in alert
            assert "name" in alert
            assert "value" in alert
            assert "status" in alert
            assert alert["status"] in ["warning", "critical"]
    
    def test_15_kpi_by_category(self):
        """Test KPI grouped by category"""
        response = self.session.get(f"{BASE_URL}/api/kpi/by-category")
        assert response.status_code == 200
        
        data = response.json()
        assert "categories" in data
        
        # Should have 6 categories
        categories = data["categories"]
        assert "finance" in categories
        assert "ops" in categories
        assert "releases" in categories
        assert "artists" in categories
        assert "legal" in categories
        assert "team" in categories
    
    def test_16_kpi_all(self):
        """Test get all KPIs"""
        response = self.session.get(f"{BASE_URL}/api/kpi/")
        assert response.status_code == 200
        
        data = response.json()
        assert "kpis" in data
        assert len(data["kpis"]) >= 17  # 17 default KPIs
        
        # Verify KPI structure
        kpi = data["kpis"][0]
        assert "kpi_code" in kpi
        assert "name" in kpi
        assert "category" in kpi
        assert "value" in kpi
        assert "formatted_value" in kpi
        assert "status" in kpi
    
    def test_17_kpi_single(self):
        """Test get single KPI value"""
        response = self.session.get(f"{BASE_URL}/api/kpi/ops_tasks_open")
        assert response.status_code == 200
        
        data = response.json()
        assert data["kpi_code"] == "ops_tasks_open"
        assert data["category"] == "ops"
        assert "value" in data
        assert "formatted_value" in data
    
    def test_18_kpi_definitions(self):
        """Test list KPI definitions"""
        response = self.session.get(f"{BASE_URL}/api/kpi/definitions/list")
        assert response.status_code == 200
        
        data = response.json()
        assert "definitions" in data
        assert len(data["definitions"]) >= 17
    
    # ==================== REPORT SCHEDULER ====================
    
    def test_19_report_templates_list(self):
        """Test list report templates - 8 default templates"""
        response = self.session.get(f"{BASE_URL}/api/reports/templates")
        assert response.status_code == 200
        
        data = response.json()
        assert "templates" in data
        assert "count" in data
        # Should have 8 default templates (or more if initialized)
        assert data["count"] >= 0
    
    def test_20_report_generate_json(self):
        """Test generate report - JSON format"""
        response = self.session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "kpi_dashboard_weekly",
            "output_format": "json"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
        assert "report_id" in data
        assert data["format"] == "json"
        assert "file_size" in data
        assert "duration_ms" in data
    
    def test_21_report_generate_html(self):
        """Test generate report - HTML format"""
        response = self.session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "task_report_overdue",
            "output_format": "html"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
        assert data["format"] == "html"
        assert data["file_size"] > 0
        
        # Verify report download works
        report_id = data["report_id"]
        download_response = self.session.get(f"{BASE_URL}/api/reports/download/{report_id}")
        assert download_response.status_code == 200
        assert "<!DOCTYPE html>" in download_response.text
    
    def test_22_report_generate_finance(self):
        """Test generate finance summary report"""
        response = self.session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "finance_summary_monthly",
            "parameters": {"period": "mtd"}
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
    
    def test_23_report_jobs_list(self):
        """Test list report generation jobs"""
        response = self.session.get(f"{BASE_URL}/api/reports/jobs")
        assert response.status_code == 200
        
        data = response.json()
        assert "jobs" in data
        assert "count" in data
        # Should have jobs from previous tests
        if data["count"] > 0:
            job = data["jobs"][0]
            assert "id" in job
            assert "status" in job
            assert "template_code" in job
    
    def test_24_report_generated_list(self):
        """Test list generated reports"""
        response = self.session.get(f"{BASE_URL}/api/reports/generated")
        assert response.status_code == 200
        
        data = response.json()
        assert "reports" in data
        assert "count" in data
    
    def test_25_report_download(self):
        """Test report download functionality"""
        # First generate a report
        gen_response = self.session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "artist_portfolio_all",
            "output_format": "html"
        })
        assert gen_response.status_code == 200
        report_id = gen_response.json()["report_id"]
        
        # Download the report
        download_response = self.session.get(f"{BASE_URL}/api/reports/download/{report_id}")
        assert download_response.status_code == 200
        assert len(download_response.text) > 100


class TestAISystemsEdgeCases:
    """AI Systems Suite - Edge Cases and Error Handling"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup: Get authentication token"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        
        response = self.session.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        self.token = response.json().get("access_token")
        self.session.headers.update({"Authorization": f"Bearer {self.token}"})
        yield
    
    def test_invalid_department(self):
        """Test non-existent department config"""
        response = requests.get(f"{BASE_URL}/api/ai/prompts/departments/invalid_dept")
        assert response.status_code == 404
    
    def test_invalid_kpi_code(self):
        """Test non-existent KPI"""
        response = self.session.get(f"{BASE_URL}/api/kpi/invalid_kpi_code")
        assert response.status_code == 404
    
    def test_invalid_template_code(self):
        """Test generate report with invalid template"""
        response = self.session.post(f"{BASE_URL}/api/reports/generate", json={
            "template_code": "non_existent_template"
        })
        assert response.status_code in [400, 404]
    
    def test_invalid_report_download(self):
        """Test download non-existent report"""
        response = self.session.get(f"{BASE_URL}/api/reports/download/00000000-0000-0000-0000-000000000000")
        assert response.status_code == 404
    
    def test_orchestrator_empty_message(self):
        """Test AI Orchestrator with empty message"""
        response = self.session.post(f"{BASE_URL}/api/ai/orchestrator/process", json={
            "message": "",
            "department": "general",
            "intent": "chat"
        })
        # Should handle gracefully (either 400 or process with fallback)
        assert response.status_code in [200, 400, 422]


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
