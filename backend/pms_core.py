# PMS Core Module for LabelOS v1
# Professional Management System: Tasks, Alerts, Planning, Dashboard
# Strict workspace isolation, RBAC enforcement, audit logging

from fastapi import APIRouter, HTTPException, Depends, Request, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid

# Real-time broadcast imports
try:
    from realtime_broadcast import (
        broadcast_task_update, 
        broadcast_release_update,
        broadcast_entity_change,
        broadcast_dashboard_refresh
    )
    REALTIME_ENABLED = True
except ImportError:
    REALTIME_ENABLED = False

pms_router = APIRouter(prefix="/api/pms", tags=["pms"])
security = HTTPBearer(auto_error=False)

# ============== ENUMS ==============

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    DONE = "done"

class LinkedEntityType(str, Enum):
    RELEASE = "release"
    TRACK = "track"
    DOCUMENT = "document"
    ROYALTY = "royalty"
    CONTRACT = "contract"
    PROJECT = "project"
    ARTIST = "artist"
    OTHER = "other"

class AlertType(str, Enum):
    QC_FAIL = "QC_FAIL"
    DEADLINE = "DEADLINE"
    DOC_EXPIRED = "DOC_EXPIRED"
    ROYALTY_BLOCK = "ROYALTY_BLOCK"
    TASK_OVERDUE = "TASK_OVERDUE"
    RELEASE_RISK = "RELEASE_RISK"
    SYSTEM = "SYSTEM"

class AlertSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"

class PlanningEventType(str, Enum):
    RELEASE = "release"
    TASK = "task"
    CONTRACT = "contract"
    ROYALTY = "royalty"
    EXTERNAL = "external"
    MILESTONE = "milestone"

# ============== TASK MODELS ==============

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    linked_entity_type: Optional[LinkedEntityType] = None
    linked_entity_id: Optional[str] = None
    assigned_to: Optional[str] = None  # user_id
    priority: TaskPriority = TaskPriority.MEDIUM
    deadline: Optional[str] = None  # ISO date
    tags: Optional[List[str]] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    linked_entity_type: Optional[LinkedEntityType] = None
    linked_entity_id: Optional[str] = None
    assigned_to: Optional[str] = None
    priority: Optional[TaskPriority] = None
    status: Optional[TaskStatus] = None
    deadline: Optional[str] = None
    tags: Optional[List[str]] = None

class TaskResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    description: Optional[str]
    linked_entity_type: Optional[str]
    linked_entity_id: Optional[str]
    owner_user_id: str
    assigned_to: Optional[str]
    assigned_to_name: Optional[str] = None
    priority: str
    status: str
    deadline: Optional[str]
    tags: Optional[List[str]]
    history: Optional[List[Dict]] = None
    created_at: str
    updated_at: str

# ============== ALERT MODELS ==============

class AlertResponse(BaseModel):
    id: str
    workspace_id: str
    type: str
    severity: str
    message: str
    linked_entity_type: Optional[str]
    linked_entity_id: Optional[str]
    assigned_user_id: Optional[str]
    read_status: bool
    created_at: str

# ============== PLANNING MODELS ==============

class PlanningEventCreate(BaseModel):
    title: str
    event_type: PlanningEventType
    linked_entity_type: Optional[LinkedEntityType] = None
    linked_entity_id: Optional[str] = None
    start_date: str  # ISO date
    end_date: Optional[str] = None
    color_code: Optional[str] = "#00E0C6"
    description: Optional[str] = None

class PlanningEventUpdate(BaseModel):
    title: Optional[str] = None
    event_type: Optional[PlanningEventType] = None
    linked_entity_type: Optional[LinkedEntityType] = None
    linked_entity_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    color_code: Optional[str] = None
    description: Optional[str] = None

class PlanningEventResponse(BaseModel):
    id: str
    workspace_id: str
    title: str
    event_type: str
    linked_entity_type: Optional[str]
    linked_entity_id: Optional[str]
    start_date: str
    end_date: Optional[str]
    owner_user_id: str
    color_code: str
    description: Optional[str]
    created_at: str

# ============== DASHBOARD MODELS ==============

class PMSDashboardSummary(BaseModel):
    releases_pipeline: Dict[str, int]
    critical_tasks: List[Dict]
    recent_alerts: List[Dict]
    upcoming_events: List[Dict]
    overdue_tasks_count: int
    unread_alerts_count: int

# ============== ALERT ENGINE ==============

