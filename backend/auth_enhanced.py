# Enhanced Authentication for LabelOS SaaS Platform
# Extends existing auth with: password reset, email verification, sessions, multi-tenant
from fastapi import APIRouter, HTTPException, Depends, Request, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import os
import uuid
import secrets
import hashlib

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'labelos-secret-key-change-in-production')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24
REFRESH_TOKEN_DAYS = 30

auth_router = APIRouter(prefix="/api/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)

# Import rate limiter from security module (Phase A)
try:
    from security import limiter, RATE_LIMITS
    RATE_LIMITING_ENABLED = True
except ImportError:
    RATE_LIMITING_ENABLED = False

# ============== ENHANCED MODELS ==============
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    name: str = Field(..., min_length=2)
    company_name: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class PasswordReset(BaseModel):
    email: EmailStr

class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8)

class EmailVerify(BaseModel):
    token: str

class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    system_role: Optional[str] = None
    department: Optional[str] = None
    tenant_id: str
    subscription_status: str
    email_verified: bool
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse

class SessionInfo(BaseModel):
    session_id: str
    device: str
    ip_address: str
    last_active: datetime
    is_current: bool

# ============== ROLE HIERARCHY ==============
ROLE_HIERARCHY = {
    "super_admin": 1000,  # Platform owner
    "admin": 100,         # Tenant admin
    "user": 50,           # Standard user
    "viewer": 10          # Read-only
}

ROLE_PERMISSIONS = {
    "super_admin": ["all", "platform_admin", "manage_tenants", "manage_users", "manage_billing", "read", "write", "delete"],
    "admin": ["manage_users", "manage_billing", "read", "write", "delete"],
    "user": ["read", "write", "delete"],
    "viewer": ["read"]
}

# ============== HELPER FUNCTIONS ==============
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(user_id: str, email: str, role: str, tenant_id: str, session_id: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "tenant_id": tenant_id,
        "session_id": session_id,
        "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def create_refresh_token(user_id: str, session_id: str) -> str:
    payload = {
        "sub": user_id,
        "session_id": session_id,
        "type": "refresh",
        "exp": datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_DAYS),
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def generate_verification_token() -> str:
    return secrets.token_urlsafe(32)

def get_client_info(request: Request) -> dict:
    user_agent = request.headers.get("user-agent", "Unknown")
    # Extract device type from user-agent
    device = "Desktop"
    if "Mobile" in user_agent or "Android" in user_agent or "iPhone" in user_agent:
        device = "Mobile"
    elif "Tablet" in user_agent or "iPad" in user_agent:
        device = "Tablet"
    
    return {
        "ip_address": request.client.host if request.client else "Unknown",
        "user_agent": user_agent[:200],
        "device": device
    }

# ============== AUTH DEPENDENCY (Enhanced) ==============
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db=None):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    payload = decode_token(credentials.credentials)
    
    if payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type")
    
    user_id = payload.get("sub")
    session_id = payload.get("session_id")
    
    if db:
        # Verify session is still valid
        session = await db.sessions.find_one({"session_id": session_id, "user_id": user_id, "revoked": False})
        if not session:
            raise HTTPException(status_code=401, detail="Session expired or revoked")
        
        # Update last active
        await db.sessions.update_one(
            {"session_id": session_id},
            {"$set": {"last_active": datetime.now(timezone.utc).isoformat()}}
        )
        
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    
    return {
        "id": user_id,
        "email": payload.get("email"),
        "role": payload.get("role"),
        "tenant_id": payload.get("tenant_id"),
        "session_id": session_id
    }

# ============== ROLE & PERMISSION CHECK ==============
def has_permission(role: str, permission: str) -> bool:
    role_perms = ROLE_PERMISSIONS.get(role, [])
    return permission in role_perms or "all" in role_perms

