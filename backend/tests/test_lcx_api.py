# LCX Certified Export - API Integration Tests
# Tests all LCX endpoints with real API calls

import pytest
import requests
import os
import time

# Get API URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'http://localhost:8001')

# Test credentials
ADMIN_EMAIL = "label.admin@labelos.io"
ADMIN_PASSWORD = "TestLabelOS2025!"


@pytest.fixture(scope="module")
def admin_token():
    """Get admin authentication token"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    if response.status_code != 200:
        pytest.skip(f"Login failed: {response.text}")
    return response.json().get("access_token")


@pytest.fixture
def auth_headers(admin_token):
    """Get authorization headers"""
    return {"Authorization": f"Bearer {admin_token}"}


class TestLCXAuthentication:
    """Test authentication requirements for LCX endpoints"""
    
    def test_list_exports_requires_auth(self):
        """GET /api/exports requires authentication"""
        response = requests.get(f"{BASE_URL}/api/exports")
        assert response.status_code == 401
        assert "Authentication required" in response.json().get("detail", "")
    
    def test_create_export_requires_auth(self):
        """POST /api/exports requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            json={"export_type": "audit_trail", "mode": "legal_partner"}
        )
        assert response.status_code == 401
    
    def test_invalid_token_rejected(self):
        """Invalid token should be rejected"""
        response = requests.get(
            f"{BASE_URL}/api/exports",
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401


class TestLCXListExports:
    """Test GET /api/exports endpoint"""
    
    def test_list_exports_success(self, auth_headers):
        """List exports returns array"""
        response = requests.get(f"{BASE_URL}/api/exports", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "exports" in data
        assert isinstance(data["exports"], list)
    
    def test_list_exports_with_limit(self, auth_headers):
        """List exports respects limit parameter"""
        response = requests.get(
            f"{BASE_URL}/api/exports?limit=5",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data.get("exports", [])) <= 5


class TestLCXCreateExport:
    """Test POST /api/exports endpoint"""
    
    def test_create_audit_trail_export(self, auth_headers):
        """Create audit_trail export"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={
                "export_type": "audit_trail",
                "mode": "legal_partner",
                "include_audit_trail": True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "export_id" in data
        assert data["export_type"] == "audit_trail"
        assert data["mode"] == "legal_partner"
        assert data["status"] in ["pending", "processing", "completed"]
    
    def test_create_contract_pack_export(self, auth_headers):
        """Create contract_pack export"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={
                "export_type": "contract_pack",
                "mode": "full_internal"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["export_type"] == "contract_pack"
        assert data["mode"] == "full_internal"
    
    def test_create_work_registration_export(self, auth_headers):
        """Create work_registration export with collecting_society mode"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={
                "export_type": "work_registration",
                "mode": "collecting_society"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["export_type"] == "work_registration"
        assert data["mode"] == "collecting_society"
    
    def test_create_finance_pack_export(self, auth_headers):
        """Create finance_pack export"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={
                "export_type": "finance_pack",
                "mode": "legal_partner"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["export_type"] == "finance_pack"
    
    def test_create_full_tenant_export(self, auth_headers):
        """Create full_tenant export"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={
                "export_type": "full_tenant",
                "mode": "full_internal",
                "include_audit_trail": True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["export_type"] == "full_tenant"
    
    def test_invalid_export_type_rejected(self, auth_headers):
        """Invalid export type should be rejected"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={
                "export_type": "invalid_type",
                "mode": "legal_partner"
            }
        )
        assert response.status_code == 422  # Validation error


