# LabelOS Enterprise Core - Immutable Audit System
# Phase 1.4: SOX-grade audit compliance
#
# DESIGN PRINCIPLES:
# - Append-only audit log (no updates, no deletes)
# - Cryptographic integrity verification
# - Chain linking for tamper detection
# - Full before/after state capture
# - Exportable for compliance audits

from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime, timezone
from enum import Enum
import hashlib
import uuid
import json
import logging

logger = logging.getLogger("labelos.audit")


# ============== AUDIT ENTRY MODEL ==============

class AuditSeverity(str, Enum):
    """Audit entry severity levels"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditEntry(BaseModel):
    """
    Immutable audit log entry.
    SOX-compliant structure with integrity verification.
    """
    # Identity
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sequence: int = 0  # Sequential number for ordering
    
    # Chain linking (blockchain-like)
    previous_hash: Optional[str] = None
    entry_hash: Optional[str] = None
    
    # Context
    tenant_id: str
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    session_id: Optional[str] = None
    
    # Action
    action: str
    category: str = "general"
    severity: str = AuditSeverity.INFO
    
    # Resource
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    resource_name: Optional[str] = None
    
    # State capture (full before/after)
    before_state: Optional[Dict[str, Any]] = None
    after_state: Optional[Dict[str, Any]] = None
    diff: Optional[Dict[str, Any]] = None
    
    # Request context
    ip_address: str = "unknown"
    user_agent: str = "unknown"
    request_id: Optional[str] = None
    
    # Timing
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    processing_time_ms: Optional[int] = None
    
    # Additional data
    metadata: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)
    
    # Compliance fields
    compliance_flags: List[str] = Field(default_factory=list)  # ["PII", "FINANCIAL", "GDPR"]
    retention_days: int = 2555  # 7 years default (SOX requirement)
    
    class Config:
        frozen = True  # Immutable


# ============== AUDIT CATEGORIES ==============

class AuditCategory(str, Enum):
    """Predefined audit categories"""
    AUTHENTICATION = "auth"
    AUTHORIZATION = "authz"
    DATA_ACCESS = "data_access"
    DATA_MODIFICATION = "data_modification"
    DATA_DELETION = "data_deletion"
    FINANCE = "finance"
    LEGAL = "legal"
    SECURITY = "security"
    SYSTEM = "system"
    COMPLIANCE = "compliance"


# ============== AUDIT SERVICE ==============

class ImmutableAuditService:
    """
    SOX-compliant immutable audit logging service.
    
    Features:
    - Append-only storage
    - Cryptographic hash chain
    - Full state capture
    - Integrity verification
    - Compliance exports
    """
    
    def __init__(self, db):
        self.db = db
        self._sequence_cache: Dict[str, int] = {}
    
    async def log(
        self,
        tenant_id: str,
        action: str,
        category: str = AuditCategory.DATA_ACCESS,
        severity: str = AuditSeverity.INFO,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        session_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        resource_name: Optional[str] = None,
        before_state: Optional[Dict] = None,
        after_state: Optional[Dict] = None,
        ip_address: str = "unknown",
        user_agent: str = "unknown",
        request_id: Optional[str] = None,
        metadata: Optional[Dict] = None,
        tags: Optional[List[str]] = None,
        compliance_flags: Optional[List[str]] = None
    ) -> str:
        """
        Create an immutable audit log entry.
        Returns the entry ID.
        """
        # Get next sequence number
        sequence = await self._get_next_sequence(tenant_id)
        
        # Get previous entry hash for chain linking
        previous_hash = await self._get_previous_hash(tenant_id)
        
        # Compute diff if we have before/after
        diff = None
        if before_state and after_state:
            diff = self._compute_diff(before_state, after_state)
        
        # Create entry
        entry = AuditEntry(
            sequence=sequence,
            previous_hash=previous_hash,
            tenant_id=tenant_id,
            user_id=user_id,
            user_email=user_email,
            session_id=session_id,
            action=action,
            category=category,
            severity=severity,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_name=resource_name,
            before_state=before_state,
            after_state=after_state,
            diff=diff,
            ip_address=ip_address,
            user_agent=user_agent[:500] if user_agent else "unknown",
            request_id=request_id,
            metadata=metadata or {},
            tags=tags or [],
            compliance_flags=compliance_flags or []
        )
        
        # Compute entry hash (for integrity)
        entry_dict = entry.model_dump()
        entry_dict["entry_hash"] = self._compute_entry_hash(entry_dict)
        
        # Store (append-only)
        await self.db.immutable_audit_log.insert_one(entry_dict)
        
        logger.debug(f"Audit log created: {entry.action} [{entry.id}]")
        return entry.id
    
    async def _get_next_sequence(self, tenant_id: str) -> int:
        """Get next sequence number for tenant"""
        # Find max sequence
        result = await self.db.immutable_audit_log.find_one(
            {"tenant_id": tenant_id},
            {"sequence": 1},
            sort=[("sequence", -1)]
        )
        
        next_seq = (result.get("sequence", 0) if result else 0) + 1
        return next_seq
    
    async def _get_previous_hash(self, tenant_id: str) -> Optional[str]:
        """Get hash of previous entry for chain linking"""
        result = await self.db.immutable_audit_log.find_one(
            {"tenant_id": tenant_id},
            {"entry_hash": 1},
            sort=[("sequence", -1)]
        )
        return result.get("entry_hash") if result else None
    
    def _compute_entry_hash(self, entry: Dict) -> str:
        """
        Compute SHA-256 hash of entry for integrity.
        Includes previous_hash for chain linking.
        """
        # Create deterministic JSON string
        hash_input = {
            "id": entry["id"],
            "sequence": entry["sequence"],
            "previous_hash": entry.get("previous_hash"),
            "tenant_id": entry["tenant_id"],
            "action": entry["action"],
            "timestamp": entry["timestamp"],
            "user_id": entry.get("user_id"),
            "resource_id": entry.get("resource_id")
        }
        
        data = json.dumps(hash_input, sort_keys=True)
        return hashlib.sha256(data.encode()).hexdigest()
    
    def _compute_diff(self, before: Dict, after: Dict) -> Dict:
        """Compute difference between before and after states"""
        diff = {
            "added": {},
            "removed": {},
            "changed": {}
        }
        
        all_keys = set(before.keys()) | set(after.keys())
        
        for key in all_keys:
            before_val = before.get(key)
            after_val = after.get(key)
            
            if key not in before:
                diff["added"][key] = after_val
            elif key not in after:
                diff["removed"][key] = before_val
            elif before_val != after_val:
                diff["changed"][key] = {
                    "from": before_val,
                    "to": after_val
                }
        
        return diff
    
    async def verify_integrity(self, tenant_id: str, limit: int = 1000) -> Dict:
        """
        Verify audit log integrity by checking hash chain.
        Returns verification report.
        """
        entries = await self.db.immutable_audit_log.find(
            {"tenant_id": tenant_id},
            {"_id": 0}
        ).sort("sequence", 1).limit(limit).to_list(limit)
        
        report = {
            "entries_checked": len(entries),
            "valid": True,
            "errors": [],
            "first_sequence": entries[0]["sequence"] if entries else None,
            "last_sequence": entries[-1]["sequence"] if entries else None,
            "verified_at": datetime.now(timezone.utc).isoformat()
        }
        
        previous_hash = None
        for i, entry in enumerate(entries):
            # Verify chain linking
            if entry.get("previous_hash") != previous_hash:
                report["valid"] = False
                report["errors"].append({
                    "sequence": entry["sequence"],
                    "error": "Chain link broken",
                    "expected_previous": previous_hash,
                    "actual_previous": entry.get("previous_hash")
                })
            
            # Verify entry hash
            expected_hash = self._compute_entry_hash(entry)
            if entry.get("entry_hash") != expected_hash:
                report["valid"] = False
                report["errors"].append({
                    "sequence": entry["sequence"],
                    "error": "Hash mismatch (possible tampering)",
                    "expected": expected_hash,
                    "actual": entry.get("entry_hash")
                })
            
            previous_hash = entry.get("entry_hash")
        
        return report
    
    async def query(
        self,
        tenant_id: str,
        action: Optional[str] = None,
        category: Optional[str] = None,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        severity: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict:
        """
        Query audit logs with filters.
        Returns paginated results.
        """
        query = {"tenant_id": tenant_id}
        
        if action:
            query["action"] = {"$regex": action, "$options": "i"}
        if category:
            query["category"] = category
        if user_id:
            query["user_id"] = user_id
        if resource_type:
            query["resource_type"] = resource_type
        if resource_id:
            query["resource_id"] = resource_id
        if severity:
            query["severity"] = severity
        if tags:
            query["tags"] = {"$in": tags}
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        if end_date:
            query.setdefault("timestamp", {})["$lte"] = end_date
        
        # Get total count
        total = await self.db.immutable_audit_log.count_documents(query)
        
        # Get paginated results
        entries = await self.db.immutable_audit_log.find(
            query, {"_id": 0}
        ).sort("sequence", -1).skip(offset).limit(limit).to_list(limit)
        
        return {
            "entries": entries,
            "total": total,
            "limit": limit,
            "offset": offset,
            "has_more": (offset + len(entries)) < total
        }
    
    async def export_for_compliance(
        self,
        tenant_id: str,
        start_date: str,
        end_date: str,
        format: str = "json"
    ) -> Dict:
        """
        Export audit logs for compliance audit.
        Includes integrity verification.
        """
        # Query all entries in range
        entries = await self.db.immutable_audit_log.find({
            "tenant_id": tenant_id,
            "timestamp": {"$gte": start_date, "$lte": end_date}
        }, {"_id": 0}).sort("sequence", 1).to_list(100000)
        
        # Verify integrity
        integrity = await self.verify_integrity(tenant_id, len(entries))
        
        export = {
            "export_id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "export_date": datetime.now(timezone.utc).isoformat(),
            "date_range": {
                "start": start_date,
                "end": end_date
            },
            "entry_count": len(entries),
            "integrity_verified": integrity["valid"],
            "integrity_report": integrity,
            "entries": entries
        }
        
        # Compute export hash for verification
        export_data = json.dumps({
            "export_id": export["export_id"],
            "tenant_id": tenant_id,
            "entry_count": len(entries),
            "first_entry_hash": entries[0].get("entry_hash") if entries else None,
            "last_entry_hash": entries[-1].get("entry_hash") if entries else None
        }, sort_keys=True)
        export["export_hash"] = hashlib.sha256(export_data.encode()).hexdigest()
        
        return export
    
    async def get_activity_summary(
        self,
        tenant_id: str,
        days: int = 30
    ) -> Dict:
        """Get summary of audit activity"""
        from datetime import timedelta
        
        start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        
        # Aggregate by category
        pipeline = [
            {"$match": {"tenant_id": tenant_id, "timestamp": {"$gte": start_date}}},
            {"$group": {
                "_id": "$category",
                "count": {"$sum": 1}
            }}
        ]
        category_counts = await self.db.immutable_audit_log.aggregate(pipeline).to_list(100)
        
        # Aggregate by user
        pipeline = [
            {"$match": {"tenant_id": tenant_id, "timestamp": {"$gte": start_date}}},
            {"$group": {
                "_id": "$user_email",
                "count": {"$sum": 1}
            }},
            {"$sort": {"count": -1}},
            {"$limit": 10}
        ]
        user_activity = await self.db.immutable_audit_log.aggregate(pipeline).to_list(10)
        
        # Total count
        total = await self.db.immutable_audit_log.count_documents({
            "tenant_id": tenant_id,
            "timestamp": {"$gte": start_date}
        })
        
        return {
            "period_days": days,
            "total_entries": total,
            "by_category": {item["_id"]: item["count"] for item in category_counts if item["_id"]},
            "top_users": [
                {"email": item["_id"], "actions": item["count"]} 
                for item in user_activity if item["_id"]
            ]
        }


# ============== AUDIT DECORATOR ==============

def audit_action(
    action: str,
    category: str = AuditCategory.DATA_ACCESS,
    capture_before: bool = False,
    capture_after: bool = True,
    compliance_flags: List[str] = None
):
    """
    Decorator to automatically audit endpoint actions.
    
    Usage:
        @audit_action("user.created", category=AuditCategory.DATA_MODIFICATION)
        async def create_user(...):
            ...
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # This would need access to request context and audit service
            # Implementation depends on FastAPI dependency injection
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# ============== FACTORY ==============

def create_audit_service(db) -> ImmutableAuditService:
    """Create immutable audit service instance"""
    return ImmutableAuditService(db)
