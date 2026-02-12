# Enterprise Security Module for LabelOS
# Production-ready security layer with audit, RBAC, soft-delete, and recovery

from fastapi import APIRouter, HTTPException, Depends, Request, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr, validator
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import secrets
import hashlib
import re
import json
from passlib.context import CryptContext

security_v2_router = APIRouter(prefix="/api/security", tags=["security-v2"])
admin_v2_router = APIRouter(prefix="/api/admin", tags=["admin-v2"])
security = HTTPBearer(auto_error=False)

# Password hashing with bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ============== ENUMS ==============

class SystemRole(str, Enum):
    SYSTEM_ADMIN = "SYSTEM_ADMIN"
    LABEL_ADMIN = "LABEL_ADMIN"
    OPS_MANAGER = "OPS_MANAGER"
    CREATIVE_USER = "CREATIVE_USER"
    ARTIST_USER = "ARTIST_USER"
    FINANCE_RESTRICT = "FINANCE_RESTRICT"
    PARTNER_VIEW = "PARTNER_VIEW"

class Module(str, Enum):
    PMS_CORE = "PMS_CORE"
    DSP_OPS = "DSP_OPS"
    LEGAL_VAULT = "LEGAL_VAULT"
    TASKS = "TASKS"
    PLANNING = "PLANNING"
    DOCUMENTS = "DOCUMENTS"
    CONTACTS = "CONTACTS"
    FINANCE = "FINANCE"
    ADMIN = "ADMIN"
    AUDIT = "AUDIT"
    TEAM_MATRIX = "TEAM_MATRIX"

class AuditAction(str, Enum):
    # Auth actions
    LOGIN = "LOGIN"
    LOGIN_FAILED = "LOGIN_FAILED"
    LOGOUT = "LOGOUT"
    PASSWORD_RESET_REQUEST = "PASSWORD_RESET_REQUEST"
    PASSWORD_RESET_CONFIRM = "PASSWORD_RESET_CONFIRM"
    PASSWORD_CHANGE = "PASSWORD_CHANGE"
    ACCOUNT_ACTIVATED = "ACCOUNT_ACTIVATED"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    ACCOUNT_UNLOCKED = "ACCOUNT_UNLOCKED"
    
    # User actions
    USER_CREATED = "USER_CREATED"
    USER_UPDATED = "USER_UPDATED"
    USER_DISABLED = "USER_DISABLED"
    USER_ENABLED = "USER_ENABLED"
    USER_DELETED = "USER_DELETED"
    USER_RESTORED = "USER_RESTORED"
    ROLE_CHANGED = "ROLE_CHANGED"
    SESSION_REVOKED = "SESSION_REVOKED"
    
    # Data actions
    DOCUMENT_ACCESSED = "DOCUMENT_ACCESSED"
    DOCUMENT_CREATED = "DOCUMENT_CREATED"
    DOCUMENT_DELETED = "DOCUMENT_DELETED"
    DOCUMENT_RESTORED = "DOCUMENT_RESTORED"
    
    TASK_CREATED = "TASK_CREATED"
    TASK_DELETED = "TASK_DELETED"
    TASK_RESTORED = "TASK_RESTORED"
    
    RELEASE_CREATED = "RELEASE_CREATED"
    RELEASE_EXPORTED = "RELEASE_EXPORTED"
    RELEASE_DELETED = "RELEASE_DELETED"
    RELEASE_RESTORED = "RELEASE_RESTORED"
    
    # Admin actions
    WORKSPACE_EXPORTED = "WORKSPACE_EXPORTED"
    WORKSPACE_IMPORTED = "WORKSPACE_IMPORTED"
    ORG_MATRIX_IMPORTED = "ORG_MATRIX_IMPORTED"
    PERMISSION_CHANGED = "PERMISSION_CHANGED"
    FORCE_PASSWORD_RESET = "FORCE_PASSWORD_RESET"

# ============== ROLE-MODULE ACCESS MATRIX ==============

ROLE_MODULE_ACCESS: Dict[SystemRole, List[Module]] = {
    SystemRole.SYSTEM_ADMIN: [m for m in Module],  # All modules
    SystemRole.LABEL_ADMIN: [
        Module.PMS_CORE, Module.DSP_OPS, Module.TASKS, Module.PLANNING,
        Module.LEGAL_VAULT, Module.CONTACTS, Module.DOCUMENTS, Module.TEAM_MATRIX
    ],
    SystemRole.OPS_MANAGER: [
        Module.PMS_CORE, Module.DSP_OPS, Module.TASKS, Module.PLANNING, Module.CONTACTS
    ],
    SystemRole.CREATIVE_USER: [
        Module.TASKS, Module.PLANNING, Module.DOCUMENTS
    ],
    SystemRole.ARTIST_USER: [
        Module.TASKS, Module.PLANNING
    ],
    SystemRole.FINANCE_RESTRICT: [
        Module.LEGAL_VAULT, Module.DOCUMENTS, Module.FINANCE
    ],
    SystemRole.PARTNER_VIEW: []  # Read-only, limited access
}

# Sensitive modules requiring extra protection
SENSITIVE_MODULES = [Module.LEGAL_VAULT, Module.FINANCE, Module.ADMIN, Module.AUDIT]

# ============== MODELS ==============