class AlertEngine:
    """Automated alert generation engine"""
    
    def __init__(self, db):
        self.db = db
    
    async def create_alert(
        self,
        workspace_id: str,
        alert_type: AlertType,
        severity: AlertSeverity,
        message: str,
        linked_entity_type: Optional[str] = None,
        linked_entity_id: Optional[str] = None,
        assigned_user_id: Optional[str] = None
    ) -> Dict:
        """Create a new alert"""
        alert_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        alert = {
            "id": alert_id,
            "workspace_id": workspace_id,
            "type": alert_type.value,
            "severity": severity.value,
            "message": message,
            "linked_entity_type": linked_entity_type,
            "linked_entity_id": linked_entity_id,
            "assigned_user_id": assigned_user_id,
            "read_status": False,
            "created_at": now
        }
        
        await self.db.pms_alerts.insert_one(alert)
        return alert
    
    async def check_qc_failures(self, workspace_id: str):
        """Check for QC failures and create alerts"""
        # Find releases with QC_FAIL status without recent alerts
        qc_failed = await self.db.releases.find({
            "workspace_id": workspace_id,
            "status": "QC_FAIL"
        }, {"_id": 0}).to_list(100)
        
        for release in qc_failed:
            # Check if alert already exists for this
            existing = await self.db.pms_alerts.find_one({
                "workspace_id": workspace_id,
                "type": AlertType.QC_FAIL.value,
                "linked_entity_id": release["id"],
                "read_status": False
            })
            
            if not existing:
                await self.create_alert(
                    workspace_id=workspace_id,
                    alert_type=AlertType.QC_FAIL,
                    severity=AlertSeverity.CRITICAL,
                    message=f"Release '{release['title']}' failed QC check",
                    linked_entity_type="release",
                    linked_entity_id=release["id"]
                )
    
    async def check_release_deadlines(self, workspace_id: str):
        """Check for releases approaching deadline without being READY"""
        now = datetime.now(timezone.utc)
        warning_threshold = now + timedelta(days=7)
        
        # Find releases with release_date within 7 days that are not READY/SENT/LIVE
        releases = await self.db.releases.find({
            "workspace_id": workspace_id,
            "status": {"$in": ["DRAFT", "QC_FAIL"]},
            "release_date": {"$lte": warning_threshold.strftime("%Y-%m-%d")}
        }, {"_id": 0}).to_list(100)
        
        for release in releases:
            existing = await self.db.pms_alerts.find_one({
                "workspace_id": workspace_id,
                "type": AlertType.RELEASE_RISK.value,
                "linked_entity_id": release["id"],
                "read_status": False
            })
            
            if not existing:
                days_until = (datetime.strptime(release["release_date"], "%Y-%m-%d") - now).days
                severity = AlertSeverity.CRITICAL if days_until <= 3 else AlertSeverity.WARNING
                
                await self.create_alert(
                    workspace_id=workspace_id,
                    alert_type=AlertType.RELEASE_RISK,
                    severity=severity,
                    message=f"Release '{release['title']}' due in {days_until} days but not READY",
                    linked_entity_type="release",
                    linked_entity_id=release["id"]
                )
    
    async def check_overdue_tasks(self, workspace_id: str):
        """Check for overdue tasks"""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        overdue_tasks = await self.db.pms_tasks.find({
            "workspace_id": workspace_id,
            "status": {"$in": ["todo", "in_progress", "blocked"]},
            "deadline": {"$lt": now}
        }, {"_id": 0}).to_list(100)
        
        for task in overdue_tasks:
            existing = await self.db.pms_alerts.find_one({
                "workspace_id": workspace_id,
                "type": AlertType.TASK_OVERDUE.value,
                "linked_entity_id": task["id"],
                "read_status": False
            })
            
            if not existing:
                await self.create_alert(
                    workspace_id=workspace_id,
                    alert_type=AlertType.TASK_OVERDUE,
                    severity=AlertSeverity.WARNING,
                    message=f"Task '{task['title']}' is overdue",
                    linked_entity_type="task",
                    linked_entity_id=task["id"],
                    assigned_user_id=task.get("assigned_to")
                )
    
    async def check_ready_not_exported(self, workspace_id: str):
        """Check for READY releases not exported within 48 hours"""
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=48)).isoformat()
        
        ready_releases = await self.db.releases.find({
            "workspace_id": workspace_id,
            "status": "READY",
            "updated_at": {"$lt": cutoff}
        }, {"_id": 0}).to_list(100)
        
        for release in ready_releases:
            # Check if export exists
            export = await self.db.release_exports.find_one({
                "workspace_id": workspace_id,
                "release_id": release["id"]
            })
            
            if not export:
                existing = await self.db.pms_alerts.find_one({
                    "workspace_id": workspace_id,
                    "type": AlertType.DEADLINE.value,
                    "linked_entity_id": release["id"],
                    "read_status": False
                })
                
                if not existing:
                    await self.create_alert(
                        workspace_id=workspace_id,
                        alert_type=AlertType.DEADLINE,
                        severity=AlertSeverity.WARNING,
                        message=f"Release '{release['title']}' is READY but not exported (48h+)",
                        linked_entity_type="release",
                        linked_entity_id=release["id"]
                    )
    
    async def run_all_checks(self, workspace_id: str):
        """Run all automated alert checks"""
        await self.check_qc_failures(workspace_id)
        await self.check_release_deadlines(workspace_id)
        await self.check_overdue_tasks(workspace_id)
        await self.check_ready_not_exported(workspace_id)

