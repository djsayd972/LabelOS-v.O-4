# LabelOS LCX — Certified Export System
# Integrity-sealed export bundles for legal and collecting society compliance
# Tier A: Hash-based verification | Tier B: Signature-sealed (optional)

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import hashlib
import json
import uuid
import zipfile
import io
import os
import logging
import re

logger = logging.getLogger("labelos.certified_export")

# ============== CONSTANTS ==============

LABELOS_VERSION = "3.0.0"
EXPORT_DIR = "/tmp/labelos_exports"

# Ensure export directory exists
os.makedirs(EXPORT_DIR, exist_ok=True)


# ============== ENUMS ==============

class ExportType(str, Enum):
    """Types of certified export bundles"""
    CONTRACT_PACK = "contract_pack"           # Contracts + signatories
    WORK_REGISTRATION = "work_registration"   # Works for SACEM/SABAM
    FINANCE_PACK = "finance_pack"             # Budgets + expenses + revenues
    ARTIST_PORTFOLIO = "artist_portfolio"     # Artist data + discography
    PROJECT_DOSSIER = "project_dossier"       # Full project history
    AUDIT_TRAIL = "audit_trail"               # Immutable audit logs
    FULL_TENANT = "full_tenant"               # Complete tenant export


class RedactionMode(str, Enum):
    """Redaction levels for PII protection"""
    FULL_INTERNAL = "full_internal"           # No redaction (internal use)
    LEGAL_PARTNER = "legal_partner"           # Redact financial details
    COLLECTING_SOCIETY = "collecting_society" # SACEM/SABAM format
    DSP_PARTNER = "dsp_partner"               # DSP delivery format
    PUBLIC_AUDIT = "public_audit"             # Maximum redaction


