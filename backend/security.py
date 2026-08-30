# Security Module for LabelOS v1
# Phase A: Security Foundation
# A1) Rate limiting, A2) Audit Log, A3) RBAC Matrix, A4) Secure File Handling

from fastapi import APIRouter, HTTPException, Depends, Request, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Callable
from datetime import datetime, timezone
from functools import wraps
import hashlib
import hmac
import secrets
import uuid
import os
from jwt_config import get_jwt_secret
from app_config import is_production_like
from storage import (
    ClamAVScanner,
    LocalPrivateStorage,
    S3PrivateStorage,
    ScanUnavailableError,
    MalwareDetectedError,
)
import json
import mimetypes
import boto3

security_router = APIRouter(prefix="/api/security", tags=["security"])
security = HTTPBearer(auto_error=False)

# ============== A1: RATE LIMITING ==============

# Custom key function that extracts IP or user ID
def get_rate_limit_key(request: Request) -> str:
    """Get rate limit key - prefer user ID if authenticated, else IP"""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            from auth_enhanced import decode_token
            token = auth_header.split(" ")[1]
            payload = decode_token(token)
            return f"user:{payload.get('sub', get_remote_address(request))}"
        except:
            pass
    return f"ip:{get_remote_address(request)}"

# Create limiter instance
limiter = Limiter(key_func=get_rate_limit_key)

# Rate limit configurations per endpoint type
RATE_LIMITS = {
    "auth": "5/minute",      # Login, register
    "invite": "10/minute",   # Send invites
    "upload": "20/minute",   # File uploads
    "download": "60/minute", # File downloads
    "api": "100/minute",     # General API calls
    "search": "30/minute"    # Search operations
}

def get_rate_limit(limit_type: str) -> str:
    """Get rate limit string for endpoint type"""
    return RATE_LIMITS.get(limit_type, RATE_LIMITS["api"])


# ============== A2: AUDIT LOG ==============

class AuditAction:
    """Audit action constants"""
    # Auth actions
    LOGIN = "auth.login"
    LOGOUT = "auth.logout"
    REGISTER = "auth.register"
    PASSWORD_RESET = "auth.password_reset"
    
    # Resource CRUD
    CREATE = "resource.create"
    READ = "resource.read"
    UPDATE = "resource.update"
    DELETE = "resource.delete"
    
    # File operations
    UPLOAD = "file.upload"
    DOWNLOAD = "file.download"
    
    # User management
    INVITE_SENT = "user.invite_sent"
    INVITE_ACCEPTED = "user.invite_accepted"
    ROLE_CHANGED = "user.role_changed"
    
    # Settings
    SETTINGS_CHANGED = "settings.changed"
    
    # Security events
    ACCESS_DENIED = "security.access_denied"
    RATE_LIMITED = "security.rate_limited"


class AuditLogEntry(BaseModel):
    """Audit log entry model"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    workspace_id: str
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    action: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    diff_json: Optional[Dict[str, Any]] = None
    ip_address: str
    user_agent: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Optional[Dict[str, Any]] = None


class AuditLogger:
    """Centralized audit logging service"""
    
    def __init__(self, db):
        self.db = db
        self.collection = db.audit_logs
    
    async def log(
        self,
        workspace_id: str,
        action: str,
        request: Request,
        user_id: Optional[str] = None,
        user_email: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        diff: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """Create an immutable audit log entry"""
        entry = AuditLogEntry(
            workspace_id=workspace_id,
            user_id=user_id,
            user_email=user_email,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            diff_json=diff,
            ip_address=self._get_client_ip(request),
            user_agent=request.headers.get("user-agent", "Unknown")[:500],
            metadata=metadata
        )
        
        await self.collection.insert_one(entry.model_dump())
        return entry.id
    
    async def get_logs(
        self,
        workspace_id: str,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """Query audit logs with filters"""
        query = {"workspace_id": workspace_id}
        
        if action:
            query["action"] = action
        if resource_type:
            query["resource_type"] = resource_type
        if user_id:
            query["user_id"] = user_id
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        if end_date:
            query.setdefault("timestamp", {})["$lte"] = end_date
        
        logs = await self.collection.find(
            query, {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        return logs
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP from request"""
        # Check for forwarded headers (behind proxy)
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "Unknown"


