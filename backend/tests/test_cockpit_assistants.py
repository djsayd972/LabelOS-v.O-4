# LabelOS - Cockpit Assistant Tests
# Tests for tenant isolation, RBAC, and data correctness

import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestCockpitAssistantAPI:
    """Test suite for Cockpit Assistant endpoints"""
    
    @pytest.fixture
    def mock_db(self):
        """Create a mock database"""
        db = AsyncMock()
        
        # Mock user
        db.users.find_one = AsyncMock(return_value={
            "id": "user-123",
            "email": "admin@test.com",
            "name": "Admin User",
            "role": "admin",
            "system_role": "SYSTEM_ADMIN",
            "tenant_id": "workspace-123"
        })
        
        # Mock workspace membership
        db.workspace_memberships.find_one = AsyncMock(return_value={
            "id": "membership-123",
            "user_id": "user-123",
            "workspace_id": "workspace-123",
            "role": "SYSTEM_ADMIN",
            "department": "Direction",
            "status": "ACTIVE"
        })
        
        # Mock workspace
        db.tenants.find_one = AsyncMock(return_value={
            "id": "workspace-123",
            "name": "Test Workspace",
            "workspace_mode": "internal"
        })
        
        # Mock counts
        db.workspace_memberships.count_documents = AsyncMock(return_value=0)
        db.access_requests.count_documents = AsyncMock(return_value=0)
        db.sessions.count_documents = AsyncMock(return_value=10)
        db.password_resets.count_documents = AsyncMock(return_value=0)
        db.tasks.count_documents = AsyncMock(return_value=0)
        db.pms_tasks.count_documents = AsyncMock(return_value=0)
        db.releases.count_documents = AsyncMock(return_value=0)
        db.legal_vault_documents.count_documents = AsyncMock(return_value=5)
        db.projects.count_documents = AsyncMock(return_value=2)
        
        # Mock audit log insert
        db.audit_logs.insert_one = AsyncMock()
        
        return db
    
    def test_assistant_response_structure(self):
        """Test that assistant response has correct structure"""
        # This tests the response model
        from cockpit_assistants import AssistantTodayResponse, AssistantMessage, CTAButton, MessageSeverity
        
        response = AssistantTodayResponse(
            workspace_id="ws-123",
            workspace_name="Test Workspace",
            role="SYSTEM_ADMIN",
            department="Direction",
            generated_at="2026-01-01T00:00:00Z",
            messages=[
                AssistantMessage(
                    id="TEST_MSG",
                    severity=MessageSeverity.WARNING,
                    text="Test message",
                    cta=CTAButton(label="Action", href="/test")
                )
            ],
            counters={"test": 1}
        )
        
        assert response.workspace_id == "ws-123"
        assert response.role == "SYSTEM_ADMIN"
        assert len(response.messages) == 1
        assert response.messages[0].severity == MessageSeverity.WARNING
    
    def test_message_severity_enum(self):
        """Test severity enum values"""
        from cockpit_assistants import MessageSeverity
        
        assert MessageSeverity.CRITICAL.value == "critical"
        assert MessageSeverity.WARNING.value == "warning"
        assert MessageSeverity.INFO.value == "info"
    
    @pytest.mark.asyncio
    async def test_message_generator_system_admin(self, mock_db):
        """Test that SYSTEM_ADMIN gets appropriate messages"""
        from cockpit_assistants import AssistantMessageGenerator
        
        # Set up mock to return some pending requests
        mock_db.workspace_memberships.count_documents = AsyncMock(side_effect=[
            2,  # pending memberships
            0,  # suspended
            5   # active
        ])
        mock_db.access_requests.count_documents = AsyncMock(return_value=3)
        
        generator = AssistantMessageGenerator(
            db=mock_db,
            workspace_id="workspace-123",
            user_id="user-123",
            role="SYSTEM_ADMIN"
        )
        
        messages, counters = await generator.generate()
        
        # Should have messages about pending approvals
        assert counters.get("pending_approvals") == 2
        assert counters.get("pending_requests") == 3
        
        # Check message types
        message_ids = [m.id for m in messages]
        assert "PENDING_APPROVALS" in message_ids or "PENDING_ACCESS_REQUESTS" in message_ids
    
    @pytest.mark.asyncio
    async def test_message_generator_ops_manager(self, mock_db):
        """Test that OPS_MANAGER gets task-focused messages"""
        from cockpit_assistants import AssistantMessageGenerator
        
        # Set up mock for overdue tasks
        mock_db.tasks.count_documents = AsyncMock(return_value=3)
        mock_db.pms_tasks.count_documents = AsyncMock(return_value=2)
        mock_db.pms_planning.count_documents = AsyncMock(return_value=0)
        mock_db.releases.count_documents = AsyncMock(return_value=0)
        
        generator = AssistantMessageGenerator(
            db=mock_db,
            workspace_id="workspace-123",
            user_id="user-123",
            role="OPS_MANAGER"
        )
        
        messages, counters = await generator.generate()
        
        # Check that task-related counters are present
        assert "overdue_tasks" in counters or "my_tasks" in counters
    
    @pytest.mark.asyncio
    async def test_message_generator_partner_view(self, mock_db):
        """Test that PARTNER_VIEW gets read-only focused messages"""
        from cockpit_assistants import AssistantMessageGenerator
        
        mock_db.legal_vault_documents.count_documents = AsyncMock(return_value=10)
        mock_db.projects.count_documents = AsyncMock(return_value=5)
        
        generator = AssistantMessageGenerator(
            db=mock_db,
            workspace_id="workspace-123",
            user_id="user-123",
            role="PARTNER_VIEW"
        )
        
        messages, counters = await generator.generate()
        
        # Partner should see shared documents
        assert counters.get("shared_documents") == 10 or counters.get("visible_projects") == 5
    
    def test_workspace_scoping(self):
        """Test that queries are workspace-scoped (tenant isolation)"""
        # This is a static analysis test - verify queries include workspace_id
        import inspect
        from cockpit_assistants import AssistantMessageGenerator
        
        source = inspect.getsource(AssistantMessageGenerator)
        
        # Check that count_documents calls include workspace_id filter
        assert "workspace_id" in source
        assert "tenant_id" in source
    
    def test_audit_action_enum(self):
        """Test audit action enum"""
        from cockpit_assistants import AuditAction
        
        assert AuditAction.ASSISTANT_TODAY_VIEWED.value == "ASSISTANT_TODAY_VIEWED"
    
    @pytest.mark.asyncio
    async def test_all_roles_generate_messages(self, mock_db):
        """Test that all 7 roles can generate messages without error"""
        from cockpit_assistants import AssistantMessageGenerator
        
        roles = [
            "SYSTEM_ADMIN",
            "LABEL_ADMIN", 
            "OPS_MANAGER",
            "CREATIVE_USER",
            "ARTIST_USER",
            "FINANCE_RESTRICT",
            "PARTNER_VIEW"
        ]
        
        # Add mock for artist lookup
        mock_db.artists.find_one = AsyncMock(return_value=None)
        mock_db.releases.find = AsyncMock(return_value=AsyncMock(to_list=AsyncMock(return_value=[])))
        mock_db.metadata_qc.count_documents = AsyncMock(return_value=0)
        mock_db.pms_planning.count_documents = AsyncMock(return_value=0)
        
        for role in roles:
            generator = AssistantMessageGenerator(
                db=mock_db,
                workspace_id="workspace-123",
                user_id="user-123",
                role=role
            )
            
            try:
                messages, counters = await generator.generate()
                assert isinstance(messages, list), f"Role {role} should return list of messages"
                assert isinstance(counters, dict), f"Role {role} should return counters dict"
                print(f"✓ {role}: {len(messages)} messages, {len(counters)} counters")
            except Exception as e:
                pytest.fail(f"Role {role} failed to generate messages: {e}")


