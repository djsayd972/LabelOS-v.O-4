# LabelOS - Field Testing Telemetry
# Lightweight internal metrics - no external dependencies
# Logs only - operational insights for stabilization

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional
import uuid
import logging

logger = logging.getLogger("labelos.telemetry")

# ============== LIGHTWEIGHT TELEMETRY ==============

class TelemetryService:
    """
    Internal telemetry for field testing.
    Tracks action success rates, flow completion, errors.
    Logs only - no external analytics.
    """
    
    def __init__(self, db):
        self.db = db
    
    async def log_action(
        self,
        action: str,
        success: bool,
        user_id: str = None,
        tenant_id: str = None,
        duration_ms: float = None,
        metadata: dict = None
    ):
        """Log an action for telemetry"""
        entry = {
            "id": str(uuid.uuid4()),
            "action": action,
            "success": success,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "duration_ms": duration_ms,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        try:
            await self.db.telemetry_actions.insert_one(entry)
        except Exception as e:
            logger.warning(f"Failed to log telemetry: {e}")
    
    async def log_flow_step(
        self,
        flow_id: str,
        flow_name: str,
        step: str,
        completed: bool,
        user_id: str = None,
        tenant_id: str = None
    ):
        """Log a flow step (onboarding, checkout, etc.)"""
        entry = {
            "id": str(uuid.uuid4()),
            "flow_id": flow_id,
            "flow_name": flow_name,
            "step": step,
            "completed": completed,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        try:
            await self.db.telemetry_flows.insert_one(entry)
        except Exception as e:
            logger.warning(f"Failed to log flow step: {e}")
    
    async def log_error(
        self,
        error_type: str,
        error_message: str,
        endpoint: str = None,
        user_id: str = None,
        tenant_id: str = None,
        request_id: str = None
    ):
        """Log an error for analysis"""
        entry = {
            "id": str(uuid.uuid4()),
            "error_type": error_type,
            "error_message": error_message[:500],  # Truncate
            "endpoint": endpoint,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "request_id": request_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        try:
            await self.db.telemetry_errors.insert_one(entry)
        except Exception as e:
            logger.warning(f"Failed to log error telemetry: {e}")
    
    async def get_action_stats(self, hours: int = 24) -> Dict:
        """Get action success rate stats"""
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        
        pipeline = [
            {"$match": {"timestamp": {"$gt": cutoff}}},
            {"$group": {
                "_id": "$action",
                "total": {"$sum": 1},
                "successes": {"$sum": {"$cond": ["$success", 1, 0]}},
                "failures": {"$sum": {"$cond": ["$success", 0, 1]}},
                "avg_duration_ms": {"$avg": "$duration_ms"}
            }},
            {"$sort": {"total": -1}},
            {"$limit": 50}
        ]
        
        stats = await self.db.telemetry_actions.aggregate(pipeline).to_list(50)
        
        # Calculate success rates
        for stat in stats:
            if stat["total"] > 0:
                stat["success_rate"] = round(stat["successes"] / stat["total"] * 100, 1)
            else:
                stat["success_rate"] = 0
        
        return {
            "period_hours": hours,
            "actions": stats
        }
    
    async def get_error_stats(self, hours: int = 24) -> Dict:
        """Get error frequency stats"""
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        
        pipeline = [
            {"$match": {"timestamp": {"$gt": cutoff}}},
            {"$group": {
                "_id": {"error_type": "$error_type", "endpoint": "$endpoint"},
                "count": {"$sum": 1},
                "last_occurrence": {"$max": "$timestamp"}
            }},
            {"$sort": {"count": -1}},
            {"$limit": 50}
        ]
        
        stats = await self.db.telemetry_errors.aggregate(pipeline).to_list(50)
        
        return {
            "period_hours": hours,
            "errors": stats,
            "total_errors": sum(s["count"] for s in stats)
        }
    
    async def get_flow_completion_stats(self, flow_name: str, hours: int = 168) -> Dict:
        """Get flow completion stats (default 7 days)"""
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        
        # Get all unique flows
        pipeline = [
            {"$match": {"flow_name": flow_name, "timestamp": {"$gt": cutoff}}},
            {"$group": {
                "_id": "$flow_id",
                "steps_completed": {"$addToSet": {"$cond": ["$completed", "$step", None]}},
                "user_id": {"$first": "$user_id"},
                "start_time": {"$min": "$timestamp"},
                "last_step_time": {"$max": "$timestamp"}
            }}
        ]
        
        flows = await self.db.telemetry_flows.aggregate(pipeline).to_list(1000)
        
        # Calculate completion rate
        total_flows = len(flows)
        completed_flows = 0
        drop_off_points = {}
        
        for flow in flows:
            steps = [s for s in flow.get("steps_completed", []) if s]
            if "complete" in steps or "finished" in steps:
                completed_flows += 1
            else:
                # Track drop-off
                last_step = max(steps) if steps else "start"
                drop_off_points[last_step] = drop_off_points.get(last_step, 0) + 1
        
        completion_rate = round(completed_flows / total_flows * 100, 1) if total_flows > 0 else 0
        
        return {
            "flow_name": flow_name,
            "period_hours": hours,
            "total_started": total_flows,
            "total_completed": completed_flows,
            "completion_rate": completion_rate,
            "drop_off_points": drop_off_points
        }
    
    async def get_onboarding_drop_off(self) -> Dict:
        """Get onboarding drop-off analysis"""
        return await self.get_flow_completion_stats("onboarding", hours=168)


# ============== DB INDEXES ==============

async def create_db_indexes(db):
    """Create indexes for common queries - performance optimization"""
    indexes_created = []
    
    try:
        # Tenant-based queries (most common)
        await db.artists.create_index([("tenant_id", 1)])
        indexes_created.append("artists.tenant_id")
        
        await db.projects.create_index([("tenant_id", 1)])
        indexes_created.append("projects.tenant_id")
        
        await db.releases.create_index([("tenant_id", 1)])
        indexes_created.append("releases.tenant_id")
        
        await db.tasks.create_index([("tenant_id", 1)])
        indexes_created.append("tasks.tenant_id")
        
        await db.documents.create_index([("tenant_id", 1)])
        indexes_created.append("documents.tenant_id")
        
        # User lookups
        await db.users.create_index([("email", 1)], unique=True)
        indexes_created.append("users.email (unique)")
        
        await db.users.create_index([("tenant_id", 1)])
        indexes_created.append("users.tenant_id")
        
        # Membership queries
        await db.workspace_memberships.create_index([("workspace_id", 1), ("status", 1)])
        indexes_created.append("workspace_memberships.workspace_id+status")
        
        await db.workspace_memberships.create_index([("user_id", 1)])
        indexes_created.append("workspace_memberships.user_id")
        
        # Audit log queries (time-based)
        await db.audit_logs.create_index([("workspace_id", 1), ("timestamp", -1)])
        indexes_created.append("audit_logs.workspace_id+timestamp")
        
        # Stripe events (idempotency)
        await db.stripe_events.create_index([("stripe_event_id", 1)], unique=True)
        indexes_created.append("stripe_events.stripe_event_id (unique)")
        
        # Notifications
        await db.comm_notifications.create_index([("tenant_id", 1), ("created_at", -1)])
        indexes_created.append("comm_notifications.tenant_id+created_at")
        
        # Telemetry
        await db.telemetry_actions.create_index([("timestamp", -1)])
        indexes_created.append("telemetry_actions.timestamp")
        
        await db.telemetry_errors.create_index([("timestamp", -1)])
        indexes_created.append("telemetry_errors.timestamp")
        
        logger.info(f"Created {len(indexes_created)} DB indexes")
        
    except Exception as e:
        logger.warning(f"Some indexes may already exist: {e}")
    
    return indexes_created


# ============== ROUTE FACTORY ==============

def create_telemetry_routes(db):
    """Create telemetry routes for admin dashboard"""
    from auth_enhanced import decode_token
    
    router = APIRouter(prefix="/api/telemetry", tags=["telemetry"])
    security = HTTPBearer(auto_error=False)
    
    telemetry_service = TelemetryService(db)
    
    async def require_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "super_admin", "admin"]:
            raise HTTPException(status_code=403, detail="Admin required")
        return user
    
    @router.get("/actions")
    async def get_action_stats(
        hours: int = 24,
        user: dict = Depends(require_admin)
    ):
        """Get action success rate stats"""
        return await telemetry_service.get_action_stats(hours)
    
    @router.get("/errors")
    async def get_error_stats(
        hours: int = 24,
        user: dict = Depends(require_admin)
    ):
        """Get error frequency stats"""
        return await telemetry_service.get_error_stats(hours)
    
    @router.get("/flows/{flow_name}")
    async def get_flow_stats(
        flow_name: str,
        hours: int = 168,
        user: dict = Depends(require_admin)
    ):
        """Get flow completion stats"""
        return await telemetry_service.get_flow_completion_stats(flow_name, hours)
    
    @router.get("/onboarding")
    async def get_onboarding_stats(user: dict = Depends(require_admin)):
        """Get onboarding drop-off analysis"""
        return await telemetry_service.get_onboarding_drop_off()
    
    @router.post("/init-indexes")
    async def init_indexes(user: dict = Depends(require_admin)):
        """Initialize DB indexes (run once)"""
        indexes = await create_db_indexes(db)
        return {"status": "success", "indexes_created": indexes}
    
    return router, telemetry_service
