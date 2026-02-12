# LabelOS P0 - Entry System API
# Clean entry flow: /welcome hub, join requests, approvals, notifications
# NON-DESTRUCTIVE: Builds on existing workspace_membership.py

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import secrets

entry_router = APIRouter(prefix="/api/entry", tags=["entry-system"])
security = HTTPBearer(auto_error=False)

# ============== ENUMS ==============

class MembershipStatus(str, Enum):
    ACTIVE = "ACTIVE"
    PENDING = "PENDING"
    REJECTED = "REJECTED"
    INVITED = "INVITED"
    DEMO = "DEMO"

class MembershipSource(str, Enum):
    JOIN_REQUEST = "JOIN_REQUEST"
    INVITE = "INVITE"
    CREATE_WORKSPACE = "CREATE_WORKSPACE"
    DEMO = "DEMO"

class AuditAction(str, Enum):
    MEMBERSHIP_REQUEST_CREATED = "MEMBERSHIP_REQUEST_CREATED"
    MEMBERSHIP_APPROVED = "MEMBERSHIP_APPROVED"
    MEMBERSHIP_REJECTED = "MEMBERSHIP_REJECTED"
    ROLE_ASSIGNED = "ROLE_ASSIGNED"

# ============== MODELS ==============

class WorkspaceLookupResponse(BaseModel):
    workspace_id: str
    name: str
    mode: str  # INTERNAL or COMMERCIAL
    member_count: Optional[int] = None

class JoinRequestCreate(BaseModel):
    message: Optional[str] = Field(None, max_length=500)

class JoinRequestResponse(BaseModel):
    id: str
    workspace_id: str
    workspace_name: str
    status: str
    requested_at: str
    message: Optional[str]

class ApprovalRequest(BaseModel):
    role: Optional[str] = "PARTNER_VIEW"
    department: Optional[str] = "A&R"

class ApprovalsListResponse(BaseModel):
    pending_requests: List[dict]
    invited_not_activated: List[dict]
    active_members_summary: dict

# ============== ROUTES FACTORY ==============

