# LabelOS - Cockpit Assistants V2 Module
# Complete AI-like Assistant System for each department
# Deterministic, rule-based - NOT generative AI
# Features: Missions, Risks, Quick Actions, Handoffs, Daily Closure

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum
import uuid

cockpit_v2_router = APIRouter(prefix="/api/cockpits/v2", tags=["cockpit-assistants-v2"])
security = HTTPBearer(auto_error=False)


# ============== ENUMS ==============

class MessageSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"
    SUCCESS = "success"


class MissionStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class HandoffStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class AuditAction(str, Enum):
    COCKPIT_OPENED = "COCKPIT_OPENED"
    MISSION_VIEWED = "MISSION_VIEWED"
    QUICK_ACTION_EXECUTED = "QUICK_ACTION_EXECUTED"
    HANDOFF_CREATED = "HANDOFF_CREATED"
    HANDOFF_ACCEPTED = "HANDOFF_ACCEPTED"
    DAILY_CLOSURE_VIEWED = "DAILY_CLOSURE_VIEWED"


# ============== MODELS ==============

class QuickAction(BaseModel):
    """Quick action button for the cockpit"""
    id: str
    label: str
    icon: str  # lucide icon name
    href: Optional[str] = None
    action_type: str = "navigate"  # navigate, modal, api_call
    api_endpoint: Optional[str] = None
    badge_count: Optional[int] = None
    variant: str = "default"  # default, primary, warning, danger


class Mission(BaseModel):
    """Daily mission for a department"""
    id: str
    title: str
    description: str
    priority: str  # P0, P1, P2
    status: MissionStatus
    due_time: Optional[str] = None
    entity_type: Optional[str] = None  # release, task, member, etc.
    entity_id: Optional[str] = None
    cta_label: Optional[str] = None
    cta_href: Optional[str] = None


class Risk(BaseModel):
    """Risk alert for a department"""
    id: str
    severity: MessageSeverity
    title: str
    description: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    cta_label: Optional[str] = None
    cta_href: Optional[str] = None
    detected_at: str


class Handoff(BaseModel):
    """Handoff between departments"""
    id: str
    from_department: str
    to_department: str
    from_user_id: str
    from_user_name: str
    entity_type: str
    entity_id: str
    entity_title: str
    message: str
    status: HandoffStatus
    created_at: str
    accepted_at: Optional[str] = None


class DepartmentCounters(BaseModel):
    """Key metrics for a department"""
    counters: Dict[str, int]
    trends: Dict[str, str] = {}  # up, down, stable


class CockpitAssistantResponse(BaseModel):
    """Complete cockpit assistant response"""
    workspace_id: str
    workspace_name: str
    role: str
    department: Optional[str]
    generated_at: str
    greeting: str
    missions: List[Mission]
    risks: List[Risk]
    quick_actions: List[QuickAction]
    counters: DepartmentCounters
    pending_handoffs: List[Handoff]


class DailyClosureResponse(BaseModel):
    """Daily closure summary"""
    workspace_id: str
    date: str
    summary: Dict[str, Any]
    activity_log: List[Dict[str, Any]]
    department_summaries: Dict[str, Dict[str, Any]]
    next_day_priorities: List[str]


# ============== DEPARTMENT ASSISTANTS ==============

class DepartmentAssistant:
    """Base class for department-specific assistants"""
    
    DEPARTMENT_CONFIG = {
        "SYSTEM_ADMIN": {
            "name": "Command Center",
            "icon": "Shield",
            "color": "#8B5CF6",
            "greeting_prefix": "Bonjour Chef,"
        },
        "LABEL_ADMIN": {
            "name": "Direction Label",
            "icon": "Crown",
            "color": "#F59E0B",
            "greeting_prefix": "Bonjour Admin,"
        },
        "OPS_MANAGER": {
            "name": "Cockpit Opérations",
            "icon": "Settings",
            "color": "#3B82F6",
            "greeting_prefix": "Bonjour Ops,"
        },
        "CREATIVE_USER": {
            "name": "Cockpit Créatif",
            "icon": "Palette",
            "color": "#EC4899",
            "greeting_prefix": "Bonjour Créatif,"
        },
        "ARTIST_USER": {
            "name": "Cockpit Artiste",
            "icon": "Music",
            "color": "#10B981",
            "greeting_prefix": "Salut"
        },
        "FINANCE_RESTRICT": {
            "name": "Cockpit Finance",
            "icon": "DollarSign",
            "color": "#6366F1",
            "greeting_prefix": "Bonjour Finance,"
        },
        "PARTNER_VIEW": {
            "name": "Espace Partenaire",
            "icon": "Handshake",
            "color": "#14B8A6",
            "greeting_prefix": "Bienvenue"
        }
    }
    
    def __init__(self, db, workspace_id: str, user_id: str, user_name: str, role: str, department: Optional[str]):
        self.db = db
        self.workspace_id = workspace_id
        self.user_id = user_id
        self.user_name = user_name
        self.role = role
        self.department = department
        self.now = datetime.now(timezone.utc)
        self.today_start = self.now.replace(hour=0, minute=0, second=0, microsecond=0)
        self.today_end = self.now.replace(hour=23, minute=59, second=59, microsecond=999999)
        
    def _get_greeting(self) -> str:
        """Generate time-aware greeting"""
        hour = self.now.hour
        config = self.DEPARTMENT_CONFIG.get(self.role, {"greeting_prefix": "Bonjour"})
        prefix = config["greeting_prefix"]
        
        # Get first name
        first_name = self.user_name.split()[0] if self.user_name else ""
        
        if hour < 12:
            time_greeting = "bonne matinée"
        elif hour < 14:
            time_greeting = "bon appétit"
        elif hour < 18:
            time_greeting = "bon après-midi"
        else:
            time_greeting = "bonne soirée"
        
        return f"{prefix} {first_name}. {time_greeting.capitalize()} !"
    
    async def generate(self) -> CockpitAssistantResponse:
        """Generate complete assistant response - override in subclasses"""
        raise NotImplementedError()