class PasswordPolicy:
    MIN_LENGTH = 10
    REQUIRE_UPPERCASE = True
    REQUIRE_LOWERCASE = True
    REQUIRE_DIGIT = True
    REQUIRE_SPECIAL = True
    SPECIAL_CHARS = "!@#$%^&*()_+-=[]{}|;:,.<>?"
    
    @classmethod
    def validate(cls, password: str) -> tuple[bool, List[str]]:
        errors = []
        
        if len(password) < cls.MIN_LENGTH:
            errors.append(f"Password must be at least {cls.MIN_LENGTH} characters")
        
        if cls.REQUIRE_UPPERCASE and not re.search(r'[A-Z]', password):
            errors.append("Password must contain at least one uppercase letter")
        
        if cls.REQUIRE_LOWERCASE and not re.search(r'[a-z]', password):
            errors.append("Password must contain at least one lowercase letter")
        
        if cls.REQUIRE_DIGIT and not re.search(r'\d', password):
            errors.append("Password must contain at least one digit")
        
        if cls.REQUIRE_SPECIAL and not any(c in cls.SPECIAL_CHARS for c in password):
            errors.append(f"Password must contain at least one special character ({cls.SPECIAL_CHARS})")
        
        return len(errors) == 0, errors

class ActivationRequest(BaseModel):
    token: str
    password: str = Field(..., min_length=10)
    password_confirm: str
    
    @validator('password_confirm')
    def passwords_match(cls, v, values):
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    token: str
    password: str = Field(..., min_length=10)
    password_confirm: str
    
    @validator('password_confirm')
    def passwords_match(cls, v, values):
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=10)
    new_password_confirm: str

class UserDisableRequest(BaseModel):
    user_id: str
    reason: Optional[str] = None

class RoleChangeRequest(BaseModel):
    user_id: str
    new_role: SystemRole
    reason: Optional[str] = None

class RestoreRequest(BaseModel):
    entity_type: str  # user, task, document, release, project
    entity_id: str

class AuditLogQuery(BaseModel):
    action: Optional[str] = None
    user_id: Optional[str] = None
    target_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    limit: int = Field(100, le=500)

# ============== SECURITY UTILITIES ==============

def generate_secure_token(length: int = 32) -> str:
    """Generate a cryptographically secure token"""
    return secrets.token_urlsafe(length)

def hash_token(token: str) -> str:
    """Hash a token for secure storage"""
    return hashlib.sha256(token.encode()).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against hash"""
    return pwd_context.verify(plain_password, hashed_password)

def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return pwd_context.hash(password)

# ============== PERMISSION CHECKER ==============

class PermissionChecker:
    """Server-side permission enforcement"""
    
    def __init__(self, db):
        self.db = db
    
    async def get_user_role(self, user: dict) -> SystemRole:
        """Get user's system role"""
        system_role = user.get("system_role")
        legacy_role = user.get("role")
        
        # Map legacy roles to system roles
        if system_role:
            try:
                return SystemRole(system_role)
            except ValueError:
                pass
        
        # Legacy mapping
        legacy_map = {
            "super_admin": SystemRole.SYSTEM_ADMIN,
            "admin": SystemRole.LABEL_ADMIN,
            "manager": SystemRole.OPS_MANAGER,
            "viewer": SystemRole.PARTNER_VIEW,
            "artist": SystemRole.ARTIST_USER
        }
        
        return legacy_map.get(legacy_role, SystemRole.PARTNER_VIEW)
    
    async def can_access_module(self, user: dict, module: Module) -> bool:
        """Check if user can access a module"""
        role = await self.get_user_role(user)
        allowed_modules = ROLE_MODULE_ACCESS.get(role, [])
        return module in allowed_modules
    
    async def is_admin(self, user: dict) -> bool:
        """Check if user is admin"""
        role = await self.get_user_role(user)
        return role in [SystemRole.SYSTEM_ADMIN, SystemRole.LABEL_ADMIN]
    
    async def is_system_admin(self, user: dict) -> bool:
        """Check if user is system admin"""
        role = await self.get_user_role(user)
        return role == SystemRole.SYSTEM_ADMIN
    
    async def can_access_sensitive(self, user: dict, module: Module) -> bool:
        """Check access to sensitive modules"""
        role = await self.get_user_role(user)
        
        if role == SystemRole.SYSTEM_ADMIN:
            return True
        
        if module == Module.FINANCE:
            return role in [SystemRole.FINANCE_RESTRICT, SystemRole.LABEL_ADMIN]
        
        if module == Module.LEGAL_VAULT:
            return role in [SystemRole.FINANCE_RESTRICT, SystemRole.LABEL_ADMIN, SystemRole.SYSTEM_ADMIN]
        
        if module in [Module.ADMIN, Module.AUDIT]:
            return role in [SystemRole.SYSTEM_ADMIN, SystemRole.LABEL_ADMIN]
        
        return False
    
    def require_module(self, module: Module):
        """Decorator to require module access"""
        def decorator(func):
            async def wrapper(*args, user: dict = None, **kwargs):
                if user is None:
                    raise HTTPException(status_code=401, detail="Authentication required")
                
                if not await self.can_access_module(user, module):
                    raise HTTPException(
                        status_code=403, 
                        detail=f"Access denied to module: {module.value}"
                    )
                
                return await func(*args, user=user, **kwargs)
            return wrapper
        return decorator

# ============== AUDIT LOGGER ==============

