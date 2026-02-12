# Workspace Membership System for LabelOS
# Professional access-controlled workspace OS architecture
# Users belong to workspaces via memberships, trial is workspace-level only

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import secrets
import bcrypt

membership_router = APIRouter(prefix="/api/workspaces", tags=["workspace-membership"])
admin_membership_router = APIRouter(prefix="/api/admin/memberships", tags=["admin-membership"])
security = HTTPBearer(auto_error=False)

# ============== ENUMS ==============

class MembershipStatus(str, Enum):
    INVITED = "INVITED"       # Invitation sent, waiting for user to activate
    PENDING = "PENDING"       # User requested access, waiting for admin approval
    ACTIVE = "ACTIVE"         # Full access
    SUSPENDED = "SUSPENDED"   # Temporarily blocked
    REMOVED = "REMOVED"       # No longer a member

class WorkspaceSubscriptionStatus(str, Enum):
    TRIAL = "trial"
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"

class SystemRole(str, Enum):
    SYSTEM_ADMIN = "SYSTEM_ADMIN"       # Full control
    LABEL_ADMIN = "LABEL_ADMIN"         # Workspace admin
    OPS_MANAGER = "OPS_MANAGER"         # Operations manager
    CREATIVE_USER = "CREATIVE_USER"     # Creative team
    ARTIST_USER = "ARTIST_USER"         # Artists
    FINANCE_RESTRICT = "FINANCE_RESTRICT"  # Finance only
    PARTNER_VIEW = "PARTNER_VIEW"       # External read-only

# ============== ROLE PERMISSIONS ==============

ROLE_PERMISSIONS = {
    SystemRole.SYSTEM_ADMIN: {
        "can_manage_workspace": True,
        "can_manage_members": True,
        "can_manage_billing": True,
        "can_view_audit": True,
        "can_export_data": True,
        "can_delete_workspace": True,
        "can_approve_requests": True,
        "can_suspend_users": True,
        "can_reset_passwords": True,
        "can_archive_users": True,
        "modules": ["*"]
    },
    SystemRole.LABEL_ADMIN: {
        "can_manage_workspace": True,
        "can_manage_members": True,
        "can_manage_billing": False,
        "can_view_audit": True,
        "can_export_data": True,
        "can_delete_workspace": False,
        "can_approve_requests": True,
        "can_suspend_users": True,
        "can_reset_passwords": True,
        "can_archive_users": False,
        "modules": ["PMS", "DSP_OPS", "LEGAL_VAULT", "TEAM_MATRIX", "TASKS", "PLANNING", "CONTACTS", "DOCUMENTS"]
    },
    SystemRole.OPS_MANAGER: {
        "can_manage_workspace": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_export_data": True,
        "can_delete_workspace": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_reset_passwords": False,
        "can_archive_users": False,
        "modules": ["PMS", "DSP_OPS", "TASKS", "PLANNING", "CONTACTS"]
    },
    SystemRole.CREATIVE_USER: {
        "can_manage_workspace": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_export_data": False,
        "can_delete_workspace": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_reset_passwords": False,
        "can_archive_users": False,
        "modules": ["TASKS", "PLANNING", "DOCUMENTS"]
    },
    SystemRole.ARTIST_USER: {
        "can_manage_workspace": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_export_data": False,
        "can_delete_workspace": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_reset_passwords": False,
        "can_archive_users": False,
        "modules": ["TASKS", "PLANNING"]
    },
    SystemRole.FINANCE_RESTRICT: {
        "can_manage_workspace": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_export_data": True,
        "can_delete_workspace": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_reset_passwords": False,
        "can_archive_users": False,
        "modules": ["LEGAL_VAULT", "DOCUMENTS", "FINANCE"]
    },
    SystemRole.PARTNER_VIEW: {
        "can_manage_workspace": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_export_data": False,
        "can_delete_workspace": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_reset_passwords": False,
        "can_archive_users": False,
        "modules": []  # Read-only limited
    }
}