class SystemAdminAssistant(DepartmentAssistant):
    """Assistant for System Admin / Command Center"""
    
    async def generate(self) -> CockpitAssistantResponse:
        missions = []
        risks = []
        quick_actions = []
        counters = {}
        
        # === MISSIONS ===
        
        # Mission 1: Pending approvals
        pending_memberships = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "PENDING"
        })
        if pending_memberships > 0:
            missions.append(Mission(
                id="approve_members",
                title=f"Approuver {pending_memberships} demande(s) d'accès",
                description="Des utilisateurs attendent votre validation pour rejoindre l'équipe.",
                priority="P0",
                status=MissionStatus.PENDING,
                entity_type="membership",
                cta_label="Voir les demandes",
                cta_href="/admin/requests"
            ))
        
        # Mission 2: Security check
        active_sessions = await self.db.sessions.count_documents({
            "tenant_id": self.workspace_id,
            "revoked": False
        })
        active_members = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "ACTIVE"
        })
        if active_sessions > active_members * 5 and active_members > 0:
            missions.append(Mission(
                id="security_audit",
                title="Audit de sécurité recommandé",
                description=f"{active_sessions} sessions actives pour {active_members} membres.",
                priority="P1",
                status=MissionStatus.PENDING,
                cta_label="Audit sécurité",
                cta_href="/settings?tab=security"
            ))
        
        # === RISKS ===
        
        # Risk: Overdue tasks across workspace
        overdue_tasks = await self.db.tasks.count_documents({
            "tenant_id": self.workspace_id,
            "due_date": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        })
        overdue_pms = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "deadline": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        total_overdue = overdue_tasks + overdue_pms
        
        if total_overdue > 0:
            risks.append(Risk(
                id="overdue_tasks_global",
                severity=MessageSeverity.CRITICAL if total_overdue > 5 else MessageSeverity.WARNING,
                title=f"{total_overdue} tâche(s) en retard",
                description="Des tâches n'ont pas été complétées à temps.",
                cta_label="Voir les retards",
                cta_href="/pms?tab=tasks&filter=overdue",
                detected_at=self.now.isoformat()
            ))
        
        # Risk: Suspended users
        suspended = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "SUSPENDED"
        })
        if suspended > 0:
            risks.append(Risk(
                id="suspended_users",
                severity=MessageSeverity.INFO,
                title=f"{suspended} utilisateur(s) suspendu(s)",
                description="Ces comptes sont temporairement désactivés.",
                cta_label="Gérer les membres",
                cta_href="/team-matrix",
                detected_at=self.now.isoformat()
            ))
        
        # === QUICK ACTIONS ===
        quick_actions = [
            QuickAction(
                id="approve_requests",
                label="Demandes",
                icon="UserPlus",
                href="/admin/requests",
                badge_count=pending_memberships if pending_memberships > 0 else None,
                variant="warning" if pending_memberships > 0 else "default"
            ),
            QuickAction(
                id="team_matrix",
                label="Équipe",
                icon="Users",
                href="/team-matrix"
            ),
            QuickAction(
                id="audit_logs",
                label="Audit",
                icon="FileSearch",
                href="/settings?tab=security"
            ),
            QuickAction(
                id="workspace_settings",
                label="Paramètres",
                icon="Settings",
                href="/settings"
            )
        ]
        
        # === COUNTERS ===
        counters = {
            "active_members": active_members,
            "pending_approvals": pending_memberships,
            "active_sessions": active_sessions,
            "overdue_tasks": total_overdue,
            "suspended_users": suspended
        }
        
        # Fetch pending handoffs
        pending_handoffs = await self._get_pending_handoffs()
        
        return CockpitAssistantResponse(
            workspace_id=self.workspace_id,
            workspace_name=await self._get_workspace_name(),
            role=self.role,
            department=self.department,
            generated_at=self.now.isoformat(),
            greeting=self._get_greeting(),
            missions=missions,
            risks=risks,
            quick_actions=quick_actions,
            counters=DepartmentCounters(counters=counters),
            pending_handoffs=pending_handoffs
        )
    
    async def _get_workspace_name(self) -> str:
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        return workspace.get("name", "Workspace") if workspace else "Workspace"
    
    async def _get_pending_handoffs(self) -> List[Handoff]:
        handoffs = await self.db.handoffs.find({
            "workspace_id": self.workspace_id,
            "to_department": self.department or self.role,
            "status": "pending"
        }, {"_id": 0}).to_list(10)
        return [Handoff(**h) for h in handoffs]