class EnterpriseAuditLogger:
    """Enterprise-grade audit logging"""
    
    def __init__(self, db):
        self.db = db
    
    async def log(
        self,
        action: AuditAction,
        user_id: str,
        user_email: str,
        workspace_id: str,
        request: Request = None,
        target_type: str = None,
        target_id: str = None,
        target_name: str = None,
        metadata: dict = None,
        severity: str = "INFO"
    ):
        """Log an audit event"""
        log_entry = {
            "id": str(uuid.uuid4()),
            "action": action.value,
            "user_id": user_id,
            "user_email": user_email,
            "workspace_id": workspace_id,
            "target_type": target_type,
            "target_id": target_id,
            "target_name": target_name,
            "metadata": metadata or {},
            "severity": severity,
            "ip_address": request.client.host if request else None,
            "user_agent": request.headers.get("user-agent") if request else None,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.audit_logs_v2.insert_one(log_entry)
        return log_entry
    
    async def query(
        self,
        workspace_id: str,
        action: str = None,
        user_id: str = None,
        target_id: str = None,
        start_date: str = None,
        end_date: str = None,
        limit: int = 100
    ) -> List[dict]:
        """Query audit logs"""
        query = {"workspace_id": workspace_id}
        
        if action:
            query["action"] = action
        if user_id:
            query["user_id"] = user_id
        if target_id:
            query["target_id"] = target_id
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        if end_date:
            if "timestamp" in query:
                query["timestamp"]["$lte"] = end_date
            else:
                query["timestamp"] = {"$lte": end_date}
        
        logs = await self.db.audit_logs_v2.find(
            query, {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        return logs

# ============== SOFT DELETE MANAGER ==============

class SoftDeleteManager:
    """Manages soft delete and recovery for all entities"""
    
    COLLECTIONS = {
        "user": "users",
        "task": "pms_tasks",
        "document": "legal_documents",
        "release": "releases",
        "project": "projects",
        "track": "tracks",
        "alert": "pms_alerts",
        "contact": "external_contacts"
    }
    
    def __init__(self, db, audit_logger: EnterpriseAuditLogger):
        self.db = db
        self.audit = audit_logger
    
    async def soft_delete(
        self,
        entity_type: str,
        entity_id: str,
        workspace_id: str,
        deleted_by: str,
        request: Request = None
    ) -> bool:
        """Soft delete an entity"""
        collection_name = self.COLLECTIONS.get(entity_type)
        if not collection_name:
            raise ValueError(f"Unknown entity type: {entity_type}")
        
        collection = self.db[collection_name]
        
        # Find entity
        entity = await collection.find_one({
            "id": entity_id,
            "workspace_id": workspace_id
        })
        
        if not entity:
            # Try with tenant_id for legacy compatibility
            entity = await collection.find_one({
                "id": entity_id,
                "tenant_id": workspace_id
            })
        
        if not entity:
            return False
        
        # Mark as deleted
        await collection.update_one(
            {"id": entity_id},
            {"$set": {
                "deleted": True,
                "deleted_at": datetime.now(timezone.utc).isoformat(),
                "deleted_by": deleted_by,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Audit log
        action_map = {
            "user": AuditAction.USER_DELETED,
            "task": AuditAction.TASK_DELETED,
            "document": AuditAction.DOCUMENT_DELETED,
            "release": AuditAction.RELEASE_DELETED
        }
        
        if entity_type in action_map:
            user = await self.db.users.find_one({"id": deleted_by}, {"_id": 0})
            await self.audit.log(
                action=action_map[entity_type],
                user_id=deleted_by,
                user_email=user.get("email", "unknown") if user else "unknown",
                workspace_id=workspace_id,
                request=request,
                target_type=entity_type,
                target_id=entity_id,
                target_name=entity.get("name") or entity.get("title") or entity.get("display_name")
            )
        
        return True
    
    async def restore(
        self,
        entity_type: str,
        entity_id: str,
        workspace_id: str,
        restored_by: str,
        request: Request = None
    ) -> bool:
        """Restore a soft-deleted entity"""
        collection_name = self.COLLECTIONS.get(entity_type)
        if not collection_name:
            raise ValueError(f"Unknown entity type: {entity_type}")
        
        collection = self.db[collection_name]
        
        # Find deleted entity
        entity = await collection.find_one({
            "id": entity_id,
            "deleted": True
        })
        
        if not entity:
            return False
        
        # Restore
        await collection.update_one(
            {"id": entity_id},
            {
                "$set": {
                    "deleted": False,
                    "restored_at": datetime.now(timezone.utc).isoformat(),
                    "restored_by": restored_by,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                },
                "$unset": {"deleted_at": "", "deleted_by": ""}
            }
        )
        
        # Audit log
        action_map = {
            "user": AuditAction.USER_RESTORED,
            "task": AuditAction.TASK_RESTORED,
            "document": AuditAction.DOCUMENT_RESTORED,
            "release": AuditAction.RELEASE_RESTORED
        }
        
        if entity_type in action_map:
            user = await self.db.users.find_one({"id": restored_by}, {"_id": 0})
            await self.audit.log(
                action=action_map[entity_type],
                user_id=restored_by,
                user_email=user.get("email", "unknown") if user else "unknown",
                workspace_id=workspace_id,
                request=request,
                target_type=entity_type,
                target_id=entity_id,
                target_name=entity.get("name") or entity.get("title") or entity.get("display_name")
            )
        
        return True
    
    async def list_deleted(
        self,
        entity_type: str,
        workspace_id: str,
        limit: int = 100
    ) -> List[dict]:
        """List soft-deleted entities"""
        collection_name = self.COLLECTIONS.get(entity_type)
        if not collection_name:
            raise ValueError(f"Unknown entity type: {entity_type}")
        
        collection = self.db[collection_name]
        
        entities = await collection.find(
            {"workspace_id": workspace_id, "deleted": True},
            {"_id": 0}
        ).sort("deleted_at", -1).limit(limit).to_list(limit)
        
        # Try with tenant_id for legacy
        if not entities:
            entities = await collection.find(
                {"tenant_id": workspace_id, "deleted": True},
                {"_id": 0}
            ).sort("deleted_at", -1).limit(limit).to_list(limit)
        
        return entities

# ============== SESSION MANAGER ==============

class SessionManager:
    """Manages user sessions with security controls"""
    
    SESSION_DURATION = timedelta(hours=24)
    IDLE_TIMEOUT = timedelta(hours=2)
    MAX_SESSIONS_PER_USER = 5
    
    def __init__(self, db):
        self.db = db
    
    async def create_session(
        self,
        user_id: str,
        workspace_id: str,
        request: Request = None
    ) -> dict:
        """Create a new session"""
        session_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        
        session = {
            "id": session_id,
            "user_id": user_id,
            "workspace_id": workspace_id,
            "ip_address": request.client.host if request else None,
            "user_agent": request.headers.get("user-agent") if request else None,
            "created_at": now.isoformat(),
            "last_activity": now.isoformat(),
            "expires_at": (now + self.SESSION_DURATION).isoformat(),
            "active": True
        }
        
        # Limit sessions per user
        active_sessions = await self.db.sessions.count_documents({
            "user_id": user_id,
            "active": True
        })
        
        if active_sessions >= self.MAX_SESSIONS_PER_USER:
            # Remove oldest session
            oldest = await self.db.sessions.find_one(
                {"user_id": user_id, "active": True},
                sort=[("created_at", 1)]
            )
            if oldest:
                await self.db.sessions.update_one(
                    {"id": oldest["id"]},
                    {"$set": {"active": False, "ended_at": now.isoformat()}}
                )
        
        await self.db.sessions.insert_one(session)
        return session
    
    async def validate_session(self, session_id: str) -> Optional[dict]:
        """Validate and refresh session"""
        session = await self.db.sessions.find_one(
            {"id": session_id, "active": True},
            {"_id": 0}
        )
        
        if not session:
            return None
        
        now = datetime.now(timezone.utc)
        expires_at = datetime.fromisoformat(session["expires_at"].replace("Z", "+00:00"))
        last_activity = datetime.fromisoformat(session["last_activity"].replace("Z", "+00:00"))
        
        # Check expiration
        if now > expires_at:
            await self.invalidate_session(session_id)
            return None
        
        # Check idle timeout
        if now - last_activity > self.IDLE_TIMEOUT:
            await self.invalidate_session(session_id)
            return None
        
        # Refresh activity
        await self.db.sessions.update_one(
            {"id": session_id},
            {"$set": {"last_activity": now.isoformat()}}
        )
        
        return session
    
    async def invalidate_session(self, session_id: str) -> bool:
        """Invalidate a session"""
        result = await self.db.sessions.update_one(
            {"id": session_id},
            {"$set": {
                "active": False,
                "ended_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        return result.modified_count > 0
    
    async def revoke_all_sessions(self, user_id: str, except_session: str = None) -> int:
        """Revoke all sessions for a user"""
        query = {"user_id": user_id, "active": True}
        if except_session:
            query["id"] = {"$ne": except_session}
        
        result = await self.db.sessions.update_many(
            query,
            {"$set": {
                "active": False,
                "ended_at": datetime.now(timezone.utc).isoformat(),
                "revoked": True
            }}
        )
        return result.modified_count
    
    async def get_user_sessions(self, user_id: str) -> List[dict]:
        """Get all active sessions for a user"""
        sessions = await self.db.sessions.find(
            {"user_id": user_id, "active": True},
            {"_id": 0}
        ).sort("created_at", -1).to_list(20)
        return sessions

# ============== LOGIN ATTEMPT TRACKER ==============

class LoginAttemptTracker:
    """Tracks login attempts for brute-force protection"""
    
    MAX_ATTEMPTS = 5
    LOCKOUT_DURATION = timedelta(minutes=30)
    ATTEMPT_WINDOW = timedelta(minutes=15)
    
    def __init__(self, db):
        self.db = db
    
    async def record_attempt(
        self,
        email: str,
        ip_address: str,
        success: bool
    ):
        """Record a login attempt"""
        attempt = {
            "id": str(uuid.uuid4()),
            "email": email.lower(),
            "ip_address": ip_address,
            "success": success,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        await self.db.login_attempts.insert_one(attempt)
    
    async def is_locked(self, email: str, ip_address: str) -> tuple[bool, Optional[datetime]]:
        """Check if account/IP is locked"""
        now = datetime.now(timezone.utc)
        window_start = (now - self.ATTEMPT_WINDOW).isoformat()
        
        # Check by email
        email_attempts = await self.db.login_attempts.count_documents({
            "email": email.lower(),
            "success": False,
            "timestamp": {"$gte": window_start}
        })
        
        # Check by IP
        ip_attempts = await self.db.login_attempts.count_documents({
            "ip_address": ip_address,
            "success": False,
            "timestamp": {"$gte": window_start}
        })
        
        if email_attempts >= self.MAX_ATTEMPTS or ip_attempts >= self.MAX_ATTEMPTS * 2:
            # Get last attempt to calculate unlock time
            last_attempt = await self.db.login_attempts.find_one(
                {"email": email.lower(), "success": False},
                sort=[("timestamp", -1)]
            )
            if last_attempt:
                last_time = datetime.fromisoformat(last_attempt["timestamp"].replace("Z", "+00:00"))
                unlock_time = last_time + self.LOCKOUT_DURATION
                if now < unlock_time:
                    return True, unlock_time
        
        return False, None
    
    async def clear_attempts(self, email: str):
        """Clear failed attempts after successful login"""
        await self.db.login_attempts.delete_many({"email": email.lower()})

# ============== WORKSPACE BACKUP MANAGER ==============

class WorkspaceBackupManager:
    """Handles workspace export and import"""
    
    COLLECTIONS_TO_EXPORT = [
        "users", "artists", "projects", "releases", "tracks",
        "pms_tasks", "pms_alerts", "legal_documents",
        "teams", "user_profiles", "external_contacts",
        "invitations", "partners"
    ]
    
    def __init__(self, db, audit_logger: EnterpriseAuditLogger):
        self.db = db
        self.audit = audit_logger
    
    async def export_workspace(
        self,
        workspace_id: str,
        exported_by: str,
        request: Request = None
    ) -> dict:
        """Export entire workspace as JSON"""
        export_data = {
            "export_id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "exported_by": exported_by,
            "version": "1.0",
            "collections": {}
        }
        
        # Get workspace info
        workspace = await self.db.tenants.find_one(
            {"id": workspace_id},
            {"_id": 0}
        )
        export_data["workspace_info"] = workspace
        
        # Export each collection
        for collection_name in self.COLLECTIONS_TO_EXPORT:
            collection = self.db[collection_name]
            
            # Query by workspace_id or tenant_id
            docs = await collection.find(
                {"$or": [
                    {"workspace_id": workspace_id},
                    {"tenant_id": workspace_id}
                ]},
                {"_id": 0}
            ).to_list(10000)
            
            export_data["collections"][collection_name] = docs
        
        # Audit log
        user = await self.db.users.find_one({"id": exported_by}, {"_id": 0})
        await self.audit.log(
            action=AuditAction.WORKSPACE_EXPORTED,
            user_id=exported_by,
            user_email=user.get("email", "unknown") if user else "unknown",
            workspace_id=workspace_id,
            request=request,
            metadata={
                "export_id": export_data["export_id"],
                "total_records": sum(len(docs) for docs in export_data["collections"].values())
            }
        )
        
        return export_data
    
    async def import_workspace(
        self,
        workspace_id: str,
        import_data: dict,
        imported_by: str,
        request: Request = None
    ) -> dict:
        """Import workspace from backup (merge mode)"""
        results = {
            "import_id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "imported_at": datetime.now(timezone.utc).isoformat(),
            "collections": {}
        }
        
        for collection_name, docs in import_data.get("collections", {}).items():
            if collection_name not in self.COLLECTIONS_TO_EXPORT:
                continue
            
            collection = self.db[collection_name]
            inserted = 0
            skipped = 0
            
            for doc in docs:
                # Update workspace_id
                if "workspace_id" in doc:
                    doc["workspace_id"] = workspace_id
                if "tenant_id" in doc:
                    doc["tenant_id"] = workspace_id
                
                # Check if exists
                existing = await collection.find_one({"id": doc.get("id")})
                if existing:
                    skipped += 1
                else:
                    await collection.insert_one(doc)
                    inserted += 1
            
            results["collections"][collection_name] = {
                "inserted": inserted,
                "skipped": skipped
            }
        
        # Audit log
        user = await self.db.users.find_one({"id": imported_by}, {"_id": 0})
        await self.audit.log(
            action=AuditAction.WORKSPACE_IMPORTED,
            user_id=imported_by,
            user_email=user.get("email", "unknown") if user else "unknown",
            workspace_id=workspace_id,
            request=request,
            metadata={
                "import_id": results["import_id"],
                "results": results["collections"]
            }
        )
        
        return results

# ============== ROUTES FACTORY ==============

def create_security_v2_routes(db):
    """Create enterprise security API routes"""
    
    from auth_enhanced import decode_token, create_access_token, create_refresh_token
    from email_service import email_service
    
    audit_logger = EnterpriseAuditLogger(db)
    permission_checker = PermissionChecker(db)
    soft_delete = SoftDeleteManager(db, audit_logger)
    session_manager = SessionManager(db)
    login_tracker = LoginAttemptTracker(db)
    backup_manager = WorkspaceBackupManager(db, audit_logger)
    
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        if user.get("disabled"):
            raise HTTPException(status_code=403, detail="Account disabled")
        if user.get("deleted"):
            raise HTTPException(status_code=403, detail="Account deleted")
        return user
    
    async def require_admin(user: dict = Depends(get_current_user)):
        if not await permission_checker.is_admin(user):
            raise HTTPException(status_code=403, detail="Admin access required")
        return user
    
    async def require_system_admin(user: dict = Depends(get_current_user)):
        if not await permission_checker.is_system_admin(user):
            raise HTTPException(status_code=403, detail="System admin access required")
        return user
    
    # ============== ACTIVATION ENDPOINTS ==============
    
    @security_v2_router.post("/activate")
    async def activate_account(
        request: Request,
        data: ActivationRequest
    ):
        """Activate an invited account with password"""
        # Find invitation by token hash
        token_hash = hash_token(data.token)
        
        invitation = await db.invitations.find_one({
            "$or": [
                {"token": data.token},
                {"token_hash": token_hash}
            ],
            "status": "pending"
        })
        
        if not invitation:
            raise HTTPException(status_code=400, detail="Invalid or expired activation token")
        
        # Check expiration
        expires_at = invitation.get("expires_at")
        if expires_at:
            if isinstance(expires_at, str):
                expires_at = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if datetime.now(timezone.utc) > expires_at:
                raise HTTPException(status_code=400, detail="Activation token has expired")
        
        # Validate password
        is_valid, errors = PasswordPolicy.validate(data.password)
        if not is_valid:
            raise HTTPException(status_code=400, detail={"password_errors": errors})
        
        # Create or update user
        email = invitation["email"]
        existing_user = await db.users.find_one({"email": email})
        
        now = datetime.now(timezone.utc).isoformat()
        user_id = existing_user["id"] if existing_user else str(uuid.uuid4())
        
        user_data = {
            "id": user_id,
            "email": email,
            "password": hash_password(data.password),
            "name": invitation.get("artist_name") or invitation.get("name", email.split("@")[0]),
            "role": invitation.get("role", "viewer"),
            "system_role": invitation.get("system_role", "PARTNER_VIEW"),
            "tenant_id": invitation["tenant_id"],
            "status": "active",
            "activated": True,
            "activated_at": now,
            "requires_password_change": False,
            "updated_at": now
        }
        
        if existing_user:
            await db.users.update_one({"id": user_id}, {"$set": user_data})
        else:
            user_data["created_at"] = now
            await db.users.insert_one(user_data)
        
        # Update invitation
        await db.invitations.update_one(
            {"id": invitation["id"]},
            {"$set": {
                "status": "accepted",
                "accepted_at": now,
                "user_id": user_id
            }}
        )
        
        # Update user profile if exists
        await db.user_profiles.update_one(
            {"email": email, "workspace_id": invitation["tenant_id"]},
            {"$set": {
                "user_id": user_id,
                "status": "ACTIVE",
                "requires_activation": False,
                "activated_at": now
            }}
        )
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.ACCOUNT_ACTIVATED,
            user_id=user_id,
            user_email=email,
            workspace_id=invitation["tenant_id"],
            request=request,
            target_type="user",
            target_id=user_id
        )
        
        # Generate tokens
        access_token = create_access_token(user_id, invitation["tenant_id"])
        refresh_token = create_refresh_token(user_id, invitation["tenant_id"])
        
        # Create session
        await session_manager.create_session(user_id, invitation["tenant_id"], request)
        
        return {
            "message": "Account activated successfully",
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": {
                "id": user_id,
                "email": email,
                "name": user_data["name"],
                "role": user_data["role"],
                "system_role": user_data["system_role"]
            }
        }
    
    # ============== PASSWORD RESET ENDPOINTS ==============
    
    @security_v2_router.post("/password/reset-request")
    async def request_password_reset(
        request: Request,
        data: PasswordResetRequest
    ):
        """Request password reset email"""
        user = await db.users.find_one({"email": data.email.lower()}, {"_id": 0, "password": 0})
        
        # Always return success (don't reveal if email exists)
        if not user:
            return {"message": "If this email exists, a reset link has been sent"}
        
        # Generate reset token
        reset_token = generate_secure_token()
        token_hash = hash_token(reset_token)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        
        # Store reset request
        await db.password_resets.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": user["id"],
            "email": user["email"],
            "token_hash": token_hash,
            "expires_at": expires_at.isoformat(),
            "used": False,
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        
        # Send email
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        reset_link = f"{frontend_url}/reset-password?token={reset_token}"
        
        await email_service.send_password_reset_email(user["email"], reset_link)
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.PASSWORD_RESET_REQUEST,
            user_id=user["id"],
            user_email=user["email"],
            workspace_id=user.get("tenant_id", "unknown"),
            request=request,
            target_type="user",
            target_id=user["id"]
        )
        
        return {"message": "If this email exists, a reset link has been sent"}
    
    @security_v2_router.post("/password/reset-confirm")
    async def confirm_password_reset(
        request: Request,
        data: PasswordResetConfirm
    ):
        """Confirm password reset with token"""
        token_hash = hash_token(data.token)
        
        reset_request = await db.password_resets.find_one({
            "token_hash": token_hash,
            "used": False
        })
        
        if not reset_request:
            raise HTTPException(status_code=400, detail="Invalid or expired reset token")
        
        # Check expiration
        expires_at = datetime.fromisoformat(reset_request["expires_at"].replace("Z", "+00:00"))
        if datetime.now(timezone.utc) > expires_at:
            raise HTTPException(status_code=400, detail="Reset token has expired")
        
        # Validate password
        is_valid, errors = PasswordPolicy.validate(data.password)
        if not is_valid:
            raise HTTPException(status_code=400, detail={"password_errors": errors})
        
        # Update password
        await db.users.update_one(
            {"id": reset_request["user_id"]},
            {"$set": {
                "password": hash_password(data.password),
                "requires_password_change": False,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Mark token as used
        await db.password_resets.update_one(
            {"id": reset_request["id"]},
            {"$set": {"used": True, "used_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        # Revoke all sessions
        await session_manager.revoke_all_sessions(reset_request["user_id"])
        
        # Audit log
        user = await db.users.find_one({"id": reset_request["user_id"]}, {"_id": 0})
        await audit_logger.log(
            action=AuditAction.PASSWORD_RESET_CONFIRM,
            user_id=reset_request["user_id"],
            user_email=reset_request["email"],
            workspace_id=user.get("tenant_id", "unknown") if user else "unknown",
            request=request,
            target_type="user",
            target_id=reset_request["user_id"],
            severity="WARNING"
        )
        
        return {"message": "Password reset successfully. Please log in with your new password."}
    
    @security_v2_router.post("/password/change")
    async def change_password(
        request: Request,
        data: ChangePasswordRequest,
        user: dict = Depends(get_current_user)
    ):
        """Change password for logged-in user"""
        # Verify current password
        full_user = await db.users.find_one({"id": user["id"]})
        if not verify_password(data.current_password, full_user["password"]):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        
        # Validate new password
        is_valid, errors = PasswordPolicy.validate(data.new_password)
        if not is_valid:
            raise HTTPException(status_code=400, detail={"password_errors": errors})
        
        if data.new_password != data.new_password_confirm:
            raise HTTPException(status_code=400, detail="Passwords do not match")
        
        # Update password
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {
                "password": hash_password(data.new_password),
                "requires_password_change": False,
                "password_changed_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.PASSWORD_CHANGE,
            user_id=user["id"],
            user_email=user["email"],
            workspace_id=user.get("tenant_id"),
            request=request,
            target_type="user",
            target_id=user["id"]
        )
        
        return {"message": "Password changed successfully"}
    
    # ============== SESSION ENDPOINTS ==============
    
    @security_v2_router.get("/sessions")
    async def get_my_sessions(user: dict = Depends(get_current_user)):
        """Get current user's active sessions"""
        sessions = await session_manager.get_user_sessions(user["id"])
        return {"sessions": sessions, "count": len(sessions)}
    
    @security_v2_router.post("/sessions/logout-all")
    async def logout_all_sessions(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Logout from all sessions except current"""
        # Get current session from token
        credentials = request.headers.get("authorization", "").replace("Bearer ", "")
        payload = decode_token(credentials)
        current_session = payload.get("session_id")
        
        count = await session_manager.revoke_all_sessions(user["id"], except_session=current_session)
        
        return {"message": f"Logged out from {count} session(s)"}
    
    # ============== PERMISSION CHECK ENDPOINT ==============
    
    @security_v2_router.get("/permissions")
    async def get_my_permissions(user: dict = Depends(get_current_user)):
        """Get current user's permissions"""
        role = await permission_checker.get_user_role(user)
        modules = ROLE_MODULE_ACCESS.get(role, [])
        
        return {
            "role": role.value,
            "modules": [m.value for m in modules],
            "is_admin": await permission_checker.is_admin(user),
            "is_system_admin": await permission_checker.is_system_admin(user),
            "can_access_sensitive": {
                "legal_vault": await permission_checker.can_access_sensitive(user, Module.LEGAL_VAULT),
                "finance": await permission_checker.can_access_sensitive(user, Module.FINANCE),
                "admin": await permission_checker.can_access_sensitive(user, Module.ADMIN)
            }
        }
    
    @security_v2_router.get("/permissions/check/{module}")
    async def check_module_permission(
        module: str,
        user: dict = Depends(get_current_user)
    ):
        """Check if user can access a specific module"""
        try:
            mod = Module(module)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid module: {module}")
        
        has_access = await permission_checker.can_access_module(user, mod)
        
        return {
            "module": module,
            "has_access": has_access,
            "role": (await permission_checker.get_user_role(user)).value
        }
    
    # ============== ADMIN ENDPOINTS ==============
    
    @admin_v2_router.post("/users/{user_id}/disable")
    async def disable_user(
        request: Request,
        user_id: str,
        data: UserDisableRequest,
        admin: dict = Depends(require_admin)
    ):
        """Disable a user account"""
        if user_id == admin["id"]:
            raise HTTPException(status_code=400, detail="Cannot disable your own account")
        
        target_user = await db.users.find_one({
            "id": user_id,
            "tenant_id": admin["tenant_id"]
        })
        
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Cannot disable higher role
        admin_role = await permission_checker.get_user_role(admin)
        target_role = await permission_checker.get_user_role(target_user)
        
        if target_role == SystemRole.SYSTEM_ADMIN and admin_role != SystemRole.SYSTEM_ADMIN:
            raise HTTPException(status_code=403, detail="Cannot disable system admin")
        
        # Disable user
        await db.users.update_one(
            {"id": user_id},
            {"$set": {
                "disabled": True,
                "disabled_at": datetime.now(timezone.utc).isoformat(),
                "disabled_by": admin["id"],
                "disabled_reason": data.reason
            }}
        )
        
        # Revoke all sessions
        await session_manager.revoke_all_sessions(user_id)
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.USER_DISABLED,
            user_id=admin["id"],
            user_email=admin["email"],
            workspace_id=admin["tenant_id"],
            request=request,
            target_type="user",
            target_id=user_id,
            target_name=target_user.get("name") or target_user.get("email"),
            metadata={"reason": data.reason},
            severity="WARNING"
        )
        
        return {"message": "User disabled", "user_id": user_id}
    
    @admin_v2_router.post("/users/{user_id}/enable")
    async def enable_user(
        request: Request,
        user_id: str,
        admin: dict = Depends(require_admin)
    ):
        """Enable a disabled user account"""
        target_user = await db.users.find_one({
            "id": user_id,
            "tenant_id": admin["tenant_id"]
        })
        
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        await db.users.update_one(
            {"id": user_id},
            {
                "$set": {"updated_at": datetime.now(timezone.utc).isoformat()},
                "$unset": {"disabled": "", "disabled_at": "", "disabled_by": "", "disabled_reason": ""}
            }
        )
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.USER_ENABLED,
            user_id=admin["id"],
            user_email=admin["email"],
            workspace_id=admin["tenant_id"],
            request=request,
            target_type="user",
            target_id=user_id,
            target_name=target_user.get("name") or target_user.get("email")
        )
        
        return {"message": "User enabled", "user_id": user_id}
    
    @admin_v2_router.post("/users/{user_id}/change-role")
    async def change_user_role(
        request: Request,
        user_id: str,
        data: RoleChangeRequest,
        admin: dict = Depends(require_admin)
    ):
        """Change a user's role"""
        if user_id == admin["id"]:
            raise HTTPException(status_code=400, detail="Cannot change your own role")
        
        target_user = await db.users.find_one({
            "id": user_id,
            "tenant_id": admin["tenant_id"]
        })
        
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Only SYSTEM_ADMIN can assign SYSTEM_ADMIN role
        admin_role = await permission_checker.get_user_role(admin)
        if data.new_role == SystemRole.SYSTEM_ADMIN and admin_role != SystemRole.SYSTEM_ADMIN:
            raise HTTPException(status_code=403, detail="Only system admin can assign system admin role")
        
        old_role = target_user.get("system_role", target_user.get("role"))
        
        await db.users.update_one(
            {"id": user_id},
            {"$set": {
                "system_role": data.new_role.value,
                "role": data.new_role.value.lower().replace("_", "-"),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Update user profile
        await db.user_profiles.update_one(
            {"user_id": user_id},
            {"$set": {"system_role": data.new_role.value}}
        )
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.ROLE_CHANGED,
            user_id=admin["id"],
            user_email=admin["email"],
            workspace_id=admin["tenant_id"],
            request=request,
            target_type="user",
            target_id=user_id,
            target_name=target_user.get("name") or target_user.get("email"),
            metadata={
                "old_role": old_role,
                "new_role": data.new_role.value,
                "reason": data.reason
            },
            severity="WARNING"
        )
        
        return {
            "message": "Role changed",
            "user_id": user_id,
            "old_role": old_role,
            "new_role": data.new_role.value
        }
    
    @admin_v2_router.post("/users/{user_id}/force-password-reset")
    async def force_password_reset(
        request: Request,
        user_id: str,
        admin: dict = Depends(require_admin)
    ):
        """Force a user to reset their password on next login"""
        target_user = await db.users.find_one({
            "id": user_id,
            "tenant_id": admin["tenant_id"]
        })
        
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        await db.users.update_one(
            {"id": user_id},
            {"$set": {
                "requires_password_change": True,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Revoke all sessions
        await session_manager.revoke_all_sessions(user_id)
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.FORCE_PASSWORD_RESET,
            user_id=admin["id"],
            user_email=admin["email"],
            workspace_id=admin["tenant_id"],
            request=request,
            target_type="user",
            target_id=user_id,
            target_name=target_user.get("name") or target_user.get("email"),
            severity="WARNING"
        )
        
        return {"message": "User will be required to reset password on next login"}
    
    @admin_v2_router.post("/users/{user_id}/revoke-sessions")
    async def revoke_user_sessions(
        request: Request,
        user_id: str,
        admin: dict = Depends(require_admin)
    ):
        """Revoke all sessions for a user"""
        target_user = await db.users.find_one({
            "id": user_id,
            "tenant_id": admin["tenant_id"]
        })
        
        if not target_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        count = await session_manager.revoke_all_sessions(user_id)
        
        # Audit log
        await audit_logger.log(
            action=AuditAction.SESSION_REVOKED,
            user_id=admin["id"],
            user_email=admin["email"],
            workspace_id=admin["tenant_id"],
            request=request,
            target_type="user",
            target_id=user_id,
            target_name=target_user.get("name") or target_user.get("email"),
            metadata={"sessions_revoked": count}
        )
        
        return {"message": f"Revoked {count} session(s)", "user_id": user_id}
    
    # ============== AUDIT LOG ENDPOINTS ==============
    
    @admin_v2_router.get("/audit-logs")
    async def get_audit_logs(
        request: Request,
        action: Optional[str] = None,
        user_id: Optional[str] = None,
        target_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
        admin: dict = Depends(require_admin)
    ):
        """Get audit logs for workspace"""
        logs = await audit_logger.query(
            workspace_id=admin["tenant_id"],
            action=action,
            user_id=user_id,
            target_id=target_id,
            start_date=start_date,
            end_date=end_date,
            limit=min(limit, 500)
        )
        
        return {"logs": logs, "count": len(logs)}
    
    @admin_v2_router.get("/audit-logs/actions")
    async def get_audit_actions(admin: dict = Depends(require_admin)):
        """Get list of available audit actions"""
        return {"actions": [a.value for a in AuditAction]}
    
    # ============== SOFT DELETE & RESTORE ENDPOINTS ==============
    
    @admin_v2_router.get("/deleted/{entity_type}")
    async def list_deleted_entities(
        entity_type: str,
        limit: int = 100,
        admin: dict = Depends(require_admin)
    ):
        """List soft-deleted entities"""
        try:
            entities = await soft_delete.list_deleted(
                entity_type=entity_type,
                workspace_id=admin["tenant_id"],
                limit=limit
            )
            return {"entities": entities, "count": len(entities), "type": entity_type}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    
    @admin_v2_router.post("/restore")
    async def restore_entity(
        request: Request,
        data: RestoreRequest,
        admin: dict = Depends(require_admin)
    ):
        """Restore a soft-deleted entity"""
        try:
            success = await soft_delete.restore(
                entity_type=data.entity_type,
                entity_id=data.entity_id,
                workspace_id=admin["tenant_id"],
                restored_by=admin["id"],
                request=request
            )
            
            if not success:
                raise HTTPException(status_code=404, detail="Entity not found or already restored")
            
            return {"message": "Entity restored", "type": data.entity_type, "id": data.entity_id}
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
    
    # ============== BACKUP & EXPORT ENDPOINTS ==============
    
    @admin_v2_router.get("/workspace-export")
    async def export_workspace(
        request: Request,
        admin: dict = Depends(require_system_admin)
    ):
        """Export entire workspace as JSON backup"""
        export_data = await backup_manager.export_workspace(
            workspace_id=admin["tenant_id"],
            exported_by=admin["id"],
            request=request
        )
        
        return export_data
    
    @admin_v2_router.post("/workspace-import")
    async def import_workspace(
        request: Request,
        import_data: dict,
        admin: dict = Depends(require_system_admin)
    ):
        """Import workspace from backup"""
        result = await backup_manager.import_workspace(
            workspace_id=admin["tenant_id"],
            import_data=import_data,
            imported_by=admin["id"],
            request=request
        )
        
        return result
    
    # ============== PASSWORD POLICY ENDPOINT ==============
    
    @security_v2_router.get("/password-policy")
    async def get_password_policy():
        """Get password policy requirements"""
        return {
            "min_length": PasswordPolicy.MIN_LENGTH,
            "require_uppercase": PasswordPolicy.REQUIRE_UPPERCASE,
            "require_lowercase": PasswordPolicy.REQUIRE_LOWERCASE,
            "require_digit": PasswordPolicy.REQUIRE_DIGIT,
            "require_special": PasswordPolicy.REQUIRE_SPECIAL,
            "special_chars": PasswordPolicy.SPECIAL_CHARS
        }
    
    return security_v2_router, admin_v2_router, {
        "audit_logger": audit_logger,
        "permission_checker": permission_checker,
        "soft_delete": soft_delete,
        "session_manager": session_manager,
        "login_tracker": login_tracker,
        "backup_manager": backup_manager
    }