def create_entry_routes(db):
    from auth_enhanced import decode_token
    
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
        return user
    
    async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            return None
        try:
            payload = decode_token(credentials.credentials)
            if payload.get("type") != "access":
                return None
            user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
            return user
        except:
            return None
    
    async def log_audit(workspace_id: str, user_id: str, action: AuditAction, 
                       target_id: str, details: dict, request: Request = None):
        """Log entry system actions to audit log"""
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
    
    async def create_admin_notification(workspace_id: str, notification_type: str, 
                                       title: str, body: str, payload: dict = None):
        """Create notification for all admins in workspace"""
        # Get admins (SYSTEM_ADMIN and LABEL_ADMIN)
        admin_memberships = await db.workspace_memberships.find({
            "workspace_id": workspace_id,
            "status": MembershipStatus.ACTIVE.value,
            "role": {"$in": ["SYSTEM_ADMIN", "LABEL_ADMIN"]}
        }).to_list(100)
        
        now = datetime.now(timezone.utc).isoformat()
        for membership in admin_memberships:
            if membership.get("user_id"):
                notification = {
                    "id": str(uuid.uuid4()),
                    "workspace_id": workspace_id,
                    "user_id": membership["user_id"],
                    "type": notification_type,
                    "title": title,
                    "body": body,
                    "read": False,
                    "read_at": None,
                    "payload": payload or {},
                    "created_at": now
                }
                await db.notifications.insert_one(notification)
    
    # ============== WORKSPACE LOOKUP ==============
    
    @entry_router.get("/workspaces/lookup")
    async def lookup_workspace(
        code: Optional[str] = None,
        name: Optional[str] = None
    ):
        """
        Lookup workspace by invite code or name.
        Returns minimal public info (no sensitive data).
        """
        if not code and not name:
            raise HTTPException(status_code=400, detail="Provide 'code' or 'name' parameter")
        
        query = {}
        if code:
            # Lookup by invite code
            query = {"invite_code": code.upper()}
        elif name:
            # Lookup by name (case-insensitive)
            query = {"name": {"$regex": f"^{name}$", "$options": "i"}}
        
        workspace = await db.tenants.find_one(query, {"_id": 0})
        
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Count active members
        member_count = await db.workspace_memberships.count_documents({
            "workspace_id": workspace["id"],
            "status": MembershipStatus.ACTIVE.value
        })
        
        return {
            "workspace_id": workspace["id"],
            "name": workspace.get("name"),
            "mode": workspace.get("workspace_mode", "COMMERCIAL"),
            "member_count": member_count
        }
    
    # ============== JOIN REQUEST ==============
    
    @entry_router.post("/workspaces/{workspace_id}/join-request")
    async def create_join_request(
        workspace_id: str,
        data: JoinRequestCreate,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """
        Create a join request for a workspace.
        Creates membership with status=PENDING.
        """
        # Check workspace exists
        workspace = await db.tenants.find_one({"id": workspace_id}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Check if user already has membership (ACTIVE, PENDING, or INVITED)
        existing = await db.workspace_memberships.find_one({
            "workspace_id": workspace_id,
            "user_id": user["id"],
            "status": {"$in": [
                MembershipStatus.ACTIVE.value,
                MembershipStatus.PENDING.value,
                MembershipStatus.INVITED.value
            ]}
        })
        
        if existing:
            if existing["status"] == MembershipStatus.ACTIVE.value:
                raise HTTPException(status_code=400, detail="You are already a member")
            elif existing["status"] == MembershipStatus.PENDING.value:
                raise HTTPException(status_code=400, detail="You already have a pending request")
            elif existing["status"] == MembershipStatus.INVITED.value:
                raise HTTPException(status_code=400, detail="You have a pending invitation")
        
        # Create PENDING membership
        now = datetime.now(timezone.utc).isoformat()
        membership_id = str(uuid.uuid4())
        
        membership = {
            "id": membership_id,
            "workspace_id": workspace_id,
            "user_id": user["id"],
            "display_name": user.get("name", user.get("display_name", "Unknown")),
            "email": user.get("email"),
            "role": "PARTNER_VIEW",  # Default role, admin can change on approval
            "status": MembershipStatus.PENDING.value,
            "source": MembershipSource.JOIN_REQUEST.value,
            "request_message": data.message,
            "requested_at": now,
            "approved_at": None,
            "approved_by": None,
            "invited_by": None,
            "invite_email": None,
            "created_at": now,
            "updated_at": now
        }
        
        await db.workspace_memberships.insert_one(membership)
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.MEMBERSHIP_REQUEST_CREATED,
            membership_id,
            {"user_name": user.get("name"), "email": user.get("email")},
            request
        )
        
        # Create notification for admins
        await create_admin_notification(
            workspace_id,
            "pending_approval",
            "Nouvelle demande d'accès",
            f"{user.get('name', 'Un utilisateur')} demande à rejoindre le workspace",
            {"membership_id": membership_id, "requester_name": user.get("name")}
        )
        
        return {
            "id": membership_id,
            "workspace_id": workspace_id,
            "workspace_name": workspace.get("name"),
            "status": MembershipStatus.PENDING.value,
            "message": "Your join request has been submitted"
        }
    
    # ============== MY REQUESTS ==============
    
    @entry_router.get("/memberships/my-requests")
    async def get_my_requests(user: dict = Depends(get_current_user)):
        """
        Get current user's join requests (PENDING/REJECTED).
        Also returns ACTIVE memberships.
        """
        # Get all memberships for user
        memberships = await db.workspace_memberships.find(
            {"user_id": user["id"]},
            {"_id": 0, "invite_token": 0, "activation_token": 0}
        ).to_list(100)
        
        # Enrich with workspace info
        result = []
        for m in memberships:
            workspace = await db.tenants.find_one(
                {"id": m["workspace_id"]}, 
                {"_id": 0, "name": 1, "workspace_mode": 1}
            )
            result.append({
                **m,
                "workspace_name": workspace.get("name") if workspace else "Unknown",
                "workspace_mode": workspace.get("workspace_mode", "COMMERCIAL") if workspace else None
            })
        
        # Separate by status
        pending = [r for r in result if r["status"] == MembershipStatus.PENDING.value]
        rejected = [r for r in result if r["status"] == MembershipStatus.REJECTED.value]
        active = [r for r in result if r["status"] == MembershipStatus.ACTIVE.value]
        invited = [r for r in result if r["status"] == MembershipStatus.INVITED.value]
        
        return {
            "pending": pending,
            "rejected": rejected,
            "active": active,
            "invited": invited,
            "has_active": len(active) > 0,
            "has_pending": len(pending) > 0
        }
    
    # ============== ADMIN APPROVALS CENTER ==============
    
    @entry_router.get("/admin/approvals")
    async def get_approvals_center(
        workspace_id: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """
        Admin approvals center.
        Returns pending requests, invited (not activated), active members summary.
        RBAC: LABEL_ADMIN or SYSTEM_ADMIN only.
        """
        # Use workspace_id from query or user's tenant
        ws_id = workspace_id or user.get("tenant_id")
        if not ws_id:
            raise HTTPException(status_code=400, detail="No workspace context")
        
        # Check permission
        membership = await db.workspace_memberships.find_one({
            "workspace_id": ws_id,
            "user_id": user["id"],
            "status": MembershipStatus.ACTIVE.value
        })
        
        if not membership:
            raise HTTPException(status_code=403, detail="No active membership in this workspace")
        
        if membership["role"] not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        # Get pending requests
        pending = await db.workspace_memberships.find({
            "workspace_id": ws_id,
            "status": MembershipStatus.PENDING.value
        }, {"_id": 0, "invite_token": 0, "activation_token": 0}).sort("requested_at", -1).to_list(100)
        
        # Get invited but not activated
        invited = await db.workspace_memberships.find({
            "workspace_id": ws_id,
            "status": MembershipStatus.INVITED.value
        }, {"_id": 0, "invite_token": 0, "activation_token": 0}).sort("created_at", -1).to_list(100)
        
        # Get active members count by role
        active_members = await db.workspace_memberships.find({
            "workspace_id": ws_id,
            "status": MembershipStatus.ACTIVE.value
        }).to_list(500)
        
        role_counts = {}
        for m in active_members:
            role = m.get("role", "UNKNOWN")
            role_counts[role] = role_counts.get(role, 0) + 1
        
        return {
            "workspace_id": ws_id,
            "pending_requests": pending,
            "pending_count": len(pending),
            "invited_not_activated": invited,
            "invited_count": len(invited),
            "active_members_summary": {
                "total": len(active_members),
                "by_role": role_counts
            }
        }
    
    # ============== APPROVE REQUEST ==============
    
    @entry_router.post("/admin/approvals/{membership_id}/approve")
    async def approve_request(
        membership_id: str,
        data: Optional[ApprovalRequest] = None,
        request: Request = None,
        user: dict = Depends(get_current_user)
    ):
        """
        Approve a pending join request.
        Sets status to ACTIVE and assigns role.
        """
        # Find the pending membership
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "status": MembershipStatus.PENDING.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Pending request not found")
        
        workspace_id = membership["workspace_id"]
        
        # Check admin permission
        admin_membership = await db.workspace_memberships.find_one({
            "workspace_id": workspace_id,
            "user_id": user["id"],
            "status": MembershipStatus.ACTIVE.value
        })
        
        if not admin_membership or admin_membership["role"] not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        now = datetime.now(timezone.utc).isoformat()
        new_role = data.role if data and data.role else "PARTNER_VIEW"
        new_department = data.department if data and data.department else "A&R"
        
        # Update membership to ACTIVE
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "status": MembershipStatus.ACTIVE.value,
                "role": new_role,
                "department": new_department,
                "approved_at": now,
                "approved_by": user["id"],
                "updated_at": now
            }}
        )
        
        # Update user's tenant_id if not set
        if membership.get("user_id"):
            await db.users.update_one(
                {"id": membership["user_id"]},
                {"$set": {
                    "tenant_id": workspace_id,
                    "system_role": new_role,
                    "department": new_department,
                    "role": new_role.lower().replace("_", "-"),
                    "needs_subscription": False
                }}
            )
        
        # Log audit - APPROVED
        await log_audit(
            workspace_id, user["id"], AuditAction.MEMBERSHIP_APPROVED,
            membership_id,
            {"approved_user": membership.get("display_name"), "role": new_role},
            request
        )
        
        # Log audit - ROLE_ASSIGNED
        await log_audit(
            workspace_id, user["id"], AuditAction.ROLE_ASSIGNED,
            membership_id,
            {"role": new_role, "user_name": membership.get("display_name")},
            request
        )
        
        # Create notification for the approved user
        if membership.get("user_id"):
            notification = {
                "id": str(uuid.uuid4()),
                "workspace_id": workspace_id,
                "user_id": membership["user_id"],
                "type": "membership_approved",
                "title": "Demande approuvée",
                "body": f"Votre demande d'accès a été approuvée. Rôle: {new_role}",
                "read": False,
                "read_at": None,
                "payload": {"membership_id": membership_id, "role": new_role},
                "created_at": now
            }
            await db.notifications.insert_one(notification)
        
        # Get workspace name for response
        workspace = await db.tenants.find_one({"id": workspace_id}, {"_id": 0, "name": 1})
        
        return {
            "message": "Request approved",
            "membership_id": membership_id,
            "status": MembershipStatus.ACTIVE.value,
            "role": new_role,
            "workspace_name": workspace.get("name") if workspace else None
        }
    
    # ============== REJECT REQUEST ==============
    
    @entry_router.post("/admin/approvals/{membership_id}/reject")
    async def reject_request(
        membership_id: str,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """
        Reject a pending join request.
        Sets status to REJECTED.
        """
        # Find the pending membership
        membership = await db.workspace_memberships.find_one({
            "id": membership_id,
            "status": MembershipStatus.PENDING.value
        })
        
        if not membership:
            raise HTTPException(status_code=404, detail="Pending request not found")
        
        workspace_id = membership["workspace_id"]
        
        # Check admin permission
        admin_membership = await db.workspace_memberships.find_one({
            "workspace_id": workspace_id,
            "user_id": user["id"],
            "status": MembershipStatus.ACTIVE.value
        })
        
        if not admin_membership or admin_membership["role"] not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        now = datetime.now(timezone.utc).isoformat()
        
        # Update membership to REJECTED
        await db.workspace_memberships.update_one(
            {"id": membership_id},
            {"$set": {
                "status": MembershipStatus.REJECTED.value,
                "rejected_at": now,
                "rejected_by": user["id"],
                "updated_at": now
            }}
        )
        
        # Log audit
        await log_audit(
            workspace_id, user["id"], AuditAction.MEMBERSHIP_REJECTED,
            membership_id,
            {"rejected_user": membership.get("display_name")},
            request
        )
        
        # Notify rejected user
        if membership.get("user_id"):
            notification = {
                "id": str(uuid.uuid4()),
                "workspace_id": workspace_id,
                "user_id": membership["user_id"],
                "type": "membership_rejected",
                "title": "Demande refusée",
                "body": "Votre demande d'accès a été refusée",
                "read": False,
                "read_at": None,
                "payload": {"membership_id": membership_id},
                "created_at": now
            }
            await db.notifications.insert_one(notification)
        
        return {
            "message": "Request rejected",
            "membership_id": membership_id,
            "status": MembershipStatus.REJECTED.value
        }
    
    # ============== NOTIFICATIONS ==============
    
    @entry_router.get("/notifications")
    async def get_notifications(
        unread_only: bool = False,
        limit: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get notifications for current user"""
        query = {"user_id": user["id"]}
        if unread_only:
            query["read"] = False
        
        notifications = await db.notifications.find(
            query, {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        unread_count = await db.notifications.count_documents({
            "user_id": user["id"],
            "read": False
        })
        
        return {
            "notifications": notifications,
            "unread_count": unread_count
        }
    
    @entry_router.post("/notifications/mark-read")
    async def mark_notifications_read(
        notification_ids: Optional[List[str]] = None,
        user: dict = Depends(get_current_user)
    ):
        """Mark notifications as read"""
        now = datetime.now(timezone.utc).isoformat()
        
        if notification_ids:
            # Mark specific notifications
            result = await db.notifications.update_many(
                {"id": {"$in": notification_ids}, "user_id": user["id"]},
                {"$set": {"read": True, "read_at": now}}
            )
        else:
            # Mark all as read
            result = await db.notifications.update_many(
                {"user_id": user["id"], "read": False},
                {"$set": {"read": True, "read_at": now}}
            )
        
        return {"marked_count": result.modified_count}
    
    # ============== MEMBERSHIP STATUS CHECK ==============
    
    @entry_router.get("/membership-status")
    async def get_membership_status(user: dict = Depends(get_current_user)):
        """
        Get current user's membership status summary.
        Used by frontend to determine redirect logic.
        """
        memberships = await db.workspace_memberships.find(
            {"user_id": user["id"]},
            {"_id": 0, "invite_token": 0, "activation_token": 0}
        ).to_list(100)
        
        active = [m for m in memberships if m["status"] == MembershipStatus.ACTIVE.value]
        pending = [m for m in memberships if m["status"] == MembershipStatus.PENDING.value]
        demo = [m for m in memberships if m.get("source") == MembershipSource.DEMO.value]
        
        # Get primary workspace (first active)
        primary_workspace = None
        if active:
            ws = await db.tenants.find_one({"id": active[0]["workspace_id"]}, {"_id": 0})
            primary_workspace = {
                "id": active[0]["workspace_id"],
                "name": ws.get("name") if ws else "Unknown",
                "role": active[0]["role"],
                "mode": ws.get("workspace_mode", "COMMERCIAL") if ws else "COMMERCIAL"
            }
        
        return {
            "user_id": user["id"],
            "has_active_membership": len(active) > 0,
            "has_pending_only": len(pending) > 0 and len(active) == 0,
            "has_demo": len(demo) > 0,
            "no_memberships": len(memberships) == 0,
            "primary_workspace": primary_workspace,
            "active_count": len(active),
            "pending_count": len(pending)
        }
    
    # ============== ADMIN PENDING COUNT (for badge) ==============
    
    @entry_router.get("/admin/pending-count")
    async def get_pending_count(user: dict = Depends(get_current_user)):
        """Get count of pending approvals for admin badge"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            return {"count": 0}
        
        # Check if user is admin
        membership = await db.workspace_memberships.find_one({
            "workspace_id": workspace_id,
            "user_id": user["id"],
            "status": MembershipStatus.ACTIVE.value,
            "role": {"$in": ["SYSTEM_ADMIN", "LABEL_ADMIN"]}
        })
        
        if not membership:
            return {"count": 0}
        
        count = await db.workspace_memberships.count_documents({
            "workspace_id": workspace_id,
            "status": MembershipStatus.PENDING.value
        })
        
        return {"count": count}
    
    return entry_router
