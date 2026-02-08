# Workspace API for LabelOS SaaS
# Manages workspaces, onboarding, and demo data seeding
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid

workspace_router = APIRouter(prefix="/api/workspace", tags=["workspace"])
security = HTTPBearer(auto_error=False)

# ============== PLAN LIMITS ==============
PLAN_LIMITS = {
    "free": {
        "max_artists": 1,
        "max_projects": 2,
        "max_team_members": 1,
        "features": ["read_only_exports", "watermark"],
        "can_invite_artists": False,
        "can_invite_team": False
    },
    "starter": {
        "max_artists": 5,
        "max_projects": 10,
        "max_team_members": 3,
        "features": ["basic_collaboration", "exports"],
        "can_invite_artists": True,
        "can_invite_team": False
    },
    "pro": {
        "max_artists": 25,
        "max_projects": 999999,  # unlimited
        "max_team_members": 10,
        "features": ["team_invites", "priority_support", "advanced_exports"],
        "can_invite_artists": True,
        "can_invite_team": True
    },
    "enterprise": {
        "max_artists": 999999,  # unlimited
        "max_projects": 999999,
        "max_team_members": 999999,
        "features": ["advanced_permissions", "audit_logs", "sla", "api_access"],
        "can_invite_artists": True,
        "can_invite_team": True
    }
}

# Trial users get starter limits
TRIAL_LIMITS = PLAN_LIMITS["starter"]

# ============== MODELS ==============
class WorkspaceCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    industry: Optional[str] = "independent_label"
    timezone: Optional[str] = "UTC"

class WorkspaceUpdate(BaseModel):
    name: Optional[str] = None
    logo_url: Optional[str] = None
    settings: Optional[dict] = None

class OnboardingProgress(BaseModel):
    workspace_created: bool = False
    first_artist_added: bool = False
    first_project_created: bool = False
    team_invited: bool = False
    onboarding_completed: bool = False
    current_step: int = 1

class WorkspaceResponse(BaseModel):
    id: str
    name: str
    owner_id: str
    subscription_status: str
    subscription_plan: Optional[str]
    trial_ends_at: Optional[str]
    onboarding: OnboardingProgress
    limits: dict
    created_at: str

# ============== DEMO DATA ==============
def get_demo_artist(tenant_id: str, created_by: str) -> dict:
    """Generate sample artist for new workspaces"""
    return {
        "id": str(uuid.uuid4()),
        "stage_name": "Demo Artist",
        "legal_name": "Sample Legal Name",
        "country": "France",
        "city": "Paris",
        "status": "active",
        "main_genre": "Pop",
        "sub_genres": "Electronic, R&B",
        "language": "French",
        "email": "demo@example.com",
        "phone": "+33 1 23 45 67 89",
        "spotify_profile_url": "",
        "instagram_handle": "@demoartist",
        "notes": "This is a sample artist created during onboarding. Feel free to edit or delete.",
        "tenant_id": tenant_id,
        "created_by": created_by,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "is_demo": True
    }

def get_demo_project(tenant_id: str, created_by: str, artist_id: str) -> dict:
    """Generate sample project for new workspaces"""
    return {
        "id": str(uuid.uuid4()),
        "title": "Demo Album 2026",
        "type": "album",
        "status": "planning",
        "main_artist_id": artist_id,
        "start_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "end_date": (datetime.now(timezone.utc) + timedelta(days=90)).strftime("%Y-%m-%d"),
        "budget_estimated": 15000.0,
        "budget_spent": 0.0,
        "description": "This is a sample project created during onboarding. Edit or delete as needed.",
        "tenant_id": tenant_id,
        "created_by": created_by,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "is_demo": True
    }

