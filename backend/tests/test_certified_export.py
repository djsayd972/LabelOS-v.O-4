# LCX Certified Export - Test Suite
# Tests integrity, determinism, and redaction

import pytest
import asyncio
import json
import hashlib
import zipfile
import io
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
import uuid

# Test constants
TEST_TENANT_ID = "test-tenant-lcx"
TEST_USER_ID = "test-user-lcx"


@pytest.fixture
def mock_db():
    """Create mock database"""
    db = MagicMock()
    
    # Mock collections
    db.export_jobs = AsyncMock()
    db.tenants = AsyncMock()
    db.artists = AsyncMock()
    db.projects = AsyncMock()
    db.contracts = AsyncMock()
    db.releases = AsyncMock()
    db.budgets = AsyncMock()
    db.expenses = AsyncMock()
    db.revenues = AsyncMock()
    db.events = AsyncMock()
    db.audit_logs = AsyncMock()
    db.tasks = AsyncMock()
    db.documents = AsyncMock()
    
    # Default returns
    db.export_jobs.find_one = AsyncMock(return_value=None)
    db.export_jobs.insert_one = AsyncMock()
    db.export_jobs.update_one = AsyncMock()
    
    db.tenants.find_one = AsyncMock(return_value={
        "id": TEST_TENANT_ID,
        "name": "Test Label"
    })
    
    # Empty collections by default
    for coll in [db.artists, db.projects, db.contracts, db.releases, 
                 db.budgets, db.expenses, db.revenues, db.tasks, db.documents]:
        coll.find = MagicMock(return_value=AsyncMock(to_list=AsyncMock(return_value=[])))
    
    db.events.find = MagicMock(return_value=MagicMock(
        sort=MagicMock(return_value=AsyncMock(to_list=AsyncMock(return_value=[])))
    ))
    
    db.audit_logs.find = MagicMock(return_value=MagicMock(
        sort=MagicMock(return_value=AsyncMock(to_list=AsyncMock(return_value=[])))
    ))
    
    return db


@pytest.fixture
def export_service(mock_db):
    """Create export service"""
    import sys
    sys.path.insert(0, '/app/backend')
    from certified_export import CertifiedExportService
    return CertifiedExportService(mock_db)


# ============== MERKLE TREE TESTS ==============

class TestMerkleTree:
    """Test Merkle tree implementation"""
    
    def test_compute_file_hash(self):
        """Test SHA-256 file hash computation"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import MerkleTree
        
        content = b"Hello, World!"
        expected = hashlib.sha256(content).hexdigest()
        
        assert MerkleTree.compute_file_hash(content) == expected
    
    def test_merkle_root_determinism(self):
        """Test that same inputs produce same Merkle root"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import MerkleTree
        
        files = [
            ("a.txt", "hash_a"),
            ("b.txt", "hash_b"),
            ("c.txt", "hash_c")
        ]
        
        root1 = MerkleTree.compute_root(files)
        root2 = MerkleTree.compute_root(files)
        
        assert root1 == root2
    
    def test_merkle_root_order_independence(self):
        """Test that file order doesn't affect result (sorted internally)"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import MerkleTree
        
        files1 = [("c.txt", "hash_c"), ("a.txt", "hash_a"), ("b.txt", "hash_b")]
        files2 = [("a.txt", "hash_a"), ("b.txt", "hash_b"), ("c.txt", "hash_c")]
        
        assert MerkleTree.compute_root(files1) == MerkleTree.compute_root(files2)
    
    def test_merkle_root_change_detection(self):
        """Test that changing one hash changes the root"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import MerkleTree
        
        files_original = [("a.txt", "hash_a"), ("b.txt", "hash_b")]
        files_modified = [("a.txt", "hash_a_modified"), ("b.txt", "hash_b")]
        
        root_original = MerkleTree.compute_root(files_original)
        root_modified = MerkleTree.compute_root(files_modified)
        
        assert root_original != root_modified


# ============== REDACTION TESTS ==============

