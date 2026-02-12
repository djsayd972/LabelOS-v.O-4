# Artist Invitation System for LabelOS
# Handles artist invites, acceptance, and role permissions
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid
import secrets

# Import real email service
from email_service import email_service

invite_router = APIRouter(prefix="/api/invite", tags=["invitations"])
security = HTTPBearer(auto_error=False)

# ============== ARTIST PERMISSIONS ==============
ARTIST_PERMISSIONS = {
    "can_view_projects": True,
    "can_upload_assets": True,
    "can_validate_tasks": True,
    "can_view_own_profile": True,
    "can_access_billing": False,
    "can_access_settings": False,
    "can_invite_others": False,
    "can_delete_data": False,
    "can_manage_team": False,
    "can_create_artists": False,
    "can_create_projects": False
}

# ============== MODELS ==============
class ArtistInvite(BaseModel):
    email: EmailStr
    artist_name: str = Field(..., min_length=2)
    message: Optional[str] = None

class TeamInvite(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=2)
    role: str = Field(..., pattern="^(manager|viewer|artist)$")
    message: Optional[str] = None

class InviteAccept(BaseModel):
    token: str
    name: str = Field(..., min_length=2)
    password: str = Field(..., min_length=8)

class InviteResponse(BaseModel):
    id: str
    email: str
    artist_name: str
    status: str
    invite_link: str
    expires_at: str
    created_at: str

