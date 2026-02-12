# LabelOS Enterprise - Communication Core
# Phase 6: Internal Communication System
#
# DESIGN PRINCIPLES:
# - Unified feed: notifications + activity + service notes
# - Real-time WebSocket support ready
# - @mention system with user lookup
# - Read/unread state tracking
# - Priority tagging (critical, high, normal, low)
# - Pinned service notes from admins

from fastapi import APIRouter, HTTPException, Depends, Request, Query, WebSocket, WebSocketDisconnect
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any, Set
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import asyncio
import logging
import json
import re

logger = logging.getLogger("labelos.communication")

communication_core_router = APIRouter(prefix="/api/comm", tags=["communication"])
security = HTTPBearer(auto_error=False)


# ============== ENUMS ==============

class NotificationType(str, Enum):
    # Task notifications
    TASK_ASSIGNED = "task_assigned"
    TASK_COMPLETED = "task_completed"
    TASK_COMMENT = "task_comment"
    TASK_OVERDUE = "task_overdue"
    
    # Approval notifications
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"
    
    # Finance notifications
    EXPENSE_SUBMITTED = "expense_submitted"
    EXPENSE_APPROVED = "expense_approved"
    BUDGET_ALERT = "budget_alert"
    
    # Team notifications
    MEMBER_JOINED = "member_joined"
    MEMBER_LEFT = "member_left"
    JOIN_REQUEST = "join_request"
    
    # Release notifications
    RELEASE_STATUS = "release_status"
    RELEASE_APPROVED = "release_approved"
    
    # Mention
    MENTION = "mention"
    
    # System
    SYSTEM_ALERT = "system_alert"
    SERVICE_NOTE = "service_note"


class NotificationPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class FeedItemType(str, Enum):
    NOTIFICATION = "notification"
    ACTIVITY = "activity"
    SERVICE_NOTE = "service_note"
    MENTION = "mention"


class ServiceNoteVisibility(str, Enum):
    ALL = "all"              # Everyone in workspace
    ADMINS = "admins"        # Admins only
    DEPARTMENT = "department" # Specific department


# ============== MODELS ==============

class NotificationCreate(BaseModel):
    type: str = NotificationType.SYSTEM_ALERT
    priority: str = NotificationPriority.NORMAL
    title: str = Field(..., max_length=200)
    message: str = Field(..., max_length=2000)
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    link: Optional[str] = None
    target_users: Optional[List[str]] = None  # Specific user IDs
    target_roles: Optional[List[str]] = None  # Target by role
    target_departments: Optional[List[str]] = None  # Target by department
    expires_at: Optional[str] = None


class ServiceNoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str = Field(..., min_length=1, max_length=10000)
    priority: str = NotificationPriority.NORMAL
    visibility: str = ServiceNoteVisibility.ALL
    target_department: Optional[str] = None  # For DEPARTMENT visibility
    pinned: bool = False
    requires_acknowledgment: bool = False
    expires_at: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class ServiceNoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    priority: Optional[str] = None
    pinned: Optional[bool] = None
    tags: Optional[List[str]] = None


class MentionCreate(BaseModel):
    content: str = Field(..., max_length=2000)
    context_type: str  # "task", "project", "comment", etc.
    context_id: str
    mentioned_users: List[str]  # User IDs to mention


class MarkReadRequest(BaseModel):
    notification_ids: List[str] = Field(default_factory=list)
    mark_all: bool = False


class AcknowledgeRequest(BaseModel):
    note_id: str


# ============== WEBSOCKET MANAGER ==============