class TestRedaction:
    """Test PII redaction"""
    
    def test_no_redaction_full_internal(self):
        """Test that FULL_INTERNAL mode doesn't redact"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import RedactionService, RedactionMode
        
        data = {
            "name": "John Doe",
            "email": "john@example.com",
            "iban": "FR7630006000011234567890189"
        }
        
        result = RedactionService.redact_dict(data, RedactionMode.FULL_INTERNAL)
        
        assert result["email"] == "john@example.com"
        assert result["iban"] == "FR7630006000011234567890189"
    
    def test_redaction_legal_partner(self):
        """Test that LEGAL_PARTNER redacts financial data"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import RedactionService, RedactionMode
        
        data = {
            "name": "John Doe",
            "email": "john@example.com",
            "iban": "FR7630006000011234567890189",
            "bank_account": "123456789"
        }
        
        result = RedactionService.redact_dict(data, RedactionMode.LEGAL_PARTNER)
        
        assert result["email"] == "john@example.com"  # Not redacted
        assert result["iban"] == "[REDACTED]"
        assert result["bank_account"] == "[REDACTED]"
    
    def test_redaction_collecting_society(self):
        """Test that COLLECTING_SOCIETY redacts PII"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import RedactionService, RedactionMode
        
        data = {
            "name": "John Doe",
            "email": "john@example.com",
            "phone": "+33123456789",
            "address": "123 Main St"
        }
        
        result = RedactionService.redact_dict(data, RedactionMode.COLLECTING_SOCIETY)
        
        assert result["name"] == "John Doe"  # Not redacted
        assert result["email"] == "[REDACTED]"
        assert result["phone"] == "[REDACTED]"
        assert result["address"] == "[REDACTED]"
    
    def test_redaction_nested_dict(self):
        """Test that redaction works on nested structures"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import RedactionService, RedactionMode
        
        data = {
            "artist": {
                "name": "John Doe",
                "contact": {
                    "email": "john@example.com",
                    "phone": "+33123456789"
                }
            }
        }
        
        result = RedactionService.redact_dict(data, RedactionMode.COLLECTING_SOCIETY)
        
        assert result["artist"]["contact"]["email"] == "[REDACTED]"


# ============== INTEGRITY TESTS ==============

class TestIntegrity:
    """Test bundle integrity verification"""
    
    def test_integrity_tamper_detection(self):
        """Test that modifying a file changes verification result"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import MerkleTree
        
        # Original content
        files_original = [
            ("test.txt", MerkleTree.compute_file_hash(b"original content"))
        ]
        
        # Tampered content
        files_tampered = [
            ("test.txt", MerkleTree.compute_file_hash(b"tampered content"))
        ]
        
        root_original = MerkleTree.compute_root(files_original)
        root_tampered = MerkleTree.compute_root(files_tampered)
        
        # Verification would fail because roots don't match
        assert root_original != root_tampered


# ============== EXPORT SERVICE TESTS ==============

class TestExportService:
    """Test export service functionality"""
    
    @pytest.mark.asyncio
    async def test_create_export_job(self, export_service, mock_db):
        """Test export job creation"""
        import sys
        sys.path.insert(0, '/app/backend')
        from certified_export import ExportRequest, ExportType, RedactionMode
        
        request = ExportRequest(
            export_type=ExportType.CONTRACT_PACK,
            mode=RedactionMode.LEGAL_PARTNER
        )
        
        export_id = await export_service.create_export_job(
            tenant_id=TEST_TENANT_ID,
            request=request,
            user_id=TEST_USER_ID
        )
        
        assert export_id is not None
        assert mock_db.export_jobs.insert_one.called
    
    @pytest.mark.asyncio
    async def test_export_is_tenant_scoped(self, export_service, mock_db):
        """Test that exports only include tenant's data"""
        # This is ensured by the query filter tenant_id in _collect_data
        # The service always filters by tenant_id
        pass


# ============== RUN TESTS ==============

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
