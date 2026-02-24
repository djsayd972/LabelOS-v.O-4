# DSP Ops Module for LabelOS v1
# Phase C: DSP Advanced - Releases, Tracks, QC, Export Workflow (JTV Connector v1)
# Strict workspace isolation, RBAC enforcement, audit logging
# Enhanced with: ISRC auto-generation, Audio validation, DDEX ERN 4.3

from fastapi import APIRouter, HTTPException, Depends, Request, UploadFile, File, Form, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse, FileResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, date
from enum import Enum
import uuid
import os
import json
import zipfile
import tempfile
import shutil
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom import minidom

# Import enhanced services
try:
    from services.isrc_generator import create_isrc_generator
    from services.audio_validator import validate_audio, get_audio_specs
    from services.ddex_generator import create_ddex_generator
    ENHANCED_SERVICES = True
except ImportError:
    ENHANCED_SERVICES = False

dsp_ops_router = APIRouter(prefix="/api/dsp-ops", tags=["dsp-ops"])
security = HTTPBearer(auto_error=False)

# ============== ENUMS ==============

class ReleaseType(str, Enum):
    SINGLE = "single"
    EP = "ep"
    ALBUM = "album"

class ReleaseStatus(str, Enum):
    DRAFT = "DRAFT"
    QC_FAIL = "QC_FAIL"
    READY = "READY"
    SENT = "SENT"
    LIVE = "LIVE"

class TrackVersion(str, Enum):
    MAIN = "main"
    CLEAN = "clean"
    INSTRUMENTAL = "instrumental"
    ACAPELLA = "acapella"
    REMIX = "remix"
    OTHER = "other"

class AssetType(str, Enum):
    AUDIO = "AUDIO"
    COVER = "COVER"
    DOC = "DOC"

# ============== MODELS ==============

# Release Models
class ReleaseCreate(BaseModel):
    artist_id: str
    title: str
    type: ReleaseType
    release_date: str  # ISO format YYYY-MM-DD
    upc: Optional[str] = None
    label_copy: Optional[str] = None
    genre: Optional[str] = None
    subgenre: Optional[str] = None
    copyright_line: Optional[str] = None
    production_line: Optional[str] = None

class ReleaseUpdate(BaseModel):
    artist_id: Optional[str] = None
    title: Optional[str] = None
    type: Optional[ReleaseType] = None
    release_date: Optional[str] = None
    upc: Optional[str] = None
    label_copy: Optional[str] = None
    genre: Optional[str] = None
    subgenre: Optional[str] = None
    copyright_line: Optional[str] = None
    production_line: Optional[str] = None

class ReleaseResponse(BaseModel):
    id: str
    workspace_id: str
    artist_id: str
    title: str
    type: str
    release_date: str
    status: str
    upc: Optional[str]
    label_copy: Optional[str]
    genre: Optional[str]
    subgenre: Optional[str]
    copyright_line: Optional[str]
    production_line: Optional[str]
    created_by: str
    created_at: str
    updated_at: str
    track_count: Optional[int] = 0
    qc_score: Optional[int] = None

# Track Models
class TrackCreate(BaseModel):
    title: str
    version: TrackVersion = TrackVersion.MAIN
    isrc: Optional[str] = None
    bpm: Optional[int] = None
    key: Optional[str] = None
    duration: Optional[int] = None  # seconds
    explicit: bool = False
    track_number: Optional[int] = None
    disc_number: int = 1
    composer: Optional[str] = None
    lyricist: Optional[str] = None
    producer: Optional[str] = None

class TrackUpdate(BaseModel):
    title: Optional[str] = None
    version: Optional[TrackVersion] = None
    isrc: Optional[str] = None
    bpm: Optional[int] = None
    key: Optional[str] = None
    duration: Optional[int] = None
    explicit: Optional[bool] = None
    track_number: Optional[int] = None
    disc_number: Optional[int] = None
    composer: Optional[str] = None
    lyricist: Optional[str] = None
    producer: Optional[str] = None

class TrackResponse(BaseModel):
    id: str
    workspace_id: str
    release_id: str
    title: str
    version: str
    isrc: Optional[str]
    bpm: Optional[int]
    key: Optional[str]
    duration: Optional[int]
    explicit: bool
    track_number: Optional[int]
    disc_number: int
    composer: Optional[str]
    lyricist: Optional[str]
    producer: Optional[str]
    created_by: str
    created_at: str
    updated_at: str
    qc_score: Optional[int] = None
    audio_asset_id: Optional[str] = None

# QC Models
class QCResult(BaseModel):
    id: str
    workspace_id: str
    entity_type: str  # release or track
    entity_id: str
    score: int  # 0-100
    missing_fields: List[str]
    warnings: List[str]
    passed: bool  # score >= 85
    last_checked_at: str
    created_at: str

# Asset Models  
class ReleaseAssetResponse(BaseModel):
    id: str
    workspace_id: str
    release_id: str
    asset_type: str
    document_id: str
    filename: str
    checksum: str
    mime: str
    size: int
    created_at: str

# Export Models
class ExportPackageResponse(BaseModel):
    id: str
    release_id: str
    workspace_id: str
    package_type: str  # "jtv_v1"
    filename: str
    download_url: str
    document_id: str
    created_at: str
    contents: Dict[str, Any]

# ============== QC ENGINE ==============