class ConnectionManager:
    """
    WebSocket connection manager for real-time notifications.
    Manages connections per user and broadcasts to tenant.
    """
    
    def __init__(self):
        # {user_id: set of WebSocket connections}
        self._user_connections: Dict[str, Set[WebSocket]] = {}
        # {tenant_id: set of user_ids}
        self._tenant_users: Dict[str, Set[str]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str, tenant_id: str):
        """Accept and register a WebSocket connection"""
        await websocket.accept()
        
        # Add to user connections
        if user_id not in self._user_connections:
            self._user_connections[user_id] = set()
        self._user_connections[user_id].add(websocket)
        
        # Add to tenant users
        if tenant_id not in self._tenant_users:
            self._tenant_users[tenant_id] = set()
        self._tenant_users[tenant_id].add(user_id)
        
        logger.info(f"WebSocket connected: user={user_id}, tenant={tenant_id}")
    
    def disconnect(self, websocket: WebSocket, user_id: str, tenant_id: str):
        """Remove a WebSocket connection"""
        if user_id in self._user_connections:
            self._user_connections[user_id].discard(websocket)
            if not self._user_connections[user_id]:
                del self._user_connections[user_id]
                if tenant_id in self._tenant_users:
                    self._tenant_users[tenant_id].discard(user_id)
        
        logger.info(f"WebSocket disconnected: user={user_id}")
    
    async def send_to_user(self, user_id: str, message: dict):
        """Send message to specific user (all their connections)"""
        if user_id in self._user_connections:
            disconnected = []
            for ws in self._user_connections[user_id]:
                try:
                    await ws.send_json(message)
                except:
                    disconnected.append(ws)
            
            # Clean up disconnected
            for ws in disconnected:
                self._user_connections[user_id].discard(ws)
    
    async def broadcast_to_tenant(self, tenant_id: str, message: dict, exclude_user: str = None):
        """Broadcast message to all users in a tenant"""
        if tenant_id not in self._tenant_users:
            return
        
        for user_id in self._tenant_users[tenant_id]:
            if exclude_user and user_id == exclude_user:
                continue
            await self.send_to_user(user_id, message)
    
    def get_online_users(self, tenant_id: str) -> List[str]:
        """Get list of online user IDs for a tenant"""
        if tenant_id not in self._tenant_users:
            return []
        return list(self._tenant_users[tenant_id])
    
    def is_user_online(self, user_id: str) -> bool:
        """Check if user has any active connections"""
        return user_id in self._user_connections and len(self._user_connections[user_id]) > 0


# Global connection manager
ws_manager = ConnectionManager()


# ============== MENTION PARSER ==============

def parse_mentions(text: str) -> List[str]:
    """
    Parse @mentions from text.
    Returns list of usernames/IDs mentioned.
    Supports: @username, @user_id, @[Full Name]
    """
    mentions = []
    
    # Pattern for @username or @user_id (alphanumeric + underscore + hyphen)
    simple_pattern = r'@([\w\-]+)'
    mentions.extend(re.findall(simple_pattern, text))
    
    # Pattern for @[Full Name] (names in brackets)
    bracket_pattern = r'@\[([^\]]+)\]'
    mentions.extend(re.findall(bracket_pattern, text))
    
    return list(set(mentions))  # Dedupe


# ============== ROUTE FACTORY ==============