class LabelAdminAssistant(DepartmentAssistant):
    """Assistant for Label Admin / Direction"""
    
    async def generate(self) -> CockpitAssistantResponse:
        missions = []
        risks = []
        quick_actions = []
        counters = {}
        
        # === MISSIONS ===
        
        # Mission 1: Releases needing QC
        releases_qc = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": {"$in": ["DRAFT", "QC_FAIL"]}
        })
        if releases_qc > 0:
            missions.append(Mission(
                id="validate_releases",
                title=f"Valider {releases_qc} release(s)",
                description="Des releases sont en attente de contrôle qualité.",
                priority="P0",
                status=MissionStatus.PENDING,
                entity_type="release",
                cta_label="DSP Ops",
                cta_href="/dsp-ops"
            ))
        
        # Mission 2: Send ready releases
        releases_ready = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": "READY"
        })
        if releases_ready > 0:
            missions.append(Mission(
                id="send_releases",
                title=f"Envoyer {releases_ready} release(s)",
                description="Ces releases sont prêtes pour distribution.",
                priority="P1",
                status=MissionStatus.PENDING,
                entity_type="release",
                cta_label="Envoyer",
                cta_href="/dsp-ops?status=READY"
            ))
        
        # Mission 3: Pending approvals
        pending = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "PENDING"
        })
        if pending > 0:
            missions.append(Mission(
                id="approve_members",
                title=f"Approuver {pending} demande(s)",
                description="Des personnes veulent rejoindre votre label.",
                priority="P1",
                status=MissionStatus.PENDING,
                cta_label="Approuver",
                cta_href="/admin/requests"
            ))
        
        # === RISKS ===
        
        # Risk: Releases with upcoming deadline
        next_48h = (self.now + timedelta(hours=48)).isoformat()
        urgent_releases = await self.db.releases.find({
            "tenant_id": self.workspace_id,
            "release_date": {"$gte": self.now.isoformat(), "$lte": next_48h},
            "status": {"$nin": ["RELEASED", "SENT", "CANCELLED"]}
        }, {"_id": 0, "id": 1, "title": 1, "release_date": 1}).to_list(5)
        
        for r in urgent_releases:
            risks.append(Risk(
                id=f"urgent_release_{r['id']}",
                severity=MessageSeverity.CRITICAL,
                title=f"Release urgente: {r['title']}",
                description="Sort dans moins de 48h et n'est pas encore envoyée.",
                entity_type="release",
                entity_id=r['id'],
                cta_label="Traiter",
                cta_href=f"/dsp-ops?release={r['id']}",
                detected_at=self.now.isoformat()
            ))
        
        # === QUICK ACTIONS ===
        quick_actions = [
            QuickAction(
                id="new_release",
                label="Nouvelle Release",
                icon="Music",
                href="/dsp-ops",
                variant="primary"
            ),
            QuickAction(
                id="pipeline",
                label="Pipeline",
                icon="GitBranch",
                href="/dsp-ops",
                badge_count=releases_qc + releases_ready if (releases_qc + releases_ready) > 0 else None
            ),
            QuickAction(
                id="team",
                label="Équipe",
                icon="Users",
                href="/team-matrix"
            ),
            QuickAction(
                id="calendar",
                label="Calendrier",
                icon="Calendar",
                href="/pms?tab=planning"
            ),
            QuickAction(
                id="artists",
                label="Artistes",
                icon="Mic",
                href="/artists"
            )
        ]
        
        # === COUNTERS ===
        total_releases = await self.db.releases.count_documents({"tenant_id": self.workspace_id})
        total_artists = await self.db.artists.count_documents({"tenant_id": self.workspace_id})
        total_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        
        counters = {
            "releases_pending": releases_qc + releases_ready,
            "total_releases": total_releases,
            "total_artists": total_artists,
            "pending_approvals": pending,
            "active_tasks": total_tasks
        }
        
        pending_handoffs = await self._get_pending_handoffs()
        
        return CockpitAssistantResponse(
            workspace_id=self.workspace_id,
            workspace_name=await self._get_workspace_name(),
            role=self.role,
            department=self.department,
            generated_at=self.now.isoformat(),
            greeting=self._get_greeting(),
            missions=missions,
            risks=risks,
            quick_actions=quick_actions,
            counters=DepartmentCounters(counters=counters),
            pending_handoffs=pending_handoffs
        )
    
    async def _get_workspace_name(self) -> str:
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        return workspace.get("name", "Workspace") if workspace else "Workspace"
    
    async def _get_pending_handoffs(self) -> List[Handoff]:
        handoffs = await self.db.handoffs.find({
            "workspace_id": self.workspace_id,
            "to_department": self.department or "Administration",
            "status": "pending"
        }, {"_id": 0}).to_list(10)
        return [Handoff(**h) for h in handoffs]


