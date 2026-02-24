# LabelOS Enterprise - Storage Service
# Cloudflare R2 / Emergent Object Storage Integration
# Buckets: labelos-audio, labelos-images, labelos-documents

import os
import uuid
import logging
import hashlib
import mimetypes
from typing import Optional, Tuple, Dict, Any, List
from datetime import datetime, timezone
from enum import Enum
import requests

logger = logging.getLogger(__name__)

# Configuration
STORAGE_URL = "https://integrations.emergentagent.com/objstore/api/v1/storage"
EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
APP_NAME = "labelos"

# Storage key (initialized once)
_storage_key: Optional[str] = None


# ================== STORAGE TYPES ==================

class StorageBucket(str, Enum):
    AUDIO = "audio"        # labelos-audio: tracks, masters, stems
    IMAGES = "images"      # labelos-images: covers, artworks, photos
    DOCUMENTS = "documents"  # labelos-documents: contracts, legal


# MIME type validation per bucket
ALLOWED_MIME_TYPES = {
    StorageBucket.AUDIO: [
        "audio/mpeg", "audio/mp3", "audio/wav", "audio/x-wav",
        "audio/flac", "audio/aac", "audio/ogg", "audio/m4a"
    ],
    StorageBucket.IMAGES: [
        "image/jpeg", "image/png", "image/gif", "image/webp",
        "image/svg+xml", "image/tiff"
    ],
    StorageBucket.DOCUMENTS: [
        "application/pdf", "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "text/plain", "text/csv"
    ]
}

# Max file sizes per bucket (in bytes)
MAX_FILE_SIZES = {
    StorageBucket.AUDIO: 500 * 1024 * 1024,    # 500 MB
    StorageBucket.IMAGES: 50 * 1024 * 1024,    # 50 MB
    StorageBucket.DOCUMENTS: 100 * 1024 * 1024  # 100 MB
}

# File extension to MIME type mapping
MIME_TYPES = {
    # Audio
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
    "flac": "audio/flac",
    "aac": "audio/aac",
    "ogg": "audio/ogg",
    "m4a": "audio/m4a",
    # Images
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "gif": "image/gif",
    "webp": "image/webp",
    "svg": "image/svg+xml",
    "tiff": "image/tiff",
    "tif": "image/tiff",
    # Documents
    "pdf": "application/pdf",
    "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xls": "application/vnd.ms-excel",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "txt": "text/plain",
    "csv": "text/csv",
}


# ================== STORAGE INITIALIZATION ==================

def init_storage() -> str:
    """Initialize storage and get session key. Call ONCE at startup."""
    global _storage_key
    
    if _storage_key:
        return _storage_key
    
    if not EMERGENT_KEY:
        raise ValueError("EMERGENT_LLM_KEY not configured")
    
    try:
        resp = requests.post(
            f"{STORAGE_URL}/init",
            json={"emergent_key": EMERGENT_KEY},
            timeout=30
        )
        resp.raise_for_status()
        _storage_key = resp.json()["storage_key"]
        logger.info("Storage initialized successfully")
        return _storage_key
    except Exception as e:
        logger.error(f"Storage initialization failed: {e}")
        raise


def get_storage_key() -> str:
    """Get or initialize storage key"""
    global _storage_key
    if not _storage_key:
        return init_storage()
    return _storage_key


# ================== VALIDATION ==================

def validate_file(
    data: bytes,
    filename: str,
    bucket: StorageBucket,
    content_type: Optional[str] = None
) -> Tuple[bool, str, str]:
    """
    Validate file before upload
    
    Returns:
        (is_valid, error_message, detected_content_type)
    """
    # Check file size
    max_size = MAX_FILE_SIZES[bucket]
    if len(data) > max_size:
        return False, f"File too large. Max size: {max_size // (1024*1024)}MB", ""
    
    # Determine content type
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    detected_type = content_type or MIME_TYPES.get(ext, "application/octet-stream")
    
    # Validate MIME type
    allowed_types = ALLOWED_MIME_TYPES[bucket]
    if detected_type not in allowed_types:
        return False, f"Invalid file type: {detected_type}. Allowed: {', '.join(allowed_types)}", detected_type
    
    # Integrity check (basic - ensure not empty)
    if len(data) == 0:
        return False, "File is empty", detected_type
    
    return True, "", detected_type


def compute_file_hash(data: bytes) -> str:
    """Compute SHA-256 hash of file data"""
    return hashlib.sha256(data).hexdigest()


# ================== CORE OPERATIONS ==================

def put_object(path: str, data: bytes, content_type: str) -> Dict:
    """
    Upload file to storage
    
    Args:
        path: Storage path (no leading slash)
        data: File content
        content_type: MIME type
    
    Returns:
        {"path": "...", "size": 123, "etag": "..."}
    """
    key = get_storage_key()
    
    try:
        resp = requests.put(
            f"{STORAGE_URL}/objects/{path}",
            headers={
                "X-Storage-Key": key,
                "Content-Type": content_type
            },
            data=data,
            timeout=120
        )
        resp.raise_for_status()
        result = resp.json()
        logger.info(f"Uploaded file: {path} ({len(data)} bytes)")
        return result
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise


def get_object(path: str) -> Tuple[bytes, str]:
    """
    Download file from storage
    
    Returns:
        (content_bytes, content_type)
    """
    key = get_storage_key()
    
    try:
        resp = requests.get(
            f"{STORAGE_URL}/objects/{path}",
            headers={"X-Storage-Key": key},
            timeout=60
        )
        resp.raise_for_status()
        return resp.content, resp.headers.get("Content-Type", "application/octet-stream")
    except Exception as e:
        logger.error(f"Download failed: {e}")
        raise


# ================== HIGH-LEVEL API ==================

