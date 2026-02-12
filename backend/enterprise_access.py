# Enterprise Workspace Access System for LabelOS
# Strict enterprise-style access model: only admins control membership
# NO public signup to workspaces - admin-driven only

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import secrets
import bcrypt

enterprise_access_router = APIRouter(prefix="/api/enterprise", tags=["enterprise-access"])
security = HTTPBearer(auto_error=False)

# ============== ENUMS ==============

class MembershipStatus(str, Enum):
    INVITED = "INVITED"       # Admin created, waiting for activation
    PENDING = "PENDING"       # User requested access, waiting for admin
    ACTIVE = "ACTIVE"         # Full access
    SUSPENDED = "SUSPENDED"   # Temporarily blocked
    REMOVED = "REMOVED"       # No longer a member

class UserStatus(str, Enum):
    UNASSIGNED = "unassigned"   # No workspace assigned (after public signup)
    INVITED = "invited"         # Invited to a workspace, pending activation
    ACTIVE = "active"           # Active in a workspace
    SUSPENDED = "suspended"     # Account suspended
    ARCHIVED = "archived"       # Soft deleted

class SystemRole(str, Enum):
    SYSTEM_ADMIN = "SYSTEM_ADMIN"       # Full control (workspace owner)
    LABEL_ADMIN = "LABEL_ADMIN"         # Workspace admin
    OPS_MANAGER = "OPS_MANAGER"         # Operations manager
    CREATIVE_USER = "CREATIVE_USER"     # Creative team
    ARTIST_USER = "ARTIST_USER"         # Artists
    FINANCE_RESTRICT = "FINANCE_RESTRICT"  # Finance only
    PARTNER_VIEW = "PARTNER_VIEW"       # External read-only

# ============== AUDIT ACTIONS ==============

class AuditAction(str, Enum):
    CREATE_MEMBER = "CREATE_MEMBER"
    ACTIVATE_MEMBER = "ACTIVATE_MEMBER"
    REMOVE_MEMBER = "REMOVE_MEMBER"
    CHANGE_ROLE = "CHANGE_ROLE"
    APPROVE_REQUEST = "APPROVE_REQUEST"
    REJECT_REQUEST = "REJECT_REQUEST"
    SUSPEND_MEMBER = "SUSPEND_MEMBER"
    UNSUSPEND_MEMBER = "UNSUSPEND_MEMBER"
    REQUEST_ACCESS = "REQUEST_ACCESS"

# ============== ROLE PERMISSIONS ==============

ROLE_PERMISSIONS = {
    SystemRole.SYSTEM_ADMIN: {
        "can_manage_workspace": True,
        "can_create_members": True,
        "can_manage_members": True,
        "can_manage_billing": True,
        "can_view_audit": True,
        "can_approve_requests": True,
        "can_suspend_users": True,
        "can_change_admin_roles": True,  # Can modify other admins
        "level": 100
    },
    SystemRole.LABEL_ADMIN: {
        "can_manage_workspace": True,
        "can_create_members": True,
        "can_manage_members": True,
        "can_manage_billing": False,
        "can_view_audit": True,
        "can_approve_requests": True,
        "can_suspend_users": True,
        "can_change_admin_roles": False,  # Cannot modify other admins
        "level": 80
    },
    SystemRole.OPS_MANAGER: {
        "can_manage_workspace": False,
        "can_create_members": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_change_admin_roles": False,
        "level": 50
    },
    SystemRole.CREATIVE_USER: {
        "can_manage_workspace": False,
        "can_create_members": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_change_admin_roles": False,
        "level": 30
    },
    SystemRole.ARTIST_USER: {
        "can_manage_workspace": False,
        "can_create_members": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_change_admin_roles": False,
        "level": 20
    },
    SystemRole.FINANCE_RESTRICT: {
        "can_manage_workspace": False,
        "can_create_members": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_change_admin_roles": False,
        "level": 25
    },
    SystemRole.PARTNER_VIEW: {
        "can_manage_workspace": False,
        "can_create_members": False,
        "can_manage_members": False,
        "can_manage_billing": False,
        "can_view_audit": False,
        "can_approve_requests": False,
        "can_suspend_users": False,
        "can_change_admin_roles": False,
        "level": 10
    }
}

# ============== MODELS ==============

class CreateMemberRequest(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=100)
    role: SystemRole = SystemRole.PARTNER_VIEW
    email: Optional[EmailStr] = None