# ============== ROUTES FACTORY ==============
def create_invite_routes(db):
    from auth_enhanced import decode_token, hash_password, create_access_token, create_refresh_token
    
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
    
    def can_invite_artists(user: dict) -> bool:
        """Check if user can invite artists"""
        return user.get("role") in ["admin", "super_admin", "owner"] or user.get("user_type") == "owner"
    
    @invite_router.post("/artist", response_model=InviteResponse)
    async def invite_artist(
        data: ArtistInvite,
        user: dict = Depends(get_current_user)
    ):
        """Invite an artist to the workspace"""
        # Check permission
        if not can_invite_artists(user):
            raise HTTPException(status_code=403, detail="You don't have permission to invite artists")
        
        tenant_id = user.get("tenant_id")
        
        # Get workspace
        workspace = await db.tenants.find_one({"id": tenant_id}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Check if email already invited or registered
        existing_invite = await db.invitations.find_one({
            "email": data.email,
            "tenant_id": tenant_id,
            "status": "pending"
        })
        if existing_invite:
            raise HTTPException(status_code=400, detail="This email has already been invited")
        
        existing_user = await db.users.find_one({"email": data.email, "tenant_id": tenant_id})
        if existing_user:
            raise HTTPException(status_code=400, detail="This email is already registered in your workspace")
        
        # Check artist limit
        artist_count = await db.users.count_documents({"tenant_id": tenant_id, "user_type": "artist"})
        limits = workspace.get("settings", {})
        max_artists = limits.get("max_artists", 5)
        
        if artist_count >= max_artists:
            raise HTTPException(
                status_code=403, 
                detail=f"Artist limit reached ({artist_count}/{max_artists}). Upgrade your plan."
            )
        
        # Create invitation
        invite_id = str(uuid.uuid4())
        invite_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        
        invitation = {
            "id": invite_id,
            "tenant_id": tenant_id,
            "email": data.email,
            "artist_name": data.artist_name,
            "role": "artist",
            "user_type": "artist",
            "token": invite_token,
            "invited_by": user["id"],
            "inviter_name": user["name"],
            "message": data.message,
            "status": "pending",
            "expires_at": expires_at.isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.invitations.insert_one(invitation)
        
        # Generate invite link (frontend URL)
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        invite_link = f"{frontend_url}/invite/accept?token={invite_token}"
        
        # Send real email
        email_result = await email_service.send_invitation_email(
            to_email=data.email,
            invite_link=invite_link,
            inviter_name=user["name"],
            workspace_name=workspace["name"],
            role="artist"
        )
        
        if not email_result.get("success"):
            print(f"Warning: Email failed to send: {email_result.get('error')}")
        
        return InviteResponse(
            id=invite_id,
            email=data.email,
            artist_name=data.artist_name,
            status="pending",
            invite_link=invite_link,
            expires_at=expires_at.isoformat(),
            created_at=invitation["created_at"]
        )
    
    @invite_router.get("/pending")
    async def get_pending_invites(user: dict = Depends(get_current_user)):
        """Get all pending invitations for the workspace"""
        if not can_invite_artists(user):
            raise HTTPException(status_code=403, detail="You don't have permission to view invitations")
        
        invites = await db.invitations.find(
            {"tenant_id": user["tenant_id"], "status": "pending"},
            {"_id": 0, "token": 0}  # Don't expose token
        ).to_list(100)
        
        return {"invitations": invites}
    
    @invite_router.post("/team")
    async def invite_team_member(
        data: TeamInvite,
        user: dict = Depends(get_current_user)
    ):
        """Invite a team member (manager, viewer) to the workspace"""
        # Check permission - only admin can invite
        if user.get("role") not in ["admin", "super_admin", "owner"]:
            raise HTTPException(status_code=403, detail="Only admins can invite team members")
        
        tenant_id = user.get("tenant_id")
        
        # Get workspace
        workspace = await db.tenants.find_one({"id": tenant_id}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Check if email already invited or registered
        existing_invite = await db.invitations.find_one({
            "email": data.email,
            "tenant_id": tenant_id,
            "status": "pending"
        })
        if existing_invite:
            raise HTTPException(status_code=400, detail="This email has already been invited")
        
        existing_user = await db.users.find_one({"email": data.email, "tenant_id": tenant_id})
        if existing_user:
            raise HTTPException(status_code=400, detail="This email is already registered in your workspace")
        
        # Check user limit
        user_count = await db.users.count_documents({"tenant_id": tenant_id})
        limits = workspace.get("settings", {})
        max_users = limits.get("max_users", 5)
        
        if user_count >= max_users:
            raise HTTPException(
                status_code=403, 
                detail=f"Team member limit reached ({user_count}/{max_users}). Upgrade your plan."
            )
        
        # Create invitation
        invite_id = str(uuid.uuid4())
        invite_token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        
        invitation = {
            "id": invite_id,
            "tenant_id": tenant_id,
            "email": data.email,
            "artist_name": data.name,  # Using same field for consistency
            "role": data.role,
            "user_type": "team" if data.role != "artist" else "artist",
            "token": invite_token,
            "invited_by": user["id"],
            "inviter_name": user["name"],
            "message": data.message,
            "status": "pending",
            "expires_at": expires_at.isoformat(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.invitations.insert_one(invitation)
        
        # Generate invite link
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        invite_link = f"{frontend_url}/invite/accept?token={invite_token}"
        
        # Send real email
        email_result = await email_service.send_invitation_email(
            to_email=data.email,
            invite_link=invite_link,
            inviter_name=user["name"],
            workspace_name=workspace["name"],
            role=data.role
        )
        
        if not email_result.get("success"):
            print(f"Warning: Email failed to send: {email_result.get('error')}")
        
        return {
            "id": invite_id,
            "email": data.email,
            "name": data.name,
            "role": data.role,
            "status": "pending",
            "invite_link": invite_link,
            "email_sent": email_result.get("success", False),
            "expires_at": expires_at.isoformat()
        }
    
    @invite_router.delete("/{invite_id}")
    async def cancel_invite(invite_id: str, user: dict = Depends(get_current_user)):
        """Cancel a pending invitation"""
        if not can_invite_artists(user):
            raise HTTPException(status_code=403, detail="You don't have permission to cancel invitations")
        
        result = await db.invitations.update_one(
            {"id": invite_id, "tenant_id": user["tenant_id"], "status": "pending"},
            {"$set": {"status": "cancelled", "cancelled_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Invitation not found or already processed")
        
        return {"message": "Invitation cancelled"}
    
    @invite_router.post("/{invite_id}/resend")
    async def resend_invite(invite_id: str, user: dict = Depends(get_current_user)):
        """Resend an invitation email"""
        if not can_invite_artists(user):
            raise HTTPException(status_code=403, detail="You don't have permission to resend invitations")
        
        invite = await db.invitations.find_one({
            "id": invite_id,
            "tenant_id": user["tenant_id"],
            "status": "pending"
        })
        
        if not invite:
            raise HTTPException(status_code=404, detail="Invitation not found")
        
        workspace = await db.tenants.find_one({"id": user["tenant_id"]}, {"_id": 0})
        
        # Generate new token and extend expiry
        new_token = secrets.token_urlsafe(32)
        new_expires = datetime.now(timezone.utc) + timedelta(days=7)
        
        await db.invitations.update_one(
            {"id": invite_id},
            {"$set": {
                "token": new_token,
                "expires_at": new_expires.isoformat(),
                "resent_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        invite_link = f"{frontend_url}/invite/accept?token={new_token}"
        
        # Send real email
        email_result = await email_service.send_invitation_email(
            to_email=invite["email"],
            invite_link=invite_link,
            inviter_name=user["name"],
            workspace_name=workspace["name"],
            role=invite.get("role", "artist")
        )
        
        if not email_result.get("success"):
            print(f"Warning: Email failed to send: {email_result.get('error')}")
        
        return {"message": "Invitation resent", "invite_link": invite_link}
    
    @invite_router.get("/validate/{token}")
    async def validate_invite_token(token: str):
        """Validate an invitation token (public endpoint)"""
        invite = await db.invitations.find_one({"token": token}, {"_id": 0})
        
        if not invite:
            raise HTTPException(status_code=404, detail="Invalid invitation")
        
        if invite["status"] != "pending":
            raise HTTPException(status_code=400, detail=f"Invitation already {invite['status']}")
        
        expires = datetime.fromisoformat(invite["expires_at"])
        if expires < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Invitation has expired")
        
        # Get workspace name
        workspace = await db.tenants.find_one({"id": invite["tenant_id"]}, {"_id": 0, "name": 1})
        
        return {
            "valid": True,
            "email": invite["email"],
            "artist_name": invite["artist_name"],
            "workspace_name": workspace["name"] if workspace else "Unknown",
            "inviter_name": invite.get("inviter_name", "Team"),
            "expires_at": invite["expires_at"]
        }
    
    @invite_router.post("/accept")
    async def accept_invite(request: Request, data: InviteAccept):
        """Accept an invitation and create artist account"""
        invite = await db.invitations.find_one({"token": data.token, "status": "pending"})
        
        if not invite:
            raise HTTPException(status_code=404, detail="Invalid or expired invitation")
        
        expires = datetime.fromisoformat(invite["expires_at"])
        if expires < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Invitation has expired")
        
        # Check if email already registered
        existing = await db.users.find_one({"email": invite["email"]})
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered. Please login instead.")
        
        # Get workspace
        workspace = await db.tenants.find_one({"id": invite["tenant_id"]}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace no longer exists")
        
        # Create artist user
        user_id = str(uuid.uuid4())
        user = {
            "id": user_id,
            "email": invite["email"],
            "name": data.name,
            "password": hash_password(data.password),
            "role": "artist",
            "user_type": "artist",
            "artist_name": invite["artist_name"],
            "tenant_id": invite["tenant_id"],
            "email_verified": True,
            "subscription_status": workspace.get("subscription_status", "trialing"),
            "permissions": ARTIST_PERMISSIONS,
            "invited_by": invite["invited_by"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "needs_onboarding": False  # Artists skip onboarding
        }
        
        await db.users.insert_one(user)
        
        # Mark invitation as accepted
        await db.invitations.update_one(
            {"token": data.token},
            {"$set": {
                "status": "accepted",
                "accepted_by": user_id,
                "accepted_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Create session
        session_id = str(uuid.uuid4())
        session = {
            "session_id": session_id,
            "user_id": user_id,
            "tenant_id": invite["tenant_id"],
            "device": "Web",
            "ip_address": request.client.host if request.client else "Unknown",
            "user_agent": request.headers.get("user-agent", "Unknown")[:200],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_active": datetime.now(timezone.utc).isoformat(),
            "revoked": False
        }
        await db.sessions.insert_one(session)
        
        # Create tokens
        access_token = create_access_token(user_id, user["email"], user["role"], invite["tenant_id"], session_id)
        refresh_token = create_refresh_token(user_id, session_id)
        
        return {
            "message": "Welcome to LabelOS!",
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": {
                "id": user_id,
                "email": user["email"],
                "name": user["name"],
                "role": user["role"],
                "user_type": user["user_type"],
                "artist_name": user["artist_name"],
                "tenant_id": invite["tenant_id"],
                "workspace_name": workspace["name"]
            }
        }
    
    @invite_router.get("/artist/permissions")
    async def get_artist_permissions(user: dict = Depends(get_current_user)):
        """Get current user's permissions"""
        if user.get("role") == "artist" or user.get("user_type") == "artist":
            return {"permissions": ARTIST_PERMISSIONS}
        
        # Non-artists have all permissions
        return {"permissions": {k: True for k in ARTIST_PERMISSIONS.keys()}}
    
    return invite_router
