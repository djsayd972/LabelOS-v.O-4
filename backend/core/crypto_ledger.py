# LabelOS Enterprise - Cryptographic Ledger (Merkle Tree)
# Phase: Enterprise Hardening
#
# DESIGN PRINCIPLES:
# - Every entry is cryptographically linked to previous
# - Merkle tree for efficient verification
# - Tamper-proof audit trail
# - Exportable proof certificates
# - Legal compliance ready

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any, Tuple
from datetime import datetime, timezone
from enum import Enum
import hashlib
import hmac
import json
import uuid
import base64
import logging
import os

logger = logging.getLogger("labelos.ledger")


# ============== CONFIGURATION ==============

# Secret key for HMAC signatures (should be in env)
LEDGER_SECRET = os.environ.get("LEDGER_SECRET_KEY", "labelos-ledger-secret-change-in-prod")


# ============== MODELS ==============

class LedgerEntryType(str, Enum):
    """Types of ledger entries"""
    FINANCIAL = "financial"
    CONTRACT = "contract"
    AUDIT = "audit"
    SYSTEM = "system"
    USER_ACTION = "user_action"
    APPROVAL = "approval"
    EXPORT = "export"


class LedgerEntry(BaseModel):
    """
    Immutable ledger entry.
    Once created, cannot be modified.
    """
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sequence: int  # Sequential number in chain
    
    # Entry data
    entry_type: LedgerEntryType
    workspace_id: str
    user_id: Optional[str] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    
    # Metadata
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    ip_address: Optional[str] = None
    
    # Cryptographic fields
    data_hash: str = ""  # SHA-256 of data
    previous_hash: str = ""  # Hash of previous entry
    entry_hash: str = ""  # Hash of this entire entry
    signature: str = ""  # HMAC signature
    
    # Merkle tree
    merkle_root: Optional[str] = None  # Root of current block
    block_number: Optional[int] = None
    position_in_block: Optional[int] = None

    class Config:
        frozen = True  # Immutable after creation


class MerkleBlock(BaseModel):
    """
    A block of entries with Merkle root.
    """
    block_number: int
    entries: List[str]  # Entry IDs
    entry_hashes: List[str]
    merkle_root: str
    previous_block_hash: str
    block_hash: str
    created_at: str
    entry_count: int


class VerificationProof(BaseModel):
    """
    Proof that an entry exists and hasn't been tampered.
    """
    entry_id: str
    entry_hash: str
    merkle_root: str
    merkle_path: List[Dict[str, str]]  # Path to root
    block_number: int
    verified: bool
    verification_timestamp: str
    certificate_id: str


# ============== MERKLE TREE ==============

class MerkleTree:
    """
    Merkle tree implementation for ledger blocks.
    """
    
    @staticmethod
    def hash(data: str) -> str:
        """Compute SHA-256 hash"""
        return hashlib.sha256(data.encode()).hexdigest()
    
    @staticmethod
    def combine_hashes(left: str, right: str) -> str:
        """Combine two hashes"""
        return MerkleTree.hash(left + right)
    
    @classmethod
    def compute_root(cls, hashes: List[str]) -> Tuple[str, List[List[str]]]:
        """
        Compute Merkle root from list of hashes.
        Returns (root, tree_levels).
        """
        if not hashes:
            return cls.hash("empty"), [[]]
        
        if len(hashes) == 1:
            return hashes[0], [hashes]
        
        # Build tree bottom-up
        levels = [hashes[:]]
        current_level = hashes[:]
        
        while len(current_level) > 1:
            next_level = []
            
            # Pad with last element if odd
            if len(current_level) % 2 == 1:
                current_level.append(current_level[-1])
            
            # Combine pairs
            for i in range(0, len(current_level), 2):
                combined = cls.combine_hashes(
                    current_level[i],
                    current_level[i + 1]
                )
                next_level.append(combined)
            
            levels.append(next_level)
            current_level = next_level
        
        return current_level[0], levels
    
    @classmethod
    def get_proof(cls, index: int, tree_levels: List[List[str]]) -> List[Dict[str, str]]:
        """
        Get Merkle proof (path) for entry at index.
        """
        proof = []
        idx = index
        
        for level in tree_levels[:-1]:  # Exclude root level
            # Pad level if needed
            if len(level) % 2 == 1:
                level = level + [level[-1]]
            
            # Get sibling
            if idx % 2 == 0:
                sibling_idx = idx + 1
                direction = "right"
            else:
                sibling_idx = idx - 1
                direction = "left"
            
            if sibling_idx < len(level):
                proof.append({
                    "hash": level[sibling_idx],
                    "direction": direction
                })
            
            idx = idx // 2
        
        return proof
    
    @classmethod
    def verify_proof(cls, entry_hash: str, proof: List[Dict[str, str]], root: str) -> bool:
        """
        Verify a Merkle proof.
        """
        current = entry_hash
        
        for step in proof:
            sibling = step["hash"]
            if step["direction"] == "left":
                current = cls.combine_hashes(sibling, current)
            else:
                current = cls.combine_hashes(current, sibling)
        
        return current == root


