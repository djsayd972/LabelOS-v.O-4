# Phase A Security Tests for LabelOS
# Tests: Rate limiting, Audit logging, RBAC, Secure file handling
import pytest
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import os
import sys

# Add backend to path
sys.path.insert(0, '/app/backend')

from security import (
    AuditLogger, AuditAction, RBACChecker, Permission, Scope,
    SecureFileHandler, RBAC_MATRIX, ALLOWED_MIME_TYPES, RATE_LIMITS
)

# Test configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'labelos_test')


class TestRBACMatrix:
    """Test RBAC permissions matrix"""
    
    def setup_method(self):
        """Setup RBAC checker for tests"""
        self.rbac_checker = RBACChecker(None)  # No DB needed for permission checks
    
    def test_role_hierarchy(self):
        """Test that role levels are properly ordered"""
        assert self.rbac_checker.has_role_level("super_admin", 1000)
        assert self.rbac_checker.has_role_level("admin", 100)
        assert self.rbac_checker.has_role_level("manager", 50)
        assert self.rbac_checker.has_role_level("viewer", 10)
        assert self.rbac_checker.has_role_level("artist", 5)
        
        # Higher roles should meet lower level requirements
        assert self.rbac_checker.has_role_level("admin", 50)  # admin >= manager
        assert self.rbac_checker.has_role_level("manager", 10)  # manager >= viewer
    
    def test_admin_permissions(self):
        """Test admin has expected permissions"""
        assert self.rbac_checker.has_permission("admin", Permission.READ)
        assert self.rbac_checker.has_permission("admin", Permission.WRITE)
        assert self.rbac_checker.has_permission("admin", Permission.DELETE)
        assert self.rbac_checker.has_permission("admin", Permission.MANAGE_USERS)
        assert self.rbac_checker.has_permission("admin", Permission.VIEW_AUDIT_LOGS)
        assert self.rbac_checker.has_permission("admin", Permission.ACCESS_LEGAL_VAULT)
        # Admin should NOT have billing (that's super_admin)
        assert not self.rbac_checker.has_permission("admin", Permission.MANAGE_BILLING)
    
    def test_manager_permissions(self):
        """Test manager has limited permissions"""
        assert self.rbac_checker.has_permission("manager", Permission.READ)
        assert self.rbac_checker.has_permission("manager", Permission.WRITE)
        assert self.rbac_checker.has_permission("manager", Permission.INVITE_USERS)
        # Manager should NOT have these
        assert not self.rbac_checker.has_permission("manager", Permission.MANAGE_USERS)
        assert not self.rbac_checker.has_permission("manager", Permission.VIEW_AUDIT_LOGS)
    
    def test_viewer_permissions(self):
        """Test viewer has read-only permissions"""
        assert self.rbac_checker.has_permission("viewer", Permission.READ)
        assert self.rbac_checker.has_permission("viewer", Permission.DOWNLOAD_FILES)
        # Viewer should NOT have write/delete
        assert not self.rbac_checker.has_permission("viewer", Permission.WRITE)
        assert not self.rbac_checker.has_permission("viewer", Permission.DELETE)
        assert not self.rbac_checker.has_permission("viewer", Permission.UPLOAD_FILES)
    
    def test_artist_permissions(self):
        """Test artist has minimal scoped permissions"""
        assert self.rbac_checker.has_permission("artist", Permission.READ)
        assert self.rbac_checker.has_permission("artist", Permission.UPLOAD_FILES)
        assert self.rbac_checker.has_permission("artist", Permission.DOWNLOAD_FILES)
        # Artist should NOT have management permissions
        assert not self.rbac_checker.has_permission("artist", Permission.WRITE)
        assert not self.rbac_checker.has_permission("artist", Permission.DELETE)
        assert not self.rbac_checker.has_permission("artist", Permission.INVITE_USERS)
    
    def test_scope_restrictions(self):
        """Test scope restrictions per role"""
        # Admin/Super Admin: ALL scope
        assert self.rbac_checker.get_scope("admin", "artists") == Scope.ALL
        assert self.rbac_checker.get_scope("admin", "legal_vault") == Scope.ALL
        
        # Manager: TEAM scope for legal vault
        assert self.rbac_checker.get_scope("manager", "legal_vault") == Scope.TEAM
        
        # Artist: OWN scope for legal vault
        assert self.rbac_checker.get_scope("artist", "legal_vault") == Scope.OWN
        assert self.rbac_checker.get_scope("artist", "projects") == Scope.ASSIGNED