class OpsManagerAssistant(DepartmentAssistant):
    """Assistant for Ops Manager / Production"""
    
    async def generate(self) -> CockpitAssistantResponse:
        missions = []
        risks = []
        quick_actions = []
        counters = {}
        
        # === MISSIONS ===
        
        # Mission 1: My tasks today
        my_tasks_today = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "deadline": {"$gte": self.today_start.isoformat(), "$lte": self.today_end.isoformat()},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if my_tasks_today > 0:
            missions.append(Mission(
                id="tasks_today",
                title=f"Traiter {my_tasks_today} tâche(s) aujourd'hui",
                description="Ces tâches doivent être complétées avant la fin de journée.",
                priority="P0",
                status=MissionStatus.PENDING,
                cta_label="Mes tâches",
                cta_href="/pms?tab=tasks&filter=mine"
            ))
        
        # Mission 2: Overdue tasks to reassign/escalate
        overdue_all = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "deadline": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if overdue_all > 0:
            missions.append(Mission(
                id="handle_overdue",
                title=f"Gérer {overdue_all} retard(s)",
                description="Des tâches sont en retard et nécessitent une action.",
                priority="P0",
                status=MissionStatus.PENDING,
                cta_label="Voir les retards",
                cta_href="/pms?tab=tasks&filter=overdue"
            ))
        
        # Mission 3: Releases ready to send
        releases_ready = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": "READY"
        })
        if releases_ready > 0:
            missions.append(Mission(
                id="send_releases",
                title=f"Distribuer {releases_ready} release(s)",
                description="Ces releases sont prêtes pour envoi aux DSP.",
                priority="P1",
                status=MissionStatus.PENDING,
                entity_type="release",
                cta_label="DSP Ops",
                cta_href="/dsp-ops?status=READY"
            ))
        
        # === RISKS ===
        
        # Risk: Blocked projects
        blocked_projects = await self.db.projects.count_documents({
            "tenant_id": self.workspace_id,
            "status": "blocked"
        })
        if blocked_projects > 0:
            risks.append(Risk(
                id="blocked_projects",
                severity=MessageSeverity.WARNING,
                title=f"{blocked_projects} projet(s) bloqué(s)",
                description="Ces projets ne peuvent pas avancer.",
                cta_label="Voir les projets",
                cta_href="/projects?status=blocked",
                detected_at=self.now.isoformat()
            ))
        
        # Risk: Tasks without assignee
        unassigned = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": None,
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if unassigned > 0:
            risks.append(Risk(
                id="unassigned_tasks",
                severity=MessageSeverity.WARNING,
                title=f"{unassigned} tâche(s) sans assignation",
                description="Ces tâches n'ont pas de responsable.",
                cta_label="Assigner",
                cta_href="/pms?tab=tasks&filter=unassigned",
                detected_at=self.now.isoformat()
            ))
        
        # === QUICK ACTIONS ===
        quick_actions = [
            QuickAction(
                id="new_task",
                label="Nouvelle Tâche",
                icon="Plus",
                href="/pms?tab=tasks",
                variant="primary"
            ),
            QuickAction(
                id="my_tasks",
                label="Mes Tâches",
                icon="CheckSquare",
                href="/pms?tab=tasks&filter=mine",
                badge_count=my_tasks_today if my_tasks_today > 0 else None
            ),
            QuickAction(
                id="overdue",
                label="Retards",
                icon="AlertTriangle",
                href="/pms?tab=tasks&filter=overdue",
                badge_count=overdue_all if overdue_all > 0 else None,
                variant="danger" if overdue_all > 0 else "default"
            ),
            QuickAction(
                id="planning",
                label="Planning",
                icon="Calendar",
                href="/pms?tab=planning"
            ),
            QuickAction(
                id="dsp_ops",
                label="DSP Ops",
                icon="Radio",
                href="/dsp-ops"
            )
        ]
        
        # === COUNTERS ===
        my_total_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        today_events = await self.db.pms_planning.count_documents({
            "workspace_id": self.workspace_id,
            "start_date": {"$lte": self.today_end.isoformat()},
            "end_date": {"$gte": self.today_start.isoformat()}
        })
        
        counters = {
            "my_tasks": my_total_tasks,
            "overdue": overdue_all,
            "today_events": today_events,
            "releases_ready": releases_ready,
            "unassigned": unassigned
        }
        
        pending_handoffs = await self._get_pending_handoffs()
        
        return CockpitAssistantResponse(
            workspace_id=self.workspace_id,
            workspace_name=await self._get_workspace_name(),
            role=self.role,
            department=self.department,
            generated_at=self.now.isoformat(),
            greeting=self._get_greeting(),
            missions=missions,
            risks=risks,
            quick_actions=quick_actions,
            counters=DepartmentCounters(counters=counters),
            pending_handoffs=pending_handoffs
        )
    
    async def _get_workspace_name(self) -> str:
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        return workspace.get("name", "Workspace") if workspace else "Workspace"
    
    async def _get_pending_handoffs(self) -> List[Handoff]:
        handoffs = await self.db.handoffs.find({
            "workspace_id": self.workspace_id,
            "to_department": self.department or "Opérations",
            "status": "pending"
        }, {"_id": 0}).to_list(10)
        return [Handoff(**h) for h in handoffs]