class ExportStatus(str, Enum):
    """Export job status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


# ============== REDACTION RULES ==============

REDACTION_FIELDS = {
    RedactionMode.FULL_INTERNAL: [],  # No redaction
    RedactionMode.LEGAL_PARTNER: [
        "iban", "bic", "bank_account", "ssn", "tax_id"
    ],
    RedactionMode.COLLECTING_SOCIETY: [
        "email", "phone", "address", "iban", "bic", "bank_account",
        "ssn", "tax_id", "internal_notes"
    ],
    RedactionMode.DSP_PARTNER: [
        "email", "phone", "address", "iban", "bic", "bank_account",
        "ssn", "tax_id", "internal_notes", "contract_value", "royalty_rate"
    ],
    RedactionMode.PUBLIC_AUDIT: [
        "email", "phone", "address", "iban", "bic", "bank_account",
        "ssn", "tax_id", "internal_notes", "contract_value", "royalty_rate",
        "legal_name", "birth_date", "nationality"
    ]
}

# Regex patterns for PII detection
PII_PATTERNS = {
    "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
    "iban": r'\b[A-Z]{2}\d{2}[A-Z0-9]{4,30}\b',
    "phone": r'\b(?:\+\d{1,3}[-.\s]?)?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}\b',
}


# ============== MODELS ==============

class ExportRequest(BaseModel):
    """Request to create a certified export"""
    export_type: ExportType
    mode: RedactionMode = RedactionMode.LEGAL_PARTNER
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    entity_ids: Optional[List[str]] = None  # Specific IDs to include
    include_attachments: bool = False
    include_audit_trail: bool = True
    notes: Optional[str] = None


class ExportJobInfo(BaseModel):
    """Export job status information"""
    export_id: str
    status: str
    export_type: str
    mode: str
    created_at: str
    completed_at: Optional[str] = None
    file_count: int = 0
    total_size_bytes: int = 0
    merkle_root: Optional[str] = None
    download_url: Optional[str] = None
    expires_at: Optional[str] = None
    error: Optional[str] = None


class ManifestFile(BaseModel):
    """File entry in manifest"""
    path: str
    sha256: str
    size_bytes: int
    content_type: str


class ExportManifest(BaseModel):
    """LCX Export Manifest - Source of Truth"""
    export_id: str
    generated_at: str
    labelos_version: str = LABELOS_VERSION
    export_type: str
    mode: str
    tenant_id: str
    tenant_name: str
    scope: Dict[str, Any]
    files: List[ManifestFile]
    merkle_root: str
    integrity_tier: str = "A"  # A = hash-based, B = signature-sealed
    signature: Optional[str] = None  # Tier B only


class VerificationResult(BaseModel):
    """Result of bundle verification"""
    export_id: str
    valid: bool
    merkle_root_match: bool
    files_verified: int
    files_failed: List[str]
    timestamp: str
    details: Optional[str] = None


# ============== MERKLE TREE ==============

class MerkleTree:
    """
    Simple Merkle tree implementation for export integrity.
    Deterministic: sorted file paths, consistent hashing.
    """
    
    @staticmethod
    def compute_file_hash(content: bytes) -> str:
        """Compute SHA-256 hash of file content"""
        return hashlib.sha256(content).hexdigest()
    
    @staticmethod
    def compute_node_hash(left: str, right: str) -> str:
        """Compute hash of two child nodes"""
        combined = f"{left}{right}".encode('utf-8')
        return hashlib.sha256(combined).hexdigest()
    
    @classmethod
    def compute_root(cls, file_hashes: List[tuple]) -> str:
        """
        Compute Merkle root from list of (path, hash) tuples.
        Files are sorted by path for determinism.
        """
        if not file_hashes:
            return hashlib.sha256(b"empty").hexdigest()
        
        # Sort by path for determinism
        sorted_hashes = sorted(file_hashes, key=lambda x: x[0])
        
        # Extract just the hashes
        hashes = [h[1] for h in sorted_hashes]
        
        # Build tree bottom-up
        while len(hashes) > 1:
            next_level = []
            for i in range(0, len(hashes), 2):
                left = hashes[i]
                right = hashes[i + 1] if i + 1 < len(hashes) else left
                next_level.append(cls.compute_node_hash(left, right))
            hashes = next_level
        
        return hashes[0]


# ============== REDACTION SERVICE ==============

class RedactionService:
    """Handles PII redaction based on export mode"""
    
    @staticmethod
    def redact_value(value: Any, field_name: str, mode: RedactionMode) -> Any:
        """Redact a single value if field is in redaction list"""
        if value is None:
            return None
        
        fields_to_redact = REDACTION_FIELDS.get(mode, [])
        
        # Check if field should be redacted
        field_lower = field_name.lower()
        for redact_field in fields_to_redact:
            if redact_field in field_lower:
                if isinstance(value, str):
                    return "[REDACTED]"
                elif isinstance(value, (int, float)):
                    return 0
                else:
                    return "[REDACTED]"
        
        return value
    
    @classmethod
    def redact_dict(cls, data: dict, mode: RedactionMode) -> dict:
        """Recursively redact a dictionary"""
        if mode == RedactionMode.FULL_INTERNAL:
            return data
        
        redacted = {}
        for key, value in data.items():
            if isinstance(value, dict):
                redacted[key] = cls.redact_dict(value, mode)
            elif isinstance(value, list):
                redacted[key] = [
                    cls.redact_dict(item, mode) if isinstance(item, dict) 
                    else cls.redact_value(item, key, mode)
                    for item in value
                ]
            else:
                redacted[key] = cls.redact_value(value, key, mode)
        
        return redacted
    
    @classmethod
    def redact_text(cls, text: str, mode: RedactionMode) -> str:
        """Redact PII from free text"""
        if mode == RedactionMode.FULL_INTERNAL:
            return text
        
        result = text
        for pattern_name, pattern in PII_PATTERNS.items():
            if pattern_name in REDACTION_FIELDS.get(mode, []):
                result = re.sub(pattern, '[REDACTED]', result)
        
        return result


# ============== EXPORT SERVICE ==============

class CertifiedExportService:
    """
    LCX Certified Export Service.
    Generates integrity-sealed export bundles.
    """
    
    def __init__(self, db):
        self.db = db
        self.redaction = RedactionService()
    
    async def create_export_job(
        self,
        tenant_id: str,
        request: ExportRequest,
        user_id: str
    ) -> str:
        """Create a new export job"""
        export_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        
        job = {
            "id": export_id,
            "tenant_id": tenant_id,
            "user_id": user_id,
            "export_type": request.export_type.value,
            "mode": request.mode.value,
            "status": ExportStatus.PENDING.value,
            "date_from": request.date_from,
            "date_to": request.date_to,
            "entity_ids": request.entity_ids,
            "include_attachments": request.include_attachments,
            "include_audit_trail": request.include_audit_trail,
            "notes": request.notes,
            "created_at": now.isoformat(),
            "completed_at": None,
            "file_count": 0,
            "total_size_bytes": 0,
            "merkle_root": None,
            "file_path": None,
            "expires_at": (now + timedelta(days=7)).isoformat(),
            "error": None
        }
        
        await self.db.export_jobs.insert_one(job)
        logger.info(f"Created export job {export_id} for tenant {tenant_id}")
        
        return export_id
    
    async def process_export(self, export_id: str):
        """Process an export job (run as background task)"""
        job = await self.db.export_jobs.find_one({"id": export_id}, {"_id": 0})
        
        if not job:
            logger.error(f"Export job {export_id} not found")
            return
        
        # Update status to processing
        await self.db.export_jobs.update_one(
            {"id": export_id},
            {"$set": {"status": ExportStatus.PROCESSING.value}}
        )
        
        try:
            # Get tenant info
            tenant = await self.db.tenants.find_one(
                {"id": job["tenant_id"]},
                {"_id": 0, "id": 1, "name": 1}
            )
            
            if not tenant:
                raise ValueError("Tenant not found")
            
            # Generate bundle
            bundle_path, manifest = await self._generate_bundle(job, tenant)
            
            # Update job with results
            await self.db.export_jobs.update_one(
                {"id": export_id},
                {"$set": {
                    "status": ExportStatus.COMPLETED.value,
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "file_count": len(manifest.files),
                    "total_size_bytes": sum(f.size_bytes for f in manifest.files),
                    "merkle_root": manifest.merkle_root,
                    "file_path": bundle_path
                }}
            )
            
            logger.info(f"Export job {export_id} completed successfully")
            
        except Exception as e:
            logger.error(f"Export job {export_id} failed: {e}")
            await self.db.export_jobs.update_one(
                {"id": export_id},
                {"$set": {
                    "status": ExportStatus.FAILED.value,
                    "error": str(e)
                }}
            )
    
    async def _generate_bundle(self, job: dict, tenant: dict) -> tuple:
        """Generate the export bundle ZIP file"""
        export_id = job["id"]
        tenant_id = job["tenant_id"]
        export_type = job["export_type"]
        mode = RedactionMode(job["mode"])
        
        # Collect data based on export type
        data = await self._collect_data(job, tenant_id, export_type)
        
        # Apply redaction
        redacted_data = self.redaction.redact_dict(data, mode)
        
        # Build bundle in memory
        bundle_files = []
        
        # 1. Machine-readable files
        bundle_files.extend(self._create_machine_files(redacted_data, export_type))
        
        # 2. Human-readable summary
        bundle_files.append(self._create_summary_html(redacted_data, job, tenant))
        
        # 3. Events/Audit trail
        if job.get("include_audit_trail"):
            events = await self._collect_events(tenant_id, job)
            bundle_files.append(("machine/events.jsonl", self._to_jsonl(events)))
        
        # 4. Proofs
        digests = []
        file_hashes = []
        
        for path, content in bundle_files:
            content_bytes = content.encode('utf-8') if isinstance(content, str) else content
            file_hash = MerkleTree.compute_file_hash(content_bytes)
            digests.append({"path": path, "sha256": file_hash, "size": len(content_bytes)})
            file_hashes.append((path, file_hash))
        
        merkle_root = MerkleTree.compute_root(file_hashes)
        
        # Add proof files
        bundle_files.append(("proofs/digests.json", json.dumps(digests, indent=2)))
        bundle_files.append(("proofs/merkle_root.txt", merkle_root))
        
        # Collect audit chain if available
        audit_chain = await self._collect_audit_chain(tenant_id, job)
        if audit_chain:
            bundle_files.append(("proofs/audit_chain.jsonl", self._to_jsonl(audit_chain)))
        
        # Create manifest
        manifest = ExportManifest(
            export_id=export_id,
            generated_at=datetime.now(timezone.utc).isoformat(),
            export_type=export_type,
            mode=job["mode"],
            tenant_id=tenant_id,
            tenant_name=tenant.get("name", "Unknown"),
            scope={
                "date_from": job.get("date_from"),
                "date_to": job.get("date_to"),
                "entity_ids": job.get("entity_ids"),
                "include_attachments": job.get("include_attachments"),
                "include_audit_trail": job.get("include_audit_trail")
            },
            files=[
                ManifestFile(
                    path=d["path"],
                    sha256=d["sha256"],
                    size_bytes=d["size"],
                    content_type="application/json" if d["path"].endswith(".json") else "text/plain"
                )
                for d in digests
            ],
            merkle_root=merkle_root,
            integrity_tier="A"
        )
        
        bundle_files.insert(0, ("manifest.json", manifest.model_dump_json(indent=2)))
        
        # Add verification HTML
        bundle_files.append(("index.html", self._create_verification_html(manifest)))
        
        # Create ZIP file
        zip_path = os.path.join(EXPORT_DIR, f"lcx_{export_id}.zip")
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for path, content in bundle_files:
                content_bytes = content.encode('utf-8') if isinstance(content, str) else content
                zf.writestr(path, content_bytes)
        
        return zip_path, manifest
    
    async def _collect_data(self, job: dict, tenant_id: str, export_type: str) -> dict:
        """Collect data based on export type"""
        data = {
            "export_type": export_type,
            "tenant_id": tenant_id,
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
        
        date_filter = {}
        if job.get("date_from"):
            date_filter["created_at"] = {"$gte": job["date_from"]}
        if job.get("date_to"):
            date_filter.setdefault("created_at", {})["$lte"] = job["date_to"]
        
        base_filter = {"tenant_id": tenant_id, **date_filter}
        
        if export_type == ExportType.CONTRACT_PACK.value:
            data["contracts"] = await self.db.contracts.find(
                base_filter, {"_id": 0}
            ).to_list(1000)
            data["parties"] = await self.db.contract_parties.find(
                base_filter, {"_id": 0}
            ).to_list(1000)
            
        elif export_type == ExportType.WORK_REGISTRATION.value:
            data["works"] = await self.db.releases.find(
                base_filter, {"_id": 0}
            ).to_list(1000)
            data["artists"] = await self.db.artists.find(
                {"tenant_id": tenant_id}, {"_id": 0}
            ).to_list(1000)
            data["rights_holders"] = await self.db.rights_holders.find(
                base_filter, {"_id": 0}
            ).to_list(1000)
            
        elif export_type == ExportType.FINANCE_PACK.value:
            data["budgets"] = await self.db.budgets.find(
                base_filter, {"_id": 0}
            ).to_list(1000)
            data["expenses"] = await self.db.expenses.find(
                base_filter, {"_id": 0}
            ).to_list(1000)
            data["revenues"] = await self.db.revenues.find(
                base_filter, {"_id": 0}
            ).to_list(1000)
            
        elif export_type == ExportType.ARTIST_PORTFOLIO.value:
            entity_filter = base_filter.copy()
            if job.get("entity_ids"):
                entity_filter["id"] = {"$in": job["entity_ids"]}
            
            data["artists"] = await self.db.artists.find(
                entity_filter, {"_id": 0}
            ).to_list(100)
            
            artist_ids = [a["id"] for a in data["artists"]]
            data["releases"] = await self.db.releases.find(
                {"tenant_id": tenant_id, "artist_id": {"$in": artist_ids}},
                {"_id": 0}
            ).to_list(1000)
            
        elif export_type == ExportType.PROJECT_DOSSIER.value:
            entity_filter = base_filter.copy()
            if job.get("entity_ids"):
                entity_filter["id"] = {"$in": job["entity_ids"]}
            
            data["projects"] = await self.db.projects.find(
                entity_filter, {"_id": 0}
            ).to_list(100)
            
            project_ids = [p["id"] for p in data["projects"]]
            data["tasks"] = await self.db.tasks.find(
                {"tenant_id": tenant_id, "project_id": {"$in": project_ids}},
                {"_id": 0}
            ).to_list(1000)
            data["documents"] = await self.db.documents.find(
                {"tenant_id": tenant_id, "project_id": {"$in": project_ids}},
                {"_id": 0}
            ).to_list(1000)
            
        elif export_type == ExportType.AUDIT_TRAIL.value:
            data["audit_logs"] = await self.db.audit_logs.find(
                base_filter, {"_id": 0}
            ).sort("timestamp", -1).to_list(10000)
            
        elif export_type == ExportType.FULL_TENANT.value:
            # Full tenant export
            collections = ["artists", "projects", "releases", "tasks", 
                          "documents", "contracts", "budgets", "expenses"]
            for coll in collections:
                data[coll] = await self.db[coll].find(
                    base_filter, {"_id": 0}
                ).to_list(10000)
        
        return data
    
    async def _collect_events(self, tenant_id: str, job: dict) -> List[dict]:
        """Collect events for audit trail"""
        filter_query = {"tenant_id": tenant_id}
        
        if job.get("date_from"):
            filter_query["timestamp"] = {"$gte": job["date_from"]}
        if job.get("date_to"):
            filter_query.setdefault("timestamp", {})["$lte"] = job["date_to"]
        
        events = await self.db.events.find(
            filter_query, {"_id": 0}
        ).sort("timestamp", 1).to_list(10000)
        
        return events
    
    async def _collect_audit_chain(self, tenant_id: str, job: dict) -> List[dict]:
        """Collect immutable audit chain"""
        filter_query = {"workspace_id": tenant_id, "immutable": True}
        
        if job.get("date_from"):
            filter_query["timestamp"] = {"$gte": job["date_from"]}
        if job.get("date_to"):
            filter_query.setdefault("timestamp", {})["$lte"] = job["date_to"]
        
        audit_logs = await self.db.audit_logs.find(
            filter_query, {"_id": 0}
        ).sort("timestamp", 1).to_list(10000)
        
        return audit_logs
    
    def _create_machine_files(self, data: dict, export_type: str) -> List[tuple]:
        """Create machine-readable files"""
        files = []
        
        # Main entities JSONL
        entities = []
        for key, value in data.items():
            if isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        item["_entity_type"] = key
                        entities.append(item)
        
        files.append(("machine/entities.jsonl", self._to_jsonl(entities)))
        
        # Mappings JSON
        mappings = {
            "export_type": export_type,
            "entity_types": list(set(e.get("_entity_type") for e in entities if e.get("_entity_type"))),
            "field_descriptions": {
                "id": "Unique identifier",
                "tenant_id": "Workspace identifier",
                "created_at": "Creation timestamp (ISO 8601)",
                "updated_at": "Last update timestamp (ISO 8601)"
            }
        }
        files.append(("machine/mappings.json", json.dumps(mappings, indent=2)))
        
        return files
    
    def _create_summary_html(self, data: dict, job: dict, tenant: dict) -> tuple:
        """Create human-readable summary HTML"""
        export_type = job["export_type"]
        
        # Count entities
        entity_counts = {}
        for key, value in data.items():
            if isinstance(value, list):
                entity_counts[key] = len(value)
        
        html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LCX Export - {export_type}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 800px; margin: 40px auto; padding: 20px; }}
        h1 {{ color: #1a1a2e; }}
        .badge {{ background: #00d4aa; color: #000; padding: 4px 8px; border-radius: 4px; font-size: 12px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ text-align: left; padding: 12px; border-bottom: 1px solid #ddd; }}
        th {{ background: #f5f5f5; }}
        .warning {{ background: #fff3cd; padding: 12px; border-radius: 4px; margin: 20px 0; }}
    </style>
</head>
<body>
    <h1>LabelOS Certified Export <span class="badge">LCX</span></h1>
    
    <h2>Informations générales</h2>
    <table>
        <tr><th>Workspace</th><td>{tenant.get('name', 'N/A')}</td></tr>
        <tr><th>Type d'export</th><td>{export_type}</td></tr>
        <tr><th>Mode</th><td>{job.get('mode', 'N/A')}</td></tr>
        <tr><th>Période</th><td>{job.get('date_from', 'Début')} → {job.get('date_to', 'Fin')}</td></tr>
        <tr><th>Généré le</th><td>{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}</td></tr>
    </table>
    
    <h2>Contenu de l'export</h2>
    <table>
        <tr><th>Type d'entité</th><th>Nombre</th></tr>
        {''.join(f"<tr><td>{k}</td><td>{v}</td></tr>" for k, v in entity_counts.items())}
    </table>
    
    <div class="warning">
        <strong>Note de conformité:</strong> Ce bundle est scellé par intégrité cryptographique (Tier A).
        Toute modification des fichiers invalide le certificat. 
        Vérifiez l'intégrité avec <code>index.html</code>.
    </div>
    
    <h2>Vérification</h2>
    <p>Ouvrez <code>index.html</code> dans un navigateur pour vérifier l'intégrité du bundle hors ligne.</p>
    
    <footer style="margin-top: 40px; color: #666; font-size: 12px;">
        LabelOS v{LABELOS_VERSION} — Export certifié généré automatiquement
    </footer>
</body>
</html>"""
        
        return ("human/summary.html", html)
    
    def _create_verification_html(self, manifest: ExportManifest) -> str:
        """Create offline verification HTML with JavaScript"""
        return f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>LCX Verification - {manifest.export_id}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 900px; margin: 40px auto; padding: 20px; background: #0a0a1a; color: #fff; }}
        h1 {{ color: #00d4aa; }}
        .status {{ padding: 20px; border-radius: 8px; margin: 20px 0; }}
        .status.valid {{ background: rgba(0, 212, 170, 0.2); border: 1px solid #00d4aa; }}
        .status.invalid {{ background: rgba(255, 100, 100, 0.2); border: 1px solid #ff6464; }}
        .status.pending {{ background: rgba(255, 200, 100, 0.2); border: 1px solid #ffc864; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ text-align: left; padding: 10px; border-bottom: 1px solid #333; }}
        th {{ color: #00d4aa; }}
        button {{ background: #00d4aa; color: #000; border: none; padding: 12px 24px; border-radius: 6px; cursor: pointer; font-weight: bold; }}
        button:hover {{ background: #00b894; }}
        .hash {{ font-family: monospace; font-size: 11px; word-break: break-all; }}
        .file-ok {{ color: #00d4aa; }}
        .file-fail {{ color: #ff6464; }}
        #results {{ max-height: 400px; overflow-y: auto; }}
    </style>
</head>
<body>
    <h1>🔐 LCX Bundle Verification</h1>
    
    <div class="status pending" id="status">
        <strong>Status:</strong> En attente de vérification
    </div>
    
    <h2>Informations du bundle</h2>
    <table>
        <tr><th>Export ID</th><td class="hash">{manifest.export_id}</td></tr>
        <tr><th>Généré le</th><td>{manifest.generated_at}</td></tr>
        <tr><th>Type</th><td>{manifest.export_type}</td></tr>
        <tr><th>Merkle Root</th><td class="hash">{manifest.merkle_root}</td></tr>
        <tr><th>Tier</th><td>{manifest.integrity_tier}</td></tr>
        <tr><th>Fichiers</th><td>{len(manifest.files)}</td></tr>
    </table>
    
    <button onclick="verifyBundle()">Vérifier l'intégrité</button>
    
    <h2>Résultats de vérification</h2>
    <div id="results">
        <p style="color: #666;">Cliquez sur "Vérifier l'intégrité" pour commencer.</p>
    </div>
    
    <script>
    const expectedDigests = {json.dumps({f.path: f.sha256 for f in manifest.files})};
    const expectedMerkleRoot = "{manifest.merkle_root}";
    
    async function sha256(data) {{
        const buffer = await crypto.subtle.digest('SHA-256', data);
        return Array.from(new Uint8Array(buffer)).map(b => b.toString(16).padStart(2, '0')).join('');
    }}
    
    async function verifyBundle() {{
        const statusEl = document.getElementById('status');
        const resultsEl = document.getElementById('results');
        
        statusEl.className = 'status pending';
        statusEl.innerHTML = '<strong>Status:</strong> Vérification en cours...';
        resultsEl.innerHTML = '<p>Vérification des fichiers...</p>';
        
        let results = [];
        let allValid = true;
        let fileHashes = [];
        
        for (const [path, expectedHash] of Object.entries(expectedDigests)) {{
            try {{
                const response = await fetch(path);
                if (!response.ok) throw new Error('Fichier non trouvé');
                
                const data = await response.arrayBuffer();
                const actualHash = await sha256(new Uint8Array(data));
                
                const valid = actualHash === expectedHash;
                if (!valid) allValid = false;
                
                fileHashes.push([path, actualHash]);
                results.push({{ path, valid, actualHash, expectedHash }});
            }} catch (e) {{
                allValid = false;
                results.push({{ path, valid: false, error: e.message }});
            }}
        }}
        
        // Verify Merkle root
        fileHashes.sort((a, b) => a[0].localeCompare(b[0]));
        let hashes = fileHashes.map(h => h[1]);
        
        while (hashes.length > 1) {{
            const nextLevel = [];
            for (let i = 0; i < hashes.length; i += 2) {{
                const left = hashes[i];
                const right = i + 1 < hashes.length ? hashes[i + 1] : left;
                const combined = new TextEncoder().encode(left + right);
                nextLevel.push(await sha256(combined));
            }}
            hashes = nextLevel;
        }}
        
        const computedRoot = hashes[0] || '';
        const merkleValid = computedRoot === expectedMerkleRoot;
        if (!merkleValid) allValid = false;
        
        // Update UI
        statusEl.className = allValid ? 'status valid' : 'status invalid';
        statusEl.innerHTML = allValid 
            ? '<strong>✅ VALIDE:</strong> Bundle intègre, aucune modification détectée.'
            : '<strong>❌ INVALIDE:</strong> Le bundle a été modifié ou est corrompu.';
        
        let html = '<table><tr><th>Fichier</th><th>Status</th></tr>';
        for (const r of results) {{
            const icon = r.valid ? '✅' : '❌';
            const cls = r.valid ? 'file-ok' : 'file-fail';
            html += `<tr class="${{cls}}"><td>${{r.path}}</td><td>${{icon}} ${{r.valid ? 'OK' : r.error || 'Hash mismatch'}}</td></tr>`;
        }}
        html += `<tr><td><strong>Merkle Root</strong></td><td>${{merkleValid ? '✅' : '❌'}} ${{merkleValid ? 'OK' : 'Mismatch'}}</td></tr>`;
        html += '</table>';
        
        resultsEl.innerHTML = html;
    }}
    </script>
</body>
</html>"""
    
    def _to_jsonl(self, items: List[dict]) -> str:
        """Convert list to JSONL format"""
        return '\n'.join(json.dumps(item, default=str) for item in items)
    
    async def get_job_status(self, export_id: str, tenant_id: str) -> Optional[ExportJobInfo]:
        """Get export job status"""
        job = await self.db.export_jobs.find_one(
            {"id": export_id, "tenant_id": tenant_id},
            {"_id": 0}
        )
        
        if not job:
            return None
        
        download_url = None
        if job["status"] == ExportStatus.COMPLETED.value:
            download_url = f"/api/exports/{export_id}/download"
        
        return ExportJobInfo(
            export_id=job["id"],
            status=job["status"],
            export_type=job["export_type"],
            mode=job["mode"],
            created_at=job["created_at"],
            completed_at=job.get("completed_at"),
            file_count=job.get("file_count", 0),
            total_size_bytes=job.get("total_size_bytes", 0),
            merkle_root=job.get("merkle_root"),
            download_url=download_url,
            expires_at=job.get("expires_at"),
            error=job.get("error")
        )
    
    async def verify_bundle(self, export_id: str, tenant_id: str) -> VerificationResult:
        """Verify bundle integrity server-side"""
        job = await self.db.export_jobs.find_one(
            {"id": export_id, "tenant_id": tenant_id},
            {"_id": 0}
        )
        
        if not job:
            raise HTTPException(status_code=404, detail="Export not found")
        
        if job["status"] != ExportStatus.COMPLETED.value:
            raise HTTPException(status_code=400, detail="Export not completed")
        
        file_path = job.get("file_path")
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Bundle file not found")
        
        # Verify bundle
        files_verified = 0
        files_failed = []
        file_hashes = []
        
        with zipfile.ZipFile(file_path, 'r') as zf:
            # Read manifest
            manifest_data = json.loads(zf.read("manifest.json"))
            expected_files = {f["path"]: f["sha256"] for f in manifest_data["files"]}
            
            for path, expected_hash in expected_files.items():
                try:
                    content = zf.read(path)
                    actual_hash = MerkleTree.compute_file_hash(content)
                    
                    if actual_hash == expected_hash:
                        files_verified += 1
                        file_hashes.append((path, actual_hash))
                    else:
                        files_failed.append(path)
                except Exception as e:
                    files_failed.append(f"{path}: {e}")
        
        # Verify Merkle root
        computed_root = MerkleTree.compute_root(file_hashes)
        merkle_match = computed_root == manifest_data["merkle_root"]
        
        return VerificationResult(
            export_id=export_id,
            valid=len(files_failed) == 0 and merkle_match,
            merkle_root_match=merkle_match,
            files_verified=files_verified,
            files_failed=files_failed,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
    
    def get_bundle_path(self, export_id: str) -> Optional[str]:
        """Get path to bundle file"""
        path = os.path.join(EXPORT_DIR, f"lcx_{export_id}.zip")
        return path if os.path.exists(path) else None


# ============== ROUTE FACTORY ==============

def create_export_routes(db):
    """Create LCX certified export routes"""
    from auth_enhanced import decode_token
    
    router = APIRouter(prefix="/api/exports", tags=["certified-exports"])
    security = HTTPBearer(auto_error=False)
    
    export_service = CertifiedExportService(db)
    
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    
    async def require_admin(user: dict = Depends(get_current_user)):
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "OPS_MANAGER", "super_admin", "admin"]:
            raise HTTPException(status_code=403, detail="Admin required for exports")
        return user
    
    @router.post("", response_model=ExportJobInfo)
    async def create_export(
        request: ExportRequest,
        background_tasks: BackgroundTasks,
        user: dict = Depends(require_admin)
    ):
        """Create a new certified export job"""
        tenant_id = user.get("tenant_id")
        if not tenant_id or tenant_id == "pending":
            raise HTTPException(status_code=400, detail="No workspace")
        
        export_id = await export_service.create_export_job(
            tenant_id=tenant_id,
            request=request,
            user_id=user["id"]
        )
        
        # Start processing in background
        background_tasks.add_task(export_service.process_export, export_id)
        
        return await export_service.get_job_status(export_id, tenant_id)
    
    @router.get("/{export_id}", response_model=ExportJobInfo)
    async def get_export_status(
        export_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get export job status"""
        tenant_id = user.get("tenant_id")
        
        job = await export_service.get_job_status(export_id, tenant_id)
        if not job:
            raise HTTPException(status_code=404, detail="Export not found")
        
        return job
    
    @router.get("/{export_id}/download")
    async def download_export(
        export_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Download certified export bundle"""
        tenant_id = user.get("tenant_id")
        
        job = await export_service.get_job_status(export_id, tenant_id)
        if not job:
            raise HTTPException(status_code=404, detail="Export not found")
        
        if job.status != ExportStatus.COMPLETED.value:
            raise HTTPException(status_code=400, detail=f"Export status: {job.status}")
        
        file_path = export_service.get_bundle_path(export_id)
        if not file_path:
            raise HTTPException(status_code=404, detail="Bundle file not found")
        
        return FileResponse(
            path=file_path,
            filename=f"lcx_{export_id}.zip",
            media_type="application/zip"
        )
    
    @router.post("/{export_id}/verify", response_model=VerificationResult)
    async def verify_export(
        export_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Verify export bundle integrity"""
        tenant_id = user.get("tenant_id")
        return await export_service.verify_bundle(export_id, tenant_id)
    
    @router.get("")
    async def list_exports(
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """List export jobs for workspace"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            return {"exports": []}
        
        jobs = await db.export_jobs.find(
            {"tenant_id": tenant_id},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return {
            "exports": [
                ExportJobInfo(
                    export_id=j["id"],
                    status=j["status"],
                    export_type=j["export_type"],
                    mode=j["mode"],
                    created_at=j["created_at"],
                    completed_at=j.get("completed_at"),
                    file_count=j.get("file_count", 0),
                    total_size_bytes=j.get("total_size_bytes", 0),
                    merkle_root=j.get("merkle_root"),
                    download_url=f"/api/exports/{j['id']}/download" if j["status"] == "completed" else None,
                    expires_at=j.get("expires_at"),
                    error=j.get("error")
                ).model_dump()
                for j in jobs
            ]
        }
    
    return router, export_service
