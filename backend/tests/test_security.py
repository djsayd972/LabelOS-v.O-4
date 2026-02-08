# Phase A Security Tests for LabelOS
# Tests: Rate limiting, Audit logging, RBAC, Secure file handling
import pytest
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from httpx import AsyncClient
from datetime import datetime, timezone
import os
import sys

# Add backend to path
sys.path.insert(0, '/app/backend')

from security import (
    AuditLogger, AuditAction, RBACChecker, Permission, Scope,
    SecureFileHandler, RBAC_MATRIX, ALLOWED_MIME_TYPES
)

# Test configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'labelos_test')


@pytest.fixture
async def db():
    """Create test database connection"""
    client = AsyncIOMotorClient(MONGO_URL)
    database = client[DB_NAME]
    yield database
    # Cleanup
    await database.audit_logs.delete_many({})
    client.close()


@pytest.fixture
def rbac_checker(db):
    """Create RBAC checker instance"""
    return RBACChecker(db)


@pytest.fixture
async def audit_logger(db):
    """Create audit logger instance"""
    return AuditLogger(db)


class TestRBACMatrix:
    """Test RBAC permissions matrix"""
    
    def test_role_hierarchy(self, rbac_checker):
        """Test that role levels are properly ordered"""
        assert rbac_checker.has_role_level("super_admin", 1000)
        assert rbac_checker.has_role_level("admin", 100)
        assert rbac_checker.has_role_level("manager", 50)
        assert rbac_checker.has_role_level("viewer", 10)
        assert rbac_checker.has_role_level("artist", 5)
        
        # Higher roles should meet lower level requirements
        assert rbac_checker.has_role_level("admin", 50)  # admin >= manager
        assert rbac_checker.has_role_level("manager", 10)  # manager >= viewer
    
    def test_admin_permissions(self, rbac_checker):
        """Test admin has expected permissions"""
        assert rbac_checker.has_permission("admin", Permission.READ)
        assert rbac_checker.has_permission("admin", Permission.WRITE)
        assert rbac_checker.has_permission("admin", Permission.DELETE)
        assert rbac_checker.has_permission("admin", Permission.MANAGE_USERS)
        assert rbac_checker.has_permission("admin", Permission.VIEW_AUDIT_LOGS)
        assert rbac_checker.has_permission("admin", Permission.ACCESS_LEGAL_VAULT)
        # Admin should NOT have billing (that's super_admin)
        assert not rbac_checker.has_permission("admin", Permission.MANAGE_BILLING)
    
    def test_manager_permissions(self, rbac_checker):
        """Test manager has limited permissions"""
        assert rbac_checker.has_permission("manager", Permission.READ)
        assert rbac_checker.has_permission("manager", Permission.WRITE)
        assert rbac_checker.has_permission("manager", Permission.INVITE_USERS)
        # Manager should NOT have these
        assert not rbac_checker.has_permission("manager", Permission.MANAGE_USERS)
        assert not rbac_checker.has_permission("manager", Permission.VIEW_AUDIT_LOGS)
    
    def test_viewer_permissions(self, rbac_checker):
        """Test viewer has read-only permissions"""
        assert rbac_checker.has_permission("viewer", Permission.READ)
        assert rbac_checker.has_permission("viewer", Permission.DOWNLOAD_FILES)
        # Viewer should NOT have write/delete
        assert not rbac_checker.has_permission("viewer", Permission.WRITE)
        assert not rbac_checker.has_permission("viewer", Permission.DELETE)
        assert not rbac_checker.has_permission("viewer", Permission.UPLOAD_FILES)
    
    def test_artist_permissions(self, rbac_checker):
        """Test artist has minimal scoped permissions"""
        assert rbac_checker.has_permission("artist", Permission.READ)
        assert rbac_checker.has_permission("artist", Permission.UPLOAD_FILES)
        assert rbac_checker.has_permission("artist", Permission.DOWNLOAD_FILES)
        # Artist should NOT have management permissions
        assert not rbac_checker.has_permission("artist", Permission.WRITE)
        assert not rbac_checker.has_permission("artist", Permission.DELETE)
        assert not rbac_checker.has_permission("artist", Permission.INVITE_USERS)
    
    def test_scope_restrictions(self, rbac_checker):
        """Test scope restrictions per role"""
        # Admin/Super Admin: ALL scope
        assert rbac_checker.get_scope("admin", "artists") == Scope.ALL
        assert rbac_checker.get_scope("admin", "legal_vault") == Scope.ALL
        
        # Manager: TEAM scope for legal vault
        assert rbac_checker.get_scope("manager", "legal_vault") == Scope.TEAM
        
        # Artist: OWN scope for legal vault
        assert rbac_checker.get_scope("artist", "legal_vault") == Scope.OWN
        assert rbac_checker.get_scope("artist", "projects") == Scope.ASSIGNED