def require_permission(permission: str):
    async def checker(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        payload = decode_token(credentials.credentials)
        role = payload.get("role", "viewer")
        if not has_permission(role, permission):
            raise HTTPException(status_code=403, detail=f"Permission '{permission}' required")
        return payload
    return checker

def require_roles(*roles):
    async def checker(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        payload = decode_token(credentials.credentials)
        user_role = payload.get("role", "viewer")
        # Check if user's role is in the allowed roles
        if user_role not in roles:
            raise HTTPException(status_code=403, detail=f"Required role: {', '.join(roles)}")
        return payload
    return checker

# ============== TENANT HELPER ==============
def get_tenant_filter(user: dict) -> dict:
    """Get MongoDB filter for tenant isolation"""
    if user.get("role") == "super_admin":
        return {}  # Super admin sees all
    return {"tenant_id": user.get("tenant_id")}

# ============== AUTH ROUTES FACTORY ==============
def create_enhanced_auth_routes(db):
    
    # Rate limiting decorator helper
    def apply_rate_limit(limit_type="auth"):
        if RATE_LIMITING_ENABLED:
            return limiter.limit(RATE_LIMITS.get(limit_type, "5/minute"))
        return lambda f: f  # No-op if rate limiting not available
    
    @auth_router.post("/register", response_model=TokenResponse)
    @apply_rate_limit("auth")
    async def register(request: Request, user_data: UserRegister):
        # Check if user exists
        existing = await db.users.find_one({"email": user_data.email})
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Check for super admin (first ever user)
        total_users = await db.users.count_documents({})
        is_super_admin = total_users == 0
        
        # Create tenant for new organization
        tenant_id = str(uuid.uuid4())
        tenant = {
            "id": tenant_id,
            "name": user_data.company_name or f"{user_data.name}'s Workspace",
            "owner_id": None,  # Will be updated after user creation
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "subscription_status": "trialing",
            "subscription_plan": None,
            "trial_ends_at": (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(),
            "settings": {
                "max_users": 5,
                "max_artists": 5,
                "max_projects": 10
            },
            "onboarding": {
                "workspace_created": True,
                "first_artist_added": False,
                "first_project_created": False,
                "team_invited": False,
                "onboarding_completed": False,
                "current_step": 1,
                "demo_seeded": False,
                "skipped": False
            }
        }
        
        # Create user
        user_id = str(uuid.uuid4())
        verification_token = generate_verification_token()
        
        user = {
            "id": user_id,
            "email": user_data.email,
            "name": user_data.name,
            "password": hash_password(user_data.password),
            "role": "super_admin" if is_super_admin else "admin",
            "user_type": "owner",  # owner, team_member, or artist
            "tenant_id": tenant_id,
            "email_verified": False,
            "verification_token": verification_token,
            "subscription_status": "trialing",
            "trial_ends_at": (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(),
            "stripe_customer_id": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "last_login": None,
            "login_count": 0,
            "data_consent": True,
            "marketing_consent": False,
            "needs_onboarding": True
        }
        
        # Update tenant owner
        tenant["owner_id"] = user_id
        
        # Save to DB
        await db.tenants.insert_one(tenant)
        await db.users.insert_one(user)
        
        # Create workspace membership for owner (SYSTEM_ADMIN)
        membership_id = str(uuid.uuid4())
        membership = {
            "id": membership_id,
            "workspace_id": tenant_id,
            "user_id": user_id,
            "display_name": user_data.name,
            "email": user_data.email,
            "role": "SYSTEM_ADMIN",
            "status": "ACTIVE",
            "invited_by": None,
            "approved_by": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.workspace_memberships.insert_one(membership)
        
        # Create session
        client_info = get_client_info(request)
        session_id = str(uuid.uuid4())
        session = {
            "session_id": session_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "device": client_info["device"],
            "ip_address": client_info["ip_address"],
            "user_agent": client_info["user_agent"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_active": datetime.now(timezone.utc).isoformat(),
            "revoked": False
        }
        await db.sessions.insert_one(session)
        
        # Cleanup: Keep only last 5 sessions per user, delete older ones
        user_sessions = await db.sessions.find(
            {"user_id": user_id, "revoked": False},
            {"_id": 0, "id": 1, "created_at": 1}
        ).sort("created_at", -1).to_list(100)
        
        if len(user_sessions) > 5:
            old_session_ids = [s["id"] for s in user_sessions[5:]]
            await db.sessions.delete_many({"id": {"$in": old_session_ids}})
        
        # Create tokens
        access_token = create_access_token(user_id, user["email"], user["role"], tenant_id, session_id)
        refresh_token = create_refresh_token(user_id, session_id)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse(
                id=user_id,
                email=user["email"],
                name=user["name"],
                role=user["role"],
                system_role=user.get("system_role"),
                department=user.get("department"),
                tenant_id=tenant_id,
                subscription_status=user["subscription_status"],
                email_verified=user["email_verified"],
                created_at=datetime.fromisoformat(user["created_at"])
            )
        )
    
    @auth_router.post("/login", response_model=TokenResponse)
    @apply_rate_limit("auth")
    async def login(request: Request, credentials: UserLogin):
        # Case-insensitive email lookup
        user = await db.users.find_one({"email": {"$regex": f"^{credentials.email}$", "$options": "i"}})
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not verify_password(credentials.password, user["password"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Handle legacy users without tenant_id - migrate them on login
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            tenant_id = str(uuid.uuid4())
            await db.users.update_one(
                {"id": user["id"]},
                {"$set": {
                    "tenant_id": tenant_id,
                    "email_verified": user.get("email_verified", False)
                }}
            )
            user["tenant_id"] = tenant_id
        
        # Ensure email_verified field exists
        if "email_verified" not in user:
            user["email_verified"] = False
        
        # Check trial expiration
        if user.get("subscription_status") == "trialing":
            trial_ends = datetime.fromisoformat(user.get("trial_ends_at", datetime.now(timezone.utc).isoformat()))
            if trial_ends < datetime.now(timezone.utc):
                await db.users.update_one(
                    {"id": user["id"]},
                    {"$set": {"subscription_status": "expired"}}
                )
                user["subscription_status"] = "expired"
        
        # Update login stats
        await db.users.update_one(
            {"id": user["id"]},
            {
                "$set": {"last_login": datetime.now(timezone.utc).isoformat()},
                "$inc": {"login_count": 1}
            }
        )
        
        # Create session
        client_info = get_client_info(request)
        session_id = str(uuid.uuid4())
        session = {
            "session_id": session_id,
            "user_id": user["id"],
            "tenant_id": tenant_id,
            "device": client_info["device"],
            "ip_address": client_info["ip_address"],
            "user_agent": client_info["user_agent"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_active": datetime.now(timezone.utc).isoformat(),
            "revoked": False
        }
        await db.sessions.insert_one(session)
        
        # Create tokens
        access_token = create_access_token(user["id"], user["email"], user["role"], tenant_id, session_id)
        refresh_token = create_refresh_token(user["id"], session_id)
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse(
                id=user["id"],
                email=user["email"],
                name=user["name"],
                role=user["role"],
                system_role=user.get("system_role"),
                department=user.get("department"),
                tenant_id=tenant_id,
                subscription_status=user.get("subscription_status", "trialing"),
                email_verified=user.get("email_verified", False),
                created_at=datetime.fromisoformat(user["created_at"])
            )
        )
    
    @auth_router.post("/refresh")
    async def refresh_token(request: Request, credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Refresh token required")
        
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user_id = payload.get("sub")
        old_session_id = payload.get("session_id")
        
        # Verify old session
        old_session = await db.sessions.find_one({"session_id": old_session_id, "user_id": user_id})
        if not old_session or old_session.get("revoked"):
            raise HTTPException(status_code=401, detail="Invalid session")
        
        # Get user
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Revoke old session and create new one
        await db.sessions.update_one({"session_id": old_session_id}, {"$set": {"revoked": True}})
        
        client_info = get_client_info(request)
        session_id = str(uuid.uuid4())
        session = {
            "session_id": session_id,
            "user_id": user_id,
            "tenant_id": user["tenant_id"],
            "device": client_info["device"],
            "ip_address": client_info["ip_address"],
            "user_agent": client_info["user_agent"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_active": datetime.now(timezone.utc).isoformat(),
            "revoked": False
        }
        await db.sessions.insert_one(session)
        
        # Create new tokens
        access_token = create_access_token(user_id, user["email"], user["role"], user["tenant_id"], session_id)
        new_refresh_token = create_refresh_token(user_id, session_id)
        
        return {"access_token": access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}
    
    @auth_router.get("/me", response_model=UserResponse)
    async def get_me(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            system_role=user.get("system_role"),
            department=user.get("department"),
            tenant_id=user.get("tenant_id", ""),
            subscription_status=user.get("subscription_status", "active"),
            email_verified=user.get("email_verified", False),
            created_at=datetime.fromisoformat(user["created_at"])
        )
    
    @auth_router.post("/logout")
    async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if credentials:
            try:
                payload = decode_token(credentials.credentials)
                session_id = payload.get("session_id")
                if session_id:
                    await db.sessions.update_one(
                        {"session_id": session_id},
                        {"$set": {"revoked": True}}
                    )
            except:
                pass
        return {"message": "Logged out successfully"}
    
    @auth_router.post("/logout-all")
    async def logout_all(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Logout from all devices"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user_id = payload.get("sub")
        
        # Revoke all sessions
        await db.sessions.update_many(
            {"user_id": user_id},
            {"$set": {"revoked": True}}
        )
        
        return {"message": "Logged out from all devices"}
    
    @auth_router.get("/sessions", response_model=List[SessionInfo])
    async def get_sessions(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Get all active sessions"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user_id = payload.get("sub")
        current_session_id = payload.get("session_id")
        
        sessions = await db.sessions.find(
            {"user_id": user_id, "revoked": False},
            {"_id": 0}
        ).to_list(100)
        
        return [
            SessionInfo(
                session_id=s["session_id"],
                device=s.get("device", "Unknown"),
                ip_address=s.get("ip_address", "Unknown"),
                last_active=datetime.fromisoformat(s["last_active"]),
                is_current=s["session_id"] == current_session_id
            )
            for s in sessions
        ]
    
    @auth_router.delete("/sessions/{session_id}")
    async def revoke_session(session_id: str, credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Revoke a specific session"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user_id = payload.get("sub")
        
        result = await db.sessions.update_one(
            {"session_id": session_id, "user_id": user_id},
            {"$set": {"revoked": True}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {"message": "Session revoked"}
    
    @auth_router.post("/password-reset")
    @apply_rate_limit("auth")
    async def request_password_reset(request: Request, data: PasswordReset):
        """Request password reset email"""
        user = await db.users.find_one({"email": data.email})
        
        # Always return success to prevent email enumeration
        if user:
            reset_token = generate_verification_token()
            expires = datetime.now(timezone.utc) + timedelta(hours=1)
            
            await db.password_resets.insert_one({
                "token": reset_token,
                "user_id": user["id"],
                "email": data.email,
                "expires_at": expires.isoformat(),
                "used": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            })
            
            # In production, send email here
            # For now, log the token (remove in production)
            print(f"Password reset token for {data.email}: {reset_token}")
        
        return {"message": "If the email exists, a reset link has been sent"}
    
    @auth_router.post("/password-reset/confirm")
    @apply_rate_limit("auth")
    async def confirm_password_reset(request: Request, data: PasswordResetConfirm):
        """Confirm password reset with token"""
        reset = await db.password_resets.find_one({
            "token": data.token,
            "used": False
        })
        
        if not reset:
            raise HTTPException(status_code=400, detail="Invalid or expired token")
        
        expires = datetime.fromisoformat(reset["expires_at"])
        if expires < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Token expired")
        
        # Update password
        await db.users.update_one(
            {"id": reset["user_id"]},
            {"$set": {
                "password": hash_password(data.new_password),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Mark token as used
        await db.password_resets.update_one(
            {"token": data.token},
            {"$set": {"used": True}}
        )
        
        # Revoke all sessions for security
        await db.sessions.update_many(
            {"user_id": reset["user_id"]},
            {"$set": {"revoked": True}}
        )
        
        return {"message": "Password reset successful. Please login again."}
    
    @auth_router.post("/verify-email")
    async def verify_email(data: EmailVerify):
        """Verify email with token"""
        user = await db.users.find_one({"verification_token": data.token})
        
        if not user:
            raise HTTPException(status_code=400, detail="Invalid verification token")
        
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {
                "email_verified": True,
                "verification_token": None,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"message": "Email verified successfully"}
    
    @auth_router.post("/resend-verification")
    async def resend_verification(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Resend verification email"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]})
        
        if user.get("email_verified"):
            raise HTTPException(status_code=400, detail="Email already verified")
        
        verification_token = generate_verification_token()
        
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {"verification_token": verification_token}}
        )
        
        # In production, send email here
        print(f"Verification token for {user['email']}: {verification_token}")
        
        return {"message": "Verification email sent"}
    
    @auth_router.put("/password")
    async def change_password(data: PasswordChange, credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]})
        
        if not verify_password(data.current_password, user["password"]):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        
        await db.users.update_one(
            {"id": payload["sub"]},
            {"$set": {
                "password": hash_password(data.new_password),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"message": "Password changed successfully"}
    
    return auth_router
