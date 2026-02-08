# Settings & Profile API for LabelOS SaaS
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime, timezone
import secrets
import uuid
from auth_enhanced import decode_token, hash_password, verify_password

settings_router = APIRouter(prefix="/api/settings", tags=["settings"])
security = HTTPBearer(auto_error=False)

# ============== MODELS ==============
class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    company_name: Optional[str] = None
    phone: Optional[str] = None
    timezone: Optional[str] = None

class SecuritySettings(BaseModel):
    two_factor_enabled: bool = False
    login_notifications: bool = True

class NotificationSettings(BaseModel):
    email_notifications: bool = True
    marketing_emails: bool = False
    weekly_digest: bool = True

class APIKeyCreate(BaseModel):
    name: str
    permissions: List[str] = ["read"]

class APIKeyResponse(BaseModel):
    id: str
    name: str
    key_preview: str
    permissions: List[str]
    last_used: Optional[datetime]
    created_at: datetime

class TeamMemberInvite(BaseModel):
    email: EmailStr
    role: str = "user"

class DataExportRequest(BaseModel):
    include_artists: bool = True
    include_projects: bool = True
    include_documents: bool = True
    format: str = "json"

# ============== SETTINGS ROUTES FACTORY ==============
def create_settings_routes(db):
    
    # ============== PROFILE ==============
    @settings_router.get("/profile")
    async def get_profile(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        tenant = await db.tenants.find_one({"id": user["tenant_id"]}, {"_id": 0})
        
        return {
            "user": user,
            "tenant": tenant
        }
    
    @settings_router.patch("/profile")
    async def update_profile(
        data: ProfileUpdate,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        update_data = {}
        if data.name:
            update_data["name"] = data.name
        if data.phone:
            update_data["phone"] = data.phone
        if data.timezone:
            update_data["timezone"] = data.timezone
        
        if update_data:
            update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
            await db.users.update_one({"id": payload["sub"]}, {"$set": update_data})
        
        # Update company name in tenant if provided
        if data.company_name:
            await db.tenants.update_one(
                {"id": payload["tenant_id"]},
                {"$set": {"name": data.company_name, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        return {"message": "Profile updated"}
    
    # ============== SECURITY ==============
    @settings_router.get("/security")
    async def get_security_settings(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]})
        
        # Get active sessions count
        sessions_count = await db.sessions.count_documents({
            "user_id": payload["sub"],
            "revoked": False
        })
        
        return {
            "two_factor_enabled": user.get("two_factor_enabled", False),
            "login_notifications": user.get("login_notifications", True),
            "active_sessions": sessions_count,
            "last_password_change": user.get("last_password_change"),
            "email_verified": user.get("email_verified", False)
        }
    
    @settings_router.patch("/security")
    async def update_security_settings(
        data: SecuritySettings,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        await db.users.update_one(
            {"id": payload["sub"]},
            {"$set": {
                "two_factor_enabled": data.two_factor_enabled,
                "login_notifications": data.login_notifications,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"message": "Security settings updated"}
    
    # ============== NOTIFICATIONS ==============
    @settings_router.get("/notifications")
    async def get_notification_settings(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]})
        
        return {
            "email_notifications": user.get("email_notifications", True),
            "marketing_emails": user.get("marketing_consent", False),
            "weekly_digest": user.get("weekly_digest", True)
        }
    
    @settings_router.patch("/notifications")
    async def update_notification_settings(
        data: NotificationSettings,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        await db.users.update_one(
            {"id": payload["sub"]},
            {"$set": {
                "email_notifications": data.email_notifications,
                "marketing_consent": data.marketing_emails,
                "weekly_digest": data.weekly_digest,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"message": "Notification settings updated"}
    
    # ============== TEAM MANAGEMENT ==============
    @settings_router.get("/team")
    async def get_team_members(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        # Get team members
        members = await db.users.find(
            {"tenant_id": payload["tenant_id"]},
            {"_id": 0, "password": 0, "verification_token": 0}
        ).to_list(100)
        
        # Get pending invitations
        invitations = await db.invitations.find(
            {"tenant_id": payload["tenant_id"], "status": "pending"},
            {"_id": 0}
        ).to_list(50)
        
        return {
            "members": members,
            "pending_invitations": invitations
        }
    
    @settings_router.post("/team/invite")
    async def invite_team_member(
        data: TeamMemberInvite,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        # Check if user has permission
        user = await db.users.find_one({"id": payload["sub"]})
        if user["role"] not in ["super_admin", "admin"]:
            raise HTTPException(status_code=403, detail="Only admins can invite members")
        
        # Check if already invited or exists
        existing = await db.users.find_one({
            "email": data.email,
            "tenant_id": payload["tenant_id"]
        })
        if existing:
            raise HTTPException(status_code=400, detail="User already in team")
        
        pending = await db.invitations.find_one({
            "email": data.email,
            "tenant_id": payload["tenant_id"],
            "status": "pending"
        })
        if pending:
            raise HTTPException(status_code=400, detail="Invitation already pending")
        
        # Create invitation
        invitation = {
            "id": str(uuid.uuid4()),
            "tenant_id": payload["tenant_id"],
            "email": data.email,
            "role": data.role,
            "token": secrets.token_urlsafe(32),
            "invited_by": payload["sub"],
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.invitations.insert_one(invitation)
        
        # In production, send email here
        print(f"Invitation token for {data.email}: {invitation['token']}")
        
        return {"message": "Invitation sent", "invitation_id": invitation["id"]}
    
    @settings_router.delete("/team/invite/{invitation_id}")
    async def cancel_invitation(
        invitation_id: str,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        result = await db.invitations.delete_one({
            "id": invitation_id,
            "tenant_id": payload["tenant_id"],
            "status": "pending"
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Invitation not found")
        
        return {"message": "Invitation cancelled"}
    
    @settings_router.patch("/team/{user_id}/role")
    async def update_member_role(
        user_id: str,
        role: str,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        # Only admins can change roles
        current_user = await db.users.find_one({"id": payload["sub"]})
        if current_user["role"] not in ["super_admin", "admin"]:
            raise HTTPException(status_code=403, detail="Only admins can change roles")
        
        # Can't change own role
        if user_id == payload["sub"]:
            raise HTTPException(status_code=400, detail="Cannot change your own role")
        
        # Validate role
        valid_roles = ["admin", "user", "viewer"]
        if role not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Invalid role. Must be one of: {valid_roles}")
        
        result = await db.users.update_one(
            {"id": user_id, "tenant_id": payload["tenant_id"]},
            {"$set": {"role": role, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": "Role updated"}
    
    @settings_router.delete("/team/{user_id}")
    async def remove_team_member(
        user_id: str,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        # Only admins can remove members
        current_user = await db.users.find_one({"id": payload["sub"]})
        if current_user["role"] not in ["super_admin", "admin"]:
            raise HTTPException(status_code=403, detail="Only admins can remove members")
        
        # Can't remove yourself
        if user_id == payload["sub"]:
            raise HTTPException(status_code=400, detail="Cannot remove yourself")
        
        # Can't remove tenant owner
        tenant = await db.tenants.find_one({"id": payload["tenant_id"]})
        if tenant and tenant.get("owner_id") == user_id:
            raise HTTPException(status_code=400, detail="Cannot remove tenant owner")
        
        # Revoke all sessions
        await db.sessions.update_many(
            {"user_id": user_id},
            {"$set": {"revoked": True}}
        )
        
        # Delete user
        result = await db.users.delete_one({
            "id": user_id,
            "tenant_id": payload["tenant_id"]
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": "Team member removed"}
    
    # ============== API KEYS ==============
    @settings_router.get("/api-keys", response_model=List[APIKeyResponse])
    async def list_api_keys(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        keys = await db.api_keys.find(
            {"user_id": payload["sub"], "revoked": False},
            {"_id": 0, "key": 0}
        ).to_list(50)
        
        return [
            APIKeyResponse(
                id=k["id"],
                name=k["name"],
                key_preview=k["key_preview"],
                permissions=k.get("permissions", ["read"]),
                last_used=datetime.fromisoformat(k["last_used"]) if k.get("last_used") else None,
                created_at=datetime.fromisoformat(k["created_at"])
            )
            for k in keys
        ]
    
    @settings_router.post("/api-keys")
    async def create_api_key(
        data: APIKeyCreate,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        # Generate API key
        key = f"sk_live_{secrets.token_urlsafe(32)}"
        key_hash = hash_password(key)
        
        api_key = {
            "id": str(uuid.uuid4()),
            "user_id": payload["sub"],
            "tenant_id": payload["tenant_id"],
            "name": data.name,
            "key_hash": key_hash,
            "key_preview": f"{key[:12]}...{key[-4:]}",
            "permissions": data.permissions,
            "revoked": False,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_used": None
        }
        
        await db.api_keys.insert_one(api_key)
        
        # Return full key only once
        return {
            "id": api_key["id"],
            "name": api_key["name"],
            "key": key,  # Only shown once!
            "permissions": api_key["permissions"],
            "message": "Save this key - it won't be shown again!"
        }
    
    @settings_router.delete("/api-keys/{key_id}")
    async def revoke_api_key(
        key_id: str,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        result = await db.api_keys.update_one(
            {"id": key_id, "user_id": payload["sub"]},
            {"$set": {"revoked": True, "revoked_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="API key not found")
        
        return {"message": "API key revoked"}
    
    # ============== DATA MANAGEMENT ==============
    @settings_router.post("/export-data")
    async def request_data_export(
        data: DataExportRequest,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        
        export_data = {}
        
        if data.include_artists:
            artists = await db.artists.find(
                {"tenant_id": payload["tenant_id"]},
                {"_id": 0}
            ).to_list(10000)
            export_data["artists"] = artists
        
        if data.include_projects:
            projects = await db.projects.find(
                {"tenant_id": payload["tenant_id"]},
                {"_id": 0}
            ).to_list(10000)
            export_data["projects"] = projects
        
        if data.include_documents:
            documents = await db.documents.find(
                {"tenant_id": payload["tenant_id"]},
                {"_id": 0}
            ).to_list(10000)
            export_data["documents"] = documents
        
        return export_data
    
    @settings_router.delete("/delete-account")
    async def delete_account(
        confirm: bool = False,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        """Delete user account and optionally all data"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        if not confirm:
            raise HTTPException(status_code=400, detail="Must confirm account deletion")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]})
        
        # Check if user is tenant owner
        tenant = await db.tenants.find_one({"owner_id": payload["sub"]})
        
        if tenant:
            # If owner, check if there are other users
            other_users = await db.users.count_documents({
                "tenant_id": tenant["id"],
                "id": {"$ne": payload["sub"]}
            })
            
            if other_users > 0:
                raise HTTPException(
                    status_code=400, 
                    detail="Transfer ownership or remove other team members first"
                )
            
            # Delete all tenant data
            await db.artists.delete_many({"tenant_id": tenant["id"]})
            await db.projects.delete_many({"tenant_id": tenant["id"]})
            await db.partners.delete_many({"tenant_id": tenant["id"]})
            await db.documents.delete_many({"tenant_id": tenant["id"]})
            await db.tenants.delete_one({"id": tenant["id"]})
        
        # Delete user sessions and data
        await db.sessions.delete_many({"user_id": payload["sub"]})
        await db.api_keys.delete_many({"user_id": payload["sub"]})
        await db.users.delete_one({"id": payload["sub"]})
        
        return {"message": "Account deleted successfully"}
    
    return settings_router
