# Phase B Legal Vault Tests for LabelOS
# Tests: Tenant isolation, RBAC access levels, audit logging, file handling
import pytest
import os
import sys

sys.path.insert(0, '/app/backend')

from legal_vault import (
    OwnerType, DocumentCategory, AccessLevel, RetentionPolicy,
    LegalVaultAccessChecker
)

# Test configuration
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'labelos_test')


class TestLegalVaultEnums:
    """Test enum values are correctly defined"""
    
    def test_owner_types(self):
        """Test owner types enum"""
        assert OwnerType.ARTIST.value == "artist"
        assert OwnerType.PROJECT.value == "project"
        assert OwnerType.PARTNER.value == "partner"
        assert OwnerType.WORKSPACE.value == "workspace"
        assert OwnerType.USER.value == "user"
    
    def test_document_categories(self):
        """Test document categories enum"""
        assert DocumentCategory.CONTRACT.value == "contract"
        assert DocumentCategory.ID.value == "id"
        assert DocumentCategory.IBAN.value == "iban"
        assert DocumentCategory.INVOICE.value == "invoice"
        assert DocumentCategory.LEGAL.value == "legal"
        assert DocumentCategory.OTHER.value == "other"
    
    def test_access_levels(self):
        """Test access levels enum"""
        assert AccessLevel.ADMIN_ONLY.value == "admin_only"
        assert AccessLevel.MANAGEMENT.value == "management"
        assert AccessLevel.ARTIST_SELF.value == "artist_self"
        assert AccessLevel.TEAM.value == "team"
        assert AccessLevel.CUSTOM_RESERVED.value == "custom_reserved"
    
    def test_retention_policies(self):
        """Test retention policies enum"""
        assert RetentionPolicy.PERMANENT.value == "permanent"
        assert RetentionPolicy.SEVEN_YEARS.value == "7_years"
        assert RetentionPolicy.FIVE_YEARS.value == "5_years"
        assert RetentionPolicy.THREE_YEARS.value == "3_years"
        assert RetentionPolicy.ONE_YEAR.value == "1_year"
        assert RetentionPolicy.PROJECT_END.value == "project_end"
        assert RetentionPolicy.CONTRACT_END.value == "contract_end"


class TestLegalVaultAccessChecker:
    """Test access control logic"""
    
    def setup_method(self):
        """Setup access checker"""
        self.checker = LegalVaultAccessChecker(None, None)
    
    def test_default_access_levels(self):
        """Test default access levels for different roles"""
        assert self.checker.get_default_access_level("admin") == AccessLevel.MANAGEMENT
        assert self.checker.get_default_access_level("manager") == AccessLevel.MANAGEMENT
        assert self.checker.get_default_access_level("artist") == AccessLevel.ARTIST_SELF
        assert self.checker.get_default_access_level("viewer") == AccessLevel.TEAM
    
    def test_upload_permissions(self):
        """Test who can upload"""
        assert self.checker.can_upload({"role": "admin"}) == True
        assert self.checker.can_upload({"role": "manager"}) == True
        assert self.checker.can_upload({"role": "artist"}) == True
        assert self.checker.can_upload({"role": "viewer"}) == False
    
    def test_access_level_setting_admin(self):
        """Test admin can set all access levels"""
        admin = {"role": "admin"}
        assert self.checker.can_set_access_level(admin, AccessLevel.ADMIN_ONLY) == True
        assert self.checker.can_set_access_level(admin, AccessLevel.MANAGEMENT) == True
        assert self.checker.can_set_access_level(admin, AccessLevel.TEAM) == True
    
    def test_access_level_setting_manager(self):
        """Test manager cannot set admin_only"""
        manager = {"role": "manager"}
        assert self.checker.can_set_access_level(manager, AccessLevel.ADMIN_ONLY) == False
        assert self.checker.can_set_access_level(manager, AccessLevel.MANAGEMENT) == True
        assert self.checker.can_set_access_level(manager, AccessLevel.TEAM) == True
    
    def test_access_level_setting_artist(self):
        """Test artist can only set artist_self"""
        artist = {"role": "artist"}
        assert self.checker.can_set_access_level(artist, AccessLevel.ADMIN_ONLY) == False
        assert self.checker.can_set_access_level(artist, AccessLevel.MANAGEMENT) == False
        assert self.checker.can_set_access_level(artist, AccessLevel.ARTIST_SELF) == True
        assert self.checker.can_set_access_level(artist, AccessLevel.TEAM) == False