# ============== MODELS ==============

class InviteMemberRequest(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    role: SystemRole = SystemRole.PARTNER_VIEW
    department: Optional[str] = None  # Team/department name

class RequestAccessRequest(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    message: Optional[str] = None

class ActivateAccountRequest(BaseModel):
    token: str
    password: str = Field(..., min_length=10)
    password_confirm: str

class ApproveMemberRequest(BaseModel):
    role: Optional[SystemRole] = None
    department: Optional[str] = None  # Team/department name

class MembershipResponse(BaseModel):
    id: str
    workspace_id: str
    user_id: Optional[str]
    display_name: str
    email: Optional[str]
    role: str
    status: str
    invited_by: Optional[str]
    approved_by: Optional[str]
    created_at: str
    updated_at: str

# ============== HELPER FUNCTIONS ==============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def generate_invite_token() -> str:
    return secrets.token_urlsafe(32)

# ============== ROUTES FACTORY ==============

def create_membership_routes(db):
    from auth_enhanced import decode_token, create_access_token, create_refresh_token
    
    # ============== AUTH HELPERS ==============
    
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Check if user is active
        if user.get("is_active") == False:
            raise HTTPException(status_code=403, detail="Account is deactivated")
        if user.get("archived") == True:
            raise HTTPException(status_code=403, detail="Account is archived")
        
        return user
    
    async def get_user_membership(user: dict, workspace_id: str) -> Optional[dict]:
        """Get user's membership in a specific workspace"""
        membership = await db.workspace_memberships.find_one({
            "user_id": user["id"],
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value
        }, {"_id": 0})
        return membership
    
    async def require_active_membership(user: dict, workspace_id: str) -> dict:
        """Require user has active membership in workspace"""
        membership = await get_user_membership(user, workspace_id)
        if not membership:
            raise HTTPException(status_code=403, detail="No active membership in this workspace")
        return membership
    
    async def require_permission(user: dict, workspace_id: str, permission: str) -> dict:
        """Require user has specific permission in workspace"""
        membership = await require_active_membership(user, workspace_id)
        role = SystemRole(membership["role"])
        perms = ROLE_PERMISSIONS.get(role, {})
        
        if not perms.get(permission, False):
            raise HTTPException(status_code=403, detail=f"Permission denied: {permission}")
        
        return membership
    
    async def get_workspace(workspace_id: str) -> dict:
        """Get workspace by ID"""
        workspace = await db.tenants.find_one({"id": workspace_id}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        return workspace
    
    # ============== WORKSPACE ENDPOINTS ==============
    
    @membership_router.get("/{workspace_id}")
    async def get_workspace_info(
        workspace_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get workspace information"""
        await require_active_membership(user, workspace_id)
        workspace = await get_workspace(workspace_id)
        
        # Count members
        member_count = await db.workspace_memberships.count_documents({
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value
        })
        
        return {
            "id": workspace["id"],
            "name": workspace.get("name"),
            "subscription_status": workspace.get("subscription_status", "trial"),
            "trial_ends_at": workspace.get("trial_ends_at"),
            "member_count": member_count,
            "created_at": workspace.get("created_at")
        }
    
    @membership_router.get("/{workspace_id}/subscription")
    async def get_workspace_subscription(
        workspace_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get workspace subscription status (trial is workspace-level only)"""
        membership = await require_active_membership(user, workspace_id)
        workspace = await get_workspace(workspace_id)
        
        subscription_status = workspace.get("subscription_status", "trial")
        trial_ends_at = workspace.get("trial_ends_at")
        
        # Normalize status (both "trial" and "trialing" mean trial)
        is_trial = subscription_status in ["trial", "trialing"]
        
        # Check if trial expired
        if is_trial and trial_ends_at:
            try:
                trial_end = datetime.fromisoformat(trial_ends_at.replace("Z", "+00:00"))
                if datetime.now(timezone.utc) > trial_end:
                    subscription_status = "expired"
                    is_trial = False
                    await db.tenants.update_one(
                        {"id": workspace_id},
                        {"$set": {"subscription_status": "expired"}}
                    )
            except:
                pass
        
        return {
            "workspace_id": workspace_id,
            "subscription_status": subscription_status,
            "subscription_plan": workspace.get("subscription_plan"),
            "trial_ends_at": trial_ends_at,
            "is_trial": is_trial,
            "is_active": subscription_status in ["trial", "trialing", "active"]
        }
    
    # ============== INVITE MEMBER (FLOW B) ==============
    
    @membership_router.post("/{workspace_id}/invite")
    async def invite_member(
        workspace_id: str,
        data: InviteMemberRequest,
        user: dict = Depends(get_current_user)
    ):
        """
        Invite a member to workspace (no email dependency).
        Admin sends invite, gets token to share manually.
        """
        # Check permission
        await require_permission(user, workspace_id, "can_manage_members")
        workspace = await get_workspace(workspace_id)
        
        # Check if email already has membership
        if data.email:
            existing = await db.workspace_memberships.find_one({
                "workspace_id": workspace_id,
                "email": data.email,
                "status": {"$in": [MembershipStatus.INVITED.value, MembershipStatus.ACTIVE.value]}
            })
            if existing:
                raise HTTPException(status_code=400, detail="This email already has a membership or pending invite")
        
        # Create membership with INVITED status
        membership_id = str(uuid.uuid4())
        invite_token = generate_invite_token()
        now = datetime.now(timezone.utc).isoformat()
        
        membership = {
            "id": membership_id,
            "workspace_id": workspace_id,
            "user_id": None,  # Will be set when user activates
            "display_name": data.display_name,
            "email": data.email,
            "role": data.role.value,
            "department": data.department,  # Team/department
            "status": MembershipStatus.INVITED.value,
            "invite_token": invite_token,
            "invited_by": user["id"],
            "invited_by_name": user.get("name"),
            "approved_by": None,
            "created_at": now,
            "updated_at": now,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        }
        
        await db.workspace_memberships.insert_one(membership)
        
        # Generate activation URL
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        activation_url = f"{frontend_url}/activate?token={invite_token}"
        
        return {
            "membership_id": membership_id,
            "display_name": data.display_name,
            "role": data.role.value,
            "status": MembershipStatus.INVITED.value,
            "invite_token": invite_token,
            "activation_url": activation_url,
            "workspace_name": workspace.get("name"),
            "message": "Share this activation URL with the user. No email required."
        }
    
    # ============== REQUEST ACCESS (FLOW C) ==============
    
    @membership_router.post("/{workspace_id}/request-access")
    async def request_access(
        workspace_id: str,
        data: RequestAccessRequest
    ):
        """
        Request access to a workspace.
        Creates PENDING membership for admin to approve.
        """
        workspace = await get_workspace(workspace_id)
        
        # Check if already has membership
        existing = await db.workspace_memberships.find_one({
            "workspace_id": workspace_id,
            "email": data.email,
            "status": {"$in": [
                MembershipStatus.PENDING.value,
                MembershipStatus.ACTIVE.value,
                MembershipStatus.INVITED.value
            ]}
        })
        if existing:
            raise HTTPException(status_code=400, detail="You already have a membership or pending request")
        
        # Create PENDING membership
        membership_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        membership = {
            "id": membership_id,
            "workspace_id": workspace_id,
            "user_id": None,
            "display_name": data.display_name,
            "email": data.email,
            "role": SystemRole.PARTNER_VIEW.value,  # Default role, admin can change
            "status": MembershipStatus.PENDING.value,
            "request_message": data.message,
            "invited_by": None,
            "approved_by": None,
            "created_at": now,
            "updated_at": now
        }
        
        await db.workspace_memberships.insert_one(membership)
        
        return {
            "membership_id": membership_id,
            "status": MembershipStatus.PENDING.value,
            "message": "Your access request has been submitted. An admin will review it."
        }
    
    # ============== ACTIVATE ACCOUNT ==============
    
    @membership_router.post("/activate")
    async def activate_account(
        request: Request,
        data: ActivateAccountRequest
    ):
        """
        Activate account using invite token.
        Creates user account and activates membership.
        """
        if data.password != data.password_confirm:
            raise HTTPException(status_code=400, detail="Passwords do not match")
        
        # Find membership by token
        membership = await db.workspace_memberships.find_one({
            "invite_token": data.token,
            "status": MembershipStatus.INVITED.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Invalid or expired invitation token")
        
        # Check expiration
        expires_at = membership.get("expires_at")
        if expires_at:
            try:
                expires = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
                if datetime.now(timezone.utc) > expires:
                    raise HTTPException(status_code=400, detail="Invitation has expired")
            except ValueError:
                pass
        
        # Get workspace
        workspace = await get_workspace(membership["workspace_id"])
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Check if user already exists
        existing_user = None
        if membership.get("email"):
            existing_user = await db.users.find_one({"email": membership["email"]})
        
        if existing_user:
            user_id = existing_user["id"]
            # Update existing user with workspace assignment
            await db.users.update_one(
                {"id": user_id},
                {"$set": {
                    "is_active": True,
                    "tenant_id": membership["workspace_id"],
                    "system_role": membership["role"],
                    "role": membership["role"].lower().replace("_", "-"),
                    "department": membership.get("department"),
                    "updated_at": now
                }}
            )
        else:
            # Create new user with full workspace assignment
            user_id = str(uuid.uuid4())
            user = {
                "id": user_id,
                "email": membership.get("email"),
                "name": membership["display_name"],
                "display_name": membership["display_name"],
                "password": hash_password(data.password),
                "role": membership["role"].lower().replace("_", "-"),
                "system_role": membership["role"],
                "tenant_id": membership["workspace_id"],  # Assign to workspace
                "department": membership.get("department"),  # Team/department
                "is_active": True,
                "archived": False,
                "email_verified": True,
                "created_at": now,
                "updated_at": now,
                "activated_at": now
            }
            await db.users.insert_one(user)
        
        # Activate membership
        await db.workspace_memberships.update_one(
            {"id": membership["id"]},
            {"$set": {
                "user_id": user_id,
                "status": MembershipStatus.ACTIVE.value,
                "activated_at": now,
                "updated_at": now,
                "invite_token": None  # Clear token after use
            }}
        )
        
        # Create session
        session_id = str(uuid.uuid4())
        session = {
            "session_id": session_id,
            "user_id": user_id,
            "tenant_id": membership["workspace_id"],
            "device": "Web",
            "ip_address": request.client.host if request.client else "Unknown",
            "user_agent": request.headers.get("user-agent", "Unknown")[:200],
            "created_at": now,
            "last_active": now,
            "revoked": False
        }
        await db.sessions.insert_one(session)
        
        # Create tokens
        access_token = create_access_token(
            user_id,
            membership.get("email", ""),
            membership["role"].lower().replace("_", "-"),
            membership["workspace_id"],
            session_id
        )
        refresh_token = create_refresh_token(user_id, session_id)
        
        return {
            "message": "Account activated successfully",
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": {
                "id": user_id,
                "name": membership["display_name"],
                "email": membership.get("email"),
                "role": membership["role"],
                "system_role": membership["role"],
                "department": membership.get("department"),
                "workspace_id": membership["workspace_id"],
                "workspace_name": workspace.get("name")
            }
        }
    
    # ============== LIST MEMBERS ==============
    
    @membership_router.get("/{workspace_id}/members")
    async def list_members(
        workspace_id: str,
        status: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """List all members of a workspace"""
        await require_active_membership(user, workspace_id)
        
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status.upper()
        
        memberships = await db.workspace_memberships.find(
            query,
            {"_id": 0, "invite_token": 0}
        ).sort("created_at", -1).to_list(500)
        
        return {"members": memberships, "count": len(memberships)}
    
    # ============== MY MEMBERSHIPS ==============
    
    @membership_router.get("/my/memberships")
    async def get_my_memberships(user: dict = Depends(get_current_user)):
        """Get all workspaces the current user is a member of"""
        memberships = await db.workspace_memberships.find(
            {"user_id": user["id"]},
            {"_id": 0, "invite_token": 0}
        ).to_list(100)
        
        # Enrich with workspace info
        result = []
        for m in memberships:
            workspace = await db.tenants.find_one({"id": m["workspace_id"]}, {"_id": 0})
            result.append({
                **m,
                "workspace_name": workspace.get("name") if workspace else "Unknown",
                "workspace_subscription": workspace.get("subscription_status") if workspace else None
            })
        
        return {"memberships": result, "count": len(result)}
    
    # ============== ADMIN ENDPOINTS ==============
    
    @admin_membership_router.get("")
    async def admin_list_memberships(
        status: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """Admin: List all memberships in user's workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace context")
        
        await require_permission(user, workspace_id, "can_manage_members")
        
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status.upper()
        
        memberships = await db.workspace_memberships.find(
            query,
            {"_id": 0}
        ).sort("created_at", -1).to_list(500)
        
        return {"memberships": memberships, "count": len(memberships)}
    
    @admin_membership_router.get("/pending")
    async def admin_list_pending(user: dict = Depends(get_current_user)):
        """Admin: List pending access requests"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace context")
        
        await require_permission(user, workspace_id, "can_approve_requests")
        
        memberships = await db.workspace_memberships.find(
            {
                "workspace_id": workspace_id,
                "status": MembershipStatus.PENDING.value
            },
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
        
        return {"pending": memberships, "count": len(memberships)}
    
    @admin_membership_router.post("/{membership_id}/approve")
    async def admin_approve_membership(
        membership_id: str,
        data: Optional[ApproveMemberRequest] = None,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Approve a pending membership request"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_approve_requests")
        
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id,
            "status": MembershipStatus.PENDING.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Pending membership not found")
        
        now = datetime.now(timezone.utc).isoformat()
        invite_token = generate_invite_token()
        
        update = {
            "status": MembershipStatus.INVITED.value,  # Now needs to activate
            "approved_by": user["id"],
            "approved_at": now,
            "updated_at": now,
            "invite_token": invite_token,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        }
        
        if data and data.role:
            update["role"] = data.role.value
        
        if data and data.department:
            update["department"] = data.department
        
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": update}
        )
        
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        activation_url = f"{frontend_url}/activate?token={invite_token}"
        
        return {
            "message": "Membership approved",
            "membership_id": membership_id,
            "status": MembershipStatus.INVITED.value,
            "activation_url": activation_url
        }
    
    @admin_membership_router.post("/{membership_id}/reject")
    async def admin_reject_membership(
        membership_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Reject a pending membership request"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_approve_requests")
        
        result = await db.workspace_memberships.update_one(
            {
                "id": membership_id,
                "workspace_id": workspace_id,
                "status": MembershipStatus.PENDING.value
            },
            {"$set": {
                "status": MembershipStatus.REMOVED.value,
                "rejected_by": user["id"],
                "rejected_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Pending membership not found")
        
        return {"message": "Membership request rejected"}
    
    @admin_membership_router.post("/{membership_id}/suspend")
    async def admin_suspend_membership(
        membership_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Suspend an active membership"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_suspend_users")
        
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Active membership not found")
        
        # Cannot suspend yourself
        if membership.get("user_id") == user["id"]:
            raise HTTPException(status_code=400, detail="Cannot suspend your own membership")
        
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "status": MembershipStatus.SUSPENDED.value,
                "suspended_by": user["id"],
                "suspended_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Revoke user's sessions for this workspace
        if membership.get("user_id"):
            await db.sessions.update_many(
                {"user_id": membership["user_id"], "tenant_id": workspace_id},
                {"$set": {"revoked": True}}
            )
        
        return {"message": "Membership suspended", "membership_id": membership_id}
    
    @admin_membership_router.post("/{membership_id}/unsuspend")
    async def admin_unsuspend_membership(
        membership_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Unsuspend a suspended membership"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_suspend_users")
        
        result = await db.workspace_memberships.update_one(
            {
                "id": membership_id,
                "workspace_id": workspace_id,
                "status": MembershipStatus.SUSPENDED.value
            },
            {"$set": {
                "status": MembershipStatus.ACTIVE.value,
                "unsuspended_by": user["id"],
                "unsuspended_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Suspended membership not found")
        
        return {"message": "Membership unsuspended"}
    
    @admin_membership_router.post("/{membership_id}/remove")
    async def admin_remove_membership(
        membership_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Remove a member from workspace"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_manage_members")
        
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Membership not found")
        
        # Cannot remove yourself
        if membership.get("user_id") == user["id"]:
            raise HTTPException(status_code=400, detail="Cannot remove your own membership")
        
        # Cannot remove SYSTEM_ADMIN
        if membership.get("role") == SystemRole.SYSTEM_ADMIN.value:
            raise HTTPException(status_code=403, detail="Cannot remove SYSTEM_ADMIN")
        
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "status": MembershipStatus.REMOVED.value,
                "removed_by": user["id"],
                "removed_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Revoke user's sessions
        if membership.get("user_id"):
            await db.sessions.update_many(
                {"user_id": membership["user_id"], "tenant_id": workspace_id},
                {"$set": {"revoked": True}}
            )
        
        return {"message": "Member removed from workspace"}
    
    @admin_membership_router.post("/{membership_id}/change-role")
    async def admin_change_role(
        membership_id: str,
        data: ApproveMemberRequest,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Change a member's role"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_manage_members")
        
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Active membership not found")
        
        # Cannot change your own role
        if membership.get("user_id") == user["id"]:
            raise HTTPException(status_code=400, detail="Cannot change your own role")
        
        # Only SYSTEM_ADMIN can assign SYSTEM_ADMIN
        if data.role == SystemRole.SYSTEM_ADMIN:
            my_membership = await get_user_membership(user, workspace_id)
            if my_membership.get("role") != SystemRole.SYSTEM_ADMIN.value:
                raise HTTPException(status_code=403, detail="Only SYSTEM_ADMIN can assign SYSTEM_ADMIN role")
        
        old_role = membership.get("role")
        new_role = data.role.value if data.role else old_role
        
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "role": new_role,
                "role_changed_by": user["id"],
                "role_changed_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Also update user's system_role
        if membership.get("user_id"):
            await db.users.update_one(
                {"id": membership["user_id"]},
                {"$set": {
                    "system_role": new_role,
                    "role": new_role.lower().replace("_", "-")
                }}
            )
        
        return {
            "message": "Role changed",
            "membership_id": membership_id,
            "old_role": old_role,
            "new_role": new_role
        }
    
    @admin_membership_router.post("/{membership_id}/reset-password")
    async def admin_reset_password(
        membership_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Force password reset for a member"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_reset_passwords")
        
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Active membership not found")
        
        if not membership.get("user_id"):
            raise HTTPException(status_code=400, detail="Member has no user account")
        
        # Generate reset token
        reset_token = generate_invite_token()
        
        await db.users.update_one(
            {"id": membership["user_id"]},
            {"$set": {
                "requires_password_reset": True,
                "password_reset_token": reset_token,
                "password_reset_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Revoke sessions
        await db.sessions.update_many(
            {"user_id": membership["user_id"]},
            {"$set": {"revoked": True}}
        )
        
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        reset_url = f"{frontend_url}/reset-password?token={reset_token}"
        
        return {
            "message": "Password reset initiated",
            "reset_url": reset_url,
            "note": "Share this URL with the user. No email sent."
        }
    
    @admin_membership_router.post("/{membership_id}/archive")
    async def admin_archive_user(
        membership_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Admin: Archive a user (soft delete, preserves audit history)"""
        workspace_id = user.get("tenant_id")
        await require_permission(user, workspace_id, "can_archive_users")
        
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Membership not found")
        
        if not membership.get("user_id"):
            raise HTTPException(status_code=400, detail="Member has no user account to archive")
        
        # Cannot archive yourself
        if membership.get("user_id") == user["id"]:
            raise HTTPException(status_code=400, detail="Cannot archive your own account")
        
        # Cannot archive SYSTEM_ADMIN
        if membership.get("role") == SystemRole.SYSTEM_ADMIN.value:
            raise HTTPException(status_code=403, detail="Cannot archive SYSTEM_ADMIN")
        
        # Archive user (soft delete)
        await db.users.update_one(
            {"id": membership["user_id"]},
            {"$set": {
                "is_active": False,
                "archived": True,
                "archived_by": user["id"],
                "archived_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Remove from workspace
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "status": MembershipStatus.REMOVED.value,
                "removed_by": user["id"],
                "removed_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Revoke all sessions
        await db.sessions.update_many(
            {"user_id": membership["user_id"]},
            {"$set": {"revoked": True}}
        )
        
        return {
            "message": "User archived successfully",
            "note": "User account preserved for audit history, but cannot login."
        }
    
    return membership_router, admin_membership_router

# ============== CREATE WORKSPACE OWNER (FLOW A) ==============

async def create_workspace_with_owner(db, owner_data: dict) -> dict:
    """
    Create a new workspace with the owner as SYSTEM_ADMIN.
    Called during registration.
    """
    now = datetime.now(timezone.utc).isoformat()
    
    # Create workspace (tenant)
    workspace_id = str(uuid.uuid4())
    workspace = {
        "id": workspace_id,
        "name": owner_data.get("company_name") or f"{owner_data['name']}'s Workspace",
        "owner_id": None,  # Will be updated after user creation
        "subscription_status": WorkspaceSubscriptionStatus.TRIAL.value,
        "subscription_plan": None,
        "trial_ends_at": (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(),
        "created_at": now,
        "updated_at": now,
        "settings": {
            "max_users": 5,
            "max_artists": 10,
            "max_projects": 20
        },
        "onboarding": {
            "workspace_created": True,
            "first_artist_added": False,
            "first_project_created": False,
            "team_invited": False,
            "onboarding_completed": False,
            "current_step": 1
        }
    }
    
    # Create owner user
    user_id = str(uuid.uuid4())
    user = {
        "id": user_id,
        "email": owner_data["email"],
        "name": owner_data["name"],
        "display_name": owner_data["name"],
        "password": hash_password(owner_data["password"]),
        "role": "admin",
        "system_role": SystemRole.SYSTEM_ADMIN.value,
        "tenant_id": workspace_id,
        "is_active": True,
        "archived": False,
        "email_verified": False,
        "created_at": now,
        "updated_at": now
    }
    
    workspace["owner_id"] = user_id
    
    # Create ACTIVE membership
    membership_id = str(uuid.uuid4())
    membership = {
        "id": membership_id,
        "workspace_id": workspace_id,
        "user_id": user_id,
        "display_name": owner_data["name"],
        "email": owner_data["email"],
        "role": SystemRole.SYSTEM_ADMIN.value,
        "status": MembershipStatus.ACTIVE.value,
        "invited_by": None,
        "approved_by": None,
        "created_at": now,
        "updated_at": now
    }
    
    # Save to DB
    await db.tenants.insert_one(workspace)
    await db.users.insert_one(user)
    await db.workspace_memberships.insert_one(membership)
    
    return {
        "workspace": workspace,
        "user": user,
        "membership": membership
    }