# ============== A3: RBAC PERMISSIONS MATRIX ==============

class Permission:
    """Permission constants"""
    # Base permissions
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    
    # Resource-specific
    MANAGE_USERS = "manage_users"
    MANAGE_BILLING = "manage_billing"
    MANAGE_SETTINGS = "manage_settings"
    MANAGE_WORKSPACE = "manage_workspace"
    
    # File permissions
    UPLOAD_FILES = "upload_files"
    DOWNLOAD_FILES = "download_files"
    DELETE_FILES = "delete_files"
    
    # Advanced permissions
    VIEW_AUDIT_LOGS = "view_audit_logs"
    EXPORT_DATA = "export_data"
    INVITE_USERS = "invite_users"
    
    # Module-specific
    ACCESS_LEGAL_VAULT = "access_legal_vault"
    MANAGE_RELEASES = "manage_releases"
    VIEW_ROYALTIES = "view_royalties"
    MANAGE_SYNC = "manage_sync"
    USE_AI_AGENTS = "use_ai_agents"


class Scope:
    """Resource scope constants"""
    ALL = "all"                 # All resources in workspace
    OWN = "own"                 # Only resources created by user
    TEAM = "team"               # Team resources
    ASSIGNED = "assigned"       # Resources assigned to user
    ADMIN_ONLY = "admin_only"   # Admin-restricted resources


# Centralized RBAC Matrix
RBAC_MATRIX = {
    "super_admin": {
        "level": 1000,
        "permissions": [
            Permission.READ, Permission.WRITE, Permission.DELETE,
            Permission.MANAGE_USERS, Permission.MANAGE_BILLING, Permission.MANAGE_SETTINGS,
            Permission.MANAGE_WORKSPACE, Permission.UPLOAD_FILES, Permission.DOWNLOAD_FILES,
            Permission.DELETE_FILES, Permission.VIEW_AUDIT_LOGS, Permission.EXPORT_DATA,
            Permission.INVITE_USERS, Permission.ACCESS_LEGAL_VAULT, Permission.MANAGE_RELEASES,
            Permission.VIEW_ROYALTIES, Permission.MANAGE_SYNC, Permission.USE_AI_AGENTS
        ],
        "scopes": {
            "artists": Scope.ALL,
            "projects": Scope.ALL,
            "documents": Scope.ALL,
            "releases": Scope.ALL,
            "royalties": Scope.ALL,
            "legal_vault": Scope.ALL
        }
    },
    "admin": {
        "level": 100,
        "permissions": [
            Permission.READ, Permission.WRITE, Permission.DELETE,
            Permission.MANAGE_USERS, Permission.MANAGE_SETTINGS, Permission.MANAGE_WORKSPACE,
            Permission.UPLOAD_FILES, Permission.DOWNLOAD_FILES, Permission.DELETE_FILES,
            Permission.VIEW_AUDIT_LOGS, Permission.EXPORT_DATA, Permission.INVITE_USERS,
            Permission.ACCESS_LEGAL_VAULT, Permission.MANAGE_RELEASES, Permission.VIEW_ROYALTIES,
            Permission.MANAGE_SYNC, Permission.USE_AI_AGENTS
        ],
        "scopes": {
            "artists": Scope.ALL,
            "projects": Scope.ALL,
            "documents": Scope.ALL,
            "releases": Scope.ALL,
            "royalties": Scope.ALL,
            "legal_vault": Scope.ALL
        }
    },
    "manager": {
        "level": 50,
        "permissions": [
            Permission.READ, Permission.WRITE, Permission.DELETE,
            Permission.UPLOAD_FILES, Permission.DOWNLOAD_FILES,
            Permission.INVITE_USERS, Permission.ACCESS_LEGAL_VAULT,
            Permission.MANAGE_RELEASES, Permission.VIEW_ROYALTIES, Permission.MANAGE_SYNC
        ],
        "scopes": {
            "artists": Scope.ALL,
            "projects": Scope.ALL,
            "documents": Scope.ALL,
            "releases": Scope.ALL,
            "royalties": Scope.TEAM,
            "legal_vault": Scope.TEAM  # Cannot access admin_only
        }
    },
    "viewer": {
        "level": 10,
        "permissions": [
            Permission.READ, Permission.DOWNLOAD_FILES
        ],
        "scopes": {
            "artists": Scope.ALL,
            "projects": Scope.ALL,
            "documents": Scope.TEAM,
            "releases": Scope.ALL,
            "royalties": Scope.OWN,
            "legal_vault": Scope.TEAM
        }
    },
    "artist": {
        "level": 5,
        "permissions": [
            Permission.READ, Permission.UPLOAD_FILES, Permission.DOWNLOAD_FILES
        ],
        "scopes": {
            "artists": Scope.OWN,
            "projects": Scope.ASSIGNED,
            "documents": Scope.ASSIGNED,
            "releases": Scope.ASSIGNED,
            "royalties": Scope.OWN,
            "legal_vault": Scope.OWN  # Only artist_self access_level
        }
    }
}