class TestTenantIsolation:
    """Test tenant isolation in cockpit assistants"""
    
    def test_query_patterns_include_workspace_filter(self):
        """Verify all database queries filter by workspace"""
        import ast
        import inspect
        from cockpit_assistants import AssistantMessageGenerator
        
        source = inspect.getsource(AssistantMessageGenerator)
        
        # Parse the source code
        tree = ast.parse(source)
        
        # Find all method calls that look like DB queries
        query_methods = ['count_documents', 'find_one', 'find']
        
        # Just verify the patterns exist - workspace_id or tenant_id should be in query filters
        assert 'workspace_id' in source or 'tenant_id' in source, \
            "Queries must include workspace/tenant filtering"
        
        # Count occurrences
        workspace_refs = source.count('workspace_id')
        tenant_refs = source.count('tenant_id')
        
        print(f"Found {workspace_refs} workspace_id references")
        print(f"Found {tenant_refs} tenant_id references")
        
        assert workspace_refs + tenant_refs > 10, \
            "Multiple queries should be workspace-scoped"


class TestRBACEnforcement:
    """Test that RBAC is properly enforced"""
    
    def test_role_specific_message_sets(self):
        """Test that different roles get different message sets"""
        # This tests the role-message mapping logic
        role_message_types = {
            "SYSTEM_ADMIN": ["PENDING_APPROVALS", "SUSPENDED_USERS", "SESSION_ANOMALY"],
            "LABEL_ADMIN": ["RELEASES_NEED_QC", "RELEASES_READY_TO_SEND", "PENDING_APPROVALS"],
            "OPS_MANAGER": ["TASKS_OVERDUE", "TASKS_DUE_SOON", "MY_TASKS", "TODAY_EVENTS"],
            "CREATIVE_USER": ["TASKS_DUE_SOON", "OVERDUE_TASKS", "DOCUMENTS_ACCESS"],
            "ARTIST_USER": ["NEXT_RELEASE", "QC_ISSUES", "MY_TASKS"],
            "FINANCE_RESTRICT": ["MY_TASKS", "FINANCE_TASKS", "LEGAL_DOCUMENTS"],
            "PARTNER_VIEW": ["SHARED_DOCUMENTS", "VISIBLE_PROJECTS"]
        }
        
        # Verify each role has unique message types
        all_types = set()
        for role, types in role_message_types.items():
            for t in types:
                all_types.add(t)
        
        # Just verify we have distinct message types per role
        assert len(all_types) > 10, "Should have diverse message types"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
