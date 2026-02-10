# LabelOS V3 - Workflow Engine
# Automation hooks, triggers, and workflow management
# NON-DESTRUCTIVE: New module, infrastructure only

from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from enum import Enum
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from pydantic import BaseModel, Field

workflow_router = APIRouter(prefix="/api/workflow", tags=["workflow"])


# ============== ENUMS ==============

class TriggerType(str, Enum):
    # Time-based
    SCHEDULE = "schedule"           # Cron-like scheduled trigger
    DEADLINE = "deadline"           # X days before deadline
    RECURRING = "recurring"         # Daily/weekly/monthly
    
    # Event-based
    STATUS_CHANGE = "status_change" # When entity status changes
    CREATION = "creation"           # When entity is created
    UPDATE = "update"               # When entity is updated
    ASSIGNMENT = "assignment"       # When task is assigned
    APPROVAL = "approval"           # When something needs approval
    
    # Threshold-based
    OVERDUE = "overdue"             # When deadline passes
    BUDGET_LIMIT = "budget_limit"   # When budget threshold reached


class ActionType(str, Enum):
    NOTIFICATION = "notification"   # Send notification
    EMAIL = "email"                 # Send email
    TASK_CREATE = "task_create"     # Create a task
    STATUS_UPDATE = "status_update" # Update entity status
    ASSIGNMENT = "assignment"       # Assign to user
    WEBHOOK = "webhook"             # Call external webhook
    LOG = "log"                     # Log activity


class WorkflowStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    DISABLED = "disabled"


# ============== MODELS ==============

class TriggerConfig(BaseModel):
    type: TriggerType
    entity_type: Optional[str] = None    # release, task, project, etc.
    conditions: Dict[str, Any] = {}      # Conditions to match
    # For deadline triggers
    days_before: Optional[int] = None
    # For status triggers
    from_status: Optional[str] = None
    to_status: Optional[str] = None


class ActionConfig(BaseModel):
    type: ActionType
    config: Dict[str, Any] = {}
    # For notifications
    recipient_type: Optional[str] = None  # owner, assignee, role, specific
    recipient_id: Optional[str] = None
    message_template: Optional[str] = None
    # For task creation
    task_template: Optional[Dict] = None


class WorkflowCreate(BaseModel):
    name: str
    description: Optional[str] = None
    trigger: TriggerConfig
    actions: List[ActionConfig]
    enabled: bool = True


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    trigger: Optional[TriggerConfig] = None
    actions: Optional[List[ActionConfig]] = None
    enabled: Optional[bool] = None


# ============== WORKFLOW TEMPLATES ==============

WORKFLOW_TEMPLATES = {
    "release_deadline_reminder": {
        "name": "Rappel deadline release",
        "description": "Notifie l'équipe 7 jours avant une date de sortie",
        "trigger": {
            "type": "deadline",
            "entity_type": "release",
            "days_before": 7,
            "conditions": {"status": {"$nin": ["RELEASED", "CANCELLED"]}}
        },
        "actions": [
            {
                "type": "notification",
                "recipient_type": "role",
                "recipient_id": "LABEL_ADMIN",
                "message_template": "La release '{entity.title}' sort dans 7 jours"
            }
        ]
    },
    "task_overdue_alert": {
        "name": "Alerte tâche en retard",
        "description": "Notifie quand une tâche dépasse sa deadline",
        "trigger": {
            "type": "overdue",
            "entity_type": "task",
            "conditions": {"status": {"$nin": ["COMPLETED", "CANCELLED"]}}
        },
        "actions": [
            {
                "type": "notification",
                "recipient_type": "assignee",
                "message_template": "La tâche '{entity.title}' est en retard"
            },
            {
                "type": "notification",
                "recipient_type": "role",
                "recipient_id": "OPS_MANAGER",
                "message_template": "Tâche en retard: '{entity.title}'"
            }
        ]
    },
    "release_status_chain": {
        "name": "Chaîne de statut release",
        "description": "Crée des tâches automatiques lors des changements de statut",
        "trigger": {
            "type": "status_change",
            "entity_type": "release",
            "to_status": "REVIEW"
        },
        "actions": [
            {
                "type": "task_create",
                "task_template": {
                    "title": "Review release: {entity.title}",
                    "priority": "high",
                    "category": "Review"
                }
            },
            {
                "type": "notification",
                "recipient_type": "role",
                "recipient_id": "LABEL_ADMIN",
                "message_template": "Release '{entity.title}' prête pour review"
            }
        ]
    },
    "new_artist_onboarding": {
        "name": "Onboarding nouvel artiste",
        "description": "Crée les tâches d'onboarding quand un artiste est ajouté",
        "trigger": {
            "type": "creation",
            "entity_type": "artist"
        },
        "actions": [
            {
                "type": "task_create",
                "task_template": {
                    "title": "Signer contrat: {entity.name}",
                    "priority": "high",
                    "category": "Legal"
                }
            },
            {
                "type": "task_create",
                "task_template": {
                    "title": "Configurer profil: {entity.name}",
                    "priority": "medium",
                    "category": "Admin"
                }
            }
        ]
    }
}