class TestTenantIsolation:
    """Test tenant isolation in Legal Vault"""
    
    def setup_method(self):
        """Setup access checker"""
        self.checker = LegalVaultAccessChecker(None, None)
    
    @pytest.mark.asyncio
    async def test_cannot_access_other_tenant_docs(self):
        """Test user cannot access documents from other tenants"""
        user = {
            "id": "user-1",
            "role": "admin",  # Even admin!
            "tenant_id": "tenant-A"
        }
        
        doc_other_tenant = {
            "workspace_id": "tenant-B",  # Different tenant
            "access_level": "team"
        }
        
        can_access = await self.checker.can_access_document(user, doc_other_tenant)
        assert can_access == False
    
    @pytest.mark.asyncio
    async def test_can_access_same_tenant_docs(self):
        """Test admin can access docs in same tenant"""
        user = {
            "id": "user-1",
            "role": "admin",
            "tenant_id": "tenant-A"
        }
        
        doc_same_tenant = {
            "workspace_id": "tenant-A",
            "access_level": "team"
        }
        
        can_access = await self.checker.can_access_document(user, doc_same_tenant)
        assert can_access == True
    
    def test_query_filter_includes_workspace(self):
        """Test query filter always includes workspace_id"""
        user = {"role": "admin", "tenant_id": "tenant-A", "id": "user-1"}
        query = self.checker.build_query_filter(user)
        assert "workspace_id" in query
        assert query["workspace_id"] == "tenant-A"


class TestRBACAccessRules:
    """Test RBAC access rules for Legal Vault"""
    
    def setup_method(self):
        """Setup access checker"""
        self.checker = LegalVaultAccessChecker(None, None)
    
    @pytest.mark.asyncio
    async def test_admin_full_access(self):
        """Test admin has full access"""
        admin = {"id": "admin-1", "role": "admin", "tenant_id": "tenant-A"}
        
        # Admin can access admin_only
        admin_only_doc = {
            "workspace_id": "tenant-A",
            "access_level": "admin_only",
            "owner_type": "workspace"
        }
        assert await self.checker.can_access_document(admin, admin_only_doc) == True
    
    @pytest.mark.asyncio
    async def test_manager_cannot_access_admin_only(self):
        """Test manager cannot access admin_only documents"""
        manager = {"id": "manager-1", "role": "manager", "tenant_id": "tenant-A"}
        
        admin_only_doc = {
            "workspace_id": "tenant-A",
            "access_level": "admin_only"
        }
        assert await self.checker.can_access_document(manager, admin_only_doc) == False
        
        # But can access management
        management_doc = {
            "workspace_id": "tenant-A",
            "access_level": "management"
        }
        assert await self.checker.can_access_document(manager, management_doc) == True
    
    @pytest.mark.asyncio
    async def test_viewer_read_only_allowed_docs(self):
        """Test viewer can only read team/management docs"""
        viewer = {"id": "viewer-1", "role": "viewer", "tenant_id": "tenant-A"}
        
        # Can access team docs
        team_doc = {
            "workspace_id": "tenant-A",
            "access_level": "team"
        }
        assert await self.checker.can_access_document(viewer, team_doc) == True
        
        # Cannot access admin_only
        admin_doc = {
            "workspace_id": "tenant-A",
            "access_level": "admin_only"
        }
        assert await self.checker.can_access_document(viewer, admin_doc) == False
    
    @pytest.mark.asyncio
    async def test_artist_access_own_docs(self):
        """Test artist can only access their own documents"""
        artist = {
            "id": "user-artist-1",
            "role": "artist",
            "tenant_id": "tenant-A",
            "artist_id": "artist-123"
        }
        
        # Can access own artist docs with artist_self
        own_doc = {
            "workspace_id": "tenant-A",
            "owner_type": "artist",
            "owner_id": "artist-123",
            "access_level": "artist_self"
        }
        assert await self.checker.can_access_document(artist, own_doc) == True
        
        # Cannot access other artist's docs
        other_doc = {
            "workspace_id": "tenant-A",
            "owner_type": "artist",
            "owner_id": "artist-456",
            "access_level": "artist_self"
        }
        assert await self.checker.can_access_document(artist, other_doc) == False
        
        # Can access team docs
        team_doc = {
            "workspace_id": "tenant-A",
            "access_level": "team"
        }
        assert await self.checker.can_access_document(artist, team_doc) == True