# ============== ROUTES FACTORY ==============
def create_workspace_routes(db):
    from auth_enhanced import decode_token
    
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
    
    def get_limits_for_workspace(workspace: dict) -> dict:
        """Get limits based on subscription status and plan"""
        status = workspace.get("subscription_status", "free")
        plan = workspace.get("subscription_plan")
        
        if status == "trialing":
            return TRIAL_LIMITS
        elif status == "active" and plan in PLAN_LIMITS:
            return PLAN_LIMITS[plan]
        else:
            return PLAN_LIMITS["free"]
    
    @workspace_router.get("/current", response_model=WorkspaceResponse)
    async def get_current_workspace(user: dict = Depends(get_current_user)):
        """Get the current user's workspace"""
        workspace = await db.tenants.find_one({"id": user["tenant_id"]}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Get onboarding progress
        onboarding = workspace.get("onboarding", {})
        onboarding_progress = OnboardingProgress(
            workspace_created=onboarding.get("workspace_created", True),
            first_artist_added=onboarding.get("first_artist_added", False),
            first_project_created=onboarding.get("first_project_created", False),
            team_invited=onboarding.get("team_invited", False),
            onboarding_completed=onboarding.get("onboarding_completed", False),
            current_step=onboarding.get("current_step", 1)
        )
        
        limits = get_limits_for_workspace(workspace)
        
        return WorkspaceResponse(
            id=workspace["id"],
            name=workspace["name"],
            owner_id=workspace["owner_id"],
            subscription_status=workspace.get("subscription_status", "free"),
            subscription_plan=workspace.get("subscription_plan"),
            trial_ends_at=workspace.get("trial_ends_at"),
            onboarding=onboarding_progress,
            limits=limits,
            created_at=workspace["created_at"]
        )
    
    @workspace_router.patch("/current")
    async def update_workspace(
        data: WorkspaceUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update workspace settings (owner only)"""
        workspace = await db.tenants.find_one({"id": user["tenant_id"]}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Only owner can update workspace
        if workspace["owner_id"] != user["id"] and user["role"] not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Only workspace owner can update settings")
        
        update_data = {}
        if data.name:
            update_data["name"] = data.name
        if data.logo_url is not None:
            update_data["logo_url"] = data.logo_url
        if data.settings:
            update_data["settings"] = {**workspace.get("settings", {}), **data.settings}
        
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        await db.tenants.update_one(
            {"id": user["tenant_id"]},
            {"$set": update_data}
        )
        
        return {"message": "Workspace updated", "updated": list(update_data.keys())}
    
    @workspace_router.get("/onboarding")
    async def get_onboarding_status(user: dict = Depends(get_current_user)):
        """Get onboarding progress and next steps"""
        workspace = await db.tenants.find_one({"id": user["tenant_id"]}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        onboarding = workspace.get("onboarding", {})
        
        # Check actual data to determine progress
        artist_count = await db.artists.count_documents({"tenant_id": user["tenant_id"]})
        project_count = await db.projects.count_documents({"tenant_id": user["tenant_id"]})
        team_count = await db.users.count_documents({"tenant_id": user["tenant_id"]})
        
        # Calculate current step
        steps = {
            "workspace_created": True,  # Always true if they're here
            "first_artist_added": artist_count > 0,
            "first_project_created": project_count > 0,
            "team_invited": team_count > 1,
            "onboarding_completed": onboarding.get("onboarding_completed", False)
        }
        
        # Determine current step number
        if not steps["first_artist_added"]:
            current_step = 2
        elif not steps["first_project_created"]:
            current_step = 3
        elif not steps["team_invited"]:
            current_step = 4
        elif not steps["onboarding_completed"]:
            current_step = 5
        else:
            current_step = 5
        
        return {
            "workspace_id": workspace["id"],
            "workspace_name": workspace["name"],
            "progress": steps,
            "current_step": current_step,
            "total_steps": 5,
            "stats": {
                "artists": artist_count,
                "projects": project_count,
                "team_members": team_count
            },
            "can_skip": current_step >= 4  # Can skip after step 3
        }
    
    @workspace_router.post("/onboarding/complete-step")
    async def complete_onboarding_step(
        step: int,
        user: dict = Depends(get_current_user)
    ):
        """Mark an onboarding step as complete"""
        step_fields = {
            1: "workspace_created",
            2: "first_artist_added",
            3: "first_project_created",
            4: "team_invited",
            5: "onboarding_completed"
        }
        
        if step not in step_fields:
            raise HTTPException(status_code=400, detail="Invalid step number")
        
        field = step_fields[step]
        
        await db.tenants.update_one(
            {"id": user["tenant_id"]},
            {"$set": {
                f"onboarding.{field}": True,
                f"onboarding.current_step": min(step + 1, 5),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"message": f"Step {step} completed", "field": field}
    
    @workspace_router.post("/onboarding/skip")
    async def skip_onboarding(user: dict = Depends(get_current_user)):
        """Skip remaining onboarding steps"""
        await db.tenants.update_one(
            {"id": user["tenant_id"]},
            {"$set": {
                "onboarding.onboarding_completed": True,
                "onboarding.current_step": 5,
                "onboarding.skipped": True,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"message": "Onboarding skipped"}
    
    @workspace_router.post("/onboarding/seed-demo")
    async def seed_demo_data(user: dict = Depends(get_current_user)):
        """Seed workspace with demo artist and project"""
        tenant_id = user["tenant_id"]
        
        # Check if demo data already exists
        existing_demo = await db.artists.find_one({"tenant_id": tenant_id, "is_demo": True})
        if existing_demo:
            return {"message": "Demo data already exists", "artist_id": existing_demo["id"]}
        
        # Create demo artist
        demo_artist = get_demo_artist(tenant_id, user["id"])
        await db.artists.insert_one(demo_artist)
        
        # Create demo project linked to artist
        demo_project = get_demo_project(tenant_id, user["id"], demo_artist["id"])
        await db.projects.insert_one(demo_project)
        
        # Update onboarding progress
        await db.tenants.update_one(
            {"id": tenant_id},
            {"$set": {
                "onboarding.first_artist_added": True,
                "onboarding.first_project_created": True,
                "onboarding.current_step": 4,
                "onboarding.demo_seeded": True,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {
            "message": "Demo data created",
            "artist": {
                "id": demo_artist["id"],
                "name": demo_artist["stage_name"]
            },
            "project": {
                "id": demo_project["id"],
                "title": demo_project["title"]
            }
        }
    
    @workspace_router.get("/limits")
    async def get_workspace_limits(user: dict = Depends(get_current_user)):
        """Get current workspace limits and usage"""
        workspace = await db.tenants.find_one({"id": user["tenant_id"]}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        limits = get_limits_for_workspace(workspace)
        
        # Get current usage
        artist_count = await db.artists.count_documents({"tenant_id": user["tenant_id"]})
        project_count = await db.projects.count_documents({"tenant_id": user["tenant_id"]})
        team_count = await db.users.count_documents({"tenant_id": user["tenant_id"]})
        
        return {
            "subscription_status": workspace.get("subscription_status", "free"),
            "subscription_plan": workspace.get("subscription_plan"),
            "trial_ends_at": workspace.get("trial_ends_at"),
            "limits": limits,
            "usage": {
                "artists": artist_count,
                "projects": project_count,
                "team_members": team_count
            },
            "can_create": {
                "artist": artist_count < limits.get("max_artists", 1),
                "project": project_count < limits.get("max_projects", 2),
                "team_member": team_count < limits.get("max_team_members", 1)
            }
        }
    
    @workspace_router.get("/check-limit/{resource}")
    async def check_resource_limit(
        resource: str,
        user: dict = Depends(get_current_user)
    ):
        """Check if user can create a specific resource"""
        workspace = await db.tenants.find_one({"id": user["tenant_id"]}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Check subscription status
        status = workspace.get("subscription_status", "free")
        if status not in ["active", "trialing"]:
            return {
                "allowed": False,
                "reason": "subscription_inactive",
                "message": "Please upgrade your subscription to continue"
            }
        
        limits = get_limits_for_workspace(workspace)
        
        resource_map = {
            "artist": ("artists", "max_artists"),
            "project": ("projects", "max_projects"),
            "team": ("users", "max_team_members")
        }
        
        if resource not in resource_map:
            raise HTTPException(status_code=400, detail="Invalid resource type")
        
        collection, limit_key = resource_map[resource]
        current = await db[collection].count_documents({"tenant_id": user["tenant_id"]})
        max_allowed = limits.get(limit_key, 0)
        
        allowed = current < max_allowed
        
        return {
            "resource": resource,
            "allowed": allowed,
            "current": current,
            "max": max_allowed,
            "reason": None if allowed else "limit_reached",
            "message": None if allowed else f"You've reached your {resource} limit ({current}/{max_allowed}). Please upgrade your plan."
        }
    
    return workspace_router