class RBACChecker:
    """Centralized RBAC permission checker"""
    
    def __init__(self, db):
        self.db = db
    
    def has_permission(self, role: str, permission: str) -> bool:
        """Check if role has specific permission"""
        role_config = RBAC_MATRIX.get(role, RBAC_MATRIX["viewer"])
        return permission in role_config["permissions"]
    
    def has_role_level(self, role: str, min_level: int) -> bool:
        """Check if role meets minimum level"""
        role_config = RBAC_MATRIX.get(role, RBAC_MATRIX["viewer"])
        return role_config["level"] >= min_level
    
    def get_scope(self, role: str, resource_type: str) -> str:
        """Get the scope for a role on a resource type"""
        role_config = RBAC_MATRIX.get(role, RBAC_MATRIX["viewer"])
        return role_config["scopes"].get(resource_type, Scope.OWN)
    
    def get_role_config(self, role: str) -> Dict:
        """Get full role configuration"""
        return RBAC_MATRIX.get(role, RBAC_MATRIX["viewer"])
    
    async def check_resource_access(
        self,
        user: Dict,
        resource_type: str,
        resource: Dict,
        required_permission: str
    ) -> bool:
        """Check if user can access specific resource"""
        role = user.get("role", "viewer")
        user_id = user.get("id")
        tenant_id = user.get("tenant_id")
        
        # Check basic permission
        if not self.has_permission(role, required_permission):
            return False
        
        # Check tenant isolation
        if resource.get("workspace_id") != tenant_id and resource.get("tenant_id") != tenant_id:
            return False
        
        # Get scope
        scope = self.get_scope(role, resource_type)
        
        if scope == Scope.ALL:
            return True
        elif scope == Scope.OWN:
            return resource.get("created_by") == user_id or resource.get("owner_id") == user_id
        elif scope == Scope.ASSIGNED:
            assigned_to = resource.get("assigned_to", [])
            if isinstance(assigned_to, str):
                assigned_to = [assigned_to]
            return user_id in assigned_to or resource.get("main_artist_id") == user_id
        elif scope == Scope.TEAM:
            # Team scope - exclude admin_only resources
            access_level = resource.get("access_level", "team")
            return access_level != "admin_only"
        
        return False


# ============== A4: SECURE FILE HANDLING ==============