def create_communication_core_routes(db, event_bus=None):
    from auth_enhanced import decode_token
    from core import get_tenant_context, EventType
    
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
    
    def get_tenant_filter(user: dict) -> dict:
        if user.get("role") == "super_admin":
            return {}
        return {"tenant_id": user.get("tenant_id")}
    
    async def resolve_target_users(
        db, 
        tenant_id: str, 
        target_users: List[str] = None,
        target_roles: List[str] = None,
        target_departments: List[str] = None
    ) -> List[str]:
        """Resolve notification targets to user IDs"""
        user_ids = set()
        
        # Explicit user IDs
        if target_users:
            user_ids.update(target_users)
        
        # By role
        if target_roles:
            members = await db.workspace_memberships.find({
                "workspace_id": tenant_id,
                "role": {"$in": target_roles},
                "status": "ACTIVE"
            }, {"user_id": 1, "_id": 0}).to_list(1000)
            user_ids.update(m["user_id"] for m in members)
        
        # By department
        if target_departments:
            members = await db.workspace_memberships.find({
                "workspace_id": tenant_id,
                "department": {"$in": target_departments},
                "status": "ACTIVE"
            }, {"user_id": 1, "_id": 0}).to_list(1000)
            user_ids.update(m["user_id"] for m in members)
        
        return list(user_ids)
    
    # ==================== UNIFIED FEED ====================
    
    @communication_core_router.get("/feed")
    async def get_unified_feed(
        request: Request,
        types: Optional[str] = None,  # comma-separated: notification,activity,service_note
        priority: Optional[str] = None,
        unread_only: bool = False,
        limit: int = Query(default=50, le=200),
        offset: int = 0,
        user: dict = Depends(get_current_user)
    ):
        """
        Get unified feed combining notifications, activity, and service notes.
        Sorted by timestamp, most recent first.
        """
        tenant_id = user.get("tenant_id")
        user_id = user["id"]
        
        feed_items = []
        type_filter = types.split(",") if types else ["notification", "activity", "service_note"]
        
        # Get notifications
        if "notification" in type_filter:
            notif_query = {
                "tenant_id": tenant_id,
                "user_id": user_id
            }
            if priority:
                notif_query["priority"] = priority
            if unread_only:
                notif_query["read"] = False
            
            notifications = await db.comm_notifications.find(
                notif_query, {"_id": 0}
            ).sort("created_at", -1).limit(limit).to_list(limit)
            
            for n in notifications:
                feed_items.append({
                    "feed_type": "notification",
                    "id": n["id"],
                    "timestamp": n["created_at"],
                    "data": n
                })
        
        # Get activity (from activity_feed collection)
        if "activity" in type_filter:
            activities = await db.activity_feed.find(
                {"tenant_id": tenant_id},
                {"_id": 0}
            ).sort("timestamp", -1).limit(limit).to_list(limit)
            
            for a in activities:
                feed_items.append({
                    "feed_type": "activity",
                    "id": a["id"],
                    "timestamp": a["timestamp"],
                    "data": a
                })
        
        # Get service notes
        if "service_note" in type_filter:
            # Get user's role and department for visibility filtering
            membership = await db.workspace_memberships.find_one({
                "workspace_id": tenant_id,
                "user_id": user_id,
                "status": "ACTIVE"
            }, {"role": 1, "department": 1, "_id": 0})
            
            user_role = membership.get("role") if membership else None
            user_dept = membership.get("department") if membership else None
            is_admin = user_role in ["SYSTEM_ADMIN", "LABEL_ADMIN"]
            
            note_query = {
                "tenant_id": tenant_id,
                "$or": [
                    {"visibility": ServiceNoteVisibility.ALL},
                    {"visibility": ServiceNoteVisibility.ADMINS, "$expr": {"$literal": is_admin}},
                    {"visibility": ServiceNoteVisibility.DEPARTMENT, "target_department": user_dept}
                ]
            }
            
            # Simplified query for non-admin
            if not is_admin:
                note_query = {
                    "tenant_id": tenant_id,
                    "$or": [
                        {"visibility": ServiceNoteVisibility.ALL},
                        {"visibility": ServiceNoteVisibility.DEPARTMENT, "target_department": user_dept}
                    ]
                }
            
            notes = await db.comm_service_notes.find(
                note_query, {"_id": 0}
            ).sort("created_at", -1).limit(limit).to_list(limit)
            
            for note in notes:
                # Check if user acknowledged
                ack = await db.comm_acknowledgments.find_one({
                    "note_id": note["id"],
                    "user_id": user_id
                })
                note["acknowledged"] = ack is not None
                
                feed_items.append({
                    "feed_type": "service_note",
                    "id": note["id"],
                    "timestamp": note["created_at"],
                    "data": note
                })
        
        # Sort all items by timestamp
        feed_items.sort(key=lambda x: x["timestamp"], reverse=True)
        
        # Paginate
        paginated = feed_items[offset:offset + limit]
        
        # Get unread count
        unread_count = await db.comm_notifications.count_documents({
            "tenant_id": tenant_id,
            "user_id": user_id,
            "read": False
        })
        
        return {
            "feed": paginated,
            "total": len(feed_items),
            "unread_count": unread_count,
            "limit": limit,
            "offset": offset
        }
    
    # ==================== NOTIFICATIONS ====================
    
    @communication_core_router.get("/notifications")
    async def list_notifications(
        request: Request,
        type: Optional[str] = None,
        priority: Optional[str] = None,
        unread_only: bool = False,
        limit: int = Query(default=50, le=200),
        offset: int = 0,
        user: dict = Depends(get_current_user)
    ):
        """Get user's notifications"""
        query = {
            "tenant_id": user.get("tenant_id"),
            "user_id": user["id"]
        }
        if type:
            query["type"] = type
        if priority:
            query["priority"] = priority
        if unread_only:
            query["read"] = False
        
        total = await db.comm_notifications.count_documents(query)
        notifications = await db.comm_notifications.find(
            query, {"_id": 0}
        ).sort("created_at", -1).skip(offset).limit(limit).to_list(limit)
        
        unread = await db.comm_notifications.count_documents({
            **query, "read": False
        }) if not unread_only else len([n for n in notifications if not n.get("read")])
        
        return {
            "notifications": notifications,
            "total": total,
            "unread_count": unread,
            "limit": limit,
            "offset": offset
        }
    
    @communication_core_router.post("/notifications")
    async def create_notification(
        request: Request,
        data: NotificationCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create and send a notification (admin only for system notifications)"""
        tenant_id = user.get("tenant_id")
        role = user.get("system_role") or user.get("role")
        
        # Only admins can create system-wide notifications
        if data.type == NotificationType.SYSTEM_ALERT and role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin required for system notifications")
        
        # Resolve target users
        target_users = await resolve_target_users(
            db, tenant_id,
            data.target_users,
            data.target_roles,
            data.target_departments
        )
        
        if not target_users:
            raise HTTPException(status_code=400, detail="No target users specified")
        
        now = datetime.now(timezone.utc).isoformat()
        notification_ids = []
        
        # Create notification for each target user
        for target_user_id in target_users:
            notification = {
                "id": str(uuid.uuid4()),
                "tenant_id": tenant_id,
                "user_id": target_user_id,
                "type": data.type,
                "priority": data.priority,
                "title": data.title,
                "message": data.message,
                "resource_type": data.resource_type,
                "resource_id": data.resource_id,
                "link": data.link,
                "read": False,
                "created_by": user["id"],
                "created_at": now,
                "expires_at": data.expires_at
            }
            
            await db.comm_notifications.insert_one(notification)
            notification_ids.append(notification["id"])
            
            # Send via WebSocket if user is online
            await ws_manager.send_to_user(target_user_id, {
                "type": "notification",
                "data": {k: v for k, v in notification.items() if k != "_id"}
            })
        
        return {
            "message": f"Notification sent to {len(target_users)} users",
            "notification_ids": notification_ids
        }
    
    @communication_core_router.post("/notifications/mark-read")
    async def mark_notifications_read(
        request: Request,
        data: MarkReadRequest,
        user: dict = Depends(get_current_user)
    ):
        """Mark notifications as read"""
        tenant_id = user.get("tenant_id")
        user_id = user["id"]
        now = datetime.now(timezone.utc).isoformat()
        
        if data.mark_all:
            result = await db.comm_notifications.update_many(
                {"tenant_id": tenant_id, "user_id": user_id, "read": False},
                {"$set": {"read": True, "read_at": now}}
            )
            return {"message": f"Marked {result.modified_count} notifications as read"}
        
        if data.notification_ids:
            result = await db.comm_notifications.update_many(
                {
                    "tenant_id": tenant_id,
                    "user_id": user_id,
                    "id": {"$in": data.notification_ids}
                },
                {"$set": {"read": True, "read_at": now}}
            )
            return {"message": f"Marked {result.modified_count} notifications as read"}
        
        return {"message": "No notifications to mark"}
    
    @communication_core_router.get("/notifications/count")
    async def get_notification_count(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get unread notification count (for badge)"""
        count = await db.comm_notifications.count_documents({
            "tenant_id": user.get("tenant_id"),
            "user_id": user["id"],
            "read": False
        })
        
        # Also get by priority
        critical = await db.comm_notifications.count_documents({
            "tenant_id": user.get("tenant_id"),
            "user_id": user["id"],
            "read": False,
            "priority": NotificationPriority.CRITICAL
        })
        
        return {
            "unread": count,
            "critical": critical
        }
    
    # ==================== SERVICE NOTES ====================
    
    @communication_core_router.get("/service-notes")
    async def list_service_notes(
        request: Request,
        pinned_only: bool = False,
        limit: int = Query(default=20, le=100),
        offset: int = 0,
        user: dict = Depends(get_current_user)
    ):
        """Get service notes visible to user"""
        tenant_id = user.get("tenant_id")
        user_id = user["id"]
        
        # Get user's membership for visibility check
        membership = await db.workspace_memberships.find_one({
            "workspace_id": tenant_id,
            "user_id": user_id,
            "status": "ACTIVE"
        }, {"role": 1, "department": 1, "_id": 0})
        
        user_role = membership.get("role") if membership else None
        user_dept = membership.get("department") if membership else None
        is_admin = user_role in ["SYSTEM_ADMIN", "LABEL_ADMIN"]
        
        # Build visibility query
        visibility_conditions = [{"visibility": ServiceNoteVisibility.ALL}]
        if is_admin:
            visibility_conditions.append({"visibility": ServiceNoteVisibility.ADMINS})
        if user_dept:
            visibility_conditions.append({
                "visibility": ServiceNoteVisibility.DEPARTMENT,
                "target_department": user_dept
            })
        
        query = {
            "tenant_id": tenant_id,
            "$or": visibility_conditions
        }
        
        if pinned_only:
            query["pinned"] = True
        
        total = await db.comm_service_notes.count_documents(query)
        notes = await db.comm_service_notes.find(
            query, {"_id": 0}
        ).sort([("pinned", -1), ("created_at", -1)]).skip(offset).limit(limit).to_list(limit)
        
        # Add acknowledgment status
        for note in notes:
            if note.get("requires_acknowledgment"):
                ack = await db.comm_acknowledgments.find_one({
                    "note_id": note["id"],
                    "user_id": user_id
                })
                note["acknowledged"] = ack is not None
                note["acknowledged_at"] = ack.get("acknowledged_at") if ack else None
        
        return {
            "notes": notes,
            "total": total,
            "limit": limit,
            "offset": offset
        }
    
    @communication_core_router.post("/service-notes")
    async def create_service_note(
        request: Request,
        data: ServiceNoteCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a service note (admin only)"""
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin required to create service notes")
        
        tenant_id = user.get("tenant_id")
        now = datetime.now(timezone.utc).isoformat()
        
        note = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "title": data.title,
            "content": data.content,
            "priority": data.priority,
            "visibility": data.visibility,
            "target_department": data.target_department if data.visibility == ServiceNoteVisibility.DEPARTMENT else None,
            "pinned": data.pinned,
            "requires_acknowledgment": data.requires_acknowledgment,
            "expires_at": data.expires_at,
            "tags": data.tags,
            "created_by": user["id"],
            "author_name": user.get("name", "Admin"),
            "created_at": now,
            "updated_at": now
        }
        
        await db.comm_service_notes.insert_one(note)
        
        # Broadcast via WebSocket
        await ws_manager.broadcast_to_tenant(tenant_id, {
            "type": "service_note",
            "data": {k: v for k, v in note.items() if k != "_id"}
        })
        
        return {"message": "Service note created", "note": {k: v for k, v in note.items() if k != "_id"}}
    
    @communication_core_router.put("/service-notes/{note_id}")
    async def update_service_note(
        request: Request,
        note_id: str,
        data: ServiceNoteUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a service note"""
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin required")
        
        tenant_id = user.get("tenant_id")
        query = {"id": note_id, "tenant_id": tenant_id}
        
        note = await db.comm_service_notes.find_one(query, {"_id": 0})
        if not note:
            raise HTTPException(status_code=404, detail="Service note not found")
        
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        updates["updated_by"] = user["id"]
        
        await db.comm_service_notes.update_one(query, {"$set": updates})
        
        return {"message": "Service note updated"}
    
    @communication_core_router.delete("/service-notes/{note_id}")
    async def delete_service_note(
        request: Request,
        note_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Delete a service note"""
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin required")
        
        result = await db.comm_service_notes.delete_one({
            "id": note_id,
            "tenant_id": user.get("tenant_id")
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Service note not found")
        
        return {"message": "Service note deleted"}
    
    @communication_core_router.post("/service-notes/{note_id}/acknowledge")
    async def acknowledge_service_note(
        request: Request,
        note_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Acknowledge reading a service note"""
        tenant_id = user.get("tenant_id")
        user_id = user["id"]
        
        # Check note exists and requires acknowledgment
        note = await db.comm_service_notes.find_one({
            "id": note_id,
            "tenant_id": tenant_id
        }, {"requires_acknowledgment": 1, "_id": 0})
        
        if not note:
            raise HTTPException(status_code=404, detail="Service note not found")
        
        if not note.get("requires_acknowledgment"):
            return {"message": "This note does not require acknowledgment"}
        
        # Check if already acknowledged
        existing = await db.comm_acknowledgments.find_one({
            "note_id": note_id,
            "user_id": user_id
        })
        
        if existing:
            return {"message": "Already acknowledged", "acknowledged_at": existing.get("acknowledged_at")}
        
        # Create acknowledgment
        ack = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "note_id": note_id,
            "user_id": user_id,
            "user_name": user.get("name"),
            "acknowledged_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.comm_acknowledgments.insert_one(ack)
        
        return {"message": "Acknowledged", "acknowledged_at": ack["acknowledged_at"]}
    
    # ==================== MENTIONS ====================
    
    @communication_core_router.post("/mentions")
    async def create_mention(
        request: Request,
        data: MentionCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a mention notification for users"""
        tenant_id = user.get("tenant_id")
        now = datetime.now(timezone.utc).isoformat()
        
        # Resolve mentioned users
        mentioned_user_ids = []
        for mention in data.mentioned_users:
            # Try to find user by ID first
            found = await db.users.find_one({"id": mention, "tenant_id": tenant_id}, {"id": 1, "_id": 0})
            if found:
                mentioned_user_ids.append(found["id"])
                continue
            
            # Try by email
            found = await db.users.find_one({"email": mention.lower(), "tenant_id": tenant_id}, {"id": 1, "_id": 0})
            if found:
                mentioned_user_ids.append(found["id"])
                continue
            
            # Try by name (case-insensitive)
            found = await db.users.find_one({
                "name": {"$regex": f"^{re.escape(mention)}$", "$options": "i"},
                "tenant_id": tenant_id
            }, {"id": 1, "_id": 0})
            if found:
                mentioned_user_ids.append(found["id"])
        
        if not mentioned_user_ids:
            raise HTTPException(status_code=400, detail="No valid users to mention")
        
        # Create mention notifications
        for target_id in mentioned_user_ids:
            notification = {
                "id": str(uuid.uuid4()),
                "tenant_id": tenant_id,
                "user_id": target_id,
                "type": NotificationType.MENTION,
                "priority": NotificationPriority.HIGH,
                "title": f"{user.get('name', 'Someone')} mentioned you",
                "message": data.content[:200] + "..." if len(data.content) > 200 else data.content,
                "resource_type": data.context_type,
                "resource_id": data.context_id,
                "read": False,
                "created_by": user["id"],
                "created_at": now
            }
            
            await db.comm_notifications.insert_one(notification)
            
            # Send via WebSocket
            await ws_manager.send_to_user(target_id, {
                "type": "mention",
                "data": {k: v for k, v in notification.items() if k != "_id"}
            })
        
        return {"message": f"Mentioned {len(mentioned_user_ids)} users"}
    
    @communication_core_router.get("/users/search")
    async def search_users_for_mention(
        request: Request,
        q: str = Query(..., min_length=1),
        limit: int = Query(default=10, le=20),
        user: dict = Depends(get_current_user)
    ):
        """Search users for @mention autocomplete"""
        tenant_id = user.get("tenant_id")
        
        # Search by name or email
        query = {
            "tenant_id": tenant_id,
            "$or": [
                {"name": {"$regex": q, "$options": "i"}},
                {"email": {"$regex": q, "$options": "i"}}
            ]
        }
        
        users = await db.users.find(
            query,
            {"id": 1, "name": 1, "email": 1, "_id": 0}
        ).limit(limit).to_list(limit)
        
        return {"users": users}
    
    # ==================== PRESENCE ====================
    
    @communication_core_router.get("/presence")
    async def get_online_users(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get list of online users in workspace"""
        tenant_id = user.get("tenant_id")
        online_user_ids = ws_manager.get_online_users(tenant_id)
        
        if not online_user_ids:
            return {"online_users": [], "count": 0}
        
        # Get user details
        users = await db.users.find(
            {"id": {"$in": online_user_ids}},
            {"id": 1, "name": 1, "email": 1, "_id": 0}
        ).to_list(100)
        
        return {
            "online_users": users,
            "count": len(users)
        }
    
    # ==================== WEBSOCKET ====================
    
    @communication_core_router.websocket("/ws")
    async def websocket_endpoint(
        websocket: WebSocket,
        token: str = Query(...)
    ):
        """
        WebSocket endpoint for real-time notifications.
        Connect with: ws://host/api/comm/ws?token=<jwt_token>
        """
        try:
            # Validate token
            payload = decode_token(token)
            if payload.get("type") != "access":
                await websocket.close(code=4001, reason="Invalid token")
                return
            
            user_id = payload.get("sub")
            tenant_id = payload.get("tenant_id")
            
            if not user_id or not tenant_id:
                await websocket.close(code=4002, reason="Invalid token payload")
                return
            
            # Connect
            await ws_manager.connect(websocket, user_id, tenant_id)
            
            # Send connected confirmation
            await websocket.send_json({
                "type": "connected",
                "user_id": user_id,
                "tenant_id": tenant_id
            })
            
            # Keep connection alive and handle incoming messages
            try:
                while True:
                    data = await websocket.receive_json()
                    
                    # Handle ping/pong
                    if data.get("type") == "ping":
                        await websocket.send_json({"type": "pong"})
                    
                    # Handle typing indicator (broadcast to channel)
                    elif data.get("type") == "typing":
                        channel = data.get("channel")
                        if channel:
                            await ws_manager.broadcast_to_tenant(
                                tenant_id,
                                {
                                    "type": "user_typing",
                                    "user_id": user_id,
                                    "channel": channel
                                },
                                exclude_user=user_id
                            )
            
            except WebSocketDisconnect:
                ws_manager.disconnect(websocket, user_id, tenant_id)
        
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            await websocket.close(code=4000, reason=str(e))
    
    return communication_core_router
