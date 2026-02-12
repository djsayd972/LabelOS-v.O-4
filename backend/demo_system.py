# LabelOS Demo System Backend
# Creates/manages demo workspaces with pre-filled data

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone, timedelta
import uuid
import secrets
import bcrypt

demo_router = APIRouter(prefix="/api/demo", tags=["demo"])
security = HTTPBearer(auto_error=False)

# ============== MODELS ==============

class DemoStartRequest(BaseModel):
    mode: str = "readonly"  # readonly | editable

class DemoStartResponse(BaseModel):
    workspace_id: str
    demo_token: Optional[str] = None
    mode: str
    message: str

# ============== DEMO DATA TEMPLATES ==============

DEMO_ARTISTS = [
    {"name": "Luna Noire", "genre": "Electro Pop", "status": "signed"},
    {"name": "The Wanderers", "genre": "Indie Rock", "status": "signed"},
    {"name": "DJ Pulse", "genre": "House / Techno", "status": "development"},
    {"name": "Sarah Mitchell", "genre": "Soul / R&B", "status": "signed"},
]

DEMO_PROJECTS = [
    {
        "name": "Luna Noire - Album 'Éclipse'",
        "type": "album",
        "status": "active",
        "budget_estimated": 45000,
        "budget_spent": 28500,
        "artist_name": "Luna Noire"
    },
    {
        "name": "The Wanderers - Single 'Roads'",
        "type": "single",
        "status": "active",
        "budget_estimated": 8000,
        "budget_spent": 9200,  # Over budget!
        "artist_name": "The Wanderers"
    },
    {
        "name": "DJ Pulse - EP 'Midnight'",
        "type": "ep",
        "status": "planning",
        "budget_estimated": 15000,
        "budget_spent": 2000,
        "artist_name": "DJ Pulse"
    },
    {
        "name": "Summer Compilation 2026",
        "type": "compilation",
        "status": "active",
        "budget_estimated": 20000,
        "budget_spent": 16800,  # At risk (84%)
        "artist_name": "Various"
    },
]

DEMO_RELEASES = [
    {
        "title": "Éclipse",
        "artist_name": "Luna Noire",
        "release_date": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
        "type": "album",
        "status": "in_progress",
        "tracks_count": 12
    },
    {
        "title": "Roads",
        "artist_name": "The Wanderers",
        "release_date": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "type": "single",
        "status": "ready",
        "tracks_count": 1
    },
    {
        "title": "Neon Dreams",
        "artist_name": "Luna Noire",
        "release_date": (datetime.now(timezone.utc) - timedelta(days=60)).isoformat(),
        "type": "single",
        "status": "released",
        "tracks_count": 1
    },
]

DEMO_TASKS = [
    {"title": "Finaliser le mix de 'Éclipse'", "status": "in_progress", "priority": "high", "due_days": 5},
    {"title": "Valider artwork cover 'Roads'", "status": "pending", "priority": "urgent", "due_days": 2},
    {"title": "Planifier shooting vidéo", "status": "pending", "priority": "medium", "due_days": 14},
    {"title": "Envoyer contrat sync licensing", "status": "completed", "priority": "high", "due_days": -3},
    {"title": "Réviser budget marketing Q2", "status": "in_progress", "priority": "medium", "due_days": 7},
    {"title": "Soumettre release à la distribution", "status": "pending", "priority": "high", "due_days": 3},
    {"title": "Préparer EPK Luna Noire", "status": "pending", "priority": "low", "due_days": 21},
    {"title": "Appel radio promo", "status": "overdue", "priority": "high", "due_days": -2},
]

DEMO_PLANNING_EVENTS = [
    {"title": "Release 'Roads'", "type": "release", "days_offset": 7},
    {"title": "Teaser vidéo Luna Noire", "type": "marketing", "days_offset": 14},
    {"title": "Cover reveal 'Éclipse'", "type": "marketing", "days_offset": 21},
    {"title": "Release 'Éclipse'", "type": "release", "days_offset": 30},
    {"title": "Concert showcase Luna", "type": "milestone", "days_offset": 45},
    {"title": "Deadline contrats sync", "type": "task", "days_offset": 10},
]

DEMO_DOCUMENTS = [
    {"name": "Contrat distribution Luna Noire", "type": "contract", "category": "legal"},
    {"name": "Split sheet 'Roads'", "type": "split", "category": "legal"},
    {"name": "Facture studio Éclipse", "type": "invoice", "category": "finance"},
    {"name": "Brief marketing Q2", "type": "brief", "category": "marketing"},
]