class CreativeAssistant(DepartmentAssistant):
    """Assistant for Creative User"""
    
    async def generate(self) -> CockpitAssistantResponse:
        missions = []
        risks = []
        quick_actions = []
        counters = {}
        
        # === MISSIONS ===
        
        # Mission 1: My tasks due this week
        next_week = (self.now + timedelta(days=7)).isoformat()
        my_tasks_week = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "deadline": {"$lte": next_week},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if my_tasks_week > 0:
            missions.append(Mission(
                id="tasks_week",
                title=f"Livrer {my_tasks_week} tâche(s) cette semaine",
                description="Assets et livrables à terminer.",
                priority="P0",
                status=MissionStatus.PENDING,
                cta_label="Mes tâches",
                cta_href="/pms?tab=tasks&filter=mine"
            ))
        
        # Mission 2: Releases without cover
        releases_no_cover = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "cover_url": None,
            "status": {"$nin": ["RELEASED", "CANCELLED"]}
        })
        if releases_no_cover > 0:
            missions.append(Mission(
                id="covers_needed",
                title=f"Créer {releases_no_cover} cover(s)",
                description="Des releases n'ont pas encore de visuel.",
                priority="P1",
                status=MissionStatus.PENDING,
                cta_label="Voir les releases",
                cta_href="/dsp-ops"
            ))
        
        # === RISKS ===
        
        # Risk: Overdue tasks
        overdue = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "deadline": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if overdue > 0:
            risks.append(Risk(
                id="my_overdue",
                severity=MessageSeverity.CRITICAL,
                title=f"{overdue} tâche(s) en retard",
                description="Action immédiate requise.",
                cta_label="Voir",
                cta_href="/pms?tab=tasks&filter=overdue",
                detected_at=self.now.isoformat()
            ))
        
        # === QUICK ACTIONS ===
        quick_actions = [
            QuickAction(
                id="my_tasks",
                label="Mes Tâches",
                icon="CheckSquare",
                href="/pms?tab=tasks&filter=mine",
                badge_count=my_tasks_week if my_tasks_week > 0 else None
            ),
            QuickAction(
                id="legal_vault",
                label="Assets",
                icon="Folder",
                href="/legal-vault"
            ),
            QuickAction(
                id="releases",
                label="Releases",
                icon="Music",
                href="/dsp-ops"
            )
        ]
        
        # === COUNTERS ===
        docs_count = await self.db.legal_vault_documents.count_documents({
            "workspace_id": self.workspace_id,
            "access_level": {"$in": ["all", "team", "creative"]}
        })
        
        counters = {
            "my_tasks": my_tasks_week,
            "overdue": overdue,
            "documents": docs_count,
            "covers_needed": releases_no_cover
        }
        
        pending_handoffs = await self._get_pending_handoffs()
        
        return CockpitAssistantResponse(
            workspace_id=self.workspace_id,
            workspace_name=await self._get_workspace_name(),
            role=self.role,
            department=self.department,
            generated_at=self.now.isoformat(),
            greeting=self._get_greeting(),
            missions=missions,
            risks=risks,
            quick_actions=quick_actions,
            counters=DepartmentCounters(counters=counters),
            pending_handoffs=pending_handoffs
        )
    
    async def _get_workspace_name(self) -> str:
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        return workspace.get("name", "Workspace") if workspace else "Workspace"
    
    async def _get_pending_handoffs(self) -> List[Handoff]:
        handoffs = await self.db.handoffs.find({
            "workspace_id": self.workspace_id,
            "to_department": self.department or "Créatif",
            "status": "pending"
        }, {"_id": 0}).to_list(10)
        return [Handoff(**h) for h in handoffs]