# ============== ACCESS CONTROL ==============

class PMSAccessChecker:
    """Access control for PMS module"""
    
    def __init__(self, db, rbac_checker):
        self.db = db
        self.rbac = rbac_checker
    
    def can_create_task(self, user: Dict) -> bool:
        """Admin and Manager can create tasks"""
        role = user.get("role", "viewer")
        return role in ["super_admin", "admin", "manager"]
    
    def can_edit_task(self, user: Dict, task: Dict) -> bool:
        """Check if user can edit a task"""
        role = user.get("role", "viewer")
        user_id = user.get("id")
        
        # Admin/Manager can edit all
        if role in ["super_admin", "admin", "manager"]:
            return True
        
        # Artist can edit tasks assigned to them
        if role == "artist" and task.get("assigned_to") == user_id:
            return True
        
        # Owner can edit
        if task.get("owner_user_id") == user_id:
            return True
        
        return False
    
    def can_delete_task(self, user: Dict, task: Dict) -> bool:
        """Only admin or task owner can delete"""
        role = user.get("role", "viewer")
        user_id = user.get("id")
        
        if role in ["super_admin", "admin"]:
            return True
        
        return task.get("owner_user_id") == user_id
    
    def can_create_event(self, user: Dict) -> bool:
        """Admin and Manager can create planning events"""
        role = user.get("role", "viewer")
        return role in ["super_admin", "admin", "manager"]
    
    def build_task_query_filter(self, user: Dict, base_filter: Dict = None) -> Dict:
        """Build query filter for tasks based on role"""
        role = user.get("role", "viewer")
        tenant_id = user.get("tenant_id")
        user_id = user.get("id")
        
        query = {"workspace_id": tenant_id}
        
        if base_filter:
            query.update(base_filter)
        
        # Artist can only see tasks assigned to them
        if role == "artist":
            query["assigned_to"] = user_id
        
        return query
    
    def build_alert_query_filter(self, user: Dict, base_filter: Dict = None) -> Dict:
        """Build query filter for alerts based on role"""
        role = user.get("role", "viewer")
        tenant_id = user.get("tenant_id")
        user_id = user.get("id")
        
        query = {"workspace_id": tenant_id}
        
        if base_filter:
            query.update(base_filter)
        
        # Artist can only see alerts assigned to them
        if role == "artist":
            query["$or"] = [
                {"assigned_user_id": user_id},
                {"assigned_user_id": None}
            ]
        
        return query

# ============== ROUTES FACTORY ==============

