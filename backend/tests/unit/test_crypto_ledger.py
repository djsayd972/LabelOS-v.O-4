# LabelOS Unit Tests - Crypto Ledger (Merkle Tree)
# Tests for cryptographic integrity and chain verification

import pytest
from datetime import datetime, timezone
import hashlib

# Import the module under test
import sys
sys.path.insert(0, '/app/backend')

from core.crypto_ledger import (
    MerkleTree,
    CryptoLedger,
    LedgerEntryType,
    LedgerEntry
)


class TestMerkleTree:
    """Test Merkle tree implementation"""
    
    def test_hash_consistency(self):
        """Hash function should be deterministic"""
        data = "test data"
        hash1 = MerkleTree.hash(data)
        hash2 = MerkleTree.hash(data)
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA-256 hex length
    
    def test_hash_different_inputs(self):
        """Different inputs should produce different hashes"""
        hash1 = MerkleTree.hash("data1")
        hash2 = MerkleTree.hash("data2")
        assert hash1 != hash2
    
    def test_combine_hashes(self):
        """Combined hashes should be deterministic"""
        h1 = MerkleTree.hash("a")
        h2 = MerkleTree.hash("b")
        combined1 = MerkleTree.combine_hashes(h1, h2)
        combined2 = MerkleTree.combine_hashes(h1, h2)
        assert combined1 == combined2
    
    def test_combine_hashes_order_matters(self):
        """Order of hashes in combination should matter"""
        h1 = MerkleTree.hash("a")
        h2 = MerkleTree.hash("b")
        combined_ab = MerkleTree.combine_hashes(h1, h2)
        combined_ba = MerkleTree.combine_hashes(h2, h1)
        assert combined_ab != combined_ba
    
    def test_compute_root_single_element(self):
        """Single element should be its own root"""
        hashes = [MerkleTree.hash("only")]
        root, levels = MerkleTree.compute_root(hashes)
        assert root == hashes[0]
        assert len(levels) == 1
    
    def test_compute_root_two_elements(self):
        """Two elements should combine to root"""
        hashes = [MerkleTree.hash("a"), MerkleTree.hash("b")]
        root, levels = MerkleTree.compute_root(hashes)
        expected_root = MerkleTree.combine_hashes(hashes[0], hashes[1])
        assert root == expected_root
        assert len(levels) == 2
    
    def test_compute_root_four_elements(self):
        """Four elements should form proper tree"""
        hashes = [MerkleTree.hash(str(i)) for i in range(4)]
        root, levels = MerkleTree.compute_root(hashes)
        
        # Manual calculation
        l1_0 = MerkleTree.combine_hashes(hashes[0], hashes[1])
        l1_1 = MerkleTree.combine_hashes(hashes[2], hashes[3])
        expected_root = MerkleTree.combine_hashes(l1_0, l1_1)
        
        assert root == expected_root
        assert len(levels) == 3  # [leaves, middle, root]
    
    def test_compute_root_odd_elements(self):
        """Odd number of elements should pad correctly"""
        hashes = [MerkleTree.hash(str(i)) for i in range(3)]
        root, levels = MerkleTree.compute_root(hashes)
        
        # Should pad with last element
        l1_0 = MerkleTree.combine_hashes(hashes[0], hashes[1])
        l1_1 = MerkleTree.combine_hashes(hashes[2], hashes[2])  # Padded
        expected_root = MerkleTree.combine_hashes(l1_0, l1_1)
        
        assert root == expected_root
    
    def test_get_proof_first_element(self):
        """Get proof for first element"""
        hashes = [MerkleTree.hash(str(i)) for i in range(4)]
        root, levels = MerkleTree.compute_root(hashes)
        proof = MerkleTree.get_proof(0, levels)
        
        assert len(proof) == 2  # Two levels to traverse
        assert proof[0]["direction"] == "right"  # Sibling is to the right
    
    def test_get_proof_last_element(self):
        """Get proof for last element"""
        hashes = [MerkleTree.hash(str(i)) for i in range(4)]
        root, levels = MerkleTree.compute_root(hashes)
        proof = MerkleTree.get_proof(3, levels)
        
        assert len(proof) == 2
        assert proof[0]["direction"] == "left"  # Sibling is to the left
    
    def test_verify_proof_valid(self):
        """Valid proof should verify"""
        hashes = [MerkleTree.hash(str(i)) for i in range(4)]
        root, levels = MerkleTree.compute_root(hashes)
        
        # Verify each element
        for i in range(4):
            proof = MerkleTree.get_proof(i, levels)
            assert MerkleTree.verify_proof(hashes[i], proof, root) == True
    
    def test_verify_proof_invalid_hash(self):
        """Invalid hash should fail verification"""
        hashes = [MerkleTree.hash(str(i)) for i in range(4)]
        root, levels = MerkleTree.compute_root(hashes)
        proof = MerkleTree.get_proof(0, levels)
        
        # Try to verify with wrong hash
        wrong_hash = MerkleTree.hash("wrong")
        assert MerkleTree.verify_proof(wrong_hash, proof, root) == False
    
    def test_verify_proof_invalid_root(self):
        """Invalid root should fail verification"""
        hashes = [MerkleTree.hash(str(i)) for i in range(4)]
        root, levels = MerkleTree.compute_root(hashes)
        proof = MerkleTree.get_proof(0, levels)
        
        # Try to verify with wrong root
        wrong_root = MerkleTree.hash("wrong_root")
        assert MerkleTree.verify_proof(hashes[0], proof, wrong_root) == False
    
    def test_empty_list(self):
        """Empty list should return empty hash"""
        root, levels = MerkleTree.compute_root([])
        assert root == MerkleTree.hash("empty")
    
    def test_large_tree(self):
        """Large tree should work correctly"""
        hashes = [MerkleTree.hash(str(i)) for i in range(100)]
        root, levels = MerkleTree.compute_root(hashes)
        
        # Verify all elements
        for i in range(100):
            proof = MerkleTree.get_proof(i, levels)
            assert MerkleTree.verify_proof(hashes[i], proof, root) == True