class StorageService:
    """High-level storage service for LabelOS"""
    
    def __init__(self):
        self._initialized = False
    
    def ensure_initialized(self):
        """Ensure storage is initialized"""
        if not self._initialized:
            try:
                init_storage()
                self._initialized = True
            except Exception as e:
                logger.warning(f"Storage not available: {e}")
    
    def generate_path(
        self,
        bucket: StorageBucket,
        user_id: str,
        filename: str
    ) -> str:
        """Generate storage path"""
        ext = filename.split(".")[-1].lower() if "." in filename else "bin"
        unique_id = str(uuid.uuid4())
        return f"{APP_NAME}/{bucket.value}/{user_id}/{unique_id}.{ext}"
    
    async def upload_file(
        self,
        data: bytes,
        filename: str,
        bucket: StorageBucket,
        user_id: str,
        workspace_id: str,
        content_type: Optional[str] = None,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Upload file with validation
        
        Returns file record for database storage
        """
        self.ensure_initialized()
        
        # Validate file
        is_valid, error, detected_type = validate_file(data, filename, bucket, content_type)
        if not is_valid:
            raise ValueError(error)
        
        # Generate path and upload
        path = self.generate_path(bucket, user_id, filename)
        result = put_object(path, data, detected_type)
        
        # Compute hash for integrity
        file_hash = compute_file_hash(data)
        
        # Create file record
        file_record = {
            "id": str(uuid.uuid4()),
            "storage_path": result.get("path", path),
            "bucket": bucket.value,
            "original_filename": filename,
            "content_type": detected_type,
            "size": len(data),
            "hash": file_hash,
            "etag": result.get("etag"),
            "user_id": user_id,
            "workspace_id": workspace_id,
            "metadata": metadata or {},
            "is_deleted": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        return file_record
    
    async def download_file(self, storage_path: str) -> Tuple[bytes, str]:
        """Download file from storage"""
        self.ensure_initialized()
        return get_object(storage_path)
    
    def get_file_url(self, file_record: Dict, base_url: str, token: str) -> str:
        """
        Generate access URL for file (through backend, not direct)
        
        Note: No presigned URLs - all access goes through backend
        """
        return f"{base_url}/api/storage/files/{file_record['id']}/download?auth={token}"


# Singleton instance
storage_service = StorageService()


# ================== FASTAPI ROUTES ==================

def create_storage_router(db):
    """Create FastAPI router for storage endpoints"""
    from fastapi import APIRouter, HTTPException, UploadFile, File, Header, Query, Depends
    from fastapi.responses import Response
    
    router = APIRouter(prefix="/api/storage", tags=["storage"])
    
    @router.post("/upload/{bucket}")
    async def upload_file(
        bucket: str,
        file: UploadFile = File(...),
        user_id: str = None,  # From auth
        workspace_id: str = None,  # From auth
        authorization: str = Header(None)
    ):
        """Upload file to specified bucket"""
        try:
            bucket_enum = StorageBucket(bucket)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid bucket: {bucket}")
        
        # Read file data
        data = await file.read()
        
        try:
            file_record = await storage_service.upload_file(
                data=data,
                filename=file.filename,
                bucket=bucket_enum,
                user_id=user_id or "system",
                workspace_id=workspace_id or "default",
                content_type=file.content_type
            )
            
            # Store in database
            await db.files.insert_one(file_record)
            
            return {
                "id": file_record["id"],
                "path": file_record["storage_path"],
                "size": file_record["size"],
                "content_type": file_record["content_type"]
            }
            
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.error(f"Upload error: {e}")
            raise HTTPException(status_code=500, detail="Upload failed")
    
    @router.get("/files/{file_id}/download")
    async def download_file(
        file_id: str,
        authorization: str = Header(None),
        auth: str = Query(None)  # For img src support
    ):
        """Download file by ID"""
        # Auth check (simplified - add proper auth middleware)
        auth_header = authorization or (f"Bearer {auth}" if auth else None)
        if not auth_header:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        # Get file record
        record = await db.files.find_one({
            "id": file_id,
            "is_deleted": False
        }, {"_id": 0})
        
        if not record:
            raise HTTPException(status_code=404, detail="File not found")
        
        try:
            data, content_type = await storage_service.download_file(record["storage_path"])
            return Response(
                content=data,
                media_type=record.get("content_type", content_type),
                headers={
                    "Content-Disposition": f"inline; filename=\"{record['original_filename']}\""
                }
            )
        except Exception as e:
            logger.error(f"Download error: {e}")
            raise HTTPException(status_code=500, detail="Download failed")
    
    @router.get("/files")
    async def list_files(
        bucket: Optional[str] = None,
        workspace_id: str = None,  # From auth
        limit: int = 50,
        skip: int = 0
    ):
        """List files in workspace"""
        query = {"is_deleted": False}
        if bucket:
            query["bucket"] = bucket
        if workspace_id:
            query["workspace_id"] = workspace_id
        
        files = await db.files.find(query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
        total = await db.files.count_documents(query)
        
        return {
            "files": files,
            "total": total,
            "limit": limit,
            "skip": skip
        }
    
    @router.delete("/files/{file_id}")
    async def delete_file(file_id: str):
        """Soft-delete file"""
        result = await db.files.update_one(
            {"id": file_id, "is_deleted": False},
            {"$set": {
                "is_deleted": True,
                "deleted_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="File not found")
        
        return {"message": "File deleted", "id": file_id}
    
    return router


# ================== HEALTH CHECK ==================

def get_storage_status() -> Dict:
    """Get storage service status"""
    global _storage_key
    return {
        "initialized": _storage_key is not None,
        "buckets": [b.value for b in StorageBucket],
        "max_sizes": {k.value: v // (1024*1024) for k, v in MAX_FILE_SIZES.items()}
    }
