# LabelOS V3 - Communication Layer
# Contextual comments, threads, activity feed
# NON-DESTRUCTIVE: New module, additive only

from datetime import datetime, timezone
from typing import Optional, List
from enum import Enum
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

communication_router = APIRouter(prefix="/api/communication", tags=["communication"])


# ============== ENUMS ==============

class EntityType(str, Enum):
    RELEASE = "release"
    TASK = "task"
    PROJECT = "project"
    DOCUMENT = "document"
    ARTIST = "artist"


class ActivityType(str, Enum):
    COMMENT = "comment"
    STATUS_CHANGE = "status_change"
    ASSIGNMENT = "assignment"
    CREATION = "creation"
    UPDATE = "update"
    DELETION = "deletion"
    APPROVAL = "approval"
    UPLOAD = "upload"
    MENTION = "mention"


# ============== MODELS ==============

class CommentCreate(BaseModel):
    entity_type: EntityType
    entity_id: str
    content: str
    parent_id: Optional[str] = None  # For threaded replies
    mentions: Optional[List[str]] = []  # User IDs mentioned


class CommentUpdate(BaseModel):
    content: str


class CommentResponse(BaseModel):
    id: str
    entity_type: str
    entity_id: str
    content: str
    author_id: str
    author_name: str
    parent_id: Optional[str]
    mentions: List[str]
    created_at: str
    updated_at: str
    is_edited: bool
    replies_count: int = 0


class ActivityLogCreate(BaseModel):
    entity_type: EntityType
    entity_id: str
    activity_type: ActivityType
    description: str
    metadata: Optional[dict] = {}


# ============== ROUTES ==============