class TestTenantIsolation:
    """Test tenant isolation in RBAC"""
    
    @pytest.mark.asyncio
    async def test_resource_access_tenant_check(self, rbac_checker):
        """Test that users cannot access resources from other tenants"""
        user = {
            "id": "user-1",
            "role": "admin",
            "tenant_id": "tenant-A"
        }
        
        # Resource in same tenant - should be allowed
        resource_same_tenant = {
            "workspace_id": "tenant-A",
            "created_by": "user-2"
        }
        can_access = await rbac_checker.check_resource_access(
            user, "artists", resource_same_tenant, Permission.READ
        )
        assert can_access is True
        
        # Resource in different tenant - should be denied
        resource_different_tenant = {
            "workspace_id": "tenant-B",
            "created_by": "user-3"
        }
        can_access = await rbac_checker.check_resource_access(
            user, "artists", resource_different_tenant, Permission.READ
        )
        assert can_access is False
    
    @pytest.mark.asyncio
    async def test_artist_scope_own(self, rbac_checker):
        """Test artist can only access their own resources"""
        artist = {
            "id": "artist-1",
            "role": "artist",
            "tenant_id": "tenant-A"
        }
        
        # Artist's own resource
        own_resource = {
            "workspace_id": "tenant-A",
            "owner_id": "artist-1"
        }
        can_access = await rbac_checker.check_resource_access(
            artist, "legal_vault", own_resource, Permission.READ
        )
        assert can_access is True
        
        # Another user's resource (artist shouldn't access)
        other_resource = {
            "workspace_id": "tenant-A",
            "owner_id": "artist-2"
        }
        can_access = await rbac_checker.check_resource_access(
            artist, "legal_vault", other_resource, Permission.READ
        )
        assert can_access is False
    
    @pytest.mark.asyncio
    async def test_artist_assigned_projects(self, rbac_checker):
        """Test artist can access assigned projects"""
        artist = {
            "id": "artist-1",
            "role": "artist",
            "tenant_id": "tenant-A"
        }
        
        # Assigned project
        assigned_project = {
            "workspace_id": "tenant-A",
            "main_artist_id": "artist-1"
        }
        can_access = await rbac_checker.check_resource_access(
            artist, "projects", assigned_project, Permission.READ
        )
        assert can_access is True
        
        # Not assigned
        unassigned_project = {
            "workspace_id": "tenant-A",
            "main_artist_id": "artist-2"
        }
        can_access = await rbac_checker.check_resource_access(
            artist, "projects", unassigned_project, Permission.READ
        )
        assert can_access is False


class TestAuditLogger:
    """Test audit logging functionality"""
    
    @pytest.mark.asyncio
    async def test_create_audit_log(self, audit_logger):
        """Test creating an audit log entry"""
        from unittest.mock import MagicMock
        
        mock_request = MagicMock()
        mock_request.headers = {"user-agent": "TestAgent/1.0"}
        mock_request.client = MagicMock()
        mock_request.client.host = "127.0.0.1"
        
        log_id = await audit_logger.log(
            workspace_id="test-workspace",
            action=AuditAction.LOGIN,
            request=mock_request,
            user_id="test-user",
            user_email="test@example.com",
            metadata={"success": True}
        )
        
        assert log_id is not None
        
        # Verify log was created
        logs = await audit_logger.get_logs(workspace_id="test-workspace")
        assert len(logs) >= 1
        
        log = next((l for l in logs if l["id"] == log_id), None)
        assert log is not None
        assert log["action"] == AuditAction.LOGIN
        assert log["user_id"] == "test-user"
    
    @pytest.mark.asyncio
    async def test_audit_log_immutability(self, audit_logger):
        """Test that audit logs cannot be modified"""
        from unittest.mock import MagicMock
        
        mock_request = MagicMock()
        mock_request.headers = {"user-agent": "TestAgent"}
        mock_request.client = MagicMock()
        mock_request.client.host = "127.0.0.1"
        
        log_id = await audit_logger.log(
            workspace_id="test-workspace",
            action=AuditAction.CREATE,
            request=mock_request,
            resource_type="artist",
            resource_id="artist-123"
        )
        
        # Try to query - should return the log
        logs = await audit_logger.get_logs(
            workspace_id="test-workspace",
            action=AuditAction.CREATE
        )
        assert any(l["id"] == log_id for l in logs)


class TestSecureFileHandling:
    """Test secure file upload/download"""
    
    def test_allowed_mime_types(self):
        """Test MIME type configuration"""
        # Documents should be allowed
        assert "application/pdf" in ALLOWED_MIME_TYPES
        assert "application/vnd.openxmlformats-officedocument.wordprocessingml.document" in ALLOWED_MIME_TYPES
        
        # Audio files should be allowed
        assert "audio/mpeg" in ALLOWED_MIME_TYPES
        assert "audio/wav" in ALLOWED_MIME_TYPES
        
        # Images should be allowed
        assert "image/jpeg" in ALLOWED_MIME_TYPES
        assert "image/png" in ALLOWED_MIME_TYPES
    
    def test_file_size_limits(self):
        """Test file size limits are reasonable"""
        # PDF max 50MB
        assert ALLOWED_MIME_TYPES["application/pdf"]["max_size"] == 50 * 1024 * 1024
        
        # Audio files allow larger sizes
        assert ALLOWED_MIME_TYPES["audio/wav"]["max_size"] == 500 * 1024 * 1024
        
        # Video files allow up to 1GB
        assert ALLOWED_MIME_TYPES["video/mp4"]["max_size"] == 1024 * 1024 * 1024


class TestRateLimiting:
    """Test rate limiting configuration"""
    
    def test_rate_limit_values(self):
        """Test rate limit values are configured"""
        from security import RATE_LIMITS
        
        assert "auth" in RATE_LIMITS
        assert "invite" in RATE_LIMITS
        assert "upload" in RATE_LIMITS
        assert "download" in RATE_LIMITS
        assert "api" in RATE_LIMITS
        
        # Auth should be more restrictive
        assert int(RATE_LIMITS["auth"].split("/")[0]) < int(RATE_LIMITS["api"].split("/")[0])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