class TestCryptoLedger:
    """Test crypto ledger functionality"""
    
    @pytest.fixture
    def ledger(self, mock_db):
        """Create ledger instance with mock db"""
        return CryptoLedger(mock_db)
    
    def test_hash_data_deterministic(self, ledger):
        """Data hashing should be deterministic"""
        data = {"key": "value", "number": 42}
        hash1 = ledger._hash_data(data)
        hash2 = ledger._hash_data(data)
        assert hash1 == hash2
    
    def test_hash_data_different(self, ledger):
        """Different data should produce different hashes"""
        hash1 = ledger._hash_data({"a": 1})
        hash2 = ledger._hash_data({"a": 2})
        assert hash1 != hash2
    
    def test_hash_data_order_independent(self, ledger):
        """Key order should not affect hash"""
        hash1 = ledger._hash_data({"a": 1, "b": 2})
        hash2 = ledger._hash_data({"b": 2, "a": 1})
        assert hash1 == hash2
    
    def test_sign_verify_entry(self, ledger):
        """Signature should verify correctly"""
        entry_hash = "test_hash_12345"
        signature = ledger._sign_entry(entry_hash)
        assert ledger._verify_signature(entry_hash, signature) == True
    
    def test_sign_verify_wrong_hash(self, ledger):
        """Wrong hash should fail verification"""
        signature = ledger._sign_entry("original_hash")
        assert ledger._verify_signature("different_hash", signature) == False
    
    @pytest.mark.asyncio
    async def test_append_entry(self, ledger, test_workspace_id):
        """Should append entry to ledger"""
        entry = await ledger.append(
            workspace_id=test_workspace_id,
            entry_type=LedgerEntryType.AUDIT,
            action="test_action",
            data={"test": "data"}
        )
        
        assert entry.id is not None
        assert entry.sequence == 1
        assert entry.workspace_id == test_workspace_id
        assert entry.action == "test_action"
        assert entry.data_hash is not None
        assert entry.entry_hash is not None
        assert entry.signature is not None
        assert entry.previous_hash == "genesis"
    
    @pytest.mark.asyncio
    async def test_append_multiple_entries(self, ledger, test_workspace_id):
        """Multiple entries should chain correctly"""
        entry1 = await ledger.append(
            workspace_id=test_workspace_id,
            entry_type=LedgerEntryType.AUDIT,
            action="action1",
            data={"n": 1}
        )
        
        entry2 = await ledger.append(
            workspace_id=test_workspace_id,
            entry_type=LedgerEntryType.AUDIT,
            action="action2",
            data={"n": 2}
        )
        
        assert entry1.sequence == 1
        assert entry2.sequence == 2
        assert entry2.previous_hash == entry1.entry_hash
    
    @pytest.mark.asyncio
    async def test_verify_chain_empty(self, ledger, test_workspace_id):
        """Empty chain should be valid"""
        result = await ledger.verify_chain(test_workspace_id)
        assert result["valid"] == True
        assert result["entries_checked"] == 0
    
    @pytest.mark.asyncio
    async def test_get_entries(self, ledger, test_workspace_id):
        """Should retrieve entries"""
        # Add some entries
        await ledger.append(
            workspace_id=test_workspace_id,
            entry_type=LedgerEntryType.FINANCIAL,
            action="payment",
            data={"amount": 100}
        )
        
        entries = await ledger.get_entries(test_workspace_id)
        assert len(entries) == 1
        assert entries[0]["action"] == "payment"
    
    @pytest.mark.asyncio
    async def test_get_entries_by_type(self, ledger, test_workspace_id):
        """Should filter entries by type"""
        await ledger.append(
            workspace_id=test_workspace_id,
            entry_type=LedgerEntryType.FINANCIAL,
            action="payment",
            data={}
        )
        await ledger.append(
            workspace_id=test_workspace_id,
            entry_type=LedgerEntryType.AUDIT,
            action="login",
            data={}
        )
        
        financial_entries = await ledger.get_entries(
            test_workspace_id,
            entry_type=LedgerEntryType.FINANCIAL
        )
        assert len(financial_entries) == 1
        assert financial_entries[0]["action"] == "payment"


class TestLedgerEntry:
    """Test ledger entry model"""
    
    def test_entry_immutable(self):
        """Entry should be immutable after creation"""
        entry = LedgerEntry(
            sequence=1,
            entry_type=LedgerEntryType.AUDIT,
            workspace_id="ws-001",
            action="test"
        )
        
        # Should raise error when trying to modify
        with pytest.raises(Exception):
            entry.action = "modified"
    
    def test_entry_has_id(self):
        """Entry should auto-generate ID"""
        entry = LedgerEntry(
            sequence=1,
            entry_type=LedgerEntryType.AUDIT,
            workspace_id="ws-001",
            action="test"
        )
        assert entry.id is not None
        assert len(entry.id) == 36  # UUID length
    
    def test_entry_has_timestamp(self):
        """Entry should auto-generate timestamp"""
        entry = LedgerEntry(
            sequence=1,
            entry_type=LedgerEntryType.AUDIT,
            workspace_id="ws-001",
            action="test"
        )
        assert entry.timestamp is not None