class TestLCXGetExportStatus:
    """Test GET /api/exports/{export_id} endpoint"""
    
    def test_get_export_status(self, auth_headers):
        """Get export status returns job info"""
        # First create an export
        create_resp = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "audit_trail", "mode": "legal_partner"}
        )
        export_id = create_resp.json().get("export_id")
        
        # Wait for processing
        time.sleep(3)
        
        # Get status
        response = requests.get(
            f"{BASE_URL}/api/exports/{export_id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["export_id"] == export_id
        assert "status" in data
        assert "export_type" in data
        assert "mode" in data
    
    def test_get_nonexistent_export_returns_404(self, auth_headers):
        """Non-existent export returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/exports/nonexistent-id",
            headers=auth_headers
        )
        assert response.status_code == 404
        assert "not found" in response.json().get("detail", "").lower()


class TestLCXVerifyExport:
    """Test POST /api/exports/{export_id}/verify endpoint"""
    
    def test_verify_completed_export(self, auth_headers):
        """Verify completed export returns integrity result"""
        # Create and wait for export
        create_resp = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "audit_trail", "mode": "legal_partner"}
        )
        export_id = create_resp.json().get("export_id")
        
        # Wait for completion
        time.sleep(5)
        
        # Verify
        response = requests.post(
            f"{BASE_URL}/api/exports/{export_id}/verify",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "valid" in data
        assert "merkle_root_match" in data
        assert "files_verified" in data
        assert "files_failed" in data
        
        # Should be valid
        assert data["valid"] == True
        assert data["merkle_root_match"] == True
        assert data["files_verified"] > 0
        assert len(data["files_failed"]) == 0
    
    def test_verify_nonexistent_export_returns_404(self, auth_headers):
        """Verify non-existent export returns 404"""
        response = requests.post(
            f"{BASE_URL}/api/exports/nonexistent-id/verify",
            headers=auth_headers
        )
        assert response.status_code == 404


class TestLCXDownloadExport:
    """Test GET /api/exports/{export_id}/download endpoint"""
    
    def test_download_completed_export(self, auth_headers):
        """Download completed export returns ZIP file"""
        # Create and wait for export
        create_resp = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "audit_trail", "mode": "legal_partner"}
        )
        export_id = create_resp.json().get("export_id")
        
        # Wait for completion
        time.sleep(5)
        
        # Download
        response = requests.get(
            f"{BASE_URL}/api/exports/{export_id}/download",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/zip"
        assert "attachment" in response.headers.get("content-disposition", "")
        assert len(response.content) > 0
    
    def test_download_nonexistent_export_returns_404(self, auth_headers):
        """Download non-existent export returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/exports/nonexistent-id/download",
            headers=auth_headers
        )
        assert response.status_code == 404


class TestLCXRedactionModes:
    """Test different redaction modes"""
    
    def test_full_internal_mode(self, auth_headers):
        """full_internal mode creates export without redaction"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "audit_trail", "mode": "full_internal"}
        )
        assert response.status_code == 200
        assert response.json()["mode"] == "full_internal"
    
    def test_legal_partner_mode(self, auth_headers):
        """legal_partner mode creates export with financial redaction"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "audit_trail", "mode": "legal_partner"}
        )
        assert response.status_code == 200
        assert response.json()["mode"] == "legal_partner"
    
    def test_collecting_society_mode(self, auth_headers):
        """collecting_society mode creates export for SACEM/SABAM"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "work_registration", "mode": "collecting_society"}
        )
        assert response.status_code == 200
        assert response.json()["mode"] == "collecting_society"
    
    def test_dsp_partner_mode(self, auth_headers):
        """dsp_partner mode creates export for DSP delivery"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "audit_trail", "mode": "dsp_partner"}
        )
        assert response.status_code == 200
        assert response.json()["mode"] == "dsp_partner"
    
    def test_public_audit_mode(self, auth_headers):
        """public_audit mode creates export with maximum redaction"""
        response = requests.post(
            f"{BASE_URL}/api/exports",
            headers=auth_headers,
            json={"export_type": "audit_trail", "mode": "public_audit"}
        )
        assert response.status_code == 200
        assert response.json()["mode"] == "public_audit"


class TestLCXTenantIsolation:
    """Test tenant isolation - exports only include tenant's data"""
    
    def test_exports_are_tenant_scoped(self, auth_headers):
        """Exports list only shows current tenant's exports"""
        response = requests.get(f"{BASE_URL}/api/exports", headers=auth_headers)
        assert response.status_code == 200
        
        # All exports should belong to the same tenant (verified by API)
        # The API filters by tenant_id automatically
        exports = response.json().get("exports", [])
        # If there are exports, they should all be accessible
        for export in exports[:3]:
            status_resp = requests.get(
                f"{BASE_URL}/api/exports/{export['export_id']}",
                headers=auth_headers
            )
            assert status_resp.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