class ArtistAssistant(DepartmentAssistant):
    """Assistant for Artist User"""
    
    async def generate(self) -> CockpitAssistantResponse:
        missions = []
        risks = []
        quick_actions = []
        counters = {}
        
        # Find artist linked to user
        artist = await self.db.artists.find_one({
            "tenant_id": self.workspace_id,
            "user_id": self.user_id
        })
        artist_id = artist["id"] if artist else None
        
        # === MISSIONS ===
        
        if artist_id:
            # Mission 1: Next release
            my_releases = await self.db.releases.find({
                "tenant_id": self.workspace_id,
                "artist_id": artist_id,
                "status": {"$nin": ["RELEASED", "CANCELLED"]}
            }, {"_id": 0}).to_list(10)
            
            upcoming = [r for r in my_releases if r.get("release_date") and r["release_date"] >= self.now.isoformat()]
            upcoming.sort(key=lambda x: x.get("release_date", ""))
            
            if upcoming:
                next_r = upcoming[0]
                release_date = datetime.fromisoformat(next_r["release_date"].replace("Z", "+00:00"))
                days_until = (release_date - self.now).days
                
                missions.append(Mission(
                    id="next_release",
                    title=f"Release dans {days_until} jour(s)",
                    description=f'"{next_r["title"]}" sort bientôt.',
                    priority="P0" if days_until <= 7 else "P1",
                    status=MissionStatus.IN_PROGRESS,
                    entity_type="release",
                    entity_id=next_r["id"],
                    cta_label="Voir",
                    cta_href=f"/dsp-ops?release={next_r['id']}"
                ))
            
            # Mission 2: Incomplete metadata
            incomplete_meta = await self.db.releases.count_documents({
                "tenant_id": self.workspace_id,
                "artist_id": artist_id,
                "status": {"$in": ["DRAFT", "QC_FAIL"]}
            })
            if incomplete_meta > 0:
                missions.append(Mission(
                    id="complete_metadata",
                    title=f"Compléter {incomplete_meta} release(s)",
                    description="Métadonnées ou crédits manquants.",
                    priority="P1",
                    status=MissionStatus.PENDING,
                    cta_label="Compléter",
                    cta_href="/dsp-ops"
                ))
        else:
            missions.append(Mission(
                id="link_profile",
                title="Lier votre profil artiste",
                description="Contactez l'admin pour associer votre compte.",
                priority="P2",
                status=MissionStatus.BLOCKED
            ))
        
        # Mission: My tasks
        my_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if my_tasks > 0:
            missions.append(Mission(
                id="my_tasks",
                title=f"{my_tasks} tâche(s) à faire",
                description="Éléments qui vous sont assignés.",
                priority="P1",
                status=MissionStatus.PENDING,
                cta_label="Voir",
                cta_href="/pms?tab=tasks&filter=mine"
            ))
        
        # === RISKS ===
        # None specific for artists typically
        
        # === QUICK ACTIONS ===
        quick_actions = [
            QuickAction(
                id="my_releases",
                label="Mes Releases",
                icon="Music",
                href="/dsp-ops"
            ),
            QuickAction(
                id="my_tasks",
                label="Mes Tâches",
                icon="CheckSquare",
                href="/pms?tab=tasks&filter=mine",
                badge_count=my_tasks if my_tasks > 0 else None
            ),
            QuickAction(
                id="planning",
                label="Planning",
                icon="Calendar",
                href="/pms?tab=planning"
            )
        ]
        
        # === COUNTERS ===
        releases_count = len(my_releases) if artist_id else 0
        counters = {
            "my_releases": releases_count,
            "my_tasks": my_tasks
        }
        
        return CockpitAssistantResponse(
            workspace_id=self.workspace_id,
            workspace_name=await self._get_workspace_name(),
            role=self.role,
            department=self.department,
            generated_at=self.now.isoformat(),
            greeting=self._get_greeting(),
            missions=missions,
            risks=risks,
            quick_actions=quick_actions,
            counters=DepartmentCounters(counters=counters),
            pending_handoffs=[]
        )
    
    async def _get_workspace_name(self) -> str:
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        return workspace.get("name", "Workspace") if workspace else "Workspace"


class FinanceAssistant(DepartmentAssistant):
    """Assistant for Finance User"""
    
    async def generate(self) -> CockpitAssistantResponse:
        missions = []
        risks = []
        quick_actions = []
        counters = {}
        
        # === MISSIONS ===
        
        # Mission 1: Finance-tagged tasks
        finance_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "tags": {"$in": ["finance", "Finance", "FINANCE", "budget", "Budget", "comptabilité"]},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if finance_tasks > 0:
            missions.append(Mission(
                id="finance_tasks",
                title=f"Traiter {finance_tasks} élément(s) finance",
                description="Tâches liées au budget ou à la comptabilité.",
                priority="P0",
                status=MissionStatus.PENDING,
                cta_label="Voir",
                cta_href="/pms?tab=tasks"
            ))
        
        # Mission 2: My tasks
        my_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        if my_tasks > 0:
            missions.append(Mission(
                id="my_tasks",
                title=f"{my_tasks} tâche(s) assignée(s)",
                description="Vos éléments à traiter.",
                priority="P1",
                status=MissionStatus.PENDING,
                cta_label="Mes tâches",
                cta_href="/pms?tab=tasks&filter=mine"
            ))
        
        # === RISKS ===
        
        # Risk: Projects over budget (if budget tracking exists)
        over_budget = await self.db.projects.count_documents({
            "tenant_id": self.workspace_id,
            "$expr": {"$gt": ["$budget_spent", "$budget_estimated"]}
        })
        if over_budget > 0:
            risks.append(Risk(
                id="over_budget",
                severity=MessageSeverity.WARNING,
                title=f"{over_budget} projet(s) dépassent le budget",
                description="Attention aux dépenses.",
                cta_label="Voir",
                cta_href="/projects",
                detected_at=self.now.isoformat()
            ))
        
        # === QUICK ACTIONS ===
        quick_actions = [
            QuickAction(
                id="my_tasks",
                label="Mes Tâches",
                icon="CheckSquare",
                href="/pms?tab=tasks&filter=mine",
                badge_count=my_tasks if my_tasks > 0 else None
            ),
            QuickAction(
                id="legal_vault",
                label="Documents",
                icon="FileText",
                href="/legal-vault"
            ),
            QuickAction(
                id="projects",
                label="Projets",
                icon="Folder",
                href="/projects"
            )
        ]
        
        # === COUNTERS ===
        docs_count = await self.db.legal_vault_documents.count_documents({
            "workspace_id": self.workspace_id,
            "access_level": {"$in": ["all", "finance", "admin_only"]}
        })
        
        counters = {
            "my_tasks": my_tasks,
            "finance_tasks": finance_tasks,
            "documents": docs_count,
            "over_budget_projects": over_budget
        }
        
        pending_handoffs = await self._get_pending_handoffs()
        
        return CockpitAssistantResponse(
            workspace_id=self.workspace_id,
            workspace_name=await self._get_workspace_name(),
            role=self.role,
            department=self.department,
            generated_at=self.now.isoformat(),
            greeting=self._get_greeting(),
            missions=missions,
            risks=risks,
            quick_actions=quick_actions,
            counters=DepartmentCounters(counters=counters),
            pending_handoffs=pending_handoffs
        )
    
    async def _get_workspace_name(self) -> str:
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        return workspace.get("name", "Workspace") if workspace else "Workspace"
    
    async def _get_pending_handoffs(self) -> List[Handoff]:
        handoffs = await self.db.handoffs.find({
            "workspace_id": self.workspace_id,
            "to_department": self.department or "Finance",
            "status": "pending"
        }, {"_id": 0}).to_list(10)
        return [Handoff(**h) for h in handoffs]