# ============== ROUTE FACTORY ==============

def create_demo_routes(db):
    from auth_enhanced import create_access_token, decode_token
    
    async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            return None
        try:
            payload = decode_token(credentials.credentials)
            user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
            return user
        except:
            return None
    
    async def create_demo_workspace(mode: str) -> dict:
        """Create a demo workspace with pre-filled data"""
        now = datetime.now(timezone.utc)
        workspace_id = f"demo-{str(uuid.uuid4())[:8]}"
        
        # Create demo workspace
        workspace = {
            "id": workspace_id,
            "name": "Label Démo",
            "workspace_mode": "DEMO",
            "demo_mode": mode,  # readonly or editable
            "invite_code": f"DEMO-{secrets.token_hex(3).upper()}",
            "created_at": now.isoformat(),
            "demo_expires_at": (now + timedelta(hours=24)).isoformat()
        }
        await db.tenants.insert_one(workspace)
        
        # Create demo user
        demo_user_id = str(uuid.uuid4())
        password_hash = bcrypt.hashpw("demo123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        demo_user = {
            "id": demo_user_id,
            "email": f"demo-{workspace_id[:8]}@labelos.demo",
            "password": password_hash,
            "name": "Demo User",
            "role": "admin",
            "system_role": "LABEL_ADMIN",
            "tenant_id": workspace_id,
            "is_active": True,
            "is_demo": True,
            "created_at": now.isoformat()
        }
        await db.users.insert_one(demo_user)
        
        # Create membership
        membership = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "user_id": demo_user_id,
            "role": "LABEL_ADMIN",
            "status": "ACTIVE",
            "source": "DEMO",
            "display_name": "Demo User",
            "created_at": now.isoformat()
        }
        await db.workspace_memberships.insert_one(membership)
        
        # Create demo artists
        for artist_data in DEMO_ARTISTS:
            artist = {
                "id": str(uuid.uuid4()),
                "tenant_id": workspace_id,
                **artist_data,
                "created_at": now.isoformat()
            }
            await db.artists.insert_one(artist)
        
        # Create demo projects
        for project_data in DEMO_PROJECTS:
            project = {
                "id": str(uuid.uuid4()),
                "tenant_id": workspace_id,
                **project_data,
                "created_at": now.isoformat()
            }
            await db.projects.insert_one(project)
        
        # Create demo releases
        for release_data in DEMO_RELEASES:
            release = {
                "id": str(uuid.uuid4()),
                "tenant_id": workspace_id,
                **release_data,
                "created_at": now.isoformat()
            }
            await db.releases.insert_one(release)
        
        # Create demo tasks
        for task_data in DEMO_TASKS:
            due_date = now + timedelta(days=task_data["due_days"])
            task = {
                "id": str(uuid.uuid4()),
                "tenant_id": workspace_id,
                "title": task_data["title"],
                "status": task_data["status"],
                "priority": task_data["priority"],
                "due_date": due_date.isoformat(),
                "assigned_to": demo_user_id if task_data["status"] != "completed" else None,
                "created_at": now.isoformat()
            }
            await db.tasks.insert_one(task)
        
        # Create demo planning events
        for event_data in DEMO_PLANNING_EVENTS:
            event_date = now + timedelta(days=event_data["days_offset"])
            event = {
                "id": str(uuid.uuid4()),
                "tenant_id": workspace_id,
                "title": event_data["title"],
                "type": event_data["type"],
                "start_date": event_date.isoformat(),
                "created_at": now.isoformat()
            }
            await db.planning_events.insert_one(event)
        
        # Create demo documents
        for doc_data in DEMO_DOCUMENTS:
            doc = {
                "id": str(uuid.uuid4()),
                "tenant_id": workspace_id,
                **doc_data,
                "status": "active",
                "created_at": now.isoformat()
            }
            await db.documents.insert_one(doc)
        
        return {
            "workspace_id": workspace_id,
            "user_id": demo_user_id,
            "email": demo_user["email"]
        }
    
    @demo_router.post("/start", response_model=DemoStartResponse)
    async def start_demo(
        request: DemoStartRequest,
        user: dict = Depends(get_current_user_optional)
    ):
        """Start a demo session with pre-filled data"""
        mode = request.mode
        if mode not in ["readonly", "editable"]:
            mode = "readonly"
        
        # Create demo workspace
        demo_data = await create_demo_workspace(mode)
        
        # Create access token for demo user
        session_id = str(uuid.uuid4())
        token = create_access_token(
            user_id=demo_data["user_id"],
            email=demo_data["email"],
            role="admin",
            tenant_id=demo_data["workspace_id"],
            session_id=session_id
        )
        
        return DemoStartResponse(
            workspace_id=demo_data["workspace_id"],
            demo_token=token,
            mode=mode,
            message="Demo workspace created successfully"
        )
    
    @demo_router.post("/reset")
    async def reset_demo(
        user: dict = Depends(get_current_user_optional)
    ):
        """Reset demo workspace data"""
        if not user or not user.get("is_demo"):
            raise HTTPException(status_code=403, detail="Not in demo mode")
        
        workspace_id = user.get("tenant_id")
        if not workspace_id or not workspace_id.startswith("demo-"):
            raise HTTPException(status_code=400, detail="Invalid demo workspace")
        
        # Delete all demo data
        collections = ["artists", "projects", "releases", "tasks", "planning_events", "documents"]
        for coll_name in collections:
            await db[coll_name].delete_many({"tenant_id": workspace_id})
        
        # Recreate demo data
        now = datetime.now(timezone.utc)
        
        for artist_data in DEMO_ARTISTS:
            artist = {"id": str(uuid.uuid4()), "tenant_id": workspace_id, **artist_data, "created_at": now.isoformat()}
            await db.artists.insert_one(artist)
        
        for project_data in DEMO_PROJECTS:
            project = {"id": str(uuid.uuid4()), "tenant_id": workspace_id, **project_data, "created_at": now.isoformat()}
            await db.projects.insert_one(project)
        
        for release_data in DEMO_RELEASES:
            release = {"id": str(uuid.uuid4()), "tenant_id": workspace_id, **release_data, "created_at": now.isoformat()}
            await db.releases.insert_one(release)
        
        for task_data in DEMO_TASKS:
            due_date = now + timedelta(days=task_data["due_days"])
            task = {"id": str(uuid.uuid4()), "tenant_id": workspace_id, "title": task_data["title"],
                    "status": task_data["status"], "priority": task_data["priority"],
                    "due_date": due_date.isoformat(), "created_at": now.isoformat()}
            await db.tasks.insert_one(task)
        
        for event_data in DEMO_PLANNING_EVENTS:
            event_date = now + timedelta(days=event_data["days_offset"])
            event = {"id": str(uuid.uuid4()), "tenant_id": workspace_id, "title": event_data["title"],
                     "type": event_data["type"], "start_date": event_date.isoformat(), "created_at": now.isoformat()}
            await db.planning_events.insert_one(event)
        
        for doc_data in DEMO_DOCUMENTS:
            doc = {"id": str(uuid.uuid4()), "tenant_id": workspace_id, **doc_data, "status": "active", "created_at": now.isoformat()}
            await db.documents.insert_one(doc)
        
        return {"message": "Demo data reset successfully"}
    
    @demo_router.post("/exit")
    async def exit_demo(
        user: dict = Depends(get_current_user_optional)
    ):
        """Exit demo mode and cleanup"""
        if not user or not user.get("is_demo"):
            return {"message": "Not in demo mode"}
        
        workspace_id = user.get("tenant_id")
        
        # Optional: Delete demo workspace data
        # For now, just return success - data will expire
        
        return {"message": "Demo session ended", "redirect": "/welcome"}
    
    @demo_router.get("/status")
    async def demo_status(
        user: dict = Depends(get_current_user_optional)
    ):
        """Check if current user is in demo mode"""
        if not user:
            return {"is_demo": False}
        
        is_demo = user.get("is_demo", False)
        workspace_id = user.get("tenant_id", "")
        
        if is_demo or workspace_id.startswith("demo-"):
            workspace = await db.tenants.find_one({"id": workspace_id}, {"_id": 0})
            return {
                "is_demo": True,
                "mode": workspace.get("demo_mode", "readonly") if workspace else "readonly",
                "workspace_name": workspace.get("name") if workspace else "Demo",
                "expires_at": workspace.get("demo_expires_at") if workspace else None
            }
        
        return {"is_demo": False}
    
    return demo_router