# Allowed file types and size limits
ALLOWED_MIME_TYPES = {
    # Documents
    "application/pdf": {"ext": [".pdf"], "max_size": 50 * 1024 * 1024},  # 50MB
    "application/msword": {"ext": [".doc"], "max_size": 20 * 1024 * 1024},
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": {"ext": [".docx"], "max_size": 20 * 1024 * 1024},
    "application/vnd.ms-excel": {"ext": [".xls"], "max_size": 20 * 1024 * 1024},
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": {"ext": [".xlsx"], "max_size": 20 * 1024 * 1024},
    
    # Images
    "image/jpeg": {"ext": [".jpg", ".jpeg"], "max_size": 10 * 1024 * 1024},
    "image/png": {"ext": [".png"], "max_size": 10 * 1024 * 1024},
    "image/webp": {"ext": [".webp"], "max_size": 10 * 1024 * 1024},
    
    # Audio
    "audio/mpeg": {"ext": [".mp3"], "max_size": 100 * 1024 * 1024},  # 100MB
    "audio/wav": {"ext": [".wav"], "max_size": 500 * 1024 * 1024},  # 500MB
    "audio/flac": {"ext": [".flac"], "max_size": 500 * 1024 * 1024},
    "audio/aiff": {"ext": [".aiff", ".aif"], "max_size": 500 * 1024 * 1024},
    
    # Video
    "video/mp4": {"ext": [".mp4"], "max_size": 1024 * 1024 * 1024},  # 1GB
    "video/quicktime": {"ext": [".mov"], "max_size": 1024 * 1024 * 1024},
    
    # Archives (for delivery packages)
    "application/zip": {"ext": [".zip"], "max_size": 1024 * 1024 * 1024},
    
    # Data
    "text/csv": {"ext": [".csv"], "max_size": 50 * 1024 * 1024},
    "application/json": {"ext": [".json"], "max_size": 10 * 1024 * 1024}
}

# Default max file size (10MB)
DEFAULT_MAX_SIZE = 10 * 1024 * 1024


class FileValidationResult(BaseModel):
    """File validation result"""
    valid: bool
    filename: str
    mime_type: str
    size: int
    checksum: str
    error: Optional[str] = None