class ActivateAccountRequest(BaseModel):
    token: str
    password: str = Field(..., min_length=10)
    password_confirm: str

class RequestAccessRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    workspace_name: str = Field(..., min_length=2)
    message: Optional[str] = None

class ChangeRoleRequest(BaseModel):
    role: SystemRole

class MemberResponse(BaseModel):
    id: str
    workspace_id: str
    user_id: Optional[str]
    display_name: str
    email: Optional[str]
    role: str
    status: str
    created_at: str
    activated_at: Optional[str] = None

class AccessRequestResponse(BaseModel):
    id: str
    name: str
    email: str
    workspace_name: str
    message: Optional[str]
    status: str
    created_at: str

# ============== HELPER FUNCTIONS ==============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def generate_activation_token() -> str:
    return secrets.token_urlsafe(32)

# ============== ROUTES FACTORY ==============

def create_enterprise_access_routes(db):
    from auth_enhanced import decode_token, create_access_token, create_refresh_token
    
    # ============== AUDIT LOGGER ==============
    
    async def log_audit(workspace_id: str, user_id: str, action: AuditAction, 
                       target_id: str, details: dict, request: Request = None):
        """Log enterprise access actions to audit log"""
        audit_entry = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "user_id": user_id,
            "action": action.value,
            "target_id": target_id,
            "target_type": "membership",
            "details": details,
            "ip_address": request.client.host if request and request.client else "Unknown",
            "user_agent": request.headers.get("user-agent", "Unknown")[:200] if request else "Unknown",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        await db.audit_logs.insert_one(audit_entry)
    
    # ============== AUTH HELPERS ==============
    
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Get current authenticated user"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        # Check user status
        if user.get("status") == UserStatus.SUSPENDED.value:
            raise HTTPException(status_code=403, detail="Account is suspended")
        if user.get("status") == UserStatus.ARCHIVED.value:
            raise HTTPException(status_code=403, detail="Account is archived")
        
        return user
    
    async def get_active_membership(user: dict, workspace_id: str) -> dict:
        """Get user's ACTIVE membership in workspace - STRICT ENFORCEMENT"""
        membership = await db.workspace_memberships.find_one({
            "user_id": user["id"],
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value
        }, {"_id": 0})
        
        if not membership:
            raise HTTPException(
                status_code=403, 
                detail="No active workspace membership"
            )
        
        return membership
    
    async def require_permission(user: dict, workspace_id: str, permission: str) -> dict:
        """Require specific permission in workspace"""
        membership = await get_active_membership(user, workspace_id)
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
    
    # ============== USER STATUS CHECK ==============
    
    @enterprise_access_router.get("/my-status")
    async def get_my_status(user: dict = Depends(get_current_user)):
        """
        Get current user's workspace status.
        Returns information about assigned workspace or unassigned status.
        """
        user_status = user.get("status", UserStatus.UNASSIGNED.value)
        
        # Check for active memberships
        memberships = await db.workspace_memberships.find({
            "user_id": user["id"]
        }, {"_id": 0, "invite_token": 0}).to_list(10)
        
        active_memberships = [m for m in memberships if m["status"] == MembershipStatus.ACTIVE.value]
        invited_memberships = [m for m in memberships if m["status"] == MembershipStatus.INVITED.value]
        
        # Enrich with workspace info
        for m in active_memberships + invited_memberships:
            workspace = await db.tenants.find_one({"id": m["workspace_id"]}, {"_id": 0, "name": 1})
            m["workspace_name"] = workspace.get("name") if workspace else "Unknown"
        
        return {
            "user_id": user["id"],
            "email": user.get("email"),
            "name": user.get("name"),
            "status": user_status,
            "has_active_workspace": len(active_memberships) > 0,
            "has_pending_invitation": len(invited_memberships) > 0,
            "active_memberships": active_memberships,
            "pending_invitations": invited_memberships
        }
    
    # ============== ADMIN: CREATE MEMBER ==============
    
    @enterprise_access_router.post("/workspaces/{workspace_id}/admin/create-member")
    async def admin_create_member(
        workspace_id: str,
        data: CreateMemberRequest,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """
        Admin creates a new member in the workspace.
        Only SYSTEM_ADMIN or LABEL_ADMIN can create members.
        Returns activation token/URL for the new member.
        """
        # Verify permission
        membership = await require_permission(user, workspace_id, "can_create_members")
        workspace = await get_workspace(workspace_id)
        
        # Check if email already has membership in this workspace
        if data.email:
            existing = await db.workspace_memberships.find_one({
                "workspace_id": workspace_id,
                "email": data.email,
                "status": {"$in": [MembershipStatus.INVITED.value, MembershipStatus.ACTIVE.value]}
            })
            if existing:
                raise HTTPException(
                    status_code=400, 
                    detail="This email already has a membership or pending invitation"
                )
        
        # Only SYSTEM_ADMIN can create other admins
        if data.role in [SystemRole.SYSTEM_ADMIN, SystemRole.LABEL_ADMIN]:
            my_role = SystemRole(membership["role"])
            if my_role != SystemRole.SYSTEM_ADMIN:
                raise HTTPException(
                    status_code=403, 
                    detail="Only SYSTEM_ADMIN can create admin members"
                )
        
        # Create membership
        membership_id = str(uuid.uuid4())
        activation_token = generate_activation_token()
        now = datetime.now(timezone.utc).isoformat()
        
        new_membership = {
            "id": membership_id,
            "workspace_id": workspace_id,
            "user_id": None,  # Set on activation
            "display_name": data.display_name,
            "email": data.email,
            "role": data.role.value,
            "status": MembershipStatus.INVITED.value,
            "activation_token": activation_token,
            "created_by": user["id"],
            "created_by_name": user.get("name"),
            "approved_by": user["id"],  # Pre-approved by admin
            "created_at": now,
            "updated_at": now,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        }
        
        await db.workspace_memberships.insert_one(new_membership)
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.CREATE_MEMBER,
            membership_id,
            {"display_name": data.display_name, "role": data.role.value, "email": data.email},
            request
        )
        
        # Generate activation URL
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        activation_url = f"{frontend_url}/activate?token={activation_token}"
        
        return {
            "membership_id": membership_id,
            "display_name": data.display_name,
            "role": data.role.value,
            "status": MembershipStatus.INVITED.value,
            "activation_token": activation_token,
            "activation_url": activation_url,
            "workspace_name": workspace.get("name"),
            "expires_at": new_membership["expires_at"],
            "message": "Share this activation URL with the team member. No email required."
        }
    
    # ============== ACTIVATE ACCOUNT ==============
    
    @enterprise_access_router.post("/activate")
    async def activate_account(
        request: Request,
        data: ActivateAccountRequest
    ):
        """
        Activate account using activation token.
        Creates user account if needed and activates membership.
        """
        if data.password != data.password_confirm:
            raise HTTPException(status_code=400, detail="Passwords do not match")
        
        # Validate password strength
        if len(data.password) < 10:
            raise HTTPException(status_code=400, detail="Password must be at least 10 characters")
        if not any(c.isupper() for c in data.password):
            raise HTTPException(status_code=400, detail="Password must contain uppercase letter")
        if not any(c.islower() for c in data.password):
            raise HTTPException(status_code=400, detail="Password must contain lowercase letter")
        if not any(c.isdigit() for c in data.password):
            raise HTTPException(status_code=400, detail="Password must contain a number")
        
        # Find membership by token
        membership = await db.workspace_memberships.find_one({
            "activation_token": data.token,
            "status": MembershipStatus.INVITED.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Invalid or expired activation token")
        
        # Check expiration
        expires_at = membership.get("expires_at")
        if expires_at:
            try:
                expires = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
                if datetime.now(timezone.utc) > expires:
                    raise HTTPException(status_code=400, detail="Activation token has expired")
            except ValueError:
                pass
        
        workspace = await get_workspace(membership["workspace_id"])
        now = datetime.now(timezone.utc).isoformat()
        
        # Check if user already exists
        existing_user = None
        if membership.get("email"):
            existing_user = await db.users.find_one({"email": membership["email"]})
        
        if existing_user:
            user_id = existing_user["id"]
            # Update existing user
            await db.users.update_one(
                {"id": user_id},
                {"$set": {
                    "status": UserStatus.ACTIVE.value,
                    "tenant_id": membership["workspace_id"],
                    "system_role": membership["role"],
                    "updated_at": now
                }}
            )
        else:
            # Create new user
            user_id = str(uuid.uuid4())
            user = {
                "id": user_id,
                "email": membership.get("email"),
                "name": membership["display_name"],
                "display_name": membership["display_name"],
                "password": hash_password(data.password),
                "role": membership["role"].lower().replace("_", "-"),
                "system_role": membership["role"],
                "tenant_id": membership["workspace_id"],
                "status": UserStatus.ACTIVE.value,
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
                "activation_token": None  # Clear token after use
            }}
        )
        
        # Log audit
        await log_audit(
            membership["workspace_id"], user_id, AuditAction.ACTIVATE_MEMBER,
            membership["id"],
            {"display_name": membership["display_name"], "role": membership["role"]},
            request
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
                "workspace_id": membership["workspace_id"],
                "workspace_name": workspace.get("name")
            }
        }
    
    # ============== REQUEST ACCESS ==============
    
    @enterprise_access_router.post("/request-access")
    async def request_workspace_access(
        request: Request,
        data: RequestAccessRequest
    ):
        """
        User requests access to a workspace.
        Creates pending request for admin approval.
        Does NOT create user account - only a request record.
        """
        # Find workspace by name
        workspace = await db.tenants.find_one(
            {"name": {"$regex": f"^{data.workspace_name}$", "$options": "i"}},
            {"_id": 0}
        )
        
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Check for existing request
        existing = await db.access_requests.find_one({
            "workspace_id": workspace["id"],
            "email": data.email,
            "status": "pending"
        })
        
        if existing:
            raise HTTPException(status_code=400, detail="You already have a pending request for this workspace")
        
        # Create access request
        request_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        access_request = {
            "id": request_id,
            "workspace_id": workspace["id"],
            "workspace_name": workspace.get("name"),
            "name": data.name,
            "email": data.email,
            "message": data.message,
            "status": "pending",
            "created_at": now,
            "updated_at": now
        }
        
        await db.access_requests.insert_one(access_request)
        
        # Log (no workspace membership yet, log to general)
        await log_audit(
            workspace["id"], None, AuditAction.REQUEST_ACCESS,
            request_id,
            {"name": data.name, "email": data.email},
            request
        )
        
        return {
            "request_id": request_id,
            "status": "pending",
            "workspace_name": workspace.get("name"),
            "message": "Your access request has been submitted. An admin will review it."
        }
    
    # ============== ADMIN: LIST PENDING REQUESTS ==============
    
    @enterprise_access_router.get("/workspaces/{workspace_id}/admin/pending-requests")
    async def list_pending_requests(
        workspace_id: str,
        user: dict = Depends(get_current_user)
    ):
        """List pending access requests for admin review"""
        await require_permission(user, workspace_id, "can_approve_requests")
        
        requests = await db.access_requests.find(
            {"workspace_id": workspace_id, "status": "pending"},
            {"_id": 0}
        ).sort("created_at", -1).to_list(100)
        
        return {"pending_requests": requests, "count": len(requests)}
    
    # ============== ADMIN: APPROVE REQUEST ==============
    
    @enterprise_access_router.post("/workspaces/{workspace_id}/admin/approve-request/{request_id}")
    async def approve_access_request(
        workspace_id: str,
        request_id: str,
        data: Optional[ChangeRoleRequest] = None,
        request: Request = None,
        user: dict = Depends(get_current_user)
    ):
        """Approve an access request and create invitation"""
        await require_permission(user, workspace_id, "can_approve_requests")
        
        access_request = await db.access_requests.find_one({
            "id": request_id,
            "workspace_id": workspace_id,
            "status": "pending"
        })
        
        if not access_request:
            raise HTTPException(status_code=404, detail="Pending request not found")
        
        workspace = await get_workspace(workspace_id)
        now = datetime.now(timezone.utc).isoformat()
        role = data.role if data else SystemRole.PARTNER_VIEW
        
        # Create membership (INVITED status)
        membership_id = str(uuid.uuid4())
        activation_token = generate_activation_token()
        
        membership = {
            "id": membership_id,
            "workspace_id": workspace_id,
            "user_id": None,
            "display_name": access_request["name"],
            "email": access_request["email"],
            "role": role.value,
            "status": MembershipStatus.INVITED.value,
            "activation_token": activation_token,
            "created_by": user["id"],
            "approved_by": user["id"],
            "approved_at": now,
            "created_at": now,
            "updated_at": now,
            "expires_at": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
        }
        
        await db.workspace_memberships.insert_one(membership)
        
        # Update request status
        await db.access_requests.update_one(
            {"id": request_id},
            {"$set": {
                "status": "approved",
                "approved_by": user["id"],
                "approved_at": now,
                "membership_id": membership_id,
                "updated_at": now
            }}
        )
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.APPROVE_REQUEST,
            request_id,
            {"name": access_request["name"], "email": access_request["email"], "role": role.value},
            request
        )
        
        frontend_url = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
        activation_url = f"{frontend_url}/activate?token={activation_token}"
        
        return {
            "message": "Request approved",
            "membership_id": membership_id,
            "activation_url": activation_url,
            "activation_token": activation_token,
            "note": "Share this activation URL with the user."
        }
    
    # ============== ADMIN: REJECT REQUEST ==============
    
    @enterprise_access_router.post("/workspaces/{workspace_id}/admin/reject-request/{request_id}")
    async def reject_access_request(
        workspace_id: str,
        request_id: str,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Reject an access request"""
        await require_permission(user, workspace_id, "can_approve_requests")
        
        access_request = await db.access_requests.find_one({
            "id": request_id,
            "workspace_id": workspace_id,
            "status": "pending"
        })
        
        if not access_request:
            raise HTTPException(status_code=404, detail="Pending request not found")
        
        now = datetime.now(timezone.utc).isoformat()
        
        await db.access_requests.update_one(
            {"id": request_id},
            {"$set": {
                "status": "rejected",
                "rejected_by": user["id"],
                "rejected_at": now,
                "updated_at": now
            }}
        )
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.REJECT_REQUEST,
            request_id,
            {"name": access_request["name"], "email": access_request["email"]},
            request
        )
        
        return {"message": "Request rejected"}
    
    # ============== LIST MEMBERS ==============
    
    @enterprise_access_router.get("/workspaces/{workspace_id}/members")
    async def list_workspace_members(
        workspace_id: str,
        status: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """List all members of a workspace"""
        await get_active_membership(user, workspace_id)
        
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status.upper()
        
        members = await db.workspace_memberships.find(
            query,
            {"_id": 0, "activation_token": 0}
        ).sort("created_at", -1).to_list(500)
        
        return {"members": members, "count": len(members)}
    
    # ============== CHANGE ROLE ==============
    
    @enterprise_access_router.post("/workspaces/{workspace_id}/admin/change-role/{membership_id}")
    async def change_member_role(
        workspace_id: str,
        membership_id: str,
        data: ChangeRoleRequest,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Change a member's role"""
        my_membership = await require_permission(user, workspace_id, "can_manage_members")
        
        target_membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id
        })
        
        if not target_membership:
            raise HTTPException(status_code=404, detail="Membership not found")
        
        # SELF-PROTECTION: Cannot change own role
        if target_membership.get("user_id") == user["id"]:
            raise HTTPException(status_code=400, detail="Cannot change your own role")
        
        old_role = target_membership["role"]
        new_role = data.role.value
        
        # Only SYSTEM_ADMIN can modify admin roles
        if old_role in [SystemRole.SYSTEM_ADMIN.value, SystemRole.LABEL_ADMIN.value]:
            if my_membership["role"] != SystemRole.SYSTEM_ADMIN.value:
                raise HTTPException(status_code=403, detail="Only SYSTEM_ADMIN can modify admin roles")
        
        if new_role in [SystemRole.SYSTEM_ADMIN.value, SystemRole.LABEL_ADMIN.value]:
            if my_membership["role"] != SystemRole.SYSTEM_ADMIN.value:
                raise HTTPException(status_code=403, detail="Only SYSTEM_ADMIN can assign admin roles")
        
        now = datetime.now(timezone.utc).isoformat()
        
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "role": new_role,
                "role_changed_by": user["id"],
                "role_changed_at": now,
                "updated_at": now
            }}
        )
        
        # Also update user if exists
        if target_membership.get("user_id"):
            await db.users.update_one(
                {"id": target_membership["user_id"]},
                {"$set": {
                    "system_role": new_role,
                    "role": new_role.lower().replace("_", "-")
                }}
            )
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.CHANGE_ROLE,
            membership_id,
            {"old_role": old_role, "new_role": new_role, "target_user": target_membership.get("display_name")},
            request
        )
        
        return {
            "message": "Role changed",
            "membership_id": membership_id,
            "old_role": old_role,
            "new_role": new_role
        }
    
    # ============== REMOVE MEMBER ==============
    
    @enterprise_access_router.post("/workspaces/{workspace_id}/admin/remove-member/{membership_id}")
    async def remove_member(
        workspace_id: str,
        membership_id: str,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Remove a member from workspace"""
        my_membership = await require_permission(user, workspace_id, "can_manage_members")
        
        target_membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id
        })
        
        if not target_membership:
            raise HTTPException(status_code=404, detail="Membership not found")
        
        # SELF-PROTECTION: Cannot remove yourself
        if target_membership.get("user_id") == user["id"]:
            raise HTTPException(status_code=400, detail="Cannot remove your own membership")
        
        # Cannot remove SYSTEM_ADMIN unless you are SYSTEM_ADMIN
        if target_membership["role"] == SystemRole.SYSTEM_ADMIN.value:
            if my_membership["role"] != SystemRole.SYSTEM_ADMIN.value:
                raise HTTPException(status_code=403, detail="Cannot remove SYSTEM_ADMIN")
        
        now = datetime.now(timezone.utc).isoformat()
        
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "status": MembershipStatus.REMOVED.value,
                "removed_by": user["id"],
                "removed_at": now,
                "updated_at": now
            }}
        )
        
        # Revoke user's sessions
        if target_membership.get("user_id"):
            await db.sessions.update_many(
                {"user_id": target_membership["user_id"], "tenant_id": workspace_id},
                {"$set": {"revoked": True}}
            )
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.REMOVE_MEMBER,
            membership_id,
            {"target_user": target_membership.get("display_name"), "target_role": target_membership["role"]},
            request
        )
        
        return {"message": "Member removed from workspace"}
    
    # ============== SUSPEND MEMBER ==============
    
    @enterprise_access_router.post("/workspaces/{workspace_id}/admin/suspend-member/{membership_id}")
    async def suspend_member(
        workspace_id: str,
        membership_id: str,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Suspend a member"""
        my_membership = await require_permission(user, workspace_id, "can_suspend_users")
        
        target_membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value
        })
        
        if not target_membership:
            raise HTTPException(status_code=404, detail="Active membership not found")
        
        # SELF-PROTECTION
        if target_membership.get("user_id") == user["id"]:
            raise HTTPException(status_code=400, detail="Cannot suspend yourself")
        
        # Cannot suspend SYSTEM_ADMIN unless you are SYSTEM_ADMIN
        if target_membership["role"] == SystemRole.SYSTEM_ADMIN.value:
            if my_membership["role"] != SystemRole.SYSTEM_ADMIN.value:
                raise HTTPException(status_code=403, detail="Cannot suspend SYSTEM_ADMIN")
        
        now = datetime.now(timezone.utc).isoformat()
        
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "status": MembershipStatus.SUSPENDED.value,
                "suspended_by": user["id"],
                "suspended_at": now,
                "updated_at": now
            }}
        )
        
        # Revoke sessions
        if target_membership.get("user_id"):
            await db.sessions.update_many(
                {"user_id": target_membership["user_id"], "tenant_id": workspace_id},
                {"$set": {"revoked": True}}
            )
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.SUSPEND_MEMBER,
            membership_id,
            {"target_user": target_membership.get("display_name")},
            request
        )
        
        return {"message": "Member suspended"}
    
    # ============== UNSUSPEND MEMBER ==============
    
    @enterprise_access_router.post("/workspaces/{workspace_id}/admin/unsuspend-member/{membership_id}")
    async def unsuspend_member(
        workspace_id: str,
        membership_id: str,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Unsuspend a member"""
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
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.UNSUSPEND_MEMBER,
            membership_id,
            {},
            request
        )
        
        return {"message": "Member unsuspended"}
    
    return enterprise_access_router


# ============== UNASSIGNED USER SIGNUP ==============

async def create_unassigned_user(db, email: str, name: str, password: str) -> dict:
    """
    Create an unassigned user (public signup without workspace).
    User cannot access any data until assigned to a workspace by an admin.
    """
    now = datetime.now(timezone.utc).isoformat()
    user_id = str(uuid.uuid4())
    
    user = {
        "id": user_id,
        "email": email,
        "name": name,
        "display_name": name,
        "password": hash_password(password),
        "role": "unassigned",
        "system_role": None,
        "tenant_id": None,  # No workspace
        "status": UserStatus.UNASSIGNED.value,
        "is_active": True,
        "archived": False,
        "email_verified": False,
        "created_at": now,
        "updated_at": now
    }
    
    await db.users.insert_one(user)
    
    return user