def create_communication_routes(db, get_current_user):
    """Create communication API routes"""

    # ============== COMMENTS ==============

    @communication_router.post("/comments", response_model=CommentResponse)
    async def create_comment(
        data: CommentCreate,
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Create a new comment on an entity"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace found")

        now = datetime.now(timezone.utc).isoformat()
        comment_id = str(uuid.uuid4())

        comment = {
            "id": comment_id,
            "tenant_id": workspace_id,
            "entity_type": data.entity_type.value,
            "entity_id": data.entity_id,
            "content": data.content,
            "author_id": user["id"],
            "author_name": user.get("name", "Unknown"),
            "parent_id": data.parent_id,
            "mentions": data.mentions or [],
            "is_edited": False,
            "created_at": now,
            "updated_at": now
        }

        await db.comments.insert_one(comment)

        # Log activity
        await _log_activity(
            db, workspace_id, user["id"],
            data.entity_type.value, data.entity_id,
            ActivityType.COMMENT.value,
            f"{user.get('name', 'Someone')} commented",
            {"comment_id": comment_id, "preview": data.content[:100]}
        )

        # Handle mentions - create notifications
        if data.mentions:
            for mentioned_user_id in data.mentions:
                await _create_notification(
                    db, workspace_id, mentioned_user_id,
                    "mention",
                    f"{user.get('name', 'Someone')} vous a mentionné",
                    {
                        "entity_type": data.entity_type.value,
                        "entity_id": data.entity_id,
                        "comment_id": comment_id
                    }
                )

        return {
            **comment,
            "replies_count": 0
        }

    @communication_router.get("/comments/{entity_type}/{entity_id}")
    async def get_comments(
        entity_type: EntityType,
        entity_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get all comments for an entity"""
        workspace_id = user.get("tenant_id")

        # Get top-level comments
        comments = await db.comments.find({
            "tenant_id": workspace_id,
            "entity_type": entity_type.value,
            "entity_id": entity_id,
            "parent_id": None
        }, {"_id": 0}).sort("created_at", -1).to_list(100)

        # Count replies for each comment
        for comment in comments:
            replies_count = await db.comments.count_documents({
                "parent_id": comment["id"]
            })
            comment["replies_count"] = replies_count

        return {
            "entity_type": entity_type.value,
            "entity_id": entity_id,
            "comments": comments,
            "total": len(comments)
        }

    @communication_router.get("/comments/{comment_id}/replies")
    async def get_comment_replies(
        comment_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get replies to a comment"""
        workspace_id = user.get("tenant_id")

        replies = await db.comments.find({
            "tenant_id": workspace_id,
            "parent_id": comment_id
        }, {"_id": 0}).sort("created_at", 1).to_list(50)

        return {
            "parent_id": comment_id,
            "replies": replies,
            "total": len(replies)
        }

    @communication_router.put("/comments/{comment_id}")
    async def update_comment(
        comment_id: str,
        data: CommentUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a comment (only author can edit)"""
        workspace_id = user.get("tenant_id")

        comment = await db.comments.find_one({
            "id": comment_id,
            "tenant_id": workspace_id
        })

        if not comment:
            raise HTTPException(status_code=404, detail="Comment not found")

        if comment["author_id"] != user["id"]:
            raise HTTPException(status_code=403, detail="Not authorized to edit this comment")

        now = datetime.now(timezone.utc).isoformat()

        await db.comments.update_one(
            {"id": comment_id},
            {"$set": {
                "content": data.content,
                "is_edited": True,
                "updated_at": now
            }}
        )

        return {"message": "Comment updated", "comment_id": comment_id}

    @communication_router.delete("/comments/{comment_id}")
    async def delete_comment(
        comment_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Soft delete a comment"""
        workspace_id = user.get("tenant_id")

        comment = await db.comments.find_one({
            "id": comment_id,
            "tenant_id": workspace_id
        })

        if not comment:
            raise HTTPException(status_code=404, detail="Comment not found")

        # Only author or admin can delete
        is_admin = user.get("role") in ["admin", "super_admin", "SYSTEM_ADMIN", "LABEL_ADMIN"]
        if comment["author_id"] != user["id"] and not is_admin:
            raise HTTPException(status_code=403, detail="Not authorized to delete this comment")

        # Soft delete - keep for audit
        await db.comments.update_one(
            {"id": comment_id},
            {"$set": {
                "deleted": True,
                "deleted_at": datetime.now(timezone.utc).isoformat(),
                "deleted_by": user["id"]
            }}
        )

        return {"message": "Comment deleted", "comment_id": comment_id}

    # ============== ACTIVITY FEED ==============

    @communication_router.get("/activity/workspace")
    async def get_workspace_activity(
        limit: int = 50,
        offset: int = 0,
        user: dict = Depends(get_current_user)
    ):
        """Get activity feed for the entire workspace"""
        workspace_id = user.get("tenant_id")

        activities = await db.activity_log.find(
            {"tenant_id": workspace_id},
            {"_id": 0}
        ).sort("created_at", -1).skip(offset).limit(limit).to_list(limit)

        total = await db.activity_log.count_documents({"tenant_id": workspace_id})

        return {
            "activities": activities,
            "total": total,
            "limit": limit,
            "offset": offset
        }

    @communication_router.get("/activity/{entity_type}/{entity_id}")
    async def get_entity_activity(
        entity_type: EntityType,
        entity_id: str,
        limit: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get activity history for a specific entity"""
        workspace_id = user.get("tenant_id")

        activities = await db.activity_log.find({
            "tenant_id": workspace_id,
            "entity_type": entity_type.value,
            "entity_id": entity_id
        }, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)

        return {
            "entity_type": entity_type.value,
            "entity_id": entity_id,
            "activities": activities,
            "total": len(activities)
        }

    @communication_router.get("/activity/my-feed")
    async def get_my_activity(
        limit: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get activity relevant to the current user"""
        workspace_id = user.get("tenant_id")
        user_id = user["id"]

        # Get activities where user is actor or mentioned
        activities = await db.activity_log.find({
            "tenant_id": workspace_id,
            "$or": [
                {"actor_id": user_id},
                {"metadata.mentions": user_id},
                {"metadata.assigned_to": user_id}
            ]
        }, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)

        return {
            "activities": activities,
            "total": len(activities)
        }

    # ============== NOTIFICATIONS ==============

    @communication_router.get("/notifications")
    async def get_notifications(
        unread_only: bool = False,
        limit: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get notifications for the current user"""
        workspace_id = user.get("tenant_id")
        user_id = user["id"]

        query = {
            "tenant_id": workspace_id,
            "user_id": user_id
        }
        if unread_only:
            query["read"] = False

        notifications = await db.notifications.find(
            query, {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)

        unread_count = await db.notifications.count_documents({
            "tenant_id": workspace_id,
            "user_id": user_id,
            "read": False
        })

        return {
            "notifications": notifications,
            "unread_count": unread_count,
            "total": len(notifications)
        }

    @communication_router.post("/notifications/{notification_id}/read")
    async def mark_notification_read(
        notification_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Mark a notification as read"""
        await db.notifications.update_one(
            {"id": notification_id, "user_id": user["id"]},
            {"$set": {"read": True, "read_at": datetime.now(timezone.utc).isoformat()}}
        )
        return {"message": "Notification marked as read"}

    @communication_router.post("/notifications/read-all")
    async def mark_all_notifications_read(
        user: dict = Depends(get_current_user)
    ):
        """Mark all notifications as read"""
        workspace_id = user.get("tenant_id")

        result = await db.notifications.update_many(
            {"tenant_id": workspace_id, "user_id": user["id"], "read": False},
            {"$set": {"read": True, "read_at": datetime.now(timezone.utc).isoformat()}}
        )

        return {"message": f"Marked {result.modified_count} notifications as read"}

    return communication_router


# ============== HELPER FUNCTIONS ==============

async def _log_activity(
    db, workspace_id: str, actor_id: str,
    entity_type: str, entity_id: str,
    activity_type: str, description: str,
    metadata: dict = None
):
    """Log an activity to the activity feed"""
    activity_id = str(uuid.uuid4())

    # Get actor name
    actor = await db.users.find_one({"id": actor_id}, {"name": 1})
    actor_name = actor.get("name", "Unknown") if actor else "Unknown"

    activity = {
        "id": activity_id,
        "tenant_id": workspace_id,
        "actor_id": actor_id,
        "actor_name": actor_name,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "activity_type": activity_type,
        "description": description,
        "metadata": metadata or {},
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    await db.activity_log.insert_one(activity)
    return activity_id


async def _create_notification(
    db, workspace_id: str, user_id: str,
    notification_type: str, message: str,
    data: dict = None
):
    """Create a notification for a user"""
    notification_id = str(uuid.uuid4())

    notification = {
        "id": notification_id,
        "tenant_id": workspace_id,
        "user_id": user_id,
        "type": notification_type,
        "message": message,
        "data": data or {},
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    await db.notifications.insert_one(notification)
    return notification_id


# Export helper for use in other modules
def log_activity_helper(db):
    """Returns a helper function for logging activities from other modules"""
    async def log(workspace_id, actor_id, entity_type, entity_id, activity_type, description, metadata=None):
        return await _log_activity(db, workspace_id, actor_id, entity_type, entity_id, activity_type, description, metadata)
    return log