def create_pms_routes(db, audit_logger, rbac_checker):
    """Create PMS API routes"""
    
    from auth_enhanced import decode_token
    from security import AuditAction
    
    access_checker = PMSAccessChecker(db, rbac_checker)
    alert_engine = AlertEngine(db)
    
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
    
    # ============== TASKS CRUD ==============
    
    @pms_router.get("/tasks", response_model=List[TaskResponse])
    async def list_tasks(
        request: Request,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assigned_to: Optional[str] = None,
        linked_entity_type: Optional[str] = None,
        linked_entity_id: Optional[str] = None,
        overdue_only: bool = False,
        limit: int = Query(50, le=200),
        user: dict = Depends(get_current_user)
    ):
        """List tasks with filters"""
        base_filter = {}
        
        if status:
            base_filter["status"] = status
        if priority:
            base_filter["priority"] = priority
        if assigned_to:
            base_filter["assigned_to"] = assigned_to
        if linked_entity_type:
            base_filter["linked_entity_type"] = linked_entity_type
        if linked_entity_id:
            base_filter["linked_entity_id"] = linked_entity_id
        if overdue_only:
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            base_filter["deadline"] = {"$lt": now}
            base_filter["status"] = {"$in": ["todo", "in_progress", "blocked"]}
        
        query = access_checker.build_task_query_filter(user, base_filter)
        
        tasks = await db.pms_tasks.find(
            query, {"_id": 0}
        ).sort([("priority", -1), ("deadline", 1)]).limit(limit).to_list(limit)
        
        # Enrich with assigned user names
        result = []
        for t in tasks:
            assigned_name = None
            if t.get("assigned_to"):
                assigned_user = await db.users.find_one({"id": t["assigned_to"]}, {"_id": 0, "name": 1, "email": 1})
                if assigned_user:
                    assigned_name = assigned_user.get("name") or assigned_user.get("email", "").split("@")[0]
            
            result.append(TaskResponse(
                id=t["id"],
                workspace_id=t["workspace_id"],
                title=t["title"],
                description=t.get("description"),
                linked_entity_type=t.get("linked_entity_type"),
                linked_entity_id=t.get("linked_entity_id"),
                owner_user_id=t["owner_user_id"],
                assigned_to=t.get("assigned_to"),
                assigned_to_name=assigned_name,
                priority=t["priority"],
                status=t["status"],
                deadline=t.get("deadline"),
                tags=t.get("tags"),
                history=t.get("history"),
                created_at=t["created_at"],
                updated_at=t["updated_at"]
            ))
        
        return result
    
    @pms_router.post("/tasks", response_model=TaskResponse)
    async def create_task(
        request: Request,
        data: TaskCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a new task"""
        if not access_checker.can_create_task(user):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        task_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        task = {
            "id": task_id,
            "workspace_id": user["tenant_id"],
            "title": data.title,
            "description": data.description,
            "linked_entity_type": data.linked_entity_type.value if data.linked_entity_type else None,
            "linked_entity_id": data.linked_entity_id,
            "owner_user_id": user["id"],
            "assigned_to": data.assigned_to,
            "priority": data.priority.value,
            "status": TaskStatus.TODO.value,
            "deadline": data.deadline,
            "tags": data.tags or [],
            "history": [{
                "action": "created",
                "timestamp": now,
                "user_id": user["id"]
            }],
            "created_at": now,
            "updated_at": now
        }
        
        await db.pms_tasks.insert_one(task)
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action="task.created",
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="task",
            resource_id=task_id,
            diff=task
        )
        
        # Real-time broadcast
        if REALTIME_ENABLED:
            try:
                await broadcast_task_update(task_id, "created", task, user["tenant_id"])
            except Exception as e:
                pass  # Don't fail on broadcast error
        
        return TaskResponse(
            id=task_id,
            workspace_id=user["tenant_id"],
            title=data.title,
            description=data.description,
            linked_entity_type=data.linked_entity_type.value if data.linked_entity_type else None,
            linked_entity_id=data.linked_entity_id,
            owner_user_id=user["id"],
            assigned_to=data.assigned_to,
            priority=data.priority.value,
            status=TaskStatus.TODO.value,
            deadline=data.deadline,
            tags=data.tags or [],
            history=task["history"],
            created_at=now,
            updated_at=now
        )
    
    @pms_router.get("/tasks/{task_id}", response_model=TaskResponse)
    async def get_task(
        request: Request,
        task_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a single task"""
        query = access_checker.build_task_query_filter(user, {"id": task_id})
        task = await db.pms_tasks.find_one(query, {"_id": 0})
        
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        assigned_name = None
        if task.get("assigned_to"):
            assigned_user = await db.users.find_one({"id": task["assigned_to"]}, {"_id": 0, "name": 1, "email": 1})
            if assigned_user:
                assigned_name = assigned_user.get("name") or assigned_user.get("email", "").split("@")[0]
        
        return TaskResponse(
            id=task["id"],
            workspace_id=task["workspace_id"],
            title=task["title"],
            description=task.get("description"),
            linked_entity_type=task.get("linked_entity_type"),
            linked_entity_id=task.get("linked_entity_id"),
            owner_user_id=task["owner_user_id"],
            assigned_to=task.get("assigned_to"),
            assigned_to_name=assigned_name,
            priority=task["priority"],
            status=task["status"],
            deadline=task.get("deadline"),
            tags=task.get("tags"),
            history=task.get("history"),
            created_at=task["created_at"],
            updated_at=task["updated_at"]
        )
    
    @pms_router.patch("/tasks/{task_id}", response_model=TaskResponse)
    async def update_task(
        request: Request,
        task_id: str,
        data: TaskUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a task"""
        query = access_checker.build_task_query_filter(user, {"id": task_id})
        task = await db.pms_tasks.find_one(query, {"_id": 0})
        
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        if not access_checker.can_edit_task(user, task):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        updates = {}
        diff = {"before": {}, "after": {}}
        now = datetime.now(timezone.utc).isoformat()
        
        update_fields = ["title", "description", "linked_entity_type", "linked_entity_id",
                        "assigned_to", "priority", "status", "deadline", "tags"]
        
        for field in update_fields:
            value = getattr(data, field, None)
            if value is not None:
                if hasattr(value, 'value'):
                    value = value.value
                diff["before"][field] = task.get(field)
                diff["after"][field] = value
                updates[field] = value
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        updates["updated_at"] = now
        
        # Add to history
        history_entry = {
            "action": "updated",
            "timestamp": now,
            "user_id": user["id"],
            "changes": list(updates.keys())
        }
        
        # Special history for status changes
        if "status" in updates:
            old_status = task.get("status")
            new_status = updates["status"]
            history_entry["action"] = f"status_changed"
            history_entry["from"] = old_status
            history_entry["to"] = new_status
            
            # If task completed, log completion
            if new_status == TaskStatus.DONE.value:
                await audit_logger.log(
                    workspace_id=user["tenant_id"],
                    action="task.completed",
                    request=request,
                    user_id=user["id"],
                    user_email=user.get("email"),
                    resource_type="task",
                    resource_id=task_id,
                    metadata={"title": task["title"]}
                )
        
        await db.pms_tasks.update_one(
            {"id": task_id},
            {
                "$set": updates,
                "$push": {"history": history_entry}
            }
        )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action="task.updated",
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="task",
            resource_id=task_id,
            diff=diff
        )
        
        # Real-time broadcast
        if REALTIME_ENABLED:
            try:
                updated_task = await db.pms_tasks.find_one({"id": task_id}, {"_id": 0})
                await broadcast_task_update(task_id, "updated", updated_task, user["tenant_id"])
            except Exception as e:
                pass  # Don't fail on broadcast error
        
        return await get_task(request, task_id, user)
    
    @pms_router.delete("/tasks/{task_id}")
    async def delete_task(
        request: Request,
        task_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Delete a task"""
        query = access_checker.build_task_query_filter(user, {"id": task_id})
        task = await db.pms_tasks.find_one(query, {"_id": 0})
        
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        if not access_checker.can_delete_task(user, task):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        await db.pms_tasks.delete_one({"id": task_id})
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.DELETE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="task",
            resource_id=task_id,
            metadata={"title": task["title"]}
        )
        
        # Real-time broadcast
        if REALTIME_ENABLED:
            try:
                await broadcast_task_update(task_id, "deleted", {"id": task_id, "title": task["title"]}, user["tenant_id"])
            except Exception as e:
                pass  # Don't fail on broadcast error
        
        return {"message": "Task deleted", "id": task_id}
    
    # ============== ALERTS ==============
    
    @pms_router.get("/alerts", response_model=List[AlertResponse])
    async def list_alerts(
        request: Request,
        alert_type: Optional[str] = None,
        severity: Optional[str] = None,
        unread_only: bool = False,
        limit: int = Query(50, le=200),
        user: dict = Depends(get_current_user)
    ):
        """List alerts"""
        base_filter = {}
        
        if alert_type:
            base_filter["type"] = alert_type
        if severity:
            base_filter["severity"] = severity
        if unread_only:
            base_filter["read_status"] = False
        
        query = access_checker.build_alert_query_filter(user, base_filter)
        
        alerts = await db.pms_alerts.find(
            query, {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return [AlertResponse(**a) for a in alerts]
    
    @pms_router.patch("/alerts/{alert_id}/read")
    async def mark_alert_read(
        request: Request,
        alert_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Mark an alert as read"""
        query = access_checker.build_alert_query_filter(user, {"id": alert_id})
        alert = await db.pms_alerts.find_one(query, {"_id": 0})
        
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        await db.pms_alerts.update_one(
            {"id": alert_id},
            {"$set": {"read_status": True}}
        )
        
        return {"message": "Alert marked as read", "id": alert_id}
    
    @pms_router.post("/alerts/mark-all-read")
    async def mark_all_alerts_read(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Mark all alerts as read"""
        query = access_checker.build_alert_query_filter(user, {"read_status": False})
        
        result = await db.pms_alerts.update_many(
            query,
            {"$set": {"read_status": True}}
        )
        
        return {"message": f"Marked {result.modified_count} alerts as read"}
    
    @pms_router.post("/alerts/refresh")
    async def refresh_alerts(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Run automated alert checks"""
        await alert_engine.run_all_checks(user["tenant_id"])
        return {"message": "Alert checks completed"}
    
    # ============== PLANNING ==============
    
    @pms_router.get("/planning", response_model=List[PlanningEventResponse])
    async def list_planning_events(
        request: Request,
        event_type: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = Query(100, le=500),
        user: dict = Depends(get_current_user)
    ):
        """List planning events"""
        query = {"workspace_id": user["tenant_id"]}
        
        if event_type:
            query["event_type"] = event_type
        if start_date:
            query["start_date"] = {"$gte": start_date}
        if end_date:
            query.setdefault("start_date", {})["$lte"] = end_date
        
        events = await db.pms_planning.find(
            query, {"_id": 0}
        ).sort("start_date", 1).limit(limit).to_list(limit)
        
        return [PlanningEventResponse(**e) for e in events]
    
    @pms_router.post("/planning", response_model=PlanningEventResponse)
    async def create_planning_event(
        request: Request,
        data: PlanningEventCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a planning event"""
        if not access_checker.can_create_event(user):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        event_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        event = {
            "id": event_id,
            "workspace_id": user["tenant_id"],
            "title": data.title,
            "event_type": data.event_type.value,
            "linked_entity_type": data.linked_entity_type.value if data.linked_entity_type else None,
            "linked_entity_id": data.linked_entity_id,
            "start_date": data.start_date,
            "end_date": data.end_date,
            "owner_user_id": user["id"],
            "color_code": data.color_code or "#00E0C6",
            "description": data.description,
            "created_at": now
        }
        
        await db.pms_planning.insert_one(event)
        
        return PlanningEventResponse(**event)
    
    @pms_router.patch("/planning/{event_id}", response_model=PlanningEventResponse)
    async def update_planning_event(
        request: Request,
        event_id: str,
        data: PlanningEventUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a planning event"""
        event = await db.pms_planning.find_one({
            "id": event_id,
            "workspace_id": user["tenant_id"]
        }, {"_id": 0})
        
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        
        if not access_checker.can_create_event(user):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        updates = {}
        update_fields = ["title", "event_type", "linked_entity_type", "linked_entity_id",
                        "start_date", "end_date", "color_code", "description"]
        
        for field in update_fields:
            value = getattr(data, field, None)
            if value is not None:
                if hasattr(value, 'value'):
                    value = value.value
                updates[field] = value
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        await db.pms_planning.update_one({"id": event_id}, {"$set": updates})
        
        updated = await db.pms_planning.find_one({"id": event_id}, {"_id": 0})
        return PlanningEventResponse(**updated)
    
    @pms_router.delete("/planning/{event_id}")
    async def delete_planning_event(
        request: Request,
        event_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Delete a planning event"""
        event = await db.pms_planning.find_one({
            "id": event_id,
            "workspace_id": user["tenant_id"]
        })
        
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        
        if not access_checker.can_create_event(user):
            raise HTTPException(status_code=403, detail="Permission denied")
        
        await db.pms_planning.delete_one({"id": event_id})
        
        return {"message": "Event deleted", "id": event_id}
    
    # ============== DASHBOARD / SUMMARY ==============
    
    @pms_router.get("/summary", response_model=PMSDashboardSummary)
    async def get_pms_summary(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get PMS dashboard summary"""
        workspace_id = user["tenant_id"]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        # Run alert checks first
        await alert_engine.run_all_checks(workspace_id)
        
        # Releases pipeline
        pipeline_counts = {}
        statuses = ["DRAFT", "QC_FAIL", "READY", "SENT", "LIVE"]
        for status in statuses:
            count = await db.releases.count_documents({
                "workspace_id": workspace_id,
                "status": status
            })
            pipeline_counts[status] = count
        
        # Critical tasks (high/critical priority, not done)
        task_query = access_checker.build_task_query_filter(user, {
            "priority": {"$in": ["high", "critical"]},
            "status": {"$ne": "done"}
        })
        critical_tasks = await db.pms_tasks.find(
            task_query, {"_id": 0}
        ).sort("deadline", 1).limit(10).to_list(10)
        
        # Recent alerts
        alert_query = access_checker.build_alert_query_filter(user, {"read_status": False})
        recent_alerts = await db.pms_alerts.find(
            alert_query, {"_id": 0}
        ).sort("created_at", -1).limit(10).to_list(10)
        
        # Upcoming events (next 14 days)
        next_14_days = (datetime.now(timezone.utc) + timedelta(days=14)).strftime("%Y-%m-%d")
        upcoming_events = await db.pms_planning.find({
            "workspace_id": workspace_id,
            "start_date": {"$gte": now, "$lte": next_14_days}
        }, {"_id": 0}).sort("start_date", 1).limit(10).to_list(10)
        
        # Overdue tasks count
        overdue_query = access_checker.build_task_query_filter(user, {
            "deadline": {"$lt": now},
            "status": {"$in": ["todo", "in_progress", "blocked"]}
        })
        overdue_count = await db.pms_tasks.count_documents(overdue_query)
        
        # Unread alerts count
        unread_query = access_checker.build_alert_query_filter(user, {"read_status": False})
        unread_count = await db.pms_alerts.count_documents(unread_query)
        
        return PMSDashboardSummary(
            releases_pipeline=pipeline_counts,
            critical_tasks=critical_tasks,
            recent_alerts=recent_alerts,
            upcoming_events=upcoming_events,
            overdue_tasks_count=overdue_count,
            unread_alerts_count=unread_count
        )
    
    # ============== CALENDAR VIEW ==============
    
    @pms_router.get("/calendar")
    async def get_calendar_view(
        request: Request,
        start_date: str = Query(..., description="Start date YYYY-MM-DD"),
        end_date: str = Query(..., description="End date YYYY-MM-DD"),
        user: dict = Depends(get_current_user)
    ):
        """Get calendar view with all events, releases, tasks"""
        workspace_id = user["tenant_id"]
        
        events = []
        
        # Planning events
        planning_events = await db.pms_planning.find({
            "workspace_id": workspace_id,
            "start_date": {"$gte": start_date, "$lte": end_date}
        }, {"_id": 0}).to_list(200)
        
        for e in planning_events:
            events.append({
                "id": e["id"],
                "title": e["title"],
                "type": "planning",
                "event_type": e["event_type"],
                "start_date": e["start_date"],
                "end_date": e.get("end_date") or e["start_date"],
                "color": e.get("color_code", "#00E0C6"),
                "linked_entity_type": e.get("linked_entity_type"),
                "linked_entity_id": e.get("linked_entity_id")
            })
        
        # Releases (by release_date)
        releases = await db.releases.find({
            "workspace_id": workspace_id,
            "release_date": {"$gte": start_date, "$lte": end_date}
        }, {"_id": 0}).to_list(200)
        
        for r in releases:
            color = "#00BFFF" if r["status"] in ["READY", "SENT", "LIVE"] else "#FF5252" if r["status"] == "QC_FAIL" else "#FFB300"
            events.append({
                "id": r["id"],
                "title": f"🎵 {r['title']}",
                "type": "release",
                "event_type": "release",
                "start_date": r["release_date"],
                "end_date": r["release_date"],
                "color": color,
                "status": r["status"],
                "linked_entity_type": "release",
                "linked_entity_id": r["id"]
            })
        
        # Tasks with deadlines
        task_query = access_checker.build_task_query_filter(user, {
            "deadline": {"$gte": start_date, "$lte": end_date}
        })
        tasks = await db.pms_tasks.find(task_query, {"_id": 0}).to_list(200)
        
        for t in tasks:
            color = "#FF5252" if t["priority"] == "critical" else "#FFB300" if t["priority"] == "high" else "#4CAF50"
            if t["status"] == "done":
                color = "#6b7c8d"
            events.append({
                "id": t["id"],
                "title": f"📋 {t['title']}",
                "type": "task",
                "event_type": "task",
                "start_date": t["deadline"],
                "end_date": t["deadline"],
                "color": color,
                "status": t["status"],
                "priority": t["priority"],
                "linked_entity_type": "task",
                "linked_entity_id": t["id"]
            })
        
        # Sort by start_date
        events.sort(key=lambda x: x["start_date"])
        
        return {"events": events, "count": len(events)}
    
    # ============== STATS ==============
    
    @pms_router.get("/stats")
    async def get_pms_stats(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get PMS statistics"""
        workspace_id = user["tenant_id"]
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        
        # Task stats
        task_query = access_checker.build_task_query_filter(user)
        total_tasks = await db.pms_tasks.count_documents(task_query)
        
        tasks_by_status = {}
        for status in ["todo", "in_progress", "blocked", "done"]:
            count = await db.pms_tasks.count_documents({**task_query, "status": status})
            tasks_by_status[status] = count
        
        # Overdue
        overdue_query = access_checker.build_task_query_filter(user, {
            "deadline": {"$lt": now},
            "status": {"$in": ["todo", "in_progress", "blocked"]}
        })
        overdue_tasks = await db.pms_tasks.count_documents(overdue_query)
        
        # Alert stats
        alert_query = access_checker.build_alert_query_filter(user)
        total_alerts = await db.pms_alerts.count_documents(alert_query)
        unread_alerts = await db.pms_alerts.count_documents({**alert_query, "read_status": False})
        
        alerts_by_severity = {}
        for severity in ["info", "warning", "critical"]:
            count = await db.pms_alerts.count_documents({**alert_query, "severity": severity, "read_status": False})
            alerts_by_severity[severity] = count
        
        # Release stats
        total_releases = await db.releases.count_documents({"workspace_id": workspace_id})
        releases_by_status = {}
        for status in ["DRAFT", "QC_FAIL", "READY", "SENT", "LIVE"]:
            count = await db.releases.count_documents({"workspace_id": workspace_id, "status": status})
            releases_by_status[status] = count
        
        return {
            "tasks": {
                "total": total_tasks,
                "by_status": tasks_by_status,
                "overdue": overdue_tasks
            },
            "alerts": {
                "total": total_alerts,
                "unread": unread_alerts,
                "by_severity": alerts_by_severity
            },
            "releases": {
                "total": total_releases,
                "by_status": releases_by_status
            }
        }
    
    # ============== WORKSPACE MEMBERS (for task assignment) ==============
    
    @pms_router.get("/members")
    async def get_workspace_members(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get list of workspace members for task assignment"""
        members = await db.users.find(
            {"tenant_id": user["tenant_id"]},
            {"_id": 0, "id": 1, "name": 1, "email": 1, "role": 1}
        ).to_list(100)
        
        return {"members": members, "count": len(members)}
    
    # ============== RELEASES ==============
    
    @pms_router.get("/releases")
    async def get_releases(
        request: Request,
        status: Optional[str] = None,
        limit: int = Query(50, ge=1, le=200),
        skip: int = Query(0, ge=0),
        user: dict = Depends(get_current_user)
    ):
        """Get releases list for the workspace"""
        workspace_id = user["tenant_id"]
        
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status
        
        releases = await db.releases.find(
            query, {"_id": 0}
        ).sort("release_date", -1).skip(skip).limit(limit).to_list(limit)
        
        total = await db.releases.count_documents(query)
        
        return {
            "releases": releases,
            "total": total,
            "limit": limit,
            "skip": skip
        }
    
    @pms_router.post("/releases")
    async def create_release(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Create a new release"""
        data = await request.json()
        workspace_id = user["tenant_id"]
        
        release = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "title": data.get("title", "Nouvelle Release"),
            "artist_id": data.get("artist_id"),
            "artist_name": data.get("artist_name", ""),
            "type": data.get("type", "single"),
            "status": "DRAFT",
            "release_date": data.get("release_date"),
            "genre": data.get("genre", ""),
            "upc": data.get("upc", ""),
            "label": data.get("label", ""),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "created_by": user["id"],
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.releases.insert_one(release)
        
        # Log audit
        await audit_logger.log(
            workspace_id=workspace_id,
            user_id=user["id"],
            action="release.create",
            entity_type="release",
            entity_id=release["id"],
            details={"title": release["title"]}
        )
        
        # Real-time broadcast
        if REALTIME_ENABLED:
            try:
                await broadcast_release_update(release["id"], "created", release, workspace_id)
            except Exception as e:
                pass  # Don't fail on broadcast error
        
        return {"release": release, "message": "Release créée avec succès"}
    
    @pms_router.get("/releases/{release_id}")
    async def get_release(
        request: Request,
        release_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a specific release"""
        workspace_id = user["tenant_id"]
        
        release = await db.releases.find_one(
            {"id": release_id, "workspace_id": workspace_id},
            {"_id": 0}
        )
        
        if not release:
            raise HTTPException(status_code=404, detail="Release non trouvée")
        
        return release
    
    return pms_router