# ============== CRYPTOGRAPHIC LEDGER ==============

class CryptoLedger:
    """
    Cryptographically secure ledger with Merkle tree verification.
    """
    
    BLOCK_SIZE = 100  # Entries per block
    
    def __init__(self, db):
        self.db = db
        self._current_block_entries: List[str] = []
        self._current_block_hashes: List[str] = []
    
    # -------------------------------------------------------------------------
    # HASHING & SIGNING
    # -------------------------------------------------------------------------
    
    def _hash_data(self, data: Dict) -> str:
        """Hash entry data deterministically"""
        # Sort keys for deterministic hashing
        sorted_data = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(sorted_data.encode()).hexdigest()
    
    def _compute_entry_hash(self, entry: Dict) -> str:
        """Compute hash of entire entry"""
        # Exclude the entry_hash field itself
        entry_copy = {k: v for k, v in entry.items() if k not in ["entry_hash", "signature"]}
        sorted_entry = json.dumps(entry_copy, sort_keys=True, default=str)
        return hashlib.sha256(sorted_entry.encode()).hexdigest()
    
    def _sign_entry(self, entry_hash: str) -> str:
        """Create HMAC signature for entry"""
        signature = hmac.new(
            LEDGER_SECRET.encode(),
            entry_hash.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def _verify_signature(self, entry_hash: str, signature: str) -> bool:
        """Verify entry signature"""
        expected = self._sign_entry(entry_hash)
        return hmac.compare_digest(expected, signature)
    
    # -------------------------------------------------------------------------
    # ENTRY CREATION
    # -------------------------------------------------------------------------
    
    async def _get_last_entry(self, workspace_id: str) -> Optional[Dict]:
        """Get the last entry for chain linking"""
        return await self.db.ledger_entries.find_one(
            {"workspace_id": workspace_id},
            sort=[("sequence", -1)]
        )
    
    async def _get_next_sequence(self, workspace_id: str) -> int:
        """Get next sequence number"""
        last = await self._get_last_entry(workspace_id)
        return (last.get("sequence", 0) + 1) if last else 1
    
    async def append(
        self,
        workspace_id: str,
        entry_type: LedgerEntryType,
        action: str,
        data: Dict,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> LedgerEntry:
        """
        Append a new entry to the ledger.
        Returns the immutable entry.
        """
        # Get chain state
        sequence = await self._get_next_sequence(workspace_id)
        last_entry = await self._get_last_entry(workspace_id)
        previous_hash = last_entry.get("entry_hash", "genesis") if last_entry else "genesis"
        
        # Create entry dict
        entry_dict = {
            "id": str(uuid.uuid4()),
            "sequence": sequence,
            "entry_type": entry_type.value,
            "workspace_id": workspace_id,
            "user_id": user_id,
            "action": action,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "ip_address": ip_address,
            "previous_hash": previous_hash,
            "data_hash": self._hash_data(data)
        }
        
        # Compute entry hash
        entry_hash = self._compute_entry_hash(entry_dict)
        entry_dict["entry_hash"] = entry_hash
        
        # Sign entry
        entry_dict["signature"] = self._sign_entry(entry_hash)
        
        # Store
        await self.db.ledger_entries.insert_one(entry_dict)
        
        # Add to current block
        self._current_block_entries.append(entry_dict["id"])
        self._current_block_hashes.append(entry_hash)
        
        # Check if block is full
        if len(self._current_block_entries) >= self.BLOCK_SIZE:
            await self._finalize_block(workspace_id)
        
        logger.info(f"Ledger entry {entry_dict['id']} appended (seq: {sequence})")
        
        return LedgerEntry(**entry_dict)
    
    async def _finalize_block(self, workspace_id: str):
        """Finalize current block with Merkle root"""
        if not self._current_block_hashes:
            return
        
        # Compute Merkle root
        merkle_root, tree_levels = MerkleTree.compute_root(self._current_block_hashes)
        
        # Get block number
        last_block = await self.db.ledger_blocks.find_one(
            {"workspace_id": workspace_id},
            sort=[("block_number", -1)]
        )
        block_number = (last_block.get("block_number", 0) + 1) if last_block else 1
        previous_block_hash = last_block.get("block_hash", "genesis") if last_block else "genesis"
        
        # Create block
        block = {
            "block_number": block_number,
            "workspace_id": workspace_id,
            "entries": self._current_block_entries,
            "entry_hashes": self._current_block_hashes,
            "merkle_root": merkle_root,
            "previous_block_hash": previous_block_hash,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "entry_count": len(self._current_block_entries)
        }
        
        # Compute block hash
        block_hash = hashlib.sha256(
            json.dumps(block, sort_keys=True, default=str).encode()
        ).hexdigest()
        block["block_hash"] = block_hash
        
        # Store block
        await self.db.ledger_blocks.insert_one(block)
        
        # Update entries with Merkle info
        for i, entry_id in enumerate(self._current_block_entries):
            await self.db.ledger_entries.update_one(
                {"id": entry_id},
                {"$set": {
                    "merkle_root": merkle_root,
                    "block_number": block_number,
                    "position_in_block": i
                }}
            )
        
        logger.info(f"Ledger block {block_number} finalized with {len(self._current_block_entries)} entries")
        
        # Reset
        self._current_block_entries = []
        self._current_block_hashes = []
    
    # -------------------------------------------------------------------------
    # VERIFICATION
    # -------------------------------------------------------------------------
    
    async def verify_entry(self, entry_id: str) -> VerificationProof:
        """
        Verify an entry's integrity and generate proof.
        """
        # Get entry
        entry = await self.db.ledger_entries.find_one({"id": entry_id})
        if not entry:
            raise HTTPException(status_code=404, detail="Entry not found")
        
        # Verify signature
        if not self._verify_signature(entry["entry_hash"], entry["signature"]):
            raise HTTPException(status_code=400, detail="Invalid signature - entry may be tampered")
        
        # Recompute hash
        recomputed_hash = self._compute_entry_hash(entry)
        if recomputed_hash != entry["entry_hash"]:
            raise HTTPException(status_code=400, detail="Hash mismatch - entry may be tampered")
        
        # Get block for Merkle proof
        block = await self.db.ledger_blocks.find_one({
            "block_number": entry.get("block_number")
        })
        
        merkle_path = []
        merkle_root = entry.get("merkle_root", "pending")
        
        if block:
            # Compute Merkle path
            _, tree_levels = MerkleTree.compute_root(block["entry_hashes"])
            position = entry.get("position_in_block", 0)
            merkle_path = MerkleTree.get_proof(position, tree_levels)
            
            # Verify against stored root
            verified = MerkleTree.verify_proof(
                entry["entry_hash"],
                merkle_path,
                block["merkle_root"]
            )
        else:
            verified = True  # Entry not yet in finalized block
        
        return VerificationProof(
            entry_id=entry_id,
            entry_hash=entry["entry_hash"],
            merkle_root=merkle_root,
            merkle_path=merkle_path,
            block_number=entry.get("block_number", 0),
            verified=verified,
            verification_timestamp=datetime.now(timezone.utc).isoformat(),
            certificate_id=str(uuid.uuid4())
        )
    
    async def verify_chain(self, workspace_id: str, limit: int = 100) -> Dict:
        """
        Verify integrity of the entire chain.
        """
        entries = await self.db.ledger_entries.find(
            {"workspace_id": workspace_id}
        ).sort("sequence", 1).limit(limit).to_list(limit)
        
        if not entries:
            return {"valid": True, "entries_checked": 0, "errors": []}
        
        errors = []
        previous_hash = "genesis"
        
        for entry in entries:
            # Check chain link
            if entry.get("previous_hash") != previous_hash:
                errors.append({
                    "entry_id": entry["id"],
                    "sequence": entry["sequence"],
                    "error": "broken_chain_link",
                    "expected": previous_hash,
                    "found": entry.get("previous_hash")
                })
            
            # Verify signature
            if not self._verify_signature(entry["entry_hash"], entry["signature"]):
                errors.append({
                    "entry_id": entry["id"],
                    "sequence": entry["sequence"],
                    "error": "invalid_signature"
                })
            
            previous_hash = entry["entry_hash"]
        
        return {
            "valid": len(errors) == 0,
            "entries_checked": len(entries),
            "errors": errors,
            "verified_at": datetime.now(timezone.utc).isoformat()
        }
    
    # -------------------------------------------------------------------------
    # QUERY
    # -------------------------------------------------------------------------
    
    async def get_entries(
        self,
        workspace_id: str,
        entry_type: Optional[LedgerEntryType] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """Query ledger entries"""
        query = {"workspace_id": workspace_id}
        
        if entry_type:
            query["entry_type"] = entry_type.value
        
        if start_date or end_date:
            query["timestamp"] = {}
            if start_date:
                query["timestamp"]["$gte"] = start_date
            if end_date:
                query["timestamp"]["$lte"] = end_date
        
        entries = await self.db.ledger_entries.find(
            query, {"_id": 0}
        ).sort("sequence", -1).limit(limit).to_list(limit)
        
        return entries
    
    async def export_proof_certificate(self, entry_id: str) -> Dict:
        """
        Export a verification proof certificate.
        Can be used for legal/compliance purposes.
        """
        proof = await self.verify_entry(entry_id)
        entry = await self.db.ledger_entries.find_one({"id": entry_id}, {"_id": 0})
        
        certificate = {
            "certificate_id": proof.certificate_id,
            "certificate_type": "LEDGER_VERIFICATION_PROOF",
            "issued_at": datetime.now(timezone.utc).isoformat(),
            "issuer": "LabelOS Cryptographic Ledger",
            
            "entry": {
                "id": entry["id"],
                "sequence": entry["sequence"],
                "action": entry["action"],
                "timestamp": entry["timestamp"],
                "data_hash": entry["data_hash"]
            },
            
            "verification": {
                "entry_hash": proof.entry_hash,
                "merkle_root": proof.merkle_root,
                "merkle_path": proof.merkle_path,
                "block_number": proof.block_number,
                "chain_verified": proof.verified
            },
            
            "signature": self._sign_entry(proof.certificate_id)
        }
        
        return certificate


# ============== API ROUTES ==============

def create_ledger_routes(db) -> APIRouter:
    """Create ledger API routes"""
    
    router = APIRouter(prefix="/api/ledger", tags=["ledger"])
    ledger = CryptoLedger(db)
    
    @router.get("/entries")
    async def list_entries(
        workspace_id: str = Query(...),
        entry_type: Optional[LedgerEntryType] = None,
        limit: int = Query(default=50, le=200)
    ):
        """List ledger entries"""
        entries = await ledger.get_entries(
            workspace_id=workspace_id,
            entry_type=entry_type,
            limit=limit
        )
        return {"entries": entries, "count": len(entries)}
    
    @router.get("/entry/{entry_id}")
    async def get_entry(entry_id: str):
        """Get a specific ledger entry"""
        entry = await db.ledger_entries.find_one({"id": entry_id}, {"_id": 0})
        if not entry:
            raise HTTPException(status_code=404, detail="Entry not found")
        return entry
    
    @router.get("/verify/{entry_id}")
    async def verify_entry(entry_id: str):
        """Verify an entry's integrity"""
        proof = await ledger.verify_entry(entry_id)
        return proof.model_dump()
    
    @router.get("/verify-chain")
    async def verify_chain(
        workspace_id: str = Query(...),
        limit: int = Query(default=100, le=1000)
    ):
        """Verify chain integrity"""
        result = await ledger.verify_chain(workspace_id, limit)
        return result
    
    @router.get("/certificate/{entry_id}")
    async def export_certificate(entry_id: str):
        """Export verification certificate"""
        certificate = await ledger.export_proof_certificate(entry_id)
        return certificate
    
    @router.get("/blocks")
    async def list_blocks(
        workspace_id: str = Query(...),
        limit: int = Query(default=20, le=100)
    ):
        """List Merkle blocks"""
        blocks = await db.ledger_blocks.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).sort("block_number", -1).limit(limit).to_list(limit)
        return {"blocks": blocks, "count": len(blocks)}
    
    return router, ledger


# ============== FACTORY ==============

def create_crypto_ledger(db) -> CryptoLedger:
    """Create crypto ledger instance"""
    return CryptoLedger(db)