class SecureFileHandler:
    """Secure file upload/download handler"""
    
    def __init__(self, db, storage_path: str = "/app/storage"):
        self.db = db
        self.storage_path = storage_path
        if is_production_like():
            bucket = os.environ.get("STORAGE_BUCKET", "").strip()
            if not bucket:
                raise RuntimeError("STORAGE_BUCKET is required in production")
            self.storage = S3PrivateStorage(bucket=bucket, client=boto3.client("s3"), prefix=os.environ.get("STORAGE_PREFIX", "labelos"))
            self.scanner = ClamAVScanner(os.environ.get("CLAMAV_HOST", ""), int(os.environ.get("CLAMAV_PORT", "3310")))
        else:
            self.storage = LocalPrivateStorage(os.path.join(storage_path, "files"))
            self.scanner = None
            self._ensure_storage_dirs()
    
    def _ensure_storage_dirs(self):
        """Ensure storage directories exist"""
        dirs = ["files", "temp", "quarantine"]
        for d in dirs:
            path = os.path.join(self.storage_path, d)
            os.makedirs(path, exist_ok=True)
    
    async def validate_file(
        self,
        file: UploadFile,
        allowed_categories: Optional[List[str]] = None
    ) -> FileValidationResult:
        """Validate uploaded file"""
        # Read file content
        content = await file.read()
        await file.seek(0)  # Reset for later use
        
        size = len(content)
        filename = file.filename or "unnamed"
        
        # Detect MIME type
        mime_type = file.content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
        
        # Calculate checksum
        checksum = hashlib.sha256(content).hexdigest()
        
        # Validate MIME type
        if mime_type not in ALLOWED_MIME_TYPES:
            return FileValidationResult(
                valid=False,
                filename=filename,
                mime_type=mime_type,
                size=size,
                checksum=checksum,
                error=f"File type '{mime_type}' is not allowed"
            )
        
        # Validate extension
        ext = os.path.splitext(filename)[1].lower()
        allowed_exts = ALLOWED_MIME_TYPES[mime_type]["ext"]
        if ext not in allowed_exts:
            return FileValidationResult(
                valid=False,
                filename=filename,
                mime_type=mime_type,
                size=size,
                checksum=checksum,
                error=f"File extension '{ext}' does not match content type"
            )
        
        # Validate size
        max_size = ALLOWED_MIME_TYPES[mime_type].get("max_size", DEFAULT_MAX_SIZE)
        if size > max_size:
            return FileValidationResult(
                valid=False,
                filename=filename,
                mime_type=mime_type,
                size=size,
                checksum=checksum,
                error=f"File size ({size} bytes) exceeds maximum ({max_size} bytes)"
            )
        
        return FileValidationResult(
            valid=True,
            filename=filename,
            mime_type=mime_type,
            size=size,
            checksum=checksum
        )
    
    async def virus_scan_placeholder(self, file_path: str) -> Dict:
        """
        Placeholder for virus scanning integration.
        In production, integrate with ClamAV or cloud-based scanner.
        """
        # TODO: Integrate real virus scanner
        return {
            "scanned": False,
            "clean": False,
            "scanner": None,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "note": "No malware scanner is configured"
        }
    
    async def save_file(
        self,
        file: UploadFile,
        workspace_id: str,
        category: str = "general"
    ) -> Dict:
        """Save file securely with validation"""
        # Validate
        validation = await self.validate_file(file)
        if not validation.valid:
            raise HTTPException(status_code=400, detail=validation.error)
        content = await file.read()
        if self.scanner:
            try:
                scan_result = await self.scanner.scan(content)
            except MalwareDetectedError:
                raise HTTPException(status_code=422, detail="File rejected by malware scanner")
            except ScanUnavailableError:
                raise HTTPException(status_code=503, detail="Malware scanner unavailable")
        else:
            scan_result = None
        
        # Generate storage key
        file_id = str(uuid.uuid4())
        ext = os.path.splitext(validation.filename)[1]
        storage_key = f"{workspace_id}/{category}/{file_id}{ext}"
        
        storage_key = await self.storage.put(workspace_id, content, ext)
        
        return {
            "file_id": file_id,
            "storage_key": storage_key,
            "filename": validation.filename,
            "mime_type": validation.mime_type,
            "size": validation.size,
            "checksum": validation.checksum,
            "scan_result": {
                "scanned": bool(scan_result),
                "clean": bool(scan_result and scan_result.clean),
                "scanner": scan_result.scanner if scan_result else None,
            }
        }
    
    def generate_signed_url(
        self,
        storage_key: str,
        workspace_id: str,
        user_id: str,
        expires_minutes: int = 60
    ) -> str:
        """Generate a signed URL for file download"""
        expires_at = datetime.now(timezone.utc).timestamp() + (expires_minutes * 60)
        
        # Create signature
        data = f"{storage_key}:{workspace_id}:{user_id}:{expires_at}"
        signature = hmac.new(
            get_jwt_secret().encode(), data.encode(), hashlib.sha256
        ).hexdigest()
        
        # Encode URL-safe
        import base64
        token = base64.urlsafe_b64encode(
            f"{storage_key}|{expires_at}|{signature}".encode()
        ).decode()
        
        return f"/api/files/download/{token}"
    
    def verify_signed_url(self, token: str, workspace_id: str, user_id: str) -> Optional[str]:
        """Verify signed URL and return storage key if valid"""
        try:
            import base64
            decoded = base64.urlsafe_b64decode(token.encode()).decode()
            storage_key, expires_at, signature = decoded.split("|")
            
            # Check expiration
            if float(expires_at) < datetime.now(timezone.utc).timestamp():
                return None
            
            # Verify signature
            data = f"{storage_key}:{workspace_id}:{user_id}:{expires_at}"
            expected_sig = hmac.new(
                get_jwt_secret().encode(), data.encode(), hashlib.sha256
            ).hexdigest()
            
            if not hmac.compare_digest(signature, expected_sig):
                return None
            
            return storage_key
        except:
            return None
    
    async def get_file_stream(self, storage_key: str):
        """Get file as stream for download"""
        tenant_id = storage_key.partition("/")[0]
        if not tenant_id:
            raise HTTPException(status_code=400, detail="Invalid storage key")
        try:
            content = await self.storage.get(tenant_id, storage_key)
        except FileNotFoundError:
            raise HTTPException(status_code=404, detail="File not found")

        def iterfile():
            for offset in range(0, len(content), 8192):
                yield content[offset:offset + 8192]
        
        return iterfile