class QCEngine:
    """Quality Control engine for releases and tracks"""
    
    RELEASE_REQUIRED_FIELDS = ["artist_id", "title", "type", "release_date"]
    TRACK_REQUIRED_FIELDS = ["title", "version", "explicit"]
    TRACK_WARNING_FIELDS = ["isrc", "bpm", "key", "duration"]
    
    READY_THRESHOLD = 85
    
    def __init__(self, db):
        self.db = db
    
    async def check_release(self, release: Dict, tracks: List[Dict] = None) -> Dict:
        """Run QC check on a release"""
        score = 100
        missing_fields = []
        warnings = []
        
        # Check required fields
        for field in self.RELEASE_REQUIRED_FIELDS:
            if not release.get(field):
                missing_fields.append(field)
                score -= 15  # Deduct for each missing required field
        
        # Check optional but recommended fields
        if not release.get("upc"):
            warnings.append("Missing UPC - required for distribution")
            score -= 5
        if not release.get("label_copy"):
            warnings.append("Missing label copy")
            score -= 3
        if not release.get("genre"):
            warnings.append("Missing genre classification")
            score -= 3
        if not release.get("copyright_line"):
            warnings.append("Missing copyright line")
            score -= 2
        if not release.get("production_line"):
            warnings.append("Missing production line")
            score -= 2
        
        # Check tracks exist
        if tracks is not None:
            if len(tracks) == 0:
                warnings.append("No tracks attached to release")
                score -= 20
            else:
                # Count tracks with audio
                tracks_with_audio = sum(1 for t in tracks if t.get("audio_asset_id"))
                if tracks_with_audio < len(tracks):
                    warnings.append(f"{len(tracks) - tracks_with_audio} tracks missing audio files")
                    score -= 10
        
        # Ensure score is in valid range
        score = max(0, min(100, score))
        
        qc_result = {
            "id": str(uuid.uuid4()),
            "workspace_id": release["workspace_id"],
            "entity_type": "release",
            "entity_id": release["id"],
            "score": score,
            "missing_fields": missing_fields,
            "warnings": warnings,
            "passed": score >= self.READY_THRESHOLD,
            "last_checked_at": datetime.now(timezone.utc).isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Store QC result
        await self.db.metadata_qc.update_one(
            {"entity_type": "release", "entity_id": release["id"]},
            {"$set": qc_result},
            upsert=True
        )
        
        return qc_result
    
    async def check_track(self, track: Dict) -> Dict:
        """Run QC check on a track"""
        score = 100
        missing_fields = []
        warnings = []
        
        # Check required fields
        for field in self.TRACK_REQUIRED_FIELDS:
            value = track.get(field)
            if value is None or (isinstance(value, str) and not value):
                missing_fields.append(field)
                score -= 20
        
        # Check warning fields (nice to have)
        for field in self.TRACK_WARNING_FIELDS:
            if not track.get(field):
                warnings.append(f"Missing {field}")
                score -= 5
        
        # Check audio file
        if not track.get("audio_asset_id"):
            warnings.append("No audio file attached")
            score -= 15
        
        score = max(0, min(100, score))
        
        qc_result = {
            "id": str(uuid.uuid4()),
            "workspace_id": track["workspace_id"],
            "entity_type": "track",
            "entity_id": track["id"],
            "score": score,
            "missing_fields": missing_fields,
            "warnings": warnings,
            "passed": score >= self.READY_THRESHOLD,
            "last_checked_at": datetime.now(timezone.utc).isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Store QC result
        await self.db.metadata_qc.update_one(
            {"entity_type": "track", "entity_id": track["id"]},
            {"$set": qc_result},
            upsert=True
        )
        
        return qc_result

# ============== JTV CONNECTOR (EXPORT ENGINE) ==============

class JTVConnector:
    """JTV Digital Connector v1 - Export workflow for distribution"""
    
    VERSION = "1.0"
    
    def __init__(self, db, file_handler, audit_logger):
        self.db = db
        self.file_handler = file_handler
        self.audit_logger = audit_logger
    
    def _generate_release_json(self, release: Dict, tracks: List[Dict], artist: Dict) -> Dict:
        """Generate release.json for the package"""
        return {
            "format_version": self.VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "release": {
                "id": release["id"],
                "title": release["title"],
                "type": release["type"],
                "release_date": release["release_date"],
                "upc": release.get("upc"),
                "label": release.get("label_copy"),
                "genre": release.get("genre"),
                "subgenre": release.get("subgenre"),
                "copyright": release.get("copyright_line"),
                "production": release.get("production_line")
            },
            "artist": {
                "id": artist.get("id"),
                "name": artist.get("stage_name"),
                "legal_name": artist.get("legal_name"),
                "country": artist.get("country")
            },
            "tracks": [
                {
                    "id": t["id"],
                    "title": t["title"],
                    "version": t["version"],
                    "isrc": t.get("isrc"),
                    "duration": t.get("duration"),
                    "explicit": t.get("explicit", False),
                    "track_number": t.get("track_number"),
                    "disc_number": t.get("disc_number", 1),
                    "bpm": t.get("bpm"),
                    "key": t.get("key"),
                    "composer": t.get("composer"),
                    "lyricist": t.get("lyricist"),
                    "producer": t.get("producer")
                }
                for t in tracks
            ],
            "track_count": len(tracks)
        }
    
    def _generate_ern_xml(self, release: Dict, tracks: List[Dict], artist: Dict) -> str:
        """Generate DDEX ERN XML stub"""
        # Create root element
        ern = Element("ern:NewReleaseMessage")
        ern.set("xmlns:ern", "http://ddex.net/xml/ern/43")
        ern.set("MessageSchemaVersionId", "ern/43")
        ern.set("LanguageAndScriptCode", "en")
        
        # Message Header
        header = SubElement(ern, "MessageHeader")
        SubElement(header, "MessageId").text = str(uuid.uuid4())
        SubElement(header, "MessageCreatedDateTime").text = datetime.now(timezone.utc).isoformat()
        
        sender = SubElement(header, "MessageSender")
        SubElement(sender, "PartyName").text = "LabelOS"
        
        recipient = SubElement(header, "MessageRecipient")
        SubElement(recipient, "PartyName").text = "JTV Digital"
        
        # Release
        release_elem = SubElement(ern, "Release")
        release_id_elem = SubElement(release_elem, "ReleaseId")
        if release.get("upc"):
            SubElement(release_id_elem, "ICPN").text = release.get("upc")
        SubElement(release_id_elem, "ProprietaryId").text = release["id"]
        
        title_elem = SubElement(release_elem, "ReferenceTitle")
        SubElement(title_elem, "TitleText").text = release["title"]
        
        SubElement(release_elem, "ReleaseType").text = release["type"].upper()
        
        details = SubElement(release_elem, "ReleaseDetailsByTerritory")
        SubElement(details, "TerritoryCode").text = "Worldwide"
        
        release_date_elem = SubElement(details, "OriginalReleaseDate")
        SubElement(release_date_elem, "ApplicableTerritoryCode").text = "Worldwide"
        release_date_elem.text = release["release_date"]
        
        # Artist
        artist_elem = SubElement(release_elem, "DisplayArtist")
        SubElement(artist_elem, "ArtistPartyReference").text = artist.get("id", "")
        name_elem = SubElement(artist_elem, "PartyName")
        SubElement(name_elem, "FullName").text = artist.get("stage_name", "")
        
        # Tracks
        for i, track in enumerate(tracks, 1):
            resource = SubElement(ern, "SoundRecording")
            res_id = SubElement(resource, "ResourceId")
            if track.get("isrc"):
                SubElement(res_id, "ISRC").text = track.get("isrc")
            SubElement(res_id, "ProprietaryId").text = track["id"]
            
            track_title = SubElement(resource, "ReferenceTitle")
            SubElement(track_title, "TitleText").text = track["title"]
            
            if track.get("duration"):
                SubElement(resource, "Duration").text = f"PT{track['duration']}S"
            
            SubElement(resource, "ParentalWarningType").text = "Explicit" if track.get("explicit") else "NotExplicit"
        
        # Pretty print
        rough_string = tostring(ern, encoding='unicode')
        reparsed = minidom.parseString(rough_string)
        return reparsed.toprettyxml(indent="  ")
    
    def _generate_manifest(self, release: Dict, files: List[Dict]) -> Dict:
        """Generate manifest.json listing all files in package"""
        return {
            "format_version": self.VERSION,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "release_id": release["id"],
            "release_title": release["title"],
            "files": files,
            "checksum_algorithm": "sha256"
        }
    
    async def export_package(
        self,
        release: Dict,
        tracks: List[Dict],
        assets: List[Dict],
        artist: Dict,
        user: Dict,
        request: Request
    ) -> Dict:
        """Generate complete JTV export package as ZIP"""
        workspace_id = release["workspace_id"]
        release_id = release["id"]
        
        # Create temp directory for package
        temp_dir = tempfile.mkdtemp()
        package_dir = os.path.join(temp_dir, f"jtv_package_{release_id}")
        os.makedirs(package_dir)
        
        try:
            files_manifest = []
            
            # Generate release.json
            release_json = self._generate_release_json(release, tracks, artist)
            release_json_path = os.path.join(package_dir, "release.json")
            with open(release_json_path, "w") as f:
                json.dump(release_json, f, indent=2)
            
            files_manifest.append({
                "name": "release.json",
                "type": "metadata",
                "size": os.path.getsize(release_json_path)
            })
            
            # Generate ern.xml (DDEX stub)
            ern_xml = self._generate_ern_xml(release, tracks, artist)
            ern_path = os.path.join(package_dir, "ern.xml")
            with open(ern_path, "w") as f:
                f.write(ern_xml)
            
            files_manifest.append({
                "name": "ern.xml",
                "type": "ddex",
                "size": os.path.getsize(ern_path)
            })
            
            # Copy assets
            assets_dir = os.path.join(package_dir, "assets")
            os.makedirs(assets_dir)
            
            for asset in assets:
                try:
                    storage_key = asset.get("storage_key")
                    if storage_key:
                        source_path = os.path.join("/app/storage/files", storage_key)
                        if os.path.exists(source_path):
                            dest_filename = f"{asset['asset_type'].lower()}_{asset['id']}_{asset['filename']}"
                            dest_path = os.path.join(assets_dir, dest_filename)
                            shutil.copy2(source_path, dest_path)
                            
                            files_manifest.append({
                                "name": f"assets/{dest_filename}",
                                "type": asset["asset_type"].lower(),
                                "size": os.path.getsize(dest_path),
                                "checksum": asset.get("checksum")
                            })
                except Exception as e:
                    # Log but continue
                    print(f"Warning: Could not copy asset {asset.get('id')}: {e}")
            
            # Generate manifest.json
            manifest = self._generate_manifest(release, files_manifest)
            manifest_path = os.path.join(package_dir, "manifest.json")
            with open(manifest_path, "w") as f:
                json.dump(manifest, f, indent=2)
            
            # Create ZIP
            zip_filename = f"jtv_export_{release_id}_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.zip"
            zip_path = os.path.join(temp_dir, zip_filename)
            
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(package_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, package_dir)
                        zipf.write(file_path, arcname)
            
            # Calculate ZIP checksum
            import hashlib
            with open(zip_path, 'rb') as f:
                zip_checksum = hashlib.sha256(f.read()).hexdigest()
            
            zip_size = os.path.getsize(zip_path)
            
            # Store ZIP in Legal Vault
            storage_key = f"{workspace_id}/exports/{release_id}/{zip_filename}"
            storage_dir = os.path.dirname(os.path.join("/app/storage/files", storage_key))
            os.makedirs(storage_dir, exist_ok=True)
            shutil.copy2(zip_path, os.path.join("/app/storage/files", storage_key))
            
            # Create Legal Vault document entry
            doc_id = str(uuid.uuid4())
            now = datetime.now(timezone.utc).isoformat()
            
            vault_doc = {
                "id": doc_id,
                "workspace_id": workspace_id,
                "owner_type": "workspace",
                "owner_id": None,
                "category": "other",
                "filename": zip_filename,
                "storage_key": storage_key,
                "checksum": zip_checksum,
                "mime": "application/zip",
                "size": zip_size,
                "access_level": "management",
                "retention_policy": "permanent",
                "description": f"JTV Export Package for release: {release['title']}",
                "tags": ["export", "jtv", release_id],
                "created_by": user["id"],
                "created_at": now,
                "updated_at": now,
                "deleted": False
            }
            
            await self.db.legal_vault_documents.insert_one(vault_doc)
            
            # Create export record
            export_id = str(uuid.uuid4())
            export_record = {
                "id": export_id,
                "release_id": release_id,
                "workspace_id": workspace_id,
                "package_type": "jtv_v1",
                "filename": zip_filename,
                "document_id": doc_id,
                "storage_key": storage_key,
                "checksum": zip_checksum,
                "size": zip_size,
                "created_by": user["id"],
                "created_at": now,
                "contents": {
                    "files": files_manifest,
                    "track_count": len(tracks),
                    "asset_count": len(assets)
                }
            }
            
            await self.db.release_exports.insert_one(export_record)
            
            # Generate signed download URL
            download_url = self.file_handler.generate_signed_url(
                storage_key=storage_key,
                workspace_id=workspace_id,
                user_id=user["id"],
                expires_minutes=60
            )
            
            return {
                "id": export_id,
                "release_id": release_id,
                "workspace_id": workspace_id,
                "package_type": "jtv_v1",
                "filename": zip_filename,
                "download_url": download_url,
                "document_id": doc_id,
                "created_at": now,
                "contents": export_record["contents"]
            }
            
        finally:
            # Cleanup temp directory
            shutil.rmtree(temp_dir, ignore_errors=True)

# ============== ACCESS CONTROL ==============

class DSPOpsAccessChecker:
    """Access control for DSP Ops module"""
    
    def __init__(self, db, rbac_checker):
        self.db = db
        self.rbac = rbac_checker
    
    def can_view_releases(self, user: Dict) -> bool:
        """All authenticated users can view releases (with scope restrictions)"""
        return True
    
    def can_create_release(self, user: Dict) -> bool:
        """Admin and Manager can create releases"""
        role = user.get("role", "viewer")
        system_role = user.get("system_role", "")
        # Include both legacy roles and system roles
        allowed_roles = ["super_admin", "admin", "manager", "label-admin"]
        allowed_system_roles = ["SYSTEM_ADMIN", "LABEL_ADMIN", "MANAGER"]
        return role in allowed_roles or system_role in allowed_system_roles
    
    def can_edit_release(self, user: Dict, release: Dict) -> bool:
        """Check if user can edit a release"""
        role = user.get("role", "viewer")
        system_role = user.get("system_role", "")
        status = release.get("status", "DRAFT")
        
        # Viewers and Artists cannot edit
        if role in ["viewer", "artist"] and system_role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "MANAGER"]:
            return False
        
        # After SENT, only admin can edit
        if status in [ReleaseStatus.SENT.value, ReleaseStatus.LIVE.value]:
            return role in ["super_admin", "admin", "label-admin"] or system_role in ["SYSTEM_ADMIN", "LABEL_ADMIN"]
        
        return True
    
    def can_delete_release(self, user: Dict, release: Dict) -> bool:
        """Only admin can delete, and not after SENT"""
        role = user.get("role", "viewer")
        system_role = user.get("system_role", "")
        status = release.get("status", "DRAFT")
        
        allowed_roles = ["super_admin", "admin", "label-admin"]
        allowed_system_roles = ["SYSTEM_ADMIN", "LABEL_ADMIN"]
        
        if role not in allowed_roles and system_role not in allowed_system_roles:
            return False
        
        # Cannot delete after SENT
        if status in [ReleaseStatus.SENT.value, ReleaseStatus.LIVE.value]:
            return False
        
        return True
    
    def can_export_release(self, user: Dict, release: Dict) -> bool:
        """All except artists can export READY releases"""
        role = user.get("role", "viewer")
        status = release.get("status", "DRAFT")
        
        if role == "artist":
            return False
        
        # Must be READY or better
        return status in [ReleaseStatus.READY.value, ReleaseStatus.SENT.value, ReleaseStatus.LIVE.value]
    
    def build_query_filter(self, user: Dict, base_filter: Dict = None) -> Dict:
        """Build MongoDB query filter based on user role"""
        role = user.get("role", "viewer")
        tenant_id = user.get("tenant_id")
        
        # Workspace isolation (CRITICAL)
        query = {"workspace_id": tenant_id}
        
        if base_filter:
            query.update(base_filter)
        
        # Artists can only see their own releases
        if role == "artist":
            artist_id = user.get("artist_id")
            if artist_id:
                query["artist_id"] = artist_id
            else:
                # No artist_id linked - show nothing
                query["_impossible"] = True
        
        return query

# ============== ROUTES FACTORY ==============

def create_dsp_ops_routes(db, audit_logger, rbac_checker, file_handler):
    """Create DSP Ops API routes"""
    
    from auth_enhanced import decode_token
    from security import AuditAction, Permission
    
    access_checker = DSPOpsAccessChecker(db, rbac_checker)
    qc_engine = QCEngine(db)
    jtv_connector = JTVConnector(db, file_handler, audit_logger)
    
    # Initialize enhanced services
    isrc_generator = None
    ddex_gen = None
    if ENHANCED_SERVICES:
        isrc_generator = create_isrc_generator(db)
        ddex_gen = create_ddex_generator(sender_name="LabelOS")
    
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
    
    # ============== ISRC GENERATION ==============
    
    @dsp_ops_router.post("/isrc/generate")
    async def generate_isrc(
        request: Request,
        track_id: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """Generate a new ISRC code"""
        if not isrc_generator:
            raise HTTPException(status_code=503, detail="ISRC generator not available")
        
        isrc = await isrc_generator.generate(
            workspace_id=user["tenant_id"],
            track_id=track_id
        )
        
        return {
            "isrc": isrc,
            "formatted": f"{isrc[:2]}_{isrc[3:6]}_{isrc[7:9]}_{isrc[10:]}",
            "track_id": track_id
        }
    
    @dsp_ops_router.get("/isrc/stats")
    async def get_isrc_stats(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get ISRC generation statistics"""
        if not isrc_generator:
            raise HTTPException(status_code=503, detail="ISRC generator not available")
        
        return await isrc_generator.get_stats(user["tenant_id"])
    
    @dsp_ops_router.post("/isrc/validate")
    async def validate_isrc(
        request: Request,
        isrc: str,
        user: dict = Depends(get_current_user)
    ):
        """Validate an ISRC code"""
        if not isrc_generator:
            raise HTTPException(status_code=503, detail="ISRC generator not available")
        
        is_valid, error = await isrc_generator.validate(isrc)
        is_unique = await isrc_generator.is_unique(isrc, user["tenant_id"])
        
        return {
            "isrc": isrc,
            "is_valid": is_valid,
            "is_unique": is_unique,
            "error": error if not is_valid else None
        }
    
    # ============== AUDIO VALIDATION ==============
    
    @dsp_ops_router.post("/audio/validate")
    async def validate_audio_file(
        request: Request,
        file: UploadFile = File(...),
        user: dict = Depends(get_current_user)
    ):
        """Validate audio file for DSP distribution requirements"""
        if not ENHANCED_SERVICES:
            raise HTTPException(status_code=503, detail="Audio validator not available")
        
        # Read file
        file_data = await file.read()
        
        # Validate
        result = validate_audio(file_data, file.filename, strict=True)
        
        return {
            "filename": file.filename,
            "file_size": len(file_data),
            **result.to_dict()
        }
    
    # ============== DDEX EXPORT ==============
    
    @dsp_ops_router.post("/releases/{release_id}/export/ddex")
    async def export_ddex_ern(
        request: Request,
        release_id: str,
        recipient: str = Query("DSP", description="Recipient DSP name"),
        territories: str = Query("Worldwide", description="Comma-separated territory codes"),
        user: dict = Depends(get_current_user)
    ):
        """Export release as complete DDEX ERN 4.3 XML (Spotify/Apple Music compatible)"""
        if not ddex_gen:
            raise HTTPException(status_code=503, detail="DDEX generator not available")
        
        # Get release
        release_query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(release_query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        # Get tracks
        tracks = await db.tracks.find({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0}).sort("track_number", 1).to_list(100)
        
        if not tracks:
            raise HTTPException(status_code=400, detail="Release has no tracks")
        
        # Get artist
        artist = await db.artists.find_one({"id": release.get("artist_id")}, {"_id": 0})
        if not artist:
            artist = {"id": "1", "stage_name": "Unknown Artist", "name": "Unknown"}
        
        # Get label/workspace info
        label = {"id": user["tenant_id"], "name": "LabelOS"}
        
        # Validate data
        validation = ddex_gen.validate_release_data(release, tracks)
        if not validation["is_valid"]:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Release data incomplete for DDEX export",
                    "errors": validation["errors"],
                    "warnings": validation["warnings"]
                }
            )
        
        # Parse territories
        territory_list = [t.strip() for t in territories.split(",")]
        
        # Generate DDEX XML
        ddex_xml = ddex_gen.generate(
            release=release,
            tracks=tracks,
            artist=artist,
            label=label,
            recipient=recipient,
            territories=territory_list
        )
        
        # Return as downloadable XML
        filename = f"DDEX_ERN_{release['title'].replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.xml"
        
        return StreamingResponse(
            iter([ddex_xml]),
            media_type="application/xml",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"'
            }
        )
    
    @dsp_ops_router.get("/releases/{release_id}/ddex/validate")
    async def validate_ddex_data(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Validate release data for DDEX compliance"""
        if not ddex_gen:
            raise HTTPException(status_code=503, detail="DDEX generator not available")
        
        # Get release
        release_query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(release_query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        # Get tracks
        tracks = await db.tracks.find({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0}).to_list(100)
        
        # Validate
        validation = ddex_gen.validate_release_data(release, tracks)
        
        return {
            "release_id": release_id,
            "release_title": release.get("title"),
            **validation
        }
    
    # ============== RELEASES CRUD ==============
    
    @dsp_ops_router.get("/releases", response_model=List[ReleaseResponse])
    async def list_releases(
        request: Request,
        status: Optional[str] = None,
        artist_id: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = Query(50, le=200),
        user: dict = Depends(get_current_user)
    ):
        """List releases with optional filters"""
        base_filter = {}
        if status:
            base_filter["status"] = status
        if artist_id:
            base_filter["artist_id"] = artist_id
        if search:
            base_filter["title"] = {"$regex": search, "$options": "i"}
        
        query = access_checker.build_query_filter(user, base_filter)
        
        releases = await db.releases.find(
            query, {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        # Enrich with track counts and QC scores
        result = []
        for r in releases:
            track_count = await db.tracks.count_documents({
                "workspace_id": r["workspace_id"],
                "release_id": r["id"]
            })
            
            qc = await db.metadata_qc.find_one(
                {"entity_type": "release", "entity_id": r["id"]},
                {"_id": 0}
            )
            
            result.append(ReleaseResponse(
                id=r["id"],
                workspace_id=r["workspace_id"],
                artist_id=r["artist_id"],
                title=r["title"],
                type=r["type"],
                release_date=r["release_date"],
                status=r["status"],
                upc=r.get("upc"),
                label_copy=r.get("label_copy"),
                genre=r.get("genre"),
                subgenre=r.get("subgenre"),
                copyright_line=r.get("copyright_line"),
                production_line=r.get("production_line"),
                created_by=r["created_by"],
                created_at=r["created_at"],
                updated_at=r["updated_at"],
                track_count=track_count,
                qc_score=qc["score"] if qc else None
            ))
        
        return result
    
    @dsp_ops_router.post("/releases", response_model=ReleaseResponse)
    async def create_release(
        request: Request,
        data: ReleaseCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a new release"""
        if not access_checker.can_create_release(user):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        # Verify artist exists in workspace
        artist = await db.artists.find_one({
            "id": data.artist_id,
            "tenant_id": user["tenant_id"]
        })
        if not artist:
            raise HTTPException(status_code=400, detail="Artist not found in workspace")
        
        release_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        release = {
            "id": release_id,
            "workspace_id": user["tenant_id"],
            "artist_id": data.artist_id,
            "title": data.title,
            "type": data.type.value,
            "release_date": data.release_date,
            "status": ReleaseStatus.DRAFT.value,
            "upc": data.upc,
            "label_copy": data.label_copy,
            "genre": data.genre,
            "subgenre": data.subgenre,
            "copyright_line": data.copyright_line,
            "production_line": data.production_line,
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now
        }
        
        await db.releases.insert_one(release)
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.CREATE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="release",
            resource_id=release_id,
            diff=release
        )
        
        return ReleaseResponse(
            id=release_id,
            workspace_id=user["tenant_id"],
            artist_id=data.artist_id,
            title=data.title,
            type=data.type.value,
            release_date=data.release_date,
            status=ReleaseStatus.DRAFT.value,
            upc=data.upc,
            label_copy=data.label_copy,
            genre=data.genre,
            subgenre=data.subgenre,
            copyright_line=data.copyright_line,
            production_line=data.production_line,
            created_by=user["id"],
            created_at=now,
            updated_at=now,
            track_count=0,
            qc_score=None
        )
    
    @dsp_ops_router.get("/releases/{release_id}", response_model=ReleaseResponse)
    async def get_release(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a single release"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        track_count = await db.tracks.count_documents({
            "workspace_id": release["workspace_id"],
            "release_id": release_id
        })
        
        qc = await db.metadata_qc.find_one(
            {"entity_type": "release", "entity_id": release_id},
            {"_id": 0}
        )
        
        return ReleaseResponse(
            id=release["id"],
            workspace_id=release["workspace_id"],
            artist_id=release["artist_id"],
            title=release["title"],
            type=release["type"],
            release_date=release["release_date"],
            status=release["status"],
            upc=release.get("upc"),
            label_copy=release.get("label_copy"),
            genre=release.get("genre"),
            subgenre=release.get("subgenre"),
            copyright_line=release.get("copyright_line"),
            production_line=release.get("production_line"),
            created_by=release["created_by"],
            created_at=release["created_at"],
            updated_at=release["updated_at"],
            track_count=track_count,
            qc_score=qc["score"] if qc else None
        )
    
    @dsp_ops_router.patch("/releases/{release_id}", response_model=ReleaseResponse)
    async def update_release(
        request: Request,
        release_id: str,
        data: ReleaseUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a release"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        if not access_checker.can_edit_release(user, release):
            raise HTTPException(status_code=403, detail="Cannot edit this release")
        
        # Build updates
        updates = {}
        diff = {"before": {}, "after": {}}
        
        update_fields = ["artist_id", "title", "type", "release_date", "upc", 
                        "label_copy", "genre", "subgenre", "copyright_line", "production_line"]
        
        for field in update_fields:
            value = getattr(data, field, None)
            if value is not None:
                if field == "type":
                    value = value.value
                diff["before"][field] = release.get(field)
                diff["after"][field] = value
                updates[field] = value
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        # Reset status to DRAFT if metadata changed
        if release["status"] in [ReleaseStatus.READY.value, ReleaseStatus.QC_FAIL.value]:
            updates["status"] = ReleaseStatus.DRAFT.value
        
        await db.releases.update_one({"id": release_id}, {"$set": updates})
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.UPDATE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="release",
            resource_id=release_id,
            diff=diff
        )
        
        return await get_release(request, release_id, user)
    
    @dsp_ops_router.delete("/releases/{release_id}")
    async def delete_release(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Delete a release"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        if not access_checker.can_delete_release(user, release):
            raise HTTPException(status_code=403, detail="Cannot delete this release")
        
        # Delete tracks first
        await db.tracks.delete_many({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        })
        
        # Delete assets
        await db.release_assets.delete_many({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        })
        
        # Delete QC records
        await db.metadata_qc.delete_many({
            "workspace_id": user["tenant_id"],
            "$or": [
                {"entity_type": "release", "entity_id": release_id},
                {"entity_type": "track", "entity_id": {"$in": []}}  # Will update with track IDs
            ]
        })
        
        # Delete release
        await db.releases.delete_one({"id": release_id})
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.DELETE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="release",
            resource_id=release_id,
            metadata={"title": release["title"]}
        )
        
        return {"message": "Release deleted", "id": release_id}
    
    # ============== TRACKS CRUD ==============
    
    @dsp_ops_router.get("/releases/{release_id}/tracks", response_model=List[TrackResponse])
    async def list_tracks(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """List tracks for a release"""
        # Verify release access
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        tracks = await db.tracks.find(
            {"workspace_id": user["tenant_id"], "release_id": release_id},
            {"_id": 0}
        ).sort("track_number", 1).to_list(100)
        
        result = []
        for t in tracks:
            qc = await db.metadata_qc.find_one(
                {"entity_type": "track", "entity_id": t["id"]},
                {"_id": 0}
            )
            
            result.append(TrackResponse(
                id=t["id"],
                workspace_id=t["workspace_id"],
                release_id=t["release_id"],
                title=t["title"],
                version=t["version"],
                isrc=t.get("isrc"),
                bpm=t.get("bpm"),
                key=t.get("key"),
                duration=t.get("duration"),
                explicit=t.get("explicit", False),
                track_number=t.get("track_number"),
                disc_number=t.get("disc_number", 1),
                composer=t.get("composer"),
                lyricist=t.get("lyricist"),
                producer=t.get("producer"),
                created_by=t["created_by"],
                created_at=t["created_at"],
                updated_at=t["updated_at"],
                qc_score=qc["score"] if qc else None,
                audio_asset_id=t.get("audio_asset_id")
            ))
        
        return result
    
    @dsp_ops_router.post("/releases/{release_id}/tracks", response_model=TrackResponse)
    async def create_track(
        request: Request,
        release_id: str,
        data: TrackCreate,
        user: dict = Depends(get_current_user)
    ):
        """Add a track to a release"""
        # Verify release access and edit permission
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        if not access_checker.can_edit_release(user, release):
            raise HTTPException(status_code=403, detail="Cannot edit this release")
        
        # Auto-assign track number if not provided
        track_number = data.track_number
        if not track_number:
            existing_count = await db.tracks.count_documents({
                "workspace_id": user["tenant_id"],
                "release_id": release_id
            })
            track_number = existing_count + 1
        
        track_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        track = {
            "id": track_id,
            "workspace_id": user["tenant_id"],
            "release_id": release_id,
            "title": data.title,
            "version": data.version.value,
            "isrc": data.isrc,
            "bpm": data.bpm,
            "key": data.key,
            "duration": data.duration,
            "explicit": data.explicit,
            "track_number": track_number,
            "disc_number": data.disc_number,
            "composer": data.composer,
            "lyricist": data.lyricist,
            "producer": data.producer,
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now,
            "audio_asset_id": None
        }
        
        await db.tracks.insert_one(track)
        
        # Reset release status if it was READY
        if release["status"] in [ReleaseStatus.READY.value, ReleaseStatus.QC_FAIL.value]:
            await db.releases.update_one(
                {"id": release_id},
                {"$set": {"status": ReleaseStatus.DRAFT.value, "updated_at": now}}
            )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.CREATE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="track",
            resource_id=track_id,
            diff=track
        )
        
        return TrackResponse(
            id=track_id,
            workspace_id=user["tenant_id"],
            release_id=release_id,
            title=data.title,
            version=data.version.value,
            isrc=data.isrc,
            bpm=data.bpm,
            key=data.key,
            duration=data.duration,
            explicit=data.explicit,
            track_number=track_number,
            disc_number=data.disc_number,
            composer=data.composer,
            lyricist=data.lyricist,
            producer=data.producer,
            created_by=user["id"],
            created_at=now,
            updated_at=now,
            qc_score=None,
            audio_asset_id=None
        )
    
    @dsp_ops_router.patch("/releases/{release_id}/tracks/{track_id}", response_model=TrackResponse)
    async def update_track(
        request: Request,
        release_id: str,
        track_id: str,
        data: TrackUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a track"""
        # Verify release access
        release_query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(release_query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        if not access_checker.can_edit_release(user, release):
            raise HTTPException(status_code=403, detail="Cannot edit this release")
        
        # Get track
        track = await db.tracks.find_one({
            "id": track_id,
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0})
        
        if not track:
            raise HTTPException(status_code=404, detail="Track not found")
        
        # Build updates
        updates = {}
        diff = {"before": {}, "after": {}}
        
        update_fields = ["title", "version", "isrc", "bpm", "key", "duration",
                        "explicit", "track_number", "disc_number", "composer", "lyricist", "producer"]
        
        for field in update_fields:
            value = getattr(data, field, None)
            if value is not None:
                if field == "version":
                    value = value.value
                diff["before"][field] = track.get(field)
                diff["after"][field] = value
                updates[field] = value
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        await db.tracks.update_one({"id": track_id}, {"$set": updates})
        
        # Reset release status if it was READY
        if release["status"] in [ReleaseStatus.READY.value, ReleaseStatus.QC_FAIL.value]:
            await db.releases.update_one(
                {"id": release_id},
                {"$set": {"status": ReleaseStatus.DRAFT.value, "updated_at": updates["updated_at"]}}
            )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.UPDATE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="track",
            resource_id=track_id,
            diff=diff
        )
        
        # Return updated track
        updated_track = await db.tracks.find_one({"id": track_id}, {"_id": 0})
        qc = await db.metadata_qc.find_one({"entity_type": "track", "entity_id": track_id}, {"_id": 0})
        
        return TrackResponse(
            id=updated_track["id"],
            workspace_id=updated_track["workspace_id"],
            release_id=updated_track["release_id"],
            title=updated_track["title"],
            version=updated_track["version"],
            isrc=updated_track.get("isrc"),
            bpm=updated_track.get("bpm"),
            key=updated_track.get("key"),
            duration=updated_track.get("duration"),
            explicit=updated_track.get("explicit", False),
            track_number=updated_track.get("track_number"),
            disc_number=updated_track.get("disc_number", 1),
            composer=updated_track.get("composer"),
            lyricist=updated_track.get("lyricist"),
            producer=updated_track.get("producer"),
            created_by=updated_track["created_by"],
            created_at=updated_track["created_at"],
            updated_at=updated_track["updated_at"],
            qc_score=qc["score"] if qc else None,
            audio_asset_id=updated_track.get("audio_asset_id")
        )
    
    @dsp_ops_router.delete("/releases/{release_id}/tracks/{track_id}")
    async def delete_track(
        request: Request,
        release_id: str,
        track_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Delete a track"""
        # Verify release access
        release_query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(release_query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        if not access_checker.can_edit_release(user, release):
            raise HTTPException(status_code=403, detail="Cannot edit this release")
        
        # Get track
        track = await db.tracks.find_one({
            "id": track_id,
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0})
        
        if not track:
            raise HTTPException(status_code=404, detail="Track not found")
        
        # Delete track
        await db.tracks.delete_one({"id": track_id})
        
        # Delete track QC
        await db.metadata_qc.delete_one({"entity_type": "track", "entity_id": track_id})
        
        # Delete associated assets
        await db.release_assets.delete_many({
            "workspace_id": user["tenant_id"],
            "release_id": release_id,
            "track_id": track_id
        })
        
        # Reset release status
        if release["status"] in [ReleaseStatus.READY.value, ReleaseStatus.QC_FAIL.value]:
            await db.releases.update_one(
                {"id": release_id},
                {"$set": {"status": ReleaseStatus.DRAFT.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.DELETE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="track",
            resource_id=track_id,
            metadata={"title": track["title"]}
        )
        
        return {"message": "Track deleted", "id": track_id}
    
    # ============== QC ENDPOINTS ==============
    
    @dsp_ops_router.post("/releases/{release_id}/qc", response_model=QCResult)
    async def run_release_qc(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Run QC check on a release"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        # Get tracks
        tracks = await db.tracks.find({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0}).to_list(100)
        
        # Run QC
        qc_result = await qc_engine.check_release(release, tracks)
        
        # Update release status based on QC
        new_status = ReleaseStatus.READY.value if qc_result["passed"] else ReleaseStatus.QC_FAIL.value
        
        # Only update if status is DRAFT or QC_FAIL
        if release["status"] in [ReleaseStatus.DRAFT.value, ReleaseStatus.QC_FAIL.value]:
            await db.releases.update_one(
                {"id": release_id},
                {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        return QCResult(**qc_result)
    
    @dsp_ops_router.post("/releases/{release_id}/tracks/{track_id}/qc", response_model=QCResult)
    async def run_track_qc(
        request: Request,
        release_id: str,
        track_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Run QC check on a track"""
        # Verify release access
        release_query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(release_query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        track = await db.tracks.find_one({
            "id": track_id,
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0})
        
        if not track:
            raise HTTPException(status_code=404, detail="Track not found")
        
        qc_result = await qc_engine.check_track(track)
        return QCResult(**qc_result)
    
    @dsp_ops_router.get("/releases/{release_id}/qc", response_model=QCResult)
    async def get_release_qc(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get latest QC result for a release"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        qc = await db.metadata_qc.find_one(
            {"entity_type": "release", "entity_id": release_id},
            {"_id": 0}
        )
        
        if not qc:
            raise HTTPException(status_code=404, detail="No QC result found. Run QC first.")
        
        return QCResult(**qc)
    
    # ============== EXPORT ENDPOINTS ==============
    
    @dsp_ops_router.post("/releases/{release_id}/export/jtv", response_model=ExportPackageResponse)
    async def export_jtv_package(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Export release as JTV Digital package"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        if not access_checker.can_export_release(user, release):
            raise HTTPException(
                status_code=403, 
                detail=f"Cannot export release with status {release['status']}. Must be READY or better."
            )
        
        # Get artist
        artist = await db.artists.find_one({
            "id": release["artist_id"],
            "tenant_id": user["tenant_id"]
        }, {"_id": 0})
        
        if not artist:
            raise HTTPException(status_code=400, detail="Artist not found")
        
        # Get tracks
        tracks = await db.tracks.find({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0}).sort("track_number", 1).to_list(100)
        
        # Get assets
        assets = await db.release_assets.find({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0}).to_list(100)
        
        # Generate package
        export_result = await jtv_connector.export_package(
            release=release,
            tracks=tracks,
            assets=assets,
            artist=artist,
            user=user,
            request=request
        )
        
        # Update release status to SENT
        await db.releases.update_one(
            {"id": release_id},
            {"$set": {"status": ReleaseStatus.SENT.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Audit logs
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action="dsp.export_package",
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="release",
            resource_id=release_id,
            metadata={
                "export_id": export_result["id"],
                "package_type": "jtv_v1",
                "filename": export_result["filename"]
            }
        )
        
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action="dsp.submit_jtv",
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="release",
            resource_id=release_id,
            metadata={
                "status": "SENT",
                "export_id": export_result["id"]
            }
        )
        
        return ExportPackageResponse(**export_result)
    
    @dsp_ops_router.get("/releases/{release_id}/exports")
    async def list_release_exports(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """List all exports for a release"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        exports = await db.release_exports.find({
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }, {"_id": 0}).sort("created_at", -1).to_list(50)
        
        return {"exports": exports, "count": len(exports)}
    
    # ============== ASSETS ENDPOINTS ==============
    
    @dsp_ops_router.post("/releases/{release_id}/assets")
    async def upload_release_asset(
        request: Request,
        release_id: str,
        file: UploadFile = File(...),
        asset_type: str = Form(...),
        track_id: Optional[str] = Form(None),
        user: dict = Depends(get_current_user)
    ):
        """Upload an asset (audio, cover, doc) to a release"""
        # Verify release access
        release_query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(release_query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        if not access_checker.can_edit_release(user, release):
            raise HTTPException(status_code=403, detail="Cannot edit this release")
        
        # Validate asset_type
        try:
            asset_type_enum = AssetType(asset_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid asset_type: {asset_type}")
        
        # If audio for track, verify track exists
        if track_id:
            track = await db.tracks.find_one({
                "id": track_id,
                "workspace_id": user["tenant_id"],
                "release_id": release_id
            })
            if not track:
                raise HTTPException(status_code=404, detail="Track not found")
        
        # Save file
        try:
            file_result = await file_handler.save_file(
                file=file,
                workspace_id=user["tenant_id"],
                category=f"releases/{release_id}/{asset_type.lower()}"
            )
        except HTTPException as e:
            raise e
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
        
        # Create asset record
        asset_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        asset = {
            "id": asset_id,
            "workspace_id": user["tenant_id"],
            "release_id": release_id,
            "track_id": track_id,
            "asset_type": asset_type_enum.value,
            "document_id": None,
            "filename": file_result["filename"],
            "storage_key": file_result["storage_key"],
            "checksum": file_result["checksum"],
            "mime": file_result["mime_type"],
            "size": file_result["size"],
            "created_by": user["id"],
            "created_at": now
        }
        
        await db.release_assets.insert_one(asset)
        
        # If audio, link to track
        if track_id and asset_type_enum == AssetType.AUDIO:
            await db.tracks.update_one(
                {"id": track_id},
                {"$set": {"audio_asset_id": asset_id, "updated_at": now}}
            )
        
        # Reset release status
        if release["status"] in [ReleaseStatus.READY.value, ReleaseStatus.QC_FAIL.value]:
            await db.releases.update_one(
                {"id": release_id},
                {"$set": {"status": ReleaseStatus.DRAFT.value, "updated_at": now}}
            )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.UPLOAD,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="release_asset",
            resource_id=asset_id,
            metadata={
                "release_id": release_id,
                "track_id": track_id,
                "asset_type": asset_type,
                "filename": file_result["filename"]
            }
        )
        
        return ReleaseAssetResponse(
            id=asset_id,
            workspace_id=user["tenant_id"],
            release_id=release_id,
            asset_type=asset_type_enum.value,
            document_id="",
            filename=file_result["filename"],
            checksum=file_result["checksum"],
            mime=file_result["mime_type"],
            size=file_result["size"],
            created_at=now
        )
    
    @dsp_ops_router.get("/releases/{release_id}/assets")
    async def list_release_assets(
        request: Request,
        release_id: str,
        asset_type: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """List assets for a release"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        asset_query = {
            "workspace_id": user["tenant_id"],
            "release_id": release_id
        }
        if asset_type:
            asset_query["asset_type"] = asset_type
        
        assets = await db.release_assets.find(asset_query, {"_id": 0}).to_list(100)
        
        return {"assets": assets, "count": len(assets)}
    
    # ============== STATUS ENDPOINTS ==============
    
    @dsp_ops_router.patch("/releases/{release_id}/status")
    async def update_release_status(
        request: Request,
        release_id: str,
        status: str = Form(...),
        user: dict = Depends(get_current_user)
    ):
        """Update release status with guardrails"""
        query = access_checker.build_query_filter(user, {"id": release_id})
        release = await db.releases.find_one(query, {"_id": 0})
        
        if not release:
            raise HTTPException(status_code=404, detail="Release not found")
        
        # Validate status
        try:
            new_status = ReleaseStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")
        
        current_status = release["status"]
        role = user.get("role", "viewer")
        
        # Status transition rules
        valid_transitions = {
            ReleaseStatus.DRAFT.value: [ReleaseStatus.DRAFT.value],  # Only via QC
            ReleaseStatus.QC_FAIL.value: [ReleaseStatus.DRAFT.value],
            ReleaseStatus.READY.value: [ReleaseStatus.SENT.value],
            ReleaseStatus.SENT.value: [ReleaseStatus.LIVE.value],
            ReleaseStatus.LIVE.value: []  # Terminal
        }
        
        # Special admin override
        if role in ["super_admin", "admin"]:
            # Admin can reset to DRAFT
            if new_status == ReleaseStatus.DRAFT:
                pass
            elif new_status.value not in valid_transitions.get(current_status, []):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid status transition from {current_status} to {new_status.value}"
                )
        else:
            if new_status.value not in valid_transitions.get(current_status, []):
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid status transition from {current_status} to {new_status.value}"
                )
        
        # Update status
        await db.releases.update_one(
            {"id": release_id},
            {"$set": {"status": new_status.value, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.UPDATE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="release",
            resource_id=release_id,
            diff={"before": {"status": current_status}, "after": {"status": new_status.value}}
        )
        
        return {"message": "Status updated", "status": new_status.value}
    
    # ============== STATS ENDPOINT ==============
    
    @dsp_ops_router.get("/stats")
    async def get_dsp_ops_stats(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get DSP Ops statistics"""
        query = access_checker.build_query_filter(user)
        
        # Release counts by status
        pipeline = [
            {"$match": query},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        status_stats = await db.releases.aggregate(pipeline).to_list(10)
        
        # Total counts
        total_releases = await db.releases.count_documents(query)
        total_tracks = await db.tracks.count_documents({"workspace_id": user["tenant_id"]})
        
        # Ready for export
        ready_count = await db.releases.count_documents({**query, "status": ReleaseStatus.READY.value})
        
        # Recent exports
        recent_exports = await db.release_exports.find(
            {"workspace_id": user["tenant_id"]},
            {"_id": 0}
        ).sort("created_at", -1).limit(5).to_list(5)
        
        return {
            "total_releases": total_releases,
            "total_tracks": total_tracks,
            "ready_for_export": ready_count,
            "by_status": {item["_id"]: item["count"] for item in status_stats},
            "recent_exports": recent_exports
        }
    
    return dsp_ops_router
