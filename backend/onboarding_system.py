# LabelOS Phase 9 - Onboarding System
# Operational onboarding, no gamification, no fluff
# Goal: New workspace becomes operational without explanation

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import logging

logger = logging.getLogger("labelos.onboarding")

# ============== ONBOARDING DEFINITIONS ==============

class OnboardingPhase(str, Enum):
    """Onboarding phases - sequential, operational"""
    WORKSPACE_SETUP = "workspace_setup"
    TEAM_STRUCTURE = "team_structure"
    FIRST_ARTIST = "first_artist"
    FIRST_PROJECT = "first_project"
    OPERATIONAL = "operational"


class MilestoneStatus(str, Enum):
    """Milestone completion status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


# Onboarding checklist - pure operational steps
ONBOARDING_CHECKLIST: Dict[str, Dict] = {
    "workspace_setup": {
        "phase": OnboardingPhase.WORKSPACE_SETUP,
        "order": 1,
        "title": "Configuration de l'espace",
        "description": "Configurer les paramètres de base du label",
        "milestones": [
            {
                "id": "workspace_name",
                "title": "Nom du label défini",
                "description": "Donnez un nom à votre espace de travail",
                "check_field": "name",
                "required": True
            },
            {
                "id": "workspace_logo",
                "title": "Logo ajouté",
                "description": "Ajoutez le logo de votre label",
                "check_field": "logo_url",
                "required": False
            },
            {
                "id": "billing_configured",
                "title": "Facturation configurée",
                "description": "Abonnement actif ou période d'essai",
                "check_field": "subscription_state",
                "check_values": ["ACTIVE", "TRIAL"],
                "required": True
            }
        ]
    },
    "team_structure": {
        "phase": OnboardingPhase.TEAM_STRUCTURE,
        "order": 2,
        "title": "Structure de l'équipe",
        "description": "Inviter les membres clés et définir les rôles",
        "milestones": [
            {
                "id": "first_team_member",
                "title": "Premier membre invité",
                "description": "Invitez au moins un collaborateur",
                "check_collection": "workspace_memberships",
                "check_count_min": 2,
                "required": False
            },
            {
                "id": "roles_assigned",
                "title": "Rôles attribués",
                "description": "Définissez les rôles de votre équipe",
                "check_collection": "workspace_memberships",
                "check_has_roles": True,
                "required": False
            }
        ]
    },
    "first_artist": {
        "phase": OnboardingPhase.FIRST_ARTIST,
        "order": 3,
        "title": "Premier artiste",
        "description": "Ajouter votre premier artiste au catalogue",
        "milestones": [
            {
                "id": "artist_created",
                "title": "Artiste créé",
                "description": "Créez la fiche de votre premier artiste",
                "check_collection": "artists",
                "check_count_min": 1,
                "required": True
            },
            {
                "id": "artist_contract",
                "title": "Contrat associé",
                "description": "Ajoutez un contrat pour l'artiste",
                "check_collection": "contracts",
                "check_count_min": 1,
                "required": False
            }
        ]
    },
    "first_project": {
        "phase": OnboardingPhase.FIRST_PROJECT,
        "order": 4,
        "title": "Premier projet",
        "description": "Lancer votre premier projet de production",
        "milestones": [
            {
                "id": "project_created",
                "title": "Projet créé",
                "description": "Créez votre premier projet (single, EP, album)",
                "check_collection": "projects",
                "check_count_min": 1,
                "required": True
            },
            {
                "id": "budget_set",
                "title": "Budget défini",
                "description": "Définissez un budget pour le projet",
                "check_collection": "budgets",
                "check_count_min": 1,
                "required": False
            }
        ]
    },
    "operational": {
        "phase": OnboardingPhase.OPERATIONAL,
        "order": 5,
        "title": "Opérationnel",
        "description": "Votre label est prêt à fonctionner",
        "milestones": [
            {
                "id": "first_task",
                "title": "Première tâche créée",
                "description": "Créez votre première tâche de travail",
                "check_collection": "tasks",
                "check_count_min": 1,
                "required": False
            },
            {
                "id": "onboarding_complete",
                "title": "Onboarding terminé",
                "description": "Vous êtes prêt à utiliser LabelOS",
                "auto_complete_when_phase_reached": True,
                "required": True
            }
        ]
    }
}

# Department-specific missions
DEPARTMENT_MISSIONS: Dict[str, List[Dict]] = {
    "DIRECTION": [
        {"id": "review_dashboard", "title": "Consulter le tableau de bord", "description": "Familiarisez-vous avec les KPIs"},
        {"id": "set_strategy", "title": "Définir les objectifs", "description": "Planifiez les releases à venir"},
    ],
    "ARTISTIQUE": [
        {"id": "review_roster", "title": "Explorer le roster", "description": "Consultez les artistes du label"},
        {"id": "review_projects", "title": "Voir les projets actifs", "description": "Découvrez les productions en cours"},
    ],
    "ADMIN_FINANCE": [
        {"id": "review_budgets", "title": "Consulter les budgets", "description": "Visualisez la situation financière"},
        {"id": "review_contracts", "title": "Voir les contrats", "description": "Accédez au vault juridique"},
    ],
    "MARKETING": [
        {"id": "review_releases", "title": "Voir les releases", "description": "Consultez le planning des sorties"},
        {"id": "review_planning", "title": "Consulter le planning", "description": "Découvrez les événements à venir"},
    ],
    "PRODUCTION": [
        {"id": "review_projects", "title": "Voir les projets", "description": "Consultez les productions en cours"},
        {"id": "review_tasks", "title": "Voir mes tâches", "description": "Découvrez vos assignations"},
    ]
}


# ============== MODELS ==============

class OnboardingStatus(BaseModel):
    """Complete onboarding status for a workspace"""
    workspace_id: str
    is_demo: bool = False
    is_complete: bool = False
    current_phase: str
    progress_percent: int
    phases: List[Dict[str, Any]]
    next_action: Optional[Dict[str, Any]] = None
    department_missions: Optional[List[Dict]] = None


class MilestoneUpdate(BaseModel):
    """Request to update a milestone"""
    milestone_id: str
    status: str = Field(..., description="completed, skipped")


class OnboardingComplete(BaseModel):
    """Response when onboarding is complete"""
    is_complete: bool
    completed_at: str
    redirect_to: str


# ============== ONBOARDING SERVICE ==============

class OnboardingService:
    """
    Operational onboarding service.
    Tracks workspace setup progress.
    No gamification. Pure operational guidance.
    """
    
    def __init__(self, db):
        self.db = db
    
    async def get_status(self, workspace_id: str, user: dict) -> OnboardingStatus:
        """Get complete onboarding status for workspace"""
        # Get workspace
        workspace = await self.db.tenants.find_one({"id": workspace_id}, {"_id": 0})
        
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Check if demo
        is_demo = workspace.get("workspace_mode") == "DEMO" or workspace_id.startswith("demo-")
        
        # Get stored onboarding state
        onboarding_state = workspace.get("onboarding", {})
        
        # Calculate phase status
        phases = []
        total_milestones = 0
        completed_milestones = 0
        current_phase = OnboardingPhase.WORKSPACE_SETUP.value
        next_action = None
        
        for phase_key, phase_def in ONBOARDING_CHECKLIST.items():
            phase_status = {
                "id": phase_key,
                "title": phase_def["title"],
                "description": phase_def["description"],
                "order": phase_def["order"],
                "milestones": []
            }
            
            phase_complete = True
            
            for milestone in phase_def["milestones"]:
                milestone_status = await self._check_milestone(
                    workspace_id, workspace, milestone, onboarding_state
                )
                
                phase_status["milestones"].append(milestone_status)
                total_milestones += 1
                
                if milestone_status["status"] == MilestoneStatus.COMPLETED.value:
                    completed_milestones += 1
                elif milestone["required"]:
                    phase_complete = False
                    if not next_action:
                        next_action = {
                            "phase": phase_key,
                            "milestone": milestone["id"],
                            "title": milestone["title"],
                            "description": milestone["description"]
                        }
            
            phase_status["is_complete"] = phase_complete
            phases.append(phase_status)
            
            if not phase_complete and current_phase == OnboardingPhase.WORKSPACE_SETUP.value:
                current_phase = phase_key
        
        # Find actual current phase
        for phase in phases:
            if not phase["is_complete"]:
                current_phase = phase["id"]
                break
        else:
            current_phase = OnboardingPhase.OPERATIONAL.value
        
        # Calculate progress
        progress_percent = int((completed_milestones / total_milestones) * 100) if total_milestones > 0 else 0
        
        # Check if complete
        is_complete = all(p["is_complete"] for p in phases)
        
        # Get department missions if user has department
        department = user.get("department")
        department_missions = None
        if department and department in DEPARTMENT_MISSIONS:
            department_missions = DEPARTMENT_MISSIONS[department]
        
        return OnboardingStatus(
            workspace_id=workspace_id,
            is_demo=is_demo,
            is_complete=is_complete,
            current_phase=current_phase,
            progress_percent=progress_percent,
            phases=phases,
            next_action=next_action,
            department_missions=department_missions
        )
    
    async def _check_milestone(
        self, 
        workspace_id: str, 
        workspace: dict, 
        milestone: dict,
        onboarding_state: dict
    ) -> dict:
        """Check if a milestone is completed"""
        milestone_id = milestone["id"]
        
        # Check if manually marked
        manual_status = onboarding_state.get(f"milestone_{milestone_id}")
        if manual_status == "completed":
            return {
                "id": milestone_id,
                "title": milestone["title"],
                "description": milestone["description"],
                "status": MilestoneStatus.COMPLETED.value,
                "required": milestone["required"]
            }
        if manual_status == "skipped":
            return {
                "id": milestone_id,
                "title": milestone["title"],
                "description": milestone["description"],
                "status": MilestoneStatus.SKIPPED.value,
                "required": milestone["required"]
            }
        
        # Auto-check based on field
        if "check_field" in milestone:
            field_value = workspace.get(milestone["check_field"])
            if "check_values" in milestone:
                is_complete = field_value in milestone["check_values"]
            else:
                is_complete = bool(field_value)
            
            return {
                "id": milestone_id,
                "title": milestone["title"],
                "description": milestone["description"],
                "status": MilestoneStatus.COMPLETED.value if is_complete else MilestoneStatus.PENDING.value,
                "required": milestone["required"]
            }
        
        # Auto-check based on collection count
        if "check_collection" in milestone:
            collection = milestone["check_collection"]
            min_count = milestone.get("check_count_min", 1)
            
            count = await self.db[collection].count_documents({"tenant_id": workspace_id})
            is_complete = count >= min_count
            
            return {
                "id": milestone_id,
                "title": milestone["title"],
                "description": milestone["description"],
                "status": MilestoneStatus.COMPLETED.value if is_complete else MilestoneStatus.PENDING.value,
                "required": milestone["required"],
                "current_count": count,
                "required_count": min_count
            }
        
        # Auto-complete when phase reached
        if milestone.get("auto_complete_when_phase_reached"):
            # Check if all previous phases are complete
            return {
                "id": milestone_id,
                "title": milestone["title"],
                "description": milestone["description"],
                "status": MilestoneStatus.PENDING.value,
                "required": milestone["required"]
            }
        
        return {
            "id": milestone_id,
            "title": milestone["title"],
            "description": milestone["description"],
            "status": MilestoneStatus.PENDING.value,
            "required": milestone["required"]
        }
    
    async def update_milestone(
        self, 
        workspace_id: str, 
        milestone_id: str, 
        status: str
    ) -> dict:
        """Manually update a milestone status"""
        if status not in ["completed", "skipped"]:
            raise HTTPException(status_code=400, detail="Invalid status")
        
        await self.db.tenants.update_one(
            {"id": workspace_id},
            {"$set": {
                f"onboarding.milestone_{milestone_id}": status,
                "onboarding.updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"status": "updated", "milestone_id": milestone_id, "new_status": status}
    
    async def complete_onboarding(self, workspace_id: str) -> OnboardingComplete:
        """Mark onboarding as complete"""
        now = datetime.now(timezone.utc).isoformat()
        
        await self.db.tenants.update_one(
            {"id": workspace_id},
            {"$set": {
                "onboarding.onboarding_completed": True,
                "onboarding.completed_at": now,
                "onboarding.milestone_onboarding_complete": "completed"
            }}
        )
        
        logger.info(f"Onboarding completed for workspace {workspace_id}")
        
        return OnboardingComplete(
            is_complete=True,
            completed_at=now,
            redirect_to="/"
        )
    
    async def skip_onboarding(self, workspace_id: str) -> dict:
        """Skip onboarding for experienced users"""
        await self.db.tenants.update_one(
            {"id": workspace_id},
            {"$set": {
                "onboarding.onboarding_completed": True,
                "onboarding.skipped": True,
                "onboarding.skipped_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"status": "skipped", "redirect_to": "/"}
    
    async def get_first_day_guide(self, workspace_id: str, user: dict) -> dict:
        """Get first operational day guidance based on role/department"""
        role = user.get("system_role") or user.get("role")
        department = user.get("department")
        
        # Role-based guidance
        role_guides = {
            "SYSTEM_ADMIN": {
                "title": "Votre première journée - Administrateur",
                "steps": [
                    {"title": "Vérifier la configuration", "action": "/settings", "description": "Confirmez les paramètres du workspace"},
                    {"title": "Inviter l'équipe", "action": "/admin/team", "description": "Ajoutez vos collaborateurs"},
                    {"title": "Créer le premier artiste", "action": "/artists/new", "description": "Ajoutez votre premier artiste"},
                    {"title": "Consulter le dashboard", "action": "/", "description": "Familiarisez-vous avec les KPIs"}
                ]
            },
            "LABEL_ADMIN": {
                "title": "Votre première journée - Direction",
                "steps": [
                    {"title": "Consulter le dashboard", "action": "/", "description": "Vue d'ensemble du label"},
                    {"title": "Explorer le roster", "action": "/artists", "description": "Découvrez les artistes"},
                    {"title": "Voir les projets", "action": "/projects", "description": "Projets en cours"}
                ]
            },
            "OPS_MANAGER": {
                "title": "Votre première journée - Operations",
                "steps": [
                    {"title": "Voir les projets", "action": "/projects", "description": "Productions en cours"},
                    {"title": "Consulter les tâches", "action": "/tasks", "description": "Vos assignations"},
                    {"title": "Planning", "action": "/planning", "description": "Calendrier des releases"}
                ]
            }
        }
        
        # Default guide
        default_guide = {
            "title": "Bienvenue sur LabelOS",
            "steps": [
                {"title": "Explorer le dashboard", "action": "/", "description": "Vue d'ensemble"},
                {"title": "Voir mes tâches", "action": "/tasks", "description": "Vos assignations"},
                {"title": "Consulter l'aide", "action": "/help", "description": "Documentation"}
            ]
        }
        
        guide = role_guides.get(role, default_guide)
        
        # Add department-specific missions
        if department and department in DEPARTMENT_MISSIONS:
            guide["department_missions"] = DEPARTMENT_MISSIONS[department]
        
        return guide


# ============== ROUTE FACTORY ==============

def create_onboarding_routes(db):
    """Create Phase 9 onboarding routes"""
    from auth_enhanced import decode_token
    
    router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])
    security = HTTPBearer(auto_error=False)
    
    onboarding_service = OnboardingService(db)
    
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
    
    @router.get("/status", response_model=OnboardingStatus)
    async def get_onboarding_status(user: dict = Depends(get_current_user)):
        """Get current onboarding status"""
        tenant_id = user.get("tenant_id")
        if not tenant_id or tenant_id == "pending":
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await onboarding_service.get_status(tenant_id, user)
    
    @router.post("/milestone")
    async def update_milestone(
        data: MilestoneUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a milestone status"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await onboarding_service.update_milestone(
            tenant_id, data.milestone_id, data.status
        )
    
    @router.post("/complete", response_model=OnboardingComplete)
    async def complete_onboarding(user: dict = Depends(get_current_user)):
        """Mark onboarding as complete"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await onboarding_service.complete_onboarding(tenant_id)
    
    @router.post("/skip")
    async def skip_onboarding(user: dict = Depends(get_current_user)):
        """Skip onboarding for experienced users"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await onboarding_service.skip_onboarding(tenant_id)
    
    @router.get("/first-day-guide")
    async def get_first_day_guide(user: dict = Depends(get_current_user)):
        """Get first operational day guidance"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await onboarding_service.get_first_day_guide(tenant_id, user)
    
    @router.get("/checklist")
    async def get_checklist():
        """Get full onboarding checklist definition"""
        return {
            "phases": [
                {
                    "id": k,
                    "title": v["title"],
                    "description": v["description"],
                    "order": v["order"],
                    "milestones": [
                        {
                            "id": m["id"],
                            "title": m["title"],
                            "description": m["description"],
                            "required": m["required"]
                        }
                        for m in v["milestones"]
                    ]
                }
                for k, v in ONBOARDING_CHECKLIST.items()
            ]
        }
    
    @router.get("/department-missions/{department}")
    async def get_department_missions(department: str):
        """Get missions for a specific department"""
        if department not in DEPARTMENT_MISSIONS:
            return {"department": department, "missions": []}
        
        return {
            "department": department,
            "missions": DEPARTMENT_MISSIONS[department]
        }
    
    return router, onboarding_service