class PartnerAssistant(DepartmentAssistant):
    """Assistant for Partner (read-only)"""
    
    async def generate(self) -> CockpitAssistantResponse:
        missions = []
        risks = []
        quick_actions = []
        counters = {}
        
        # === Minimal view for partners ===
        
        # Shared documents
        docs = await self.db.legal_vault_documents.count_documents({
            "workspace_id": self.workspace_id,
            "access_level": {"$in": ["all", "partner", "external"]}
        })
        if docs > 0:
            missions.append(Mission(
                id="view_documents",
                title=f"Consulter {docs} document(s)",
                description="Documents partagés avec vous.",
                priority="P2",
                status=MissionStatus.PENDING,
                cta_label="Voir",
                cta_href="/legal-vault"
            ))
        
        # Visible projects
        projects = await self.db.projects.count_documents({
            "tenant_id": self.workspace_id
        })
        
        quick_actions = [
            QuickAction(
                id="documents",
                label="Documents",
                icon="FileText",
                href="/legal-vault",
                badge_count=docs if docs > 0 else None
            ),
            QuickAction(
                id="projects",
                label="Projets",
                icon="Folder",
                href="/projects"
            ),
            QuickAction(
                id="contact",
                label="Contacter",
                icon="Mail",
                href="/contact"
            )
        ]
        
        counters = {
            "shared_documents": docs,
            "visible_projects": projects
        }
        
        return CockpitAssistantResponse(
            workspace_id=self.workspace_id,
            workspace_name=await self._get_workspace_name(),
            role=self.role,
            department=self.department,
            generated_at=self.now.isoformat(),
            greeting=self._get_greeting(),
            missions=missions,
            risks=risks,
            quick_actions=quick_actions,
            counters=DepartmentCounters(counters=counters),
            pending_handoffs=[]
        )
    
    async def _get_workspace_name(self) -> str:
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        return workspace.get("name", "Workspace") if workspace else "Workspace"


# ============== FACTORY ==============

def get_assistant_for_role(role: str):
    """Factory to get the right assistant class for a role"""
    assistants = {
        "SYSTEM_ADMIN": SystemAdminAssistant,
        "LABEL_ADMIN": LabelAdminAssistant,
        "OPS_MANAGER": OpsManagerAssistant,
        "CREATIVE_USER": CreativeAssistant,
        "ARTIST_USER": ArtistAssistant,
        "FINANCE_RESTRICT": FinanceAssistant,
        "PARTNER_VIEW": PartnerAssistant
    }
    return assistants.get(role, PartnerAssistant)


# ============== ROUTES ==============