# ============== FACTORY FUNCTION ==============
def create_security_routes(db):
    """Create security-related API routes"""
    
    audit_logger = AuditLogger(db)
    rbac_checker = RBACChecker(db)
    file_handler = SecureFileHandler(db)
    
    from auth_enhanced import decode_token
    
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
    
    # ============== AUDIT LOG ENDPOINTS ==============
    
    @security_router.get("/audit-logs")
    @limiter.limit(RATE_LIMITS["api"])
    async def get_audit_logs(
        request: Request,
        action: Optional[str] = None,
        resource_type: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
        user: dict = Depends(get_current_user)
    ):
        """Get audit logs for workspace (admin/manager only)"""
        if not rbac_checker.has_permission(user["role"], Permission.VIEW_AUDIT_LOGS):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        logs = await audit_logger.get_logs(
            workspace_id=user["tenant_id"],
            action=action,
            resource_type=resource_type,
            user_id=user_id,
            start_date=start_date,
            end_date=end_date,
            limit=min(limit, 500)
        )
        
        return {"logs": logs, "count": len(logs)}
    
    # ============== PERMISSIONS ENDPOINTS ==============
    
    @security_router.get("/permissions")
    async def get_my_permissions(user: dict = Depends(get_current_user)):
        """Get current user's permissions"""
        role_config = rbac_checker.get_role_config(user["role"])
        return {
            "role": user["role"],
            "level": role_config["level"],
            "permissions": role_config["permissions"],
            "scopes": role_config["scopes"]
        }
    
    @security_router.get("/permissions/matrix")
    async def get_permissions_matrix(user: dict = Depends(get_current_user)):
        """Get full RBAC matrix (admin only)"""
        if not rbac_checker.has_permission(user["role"], Permission.MANAGE_USERS):
            raise HTTPException(status_code=403, detail="Admin access required")
        
        return {"matrix": RBAC_MATRIX}
    
    @security_router.post("/permissions/check")
    async def check_permission(
        permission: str,
        resource_type: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """Check if user has specific permission"""
        has_perm = rbac_checker.has_permission(user["role"], permission)
        scope = rbac_checker.get_scope(user["role"], resource_type) if resource_type else None
        
        return {
            "permission": permission,
            "allowed": has_perm,
            "scope": scope
        }
    
    # ============== FILE HANDLING ENDPOINTS ==============
    
    @security_router.post("/files/validate")
    @limiter.limit(RATE_LIMITS["upload"])
    async def validate_file_upload(
        request: Request,
        file: UploadFile = File(...),
        user: dict = Depends(get_current_user)
    ):
        """Validate file before upload"""
        if not rbac_checker.has_permission(user["role"], Permission.UPLOAD_FILES):
            raise HTTPException(status_code=403, detail="Upload permission denied")
        
        result = await file_handler.validate_file(file)
        return result.model_dump()
    
    @security_router.get("/files/allowed-types")
    async def get_allowed_file_types():
        """Get list of allowed file types"""
        return {
            "allowed_types": [
                {
                    "mime": mime,
                    "extensions": config["ext"],
                    "max_size_bytes": config["max_size"],
                    "max_size_mb": config["max_size"] / (1024 * 1024)
                }
                for mime, config in ALLOWED_MIME_TYPES.items()
            ]
        }
    
    return security_router, audit_logger, rbac_checker, file_handler
