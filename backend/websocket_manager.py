# LabelOS WebSocket Manager
# Real-time synchronization across all clients

import asyncio
import json
from datetime import datetime, timezone
from typing import Dict, Set, Optional, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])


class WebSocketMessage(BaseModel):
    """Standard WebSocket message format"""
    type: str  # event type: data_update, notification, presence, etc.
    channel: str  # channel/room: global, workspace:{id}, user:{id}
    payload: dict  # event data
    timestamp: str = None
    
    def __init__(self, **data):
        if 'timestamp' not in data or data['timestamp'] is None:
            data['timestamp'] = datetime.now(timezone.utc).isoformat()
        super().__init__(**data)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time updates
    Supports channels/rooms for targeted broadcasting
    """
    
    def __init__(self):
        # All active connections: {websocket: {user_id, workspace_id, channels}}
        self.active_connections: Dict[WebSocket, dict] = {}
        # Channel subscriptions: {channel_name: set of websockets}
        self.channels: Dict[str, Set[WebSocket]] = {}
        # User presence tracking
        self.user_presence: Dict[str, dict] = {}
        
    async def connect(
        self, 
        websocket: WebSocket, 
        user_id: str = None,
        workspace_id: str = None
    ):
        """Accept and register a new WebSocket connection"""
        await websocket.accept()
        
        self.active_connections[websocket] = {
            "user_id": user_id,
            "workspace_id": workspace_id,
            "connected_at": datetime.now(timezone.utc).isoformat(),
            "channels": set()
        }
        
        # Auto-subscribe to relevant channels
        if user_id:
            await self.subscribe(websocket, f"user:{user_id}")
            self.user_presence[user_id] = {
                "status": "online",
                "last_seen": datetime.now(timezone.utc).isoformat()
            }
            
        if workspace_id:
            await self.subscribe(websocket, f"workspace:{workspace_id}")
            
        # Subscribe to global channel
        await self.subscribe(websocket, "global")
        
        logger.info(f"WebSocket connected: user={user_id}, workspace={workspace_id}")
        
        # Notify others of presence
        if user_id and workspace_id:
            await self.broadcast_to_channel(
                f"workspace:{workspace_id}",
                WebSocketMessage(
                    type="presence",
                    channel=f"workspace:{workspace_id}",
                    payload={
                        "event": "user_connected",
                        "user_id": user_id,
                        "status": "online"
                    }
                ),
                exclude=websocket
            )
        
        return True
    
    async def disconnect(self, websocket: WebSocket):
        """Handle WebSocket disconnection"""
        if websocket not in self.active_connections:
            return
            
        conn_info = self.active_connections[websocket]
        user_id = conn_info.get("user_id")
        workspace_id = conn_info.get("workspace_id")
        
        # Unsubscribe from all channels
        for channel in list(conn_info.get("channels", [])):
            await self.unsubscribe(websocket, channel)
        
        # Update presence
        if user_id:
            self.user_presence[user_id] = {
                "status": "offline",
                "last_seen": datetime.now(timezone.utc).isoformat()
            }
            
            # Notify others
            if workspace_id:
                await self.broadcast_to_channel(
                    f"workspace:{workspace_id}",
                    WebSocketMessage(
                        type="presence",
                        channel=f"workspace:{workspace_id}",
                        payload={
                            "event": "user_disconnected",
                            "user_id": user_id,
                            "status": "offline"
                        }
                    )
                )
        
        del self.active_connections[websocket]
        logger.info(f"WebSocket disconnected: user={user_id}")
    
    async def subscribe(self, websocket: WebSocket, channel: str):
        """Subscribe a connection to a channel"""
        if channel not in self.channels:
            self.channels[channel] = set()
        
        self.channels[channel].add(websocket)
        
        if websocket in self.active_connections:
            self.active_connections[websocket]["channels"].add(channel)
    
    async def unsubscribe(self, websocket: WebSocket, channel: str):
        """Unsubscribe a connection from a channel"""
        if channel in self.channels:
            self.channels[channel].discard(websocket)
            if not self.channels[channel]:
                del self.channels[channel]
        
        if websocket in self.active_connections:
            self.active_connections[websocket]["channels"].discard(channel)
    
    async def send_personal(self, websocket: WebSocket, message: WebSocketMessage):
        """Send message to a specific connection"""
        try:
            await websocket.send_json(message.dict())
        except Exception as e:
            logger.error(f"Failed to send personal message: {e}")
            await self.disconnect(websocket)
    
    async def broadcast_to_channel(
        self, 
        channel: str, 
        message: WebSocketMessage,
        exclude: WebSocket = None
    ):
        """Broadcast message to all subscribers of a channel"""
        if channel not in self.channels:
            return
            
        disconnected = []
        for websocket in self.channels[channel]:
            if websocket == exclude:
                continue
            try:
                await websocket.send_json(message.dict())
            except Exception as e:
                logger.error(f"Failed to broadcast to channel {channel}: {e}")
                disconnected.append(websocket)
        
        # Clean up disconnected
        for ws in disconnected:
            await self.disconnect(ws)
    
    async def broadcast_to_workspace(
        self, 
        workspace_id: str, 
        message: WebSocketMessage,
        exclude: WebSocket = None
    ):
        """Convenience method for workspace broadcasts"""
        await self.broadcast_to_channel(f"workspace:{workspace_id}", message, exclude)
    
    async def broadcast_to_user(self, user_id: str, message: WebSocketMessage):
        """Send message to a specific user (all their connections)"""
        await self.broadcast_to_channel(f"user:{user_id}", message)
    
    async def broadcast_global(self, message: WebSocketMessage):
        """Broadcast to all connected clients"""
        await self.broadcast_to_channel("global", message)
    
    def get_online_users(self, workspace_id: str = None) -> list:
        """Get list of online users, optionally filtered by workspace"""
        online = []
        for ws, info in self.active_connections.items():
            if workspace_id and info.get("workspace_id") != workspace_id:
                continue
            if info.get("user_id"):
                online.append({
                    "user_id": info["user_id"],
                    "workspace_id": info.get("workspace_id"),
                    "connected_at": info.get("connected_at")
                })
        return online
    
    def get_connection_count(self) -> int:
        """Get total number of active connections"""
        return len(self.active_connections)


# Global connection manager instance
manager = ConnectionManager()


# ==================== WebSocket Endpoint ====================

@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(None),
    workspace_id: str = Query(None)
):
    """
    Main WebSocket endpoint for real-time updates
    
    Connect with: ws://host/ws?token=JWT&workspace_id=WORKSPACE_ID
    
    Message format (send/receive):
    {
        "type": "subscribe|unsubscribe|ping|data_update|...",
        "channel": "channel_name",
        "payload": { ... }
    }
    """
    user_id = None
    
    # Validate token and extract user_id
    if token:
        try:
            from auth import decode_token
            payload = decode_token(token)
            user_id = payload.get("sub")
        except Exception as e:
            logger.warning(f"Invalid WebSocket token: {e}")
    
    await manager.connect(websocket, user_id=user_id, workspace_id=workspace_id)
    
    # Send initial connection confirmation
    await manager.send_personal(websocket, WebSocketMessage(
        type="connected",
        channel="system",
        payload={
            "user_id": user_id,
            "workspace_id": workspace_id,
            "online_users": manager.get_online_users(workspace_id)
        }
    ))
    
    try:
        while True:
            # Receive and process messages
            data = await websocket.receive_json()
            
            msg_type = data.get("type", "")
            channel = data.get("channel", "")
            payload = data.get("payload", {})
            
            # Handle different message types
            if msg_type == "ping":
                await manager.send_personal(websocket, WebSocketMessage(
                    type="pong",
                    channel="system",
                    payload={"timestamp": datetime.now(timezone.utc).isoformat()}
                ))
                
            elif msg_type == "subscribe":
                await manager.subscribe(websocket, channel)
                await manager.send_personal(websocket, WebSocketMessage(
                    type="subscribed",
                    channel=channel,
                    payload={"success": True}
                ))
                
            elif msg_type == "unsubscribe":
                await manager.unsubscribe(websocket, channel)
                await manager.send_personal(websocket, WebSocketMessage(
                    type="unsubscribed",
                    channel=channel,
                    payload={"success": True}
                ))
                
            elif msg_type == "get_online_users":
                users = manager.get_online_users(workspace_id)
                await manager.send_personal(websocket, WebSocketMessage(
                    type="online_users",
                    channel="system",
                    payload={"users": users}
                ))
                
            elif msg_type == "broadcast":
                # Allow clients to broadcast to their workspace
                if workspace_id:
                    await manager.broadcast_to_workspace(
                        workspace_id,
                        WebSocketMessage(
                            type=payload.get("event_type", "custom"),
                            channel=f"workspace:{workspace_id}",
                            payload=payload
                        ),
                        exclude=websocket
                    )
                    
    except WebSocketDisconnect:
        await manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await manager.disconnect(websocket)


# ==================== Helper Functions for Broadcasting ====================

async def broadcast_data_update(
    entity_type: str,
    entity_id: str,
    action: str,  # created, updated, deleted
    data: dict,
    workspace_id: str = None
):
    """
    Broadcast a data update to relevant clients
    Called from other parts of the application when data changes
    """
    message = WebSocketMessage(
        type="data_update",
        channel=f"workspace:{workspace_id}" if workspace_id else "global",
        payload={
            "entity_type": entity_type,
            "entity_id": entity_id,
            "action": action,
            "data": data
        }
    )
    
    if workspace_id:
        await manager.broadcast_to_workspace(workspace_id, message)
    else:
        await manager.broadcast_global(message)


async def broadcast_notification(
    user_id: str = None,
    workspace_id: str = None,
    title: str = "",
    message: str = "",
    level: str = "info",  # info, success, warning, error
    data: dict = None
):
    """Send a notification to specific user or workspace"""
    notification = WebSocketMessage(
        type="notification",
        channel=f"user:{user_id}" if user_id else f"workspace:{workspace_id}",
        payload={
            "title": title,
            "message": message,
            "level": level,
            "data": data or {}
        }
    )
    
    if user_id:
        await manager.broadcast_to_user(user_id, notification)
    elif workspace_id:
        await manager.broadcast_to_workspace(workspace_id, notification)


# ==================== REST Endpoints for WebSocket Status ====================

@router.get("/api/ws/status")
async def get_websocket_status():
    """Get WebSocket server status"""
    return {
        "status": "online",
        "connections": manager.get_connection_count(),
        "channels": list(manager.channels.keys())
    }


@router.get("/api/ws/online-users")
async def get_online_users(workspace_id: str = None):
    """Get list of online users"""
    return {
        "users": manager.get_online_users(workspace_id),
        "count": len(manager.get_online_users(workspace_id))
    }