def create_cockpit_v2_routes(db):
    """Create cockpit assistant V2 API routes"""
    from auth_enhanced import decode_token
    
    async def get_current_user_with_membership(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Get current user with workspace membership"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user_id = payload.get("sub")
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace assigned")
        
        membership = await db.workspace_memberships.find_one({
            "user_id": user_id,
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        }, {"_id": 0})
        
        if not membership:
            raise HTTPException(status_code=403, detail="No active membership")
        
        return {"user": user, "membership": membership}
    
    @cockpit_v2_router.get("/assistant", response_model=CockpitAssistantResponse)
    async def get_cockpit_assistant(auth_data: dict = Depends(get_current_user_with_membership)):
        """Get complete cockpit assistant data for current user"""
        user = auth_data["user"]
        membership = auth_data["membership"]
        
        workspace_id = user.get("tenant_id")
        user_id = user.get("id")
        user_name = user.get("name", user.get("email", ""))
        role = membership.get("role", user.get("system_role", "PARTNER_VIEW"))
        department = membership.get("department")
        
        # Get the right assistant
        AssistantClass = get_assistant_for_role(role)
        assistant = AssistantClass(db, workspace_id, user_id, user_name, role, department)
        
        # Generate response
        response = await assistant.generate()
        
        # Audit log
        await db.audit_logs.insert_one({
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "user_id": user_id,
            "action": AuditAction.COCKPIT_OPENED.value,
            "resource_type": "cockpit_assistant_v2",
            "resource_id": role,
            "details": {
                "role": role,
                "missions_count": len(response.missions),
                "risks_count": len(response.risks)
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return response
    
    # === HANDOFF ENDPOINTS ===
    
    class CreateHandoffRequest(BaseModel):
        to_department: str
        entity_type: str
        entity_id: str
        entity_title: str
        message: str
    
    @cockpit_v2_router.post("/handoffs")
    async def create_handoff(
        request: CreateHandoffRequest,
        auth_data: dict = Depends(get_current_user_with_membership)
    ):
        """Create a handoff to another department"""
        user = auth_data["user"]
        membership = auth_data["membership"]
        
        handoff = {
            "id": str(uuid.uuid4()),
            "workspace_id": user.get("tenant_id"),
            "from_department": membership.get("department", "Unknown"),
            "to_department": request.to_department,
            "from_user_id": user.get("id"),
            "from_user_name": user.get("name", user.get("email", "")),
            "entity_type": request.entity_type,
            "entity_id": request.entity_id,
            "entity_title": request.entity_title,
            "message": request.message,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "accepted_at": None
        }
        
        await db.handoffs.insert_one(handoff)
        
        # Audit
        await db.audit_logs.insert_one({
            "id": str(uuid.uuid4()),
            "workspace_id": user.get("tenant_id"),
            "user_id": user.get("id"),
            "action": AuditAction.HANDOFF_CREATED.value,
            "resource_type": "handoff",
            "resource_id": handoff["id"],
            "details": {"to_department": request.to_department},
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return {"success": True, "handoff_id": handoff["id"]}
    
    @cockpit_v2_router.post("/handoffs/{handoff_id}/accept")
    async def accept_handoff(
        handoff_id: str,
        auth_data: dict = Depends(get_current_user_with_membership)
    ):
        """Accept a handoff"""
        user = auth_data["user"]
        
        result = await db.handoffs.update_one(
            {"id": handoff_id, "workspace_id": user.get("tenant_id"), "status": "pending"},
            {"$set": {"status": "accepted", "accepted_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Handoff not found or already processed")
        
        return {"success": True}
    
    # === DAILY CLOSURE ===
    
    @cockpit_v2_router.get("/daily-closure", response_model=DailyClosureResponse)
    async def get_daily_closure(
        date: Optional[str] = None,
        auth_data: dict = Depends(get_current_user_with_membership)
    ):
        """Get daily closure summary"""
        user = auth_data["user"]
        workspace_id = user.get("tenant_id")
        
        # Default to today
        if not date:
            target_date = datetime.now(timezone.utc).date()
        else:
            target_date = datetime.fromisoformat(date).date()
        
        start = datetime.combine(target_date, datetime.min.time()).replace(tzinfo=timezone.utc)
        end = datetime.combine(target_date, datetime.max.time()).replace(tzinfo=timezone.utc)
        
        # Fetch audit logs for the day
        logs = await db.audit_logs.find({
            "workspace_id": workspace_id,
            "timestamp": {"$gte": start.isoformat(), "$lte": end.isoformat()}
        }, {"_id": 0}).sort("timestamp", -1).to_list(100)
        
        # Count by action type
        action_counts = {}
        for log in logs:
            action = log.get("action", "UNKNOWN")
            action_counts[action] = action_counts.get(action, 0) + 1
        
        # Get unique users who worked today
        active_users = set()
        for log in logs:
            if log.get("user_id"):
                active_users.add(log["user_id"])
        
        # Tasks completed today
        tasks_completed = await db.pms_tasks.count_documents({
            "workspace_id": workspace_id,
            "completed_at": {"$gte": start.isoformat(), "$lte": end.isoformat()}
        })
        
        # Releases sent today
        releases_sent = await db.releases.count_documents({
            "tenant_id": workspace_id,
            "sent_at": {"$gte": start.isoformat(), "$lte": end.isoformat()}
        })
        
        summary = {
            "total_actions": len(logs),
            "unique_users_active": len(active_users),
            "action_breakdown": action_counts,
            "tasks_completed": tasks_completed,
            "releases_sent": releases_sent
        }
        
        # Department summaries (simplified)
        dept_summaries = {}
        
        return DailyClosureResponse(
            workspace_id=workspace_id,
            date=target_date.isoformat(),
            summary=summary,
            activity_log=logs[:50],  # Last 50 activities
            department_summaries=dept_summaries,
            next_day_priorities=[]  # Could be computed from overdue tasks
        )
    
    return cockpit_v2_router