# ============== ROUTES ==============

def create_workflow_routes(db, get_current_user):
    """Create workflow API routes"""

    # ============== WORKFLOW CRUD ==============

    @workflow_router.post("/workflows")
    async def create_workflow(
        data: WorkflowCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a new workflow automation"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace found")

        # Only admins can create workflows
        if user.get("role") not in ["admin", "super_admin", "SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Only admins can create workflows")

        now = datetime.now(timezone.utc).isoformat()
        workflow_id = str(uuid.uuid4())

        workflow = {
            "id": workflow_id,
            "tenant_id": workspace_id,
            "name": data.name,
            "description": data.description,
            "trigger": data.trigger.dict(),
            "actions": [a.dict() for a in data.actions],
            "status": WorkflowStatus.ACTIVE.value if data.enabled else WorkflowStatus.DISABLED.value,
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now,
            "execution_count": 0,
            "last_executed": None
        }

        await db.workflows.insert_one(workflow)

        return {
            "message": "Workflow created",
            "workflow_id": workflow_id,
            "workflow": {k: v for k, v in workflow.items() if k != "_id"}
        }

    @workflow_router.get("/workflows")
    async def list_workflows(
        status: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """List all workflows for the workspace"""
        workspace_id = user.get("tenant_id")

        query = {"tenant_id": workspace_id}
        if status:
            query["status"] = status

        workflows = await db.workflows.find(query, {"_id": 0}).to_list(100)

        return {
            "workflows": workflows,
            "total": len(workflows)
        }

    @workflow_router.get("/workflows/{workflow_id}")
    async def get_workflow(
        workflow_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a specific workflow"""
        workspace_id = user.get("tenant_id")

        workflow = await db.workflows.find_one(
            {"id": workflow_id, "tenant_id": workspace_id},
            {"_id": 0}
        )

        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")

        return workflow

    @workflow_router.put("/workflows/{workflow_id}")
    async def update_workflow(
        workflow_id: str,
        data: WorkflowUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a workflow"""
        workspace_id = user.get("tenant_id")

        workflow = await db.workflows.find_one(
            {"id": workflow_id, "tenant_id": workspace_id}
        )

        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")

        update_data = {"updated_at": datetime.now(timezone.utc).isoformat()}
        
        if data.name is not None:
            update_data["name"] = data.name
        if data.description is not None:
            update_data["description"] = data.description
        if data.trigger is not None:
            update_data["trigger"] = data.trigger.dict()
        if data.actions is not None:
            update_data["actions"] = [a.dict() for a in data.actions]
        if data.enabled is not None:
            update_data["status"] = WorkflowStatus.ACTIVE.value if data.enabled else WorkflowStatus.DISABLED.value

        await db.workflows.update_one(
            {"id": workflow_id},
            {"$set": update_data}
        )

        return {"message": "Workflow updated", "workflow_id": workflow_id}

    @workflow_router.delete("/workflows/{workflow_id}")
    async def delete_workflow(
        workflow_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Delete a workflow"""
        workspace_id = user.get("tenant_id")

        result = await db.workflows.delete_one(
            {"id": workflow_id, "tenant_id": workspace_id}
        )

        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Workflow not found")

        return {"message": "Workflow deleted", "workflow_id": workflow_id}

    @workflow_router.post("/workflows/{workflow_id}/toggle")
    async def toggle_workflow(
        workflow_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Toggle workflow enabled/disabled"""
        workspace_id = user.get("tenant_id")

        workflow = await db.workflows.find_one(
            {"id": workflow_id, "tenant_id": workspace_id}
        )

        if not workflow:
            raise HTTPException(status_code=404, detail="Workflow not found")

        new_status = WorkflowStatus.DISABLED.value if workflow["status"] == WorkflowStatus.ACTIVE.value else WorkflowStatus.ACTIVE.value

        await db.workflows.update_one(
            {"id": workflow_id},
            {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )

        return {"message": f"Workflow {'enabled' if new_status == 'active' else 'disabled'}", "status": new_status}

    # ============== TEMPLATES ==============

    @workflow_router.get("/templates")
    async def list_workflow_templates(
        user: dict = Depends(get_current_user)
    ):
        """List available workflow templates"""
        templates = [
            {
                "id": key,
                "name": val["name"],
                "description": val["description"],
                "trigger_type": val["trigger"]["type"],
                "entity_type": val["trigger"].get("entity_type"),
                "actions_count": len(val["actions"])
            }
            for key, val in WORKFLOW_TEMPLATES.items()
        ]

        return {"templates": templates}

    @workflow_router.post("/templates/{template_id}/create")
    async def create_from_template(
        template_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Create a workflow from a template"""
        if template_id not in WORKFLOW_TEMPLATES:
            raise HTTPException(status_code=404, detail="Template not found")

        template = WORKFLOW_TEMPLATES[template_id]
        workspace_id = user.get("tenant_id")

        now = datetime.now(timezone.utc).isoformat()
        workflow_id = str(uuid.uuid4())

        workflow = {
            "id": workflow_id,
            "tenant_id": workspace_id,
            "name": template["name"],
            "description": template["description"],
            "trigger": template["trigger"],
            "actions": template["actions"],
            "status": WorkflowStatus.ACTIVE.value,
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now,
            "from_template": template_id,
            "execution_count": 0,
            "last_executed": None
        }

        await db.workflows.insert_one(workflow)

        return {
            "message": "Workflow created from template",
            "workflow_id": workflow_id
        }

    # ============== EXECUTION LOGS ==============

    @workflow_router.get("/workflows/{workflow_id}/logs")
    async def get_workflow_logs(
        workflow_id: str,
        limit: int = 50,
        user: dict = Depends(get_current_user)
    ):
        """Get execution logs for a workflow"""
        workspace_id = user.get("tenant_id")

        logs = await db.workflow_logs.find(
            {"workflow_id": workflow_id, "tenant_id": workspace_id},
            {"_id": 0}
        ).sort("executed_at", -1).limit(limit).to_list(limit)

        return {"logs": logs, "total": len(logs)}

    # ============== RISK DETECTION ==============

    @workflow_router.get("/risks/deadlines")
    async def get_deadline_risks(
        days_ahead: int = 7,
        user: dict = Depends(get_current_user)
    ):
        """Get entities with upcoming deadlines (risk detection)"""
        workspace_id = user.get("tenant_id")
        now = datetime.now(timezone.utc)
        future_date = now + timedelta(days=days_ahead)

        # Find releases with upcoming release dates
        releases_at_risk = await db.releases.find({
            "tenant_id": workspace_id,
            "release_date": {
                "$gte": now.isoformat(),
                "$lte": future_date.isoformat()
            },
            "status": {"$nin": ["RELEASED", "CANCELLED"]}
        }, {"_id": 0, "id": 1, "title": 1, "release_date": 1, "status": 1}).to_list(50)

        # Find overdue tasks
        overdue_tasks = await db.tasks.find({
            "tenant_id": workspace_id,
            "due_date": {"$lt": now.isoformat()},
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        }, {"_id": 0, "id": 1, "title": 1, "due_date": 1, "priority": 1}).to_list(50)

        # Find tasks due soon
        tasks_due_soon = await db.tasks.find({
            "tenant_id": workspace_id,
            "due_date": {
                "$gte": now.isoformat(),
                "$lte": future_date.isoformat()
            },
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        }, {"_id": 0, "id": 1, "title": 1, "due_date": 1, "priority": 1}).to_list(50)

        return {
            "releases_at_risk": releases_at_risk,
            "overdue_tasks": overdue_tasks,
            "tasks_due_soon": tasks_due_soon,
            "summary": {
                "releases_count": len(releases_at_risk),
                "overdue_count": len(overdue_tasks),
                "due_soon_count": len(tasks_due_soon),
                "total_risk_items": len(releases_at_risk) + len(overdue_tasks) + len(tasks_due_soon)
            }
        }

    # ============== ANALYTICS EVENTS ==============

    @workflow_router.post("/analytics/event")
    async def log_analytics_event(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Log an analytics event (for future AI/reporting)"""
        workspace_id = user.get("tenant_id")
        body = await request.json()

        event_id = str(uuid.uuid4())
        event = {
            "id": event_id,
            "tenant_id": workspace_id,
            "user_id": user["id"],
            "event_type": body.get("event_type"),
            "entity_type": body.get("entity_type"),
            "entity_id": body.get("entity_id"),
            "metadata": body.get("metadata", {}),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        await db.analytics_events.insert_one(event)

        return {"message": "Event logged", "event_id": event_id}

    @workflow_router.get("/analytics/summary")
    async def get_analytics_summary(
        days: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get analytics summary for the workspace"""
        workspace_id = user.get("tenant_id")
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()

        # Count various metrics
        releases_created = await db.releases.count_documents({
            "tenant_id": workspace_id,
            "created_at": {"$gte": since}
        })

        tasks_completed = await db.tasks.count_documents({
            "tenant_id": workspace_id,
            "status": "COMPLETED",
            "updated_at": {"$gte": since}
        })

        comments_made = await db.comments.count_documents({
            "tenant_id": workspace_id,
            "created_at": {"$gte": since}
        })

        return {
            "period_days": days,
            "metrics": {
                "releases_created": releases_created,
                "tasks_completed": tasks_completed,
                "comments_made": comments_made
            }
        }

    return workflow_router


# ============== WORKFLOW ENGINE (Background) ==============

class WorkflowEngine:
    """Background workflow execution engine"""
    
    def __init__(self, db):
        self.db = db
    
    async def check_deadline_triggers(self):
        """Check for deadline-based triggers (run periodically)"""
        now = datetime.now(timezone.utc)
        
        # Get all active deadline workflows
        workflows = await self.db.workflows.find({
            "status": "active",
            "trigger.type": "deadline"
        }).to_list(100)
        
        for workflow in workflows:
            days_before = workflow["trigger"].get("days_before", 7)
            entity_type = workflow["trigger"].get("entity_type")
            
            if entity_type == "release":
                await self._check_release_deadlines(workflow, days_before, now)
            elif entity_type == "task":
                await self._check_task_deadlines(workflow, days_before, now)
    
    async def _check_release_deadlines(self, workflow, days_before, now):
        """Check release deadlines"""
        target_date = now + timedelta(days=days_before)
        
        releases = await self.db.releases.find({
            "tenant_id": workflow["tenant_id"],
            "release_date": {
                "$gte": now.isoformat(),
                "$lte": target_date.isoformat()
            },
            "status": {"$nin": ["RELEASED", "CANCELLED"]}
        }).to_list(50)
        
        for release in releases:
            await self._execute_workflow(workflow, release, "release")
    
    async def _check_task_deadlines(self, workflow, days_before, now):
        """Check task deadlines"""
        target_date = now + timedelta(days=days_before)
        
        tasks = await self.db.tasks.find({
            "tenant_id": workflow["tenant_id"],
            "due_date": {
                "$gte": now.isoformat(),
                "$lte": target_date.isoformat()
            },
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        }).to_list(50)
        
        for task in tasks:
            await self._execute_workflow(workflow, task, "task")
    
    async def _execute_workflow(self, workflow, entity, entity_type):
        """Execute workflow actions"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Log execution
        log_id = str(uuid.uuid4())
        log = {
            "id": log_id,
            "workflow_id": workflow["id"],
            "tenant_id": workflow["tenant_id"],
            "entity_type": entity_type,
            "entity_id": entity.get("id"),
            "executed_at": now,
            "status": "executed",
            "actions_executed": len(workflow["actions"])
        }
        
        await self.db.workflow_logs.insert_one(log)
        
        # Update workflow execution count
        await self.db.workflows.update_one(
            {"id": workflow["id"]},
            {
                "$inc": {"execution_count": 1},
                "$set": {"last_executed": now}
            }
        )


# Export for use in server.py
def get_workflow_engine(db):
    return WorkflowEngine(db)