class TestTenantIsolation:
    """Test tenant isolation in RBAC"""
    
    def setup_method(self):
        """Setup RBAC checker"""
        self.rbac_checker = RBACChecker(None)
    
    @pytest.mark.asyncio
    async def test_resource_access_tenant_check(self):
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
        can_access = await self.rbac_checker.check_resource_access(
            user, "artists", resource_same_tenant, Permission.READ
        )
        assert can_access is True
        
        # Resource in different tenant - should be denied
        resource_different_tenant = {
            "workspace_id": "tenant-B",
            "created_by": "user-3"
        }
        can_access = await self.rbac_checker.check_resource_access(
            user, "artists", resource_different_tenant, Permission.READ
        )
        assert can_access is False
    
    @pytest.mark.asyncio
    async def test_artist_scope_own(self):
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
        can_access = await self.rbac_checker.check_resource_access(
            artist, "legal_vault", own_resource, Permission.READ
        )
        assert can_access is True
        
        # Another user's resource (artist shouldn't access)
        other_resource = {
            "workspace_id": "tenant-A",
            "owner_id": "artist-2"
        }
        can_access = await self.rbac_checker.check_resource_access(
            artist, "legal_vault", other_resource, Permission.READ
        )
        assert can_access is False
    
    @pytest.mark.asyncio
    async def test_artist_assigned_projects(self):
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
        can_access = await self.rbac_checker.check_resource_access(
            artist, "projects", assigned_project, Permission.READ
        )
        assert can_access is True
        
        # Not assigned
        unassigned_project = {
            "workspace_id": "tenant-A",
            "main_artist_id": "artist-2"
        }
        can_access = await self.rbac_checker.check_resource_access(
            artist, "projects", unassigned_project, Permission.READ
        )
        assert can_access is False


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
        assert "auth" in RATE_LIMITS
        assert "invite" in RATE_LIMITS
        assert "upload" in RATE_LIMITS
        assert "download" in RATE_LIMITS
        assert "api" in RATE_LIMITS
        
        # Auth should be more restrictive
        assert int(RATE_LIMITS["auth"].split("/")[0]) < int(RATE_LIMITS["api"].split("/")[0])
    
    def test_auth_rate_limit_is_strict(self):
        """Test auth rate limit is strict enough for security"""
        auth_limit = int(RATE_LIMITS["auth"].split("/")[0])
        # Should be <= 10 per minute for security
        assert auth_limit <= 10


class TestAuditActions:
    """Test audit action constants"""
    
    def test_audit_actions_defined(self):
        """Test all required audit actions are defined"""
        assert hasattr(AuditAction, 'LOGIN')
        assert hasattr(AuditAction, 'LOGOUT')
        assert hasattr(AuditAction, 'REGISTER')
        assert hasattr(AuditAction, 'CREATE')
        assert hasattr(AuditAction, 'READ')
        assert hasattr(AuditAction, 'UPDATE')
        assert hasattr(AuditAction, 'DELETE')
        assert hasattr(AuditAction, 'UPLOAD')
        assert hasattr(AuditAction, 'DOWNLOAD')
        assert hasattr(AuditAction, 'ACCESS_DENIED')


class TestPermissionConstants:
    """Test permission constants"""
    
    def test_base_permissions(self):
        """Test base permissions are defined"""
        assert Permission.READ == "read"
        assert Permission.WRITE == "write"
        assert Permission.DELETE == "delete"
    
    def test_module_permissions(self):
        """Test module-specific permissions are defined"""
        assert Permission.ACCESS_LEGAL_VAULT == "access_legal_vault"
        assert Permission.MANAGE_RELEASES == "manage_releases"
        assert Permission.VIEW_ROYALTIES == "view_royalties"
        assert Permission.MANAGE_SYNC == "manage_sync"
        assert Permission.USE_AI_AGENTS == "use_ai_agents"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
