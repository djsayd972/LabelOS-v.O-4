# LabelOS Real-Time Broadcast Utilities
# Automatically broadcast data updates to connected WebSocket clients

import asyncio
from typing import Optional, Any
import logging

logger = logging.getLogger(__name__)

# Import the WebSocket manager
try:
    from websocket_manager import manager, broadcast_data_update, broadcast_notification
except ImportError:
    manager = None
    broadcast_data_update = None
    broadcast_notification = None
    logger.warning("WebSocket manager not available for real-time broadcasts")


async def broadcast_entity_change(
    entity_type: str,
    entity_id: str,
    action: str,  # "created", "updated", "deleted"
    data: dict = None,
    workspace_id: str = None,
    user_id: str = None
):
    """
    Broadcast an entity change to all connected clients
    
    Usage:
        await broadcast_entity_change("release", release_id, "created", release_data, workspace_id)
        await broadcast_entity_change("artist", artist_id, "updated", artist_data)
        await broadcast_entity_change("track", track_id, "deleted", None, workspace_id)
    """
    if broadcast_data_update is None:
        logger.debug(f"WebSocket not available, skipping broadcast for {entity_type}:{entity_id}")
        return
    
    try:
        await broadcast_data_update(
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            data=data or {},
            workspace_id=workspace_id
        )
        logger.info(f"Broadcasted {action} for {entity_type}:{entity_id}")
    except Exception as e:
        logger.error(f"Failed to broadcast {entity_type} update: {e}")


async def broadcast_user_notification(
    user_id: str,
    title: str,
    message: str,
    level: str = "info",
    data: dict = None
):
    """
    Send a notification to a specific user
    
    Usage:
        await broadcast_user_notification(user_id, "Release Approved", "Your release has been approved!", "success")
    """
    if broadcast_notification is None:
        return
    
    try:
        await broadcast_notification(
            user_id=user_id,
            title=title,
            message=message,
            level=level,
            data=data
        )
    except Exception as e:
        logger.error(f"Failed to send notification to user {user_id}: {e}")


async def broadcast_workspace_notification(
    workspace_id: str,
    title: str,
    message: str,
    level: str = "info",
    data: dict = None
):
    """
    Send a notification to all users in a workspace
    
    Usage:
        await broadcast_workspace_notification(workspace_id, "New Release", "A new release was added", "info")
    """
    if broadcast_notification is None:
        return
    
    try:
        await broadcast_notification(
            workspace_id=workspace_id,
            title=title,
            message=message,
            level=level,
            data=data
        )
    except Exception as e:
        logger.error(f"Failed to send notification to workspace {workspace_id}: {e}")


# Entity-specific broadcast helpers

async def broadcast_release_update(release_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast release changes"""
    await broadcast_entity_change("release", release_id, action, data, workspace_id)


async def broadcast_artist_update(artist_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast artist changes"""
    await broadcast_entity_change("artist", artist_id, action, data, workspace_id)


async def broadcast_project_update(project_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast project changes"""
    await broadcast_entity_change("project", project_id, action, data, workspace_id)


async def broadcast_task_update(task_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast task changes"""
    await broadcast_entity_change("task", task_id, action, data, workspace_id)


async def broadcast_track_update(track_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast track changes"""
    await broadcast_entity_change("track", track_id, action, data, workspace_id)


async def broadcast_document_update(doc_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast document changes"""
    await broadcast_entity_change("document", doc_id, action, data, workspace_id)


async def broadcast_partner_update(partner_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast partner changes"""
    await broadcast_entity_change("partner", partner_id, action, data, workspace_id)


async def broadcast_approval_update(approval_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast approval changes"""
    await broadcast_entity_change("approval", approval_id, action, data, workspace_id)


async def broadcast_notification_update(notification_id: str, action: str, data: dict, workspace_id: str = None):
    """Broadcast notification changes"""
    await broadcast_entity_change("notification", notification_id, action, data, workspace_id)


async def broadcast_dashboard_refresh(workspace_id: str, dashboard_type: str = "all"):
    """Trigger dashboard refresh for all users in workspace"""
    await broadcast_entity_change("dashboard", dashboard_type, "refresh", {"type": dashboard_type}, workspace_id)