class TestModifyDeletePermissions:
    """Test modify and delete permissions"""
    
    def setup_method(self):
        """Setup access checker"""
        self.checker = LegalVaultAccessChecker(None, None)
    
    @pytest.mark.asyncio
    async def test_viewer_cannot_modify(self):
        """Test viewer cannot modify any document"""
        viewer = {"id": "viewer-1", "role": "viewer", "tenant_id": "tenant-A"}
        
        doc = {
            "workspace_id": "tenant-A",
            "access_level": "team"
        }
        
        assert await self.checker.can_modify_document(viewer, doc) == False
    
    @pytest.mark.asyncio
    async def test_only_admin_can_delete(self):
        """Test only admin can delete documents"""
        admin = {"id": "admin-1", "role": "admin", "tenant_id": "tenant-A"}
        manager = {"id": "manager-1", "role": "manager", "tenant_id": "tenant-A"}
        viewer = {"id": "viewer-1", "role": "viewer", "tenant_id": "tenant-A"}
        
        doc = {
            "workspace_id": "tenant-A",
            "access_level": "team"
        }
        
        assert await self.checker.can_delete_document(admin, doc) == True
        assert await self.checker.can_delete_document(manager, doc) == False
        assert await self.checker.can_delete_document(viewer, doc) == False


class TestQueryFilterByRole:
    """Test query filter generation by role"""
    
    def setup_method(self):
        """Setup access checker"""
        self.checker = LegalVaultAccessChecker(None, None)
    
    def test_admin_sees_all(self):
        """Test admin query filter includes all docs"""
        admin = {"id": "admin-1", "role": "admin", "tenant_id": "tenant-A"}
        query = self.checker.build_query_filter(admin)
        
        # Admin filter should not exclude any access_level
        assert "access_level" not in query
        assert query["workspace_id"] == "tenant-A"
    
    def test_manager_excludes_admin_only(self):
        """Test manager query filter excludes admin_only"""
        manager = {"id": "manager-1", "role": "manager", "tenant_id": "tenant-A"}
        query = self.checker.build_query_filter(manager)
        
        assert query["access_level"] == {"$ne": "admin_only"}
    
    def test_viewer_limited_access_levels(self):
        """Test viewer query filter only includes allowed levels"""
        viewer = {"id": "viewer-1", "role": "viewer", "tenant_id": "tenant-A"}
        query = self.checker.build_query_filter(viewer)
        
        assert "team" in query["access_level"]["$in"]
        assert "management" in query["access_level"]["$in"]
    
    def test_artist_complex_filter(self):
        """Test artist has complex OR filter"""
        artist = {
            "id": "user-1",
            "role": "artist",
            "tenant_id": "tenant-A",
            "artist_id": "artist-123"
        }
        query = self.checker.build_query_filter(artist)
        
        # Artist filter should have $or clause
        assert "$or" in query
        assert len(query["$or"]) == 3  # Own artist docs, own user docs, team docs


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
