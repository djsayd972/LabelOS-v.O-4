# LabelOS - Cockpit Assistants Module
# Deterministic, actionable, auditable insights for each department
# NO AI/LLM - Messages computed from real data and rules

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from enum import Enum
import uuid

cockpit_assistant_router = APIRouter(prefix="/api/cockpits", tags=["cockpit-assistants"])
security = HTTPBearer(auto_error=False)


# ============== ENUMS ==============

class MessageSeverity(str, Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AuditAction(str, Enum):
    ASSISTANT_TODAY_VIEWED = "ASSISTANT_TODAY_VIEWED"


# ============== MODELS ==============

class CTAButton(BaseModel):
    label: str
    href: str


class AssistantMessage(BaseModel):
    id: str
    severity: MessageSeverity
    text: str
    cta: Optional[CTAButton] = None


class AssistantTodayResponse(BaseModel):
    workspace_id: str
    workspace_name: str
    role: str
    department: Optional[str]
    generated_at: str
    messages: List[AssistantMessage]
    counters: Dict[str, int]


# ============== ROLE MESSAGE GENERATORS ==============

class AssistantMessageGenerator:
    """Generates deterministic messages based on workspace data and user role"""
    
    def __init__(self, db, workspace_id: str, user_id: str, role: str):
        self.db = db
        self.workspace_id = workspace_id
        self.user_id = user_id
        self.role = role
        self.now = datetime.now(timezone.utc)
        self.messages: List[AssistantMessage] = []
        self.counters: Dict[str, int] = {}
    
    async def generate(self) -> tuple[List[AssistantMessage], Dict[str, int]]:
        """Generate messages based on role"""
        role_generators = {
            "SYSTEM_ADMIN": self._generate_system_admin,
            "LABEL_ADMIN": self._generate_label_admin,
            "OPS_MANAGER": self._generate_ops_manager,
            "CREATIVE_USER": self._generate_creative_user,
            "ARTIST_USER": self._generate_artist_user,
            "FINANCE_RESTRICT": self._generate_finance,
            "PARTNER_VIEW": self._generate_partner,
        }
        
        generator = role_generators.get(self.role, self._generate_default)
        await generator()
        
        return self.messages, self.counters
    
    # ============== SYSTEM_ADMIN ==============
    async def _generate_system_admin(self):
        """Generate messages for System Admin cockpit"""
        
        # Pending membership approvals
        pending_memberships = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "PENDING"
        })
        self.counters["pending_approvals"] = pending_memberships
        
        if pending_memberships > 0:
            self.messages.append(AssistantMessage(
                id="PENDING_APPROVALS",
                severity=MessageSeverity.WARNING,
                text=f"{pending_memberships} demande(s) d'accès en attente d'approbation.",
                cta=CTAButton(label="Voir les demandes", href="/admin/requests")
            ))
        
        # Pending access requests (from access_requests collection)
        pending_requests = await self.db.access_requests.count_documents({
            "workspace_id": self.workspace_id,
            "status": "pending"
        })
        self.counters["pending_requests"] = pending_requests
        
        if pending_requests > 0:
            self.messages.append(AssistantMessage(
                id="PENDING_ACCESS_REQUESTS",
                severity=MessageSeverity.WARNING,
                text=f"{pending_requests} nouvelle(s) demande(s) de rejoindre le workspace.",
                cta=CTAButton(label="Gérer les demandes", href="/admin/requests")
            ))
        
        # Suspended users
        suspended_members = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "SUSPENDED"
        })
        self.counters["suspended_users"] = suspended_members
        
        if suspended_members > 0:
            self.messages.append(AssistantMessage(
                id="SUSPENDED_USERS",
                severity=MessageSeverity.INFO,
                text=f"{suspended_members} utilisateur(s) suspendu(s).",
                cta=CTAButton(label="Voir les membres", href="/team-matrix")
            ))
        
        # Total active members
        active_members = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "ACTIVE"
        })
        self.counters["active_members"] = active_members
        
        # Active sessions (security metric)
        active_sessions = await self.db.sessions.count_documents({
            "tenant_id": self.workspace_id,
            "revoked": False
        })
        self.counters["active_sessions"] = active_sessions
        
        # Abnormal session count warning (more than 10x members)
        if active_sessions > active_members * 10 and active_members > 0:
            self.messages.append(AssistantMessage(
                id="SESSION_ANOMALY",
                severity=MessageSeverity.WARNING,
                text=f"Nombre de sessions élevé ({active_sessions}). Vérifiez les accès.",
                cta=CTAButton(label="Audit sécurité", href="/settings?tab=security")
            ))
        
        # Recent password resets (last 24h)
        yesterday = (self.now - timedelta(hours=24)).isoformat()
        recent_resets = await self.db.password_resets.count_documents({
            "created_at": {"$gte": yesterday}
        })
        self.counters["recent_password_resets"] = recent_resets
        
        if recent_resets > 3:
            self.messages.append(AssistantMessage(
                id="PASSWORD_RESETS",
                severity=MessageSeverity.INFO,
                text=f"{recent_resets} réinitialisations de mot de passe en 24h.",
                cta=CTAButton(label="Voir les logs", href="/settings?tab=security")
            ))
        
        # Critical tasks across workspace
        await self._add_critical_tasks_message()
        
        # Add welcome message if no issues
        if len(self.messages) == 0:
            self.messages.append(AssistantMessage(
                id="ALL_CLEAR",
                severity=MessageSeverity.INFO,
                text="Aucune action urgente. Le workspace fonctionne normalement.",
                cta=None
            ))
    
    # ============== LABEL_ADMIN ==============
    async def _generate_label_admin(self):
        """Generate messages for Label Admin cockpit"""
        
        # Releases needing QC
        releases_draft = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": {"$in": ["DRAFT", "QC_FAIL"]}
        })
        self.counters["releases_pending_qc"] = releases_draft
        
        if releases_draft > 0:
            self.messages.append(AssistantMessage(
                id="RELEASES_NEED_QC",
                severity=MessageSeverity.WARNING,
                text=f"{releases_draft} release(s) en attente de validation QC.",
                cta=CTAButton(label="DSP Ops", href="/dsp-ops")
            ))
        
        # Releases READY but not SENT
        releases_ready = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": "READY"
        })
        self.counters["releases_ready"] = releases_ready
        
        if releases_ready > 0:
            self.messages.append(AssistantMessage(
                id="RELEASES_READY_TO_SEND",
                severity=MessageSeverity.INFO,
                text=f"{releases_ready} release(s) prête(s) à envoyer aux distributeurs.",
                cta=CTAButton(label="Envoyer", href="/dsp-ops?status=READY")
            ))
        
        # Pending approvals
        pending = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "PENDING"
        })
        self.counters["pending_approvals"] = pending
        
        if pending > 0:
            self.messages.append(AssistantMessage(
                id="PENDING_APPROVALS",
                severity=MessageSeverity.WARNING,
                text=f"{pending} demande(s) d'accès en attente.",
                cta=CTAButton(label="Approuver", href="/admin/requests")
            ))
        
        # Critical tasks
        await self._add_critical_tasks_message()
        
        # Upcoming releases (next 7 days)
        next_week = (self.now + timedelta(days=7)).isoformat()
        upcoming_releases = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "release_date": {"$gte": self.now.isoformat(), "$lte": next_week},
            "status": {"$nin": ["RELEASED", "CANCELLED"]}
        })
        self.counters["upcoming_releases"] = upcoming_releases
        
        if upcoming_releases > 0:
            self.messages.append(AssistantMessage(
                id="UPCOMING_RELEASES",
                severity=MessageSeverity.INFO,
                text=f"{upcoming_releases} release(s) prévue(s) dans les 7 prochains jours.",
                cta=CTAButton(label="Voir le calendrier", href="/pms?tab=planning")
            ))
        
        if len(self.messages) == 0:
            self.messages.append(AssistantMessage(
                id="ALL_CLEAR",
                severity=MessageSeverity.INFO,
                text="Pipeline de releases sous contrôle. Aucune action urgente.",
                cta=None
            ))
    
    # ============== OPS_MANAGER ==============
    async def _generate_ops_manager(self):
        """Generate messages for Ops Manager cockpit"""
        
        # Critical tasks (overdue + next 72h)
        await self._add_critical_tasks_message(hours_ahead=72)
        
        # Tasks assigned to me
        my_tasks = await self.db.tasks.count_documents({
            "tenant_id": self.workspace_id,
            "assigned_to": self.user_id,
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        })
        
        # Also check pms_tasks
        my_pms_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "status": {"$nin": ["done", "COMPLETED", "CANCELLED"]}
        })
        
        total_my_tasks = my_tasks + my_pms_tasks
        self.counters["my_tasks"] = total_my_tasks
        
        if total_my_tasks > 0:
            self.messages.append(AssistantMessage(
                id="MY_TASKS",
                severity=MessageSeverity.INFO,
                text=f"{total_my_tasks} tâche(s) assignée(s) à traiter.",
                cta=CTAButton(label="Mes tâches", href="/pms?tab=tasks&filter=mine")
            ))
        
        # Planning events today
        today_start = self.now.replace(hour=0, minute=0, second=0).isoformat()
        today_end = self.now.replace(hour=23, minute=59, second=59).isoformat()
        
        today_events = await self.db.pms_planning.count_documents({
            "workspace_id": self.workspace_id,
            "start_date": {"$lte": today_end},
            "end_date": {"$gte": today_start}
        })
        self.counters["today_events"] = today_events
        
        if today_events > 0:
            self.messages.append(AssistantMessage(
                id="TODAY_EVENTS",
                severity=MessageSeverity.INFO,
                text=f"{today_events} événement(s) au planning aujourd'hui.",
                cta=CTAButton(label="Planning", href="/pms?tab=planning")
            ))
        
        # Releases READY to send
        releases_ready = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": "READY"
        })
        self.counters["releases_ready"] = releases_ready
        
        if releases_ready > 0:
            self.messages.append(AssistantMessage(
                id="RELEASES_READY",
                severity=MessageSeverity.INFO,
                text=f"{releases_ready} release(s) prête(s) pour distribution.",
                cta=CTAButton(label="DSP Ops", href="/dsp-ops?status=READY")
            ))
        
        if len(self.messages) == 0:
            self.messages.append(AssistantMessage(
                id="ALL_CLEAR",
                severity=MessageSeverity.INFO,
                text="Opérations sous contrôle. Aucune urgence.",
                cta=None
            ))
    
    # ============== CREATIVE_USER ==============
    async def _generate_creative_user(self):
        """Generate messages for Creative User cockpit"""
        
        # Tasks assigned to me
        my_tasks = await self._count_my_tasks()
        self.counters["my_tasks"] = my_tasks
        
        # Tasks due within 7 days
        next_week = (self.now + timedelta(days=7)).isoformat()
        due_soon_tasks = await self.db.tasks.count_documents({
            "tenant_id": self.workspace_id,
            "assigned_to": self.user_id,
            "due_date": {"$lte": next_week},
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        })
        
        due_soon_pms = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "deadline": {"$lte": next_week},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        
        due_soon = due_soon_tasks + due_soon_pms
        self.counters["tasks_due_soon"] = due_soon
        
        if due_soon > 0:
            self.messages.append(AssistantMessage(
                id="TASKS_DUE_SOON",
                severity=MessageSeverity.WARNING if due_soon > 3 else MessageSeverity.INFO,
                text=f"{due_soon} tâche(s) à livrer cette semaine.",
                cta=CTAButton(label="Mes tâches", href="/pms?tab=tasks&filter=mine")
            ))
        
        # Overdue tasks
        overdue = await self._count_overdue_tasks_for_user()
        self.counters["overdue_tasks"] = overdue
        
        if overdue > 0:
            self.messages.append(AssistantMessage(
                id="OVERDUE_TASKS",
                severity=MessageSeverity.CRITICAL,
                text=f"{overdue} tâche(s) en retard. Action requise.",
                cta=CTAButton(label="Voir les retards", href="/pms?tab=tasks&filter=overdue")
            ))
        
        # Documents count
        docs_count = await self.db.legal_vault_documents.count_documents({
            "workspace_id": self.workspace_id,
            "access_level": {"$in": ["all", "team", "creative"]}
        })
        self.counters["accessible_documents"] = docs_count
        
        self.messages.append(AssistantMessage(
            id="DOCUMENTS_ACCESS",
            severity=MessageSeverity.INFO,
            text=f"{docs_count} document(s) accessibles dans le Legal Vault.",
            cta=CTAButton(label="Documents", href="/legal-vault")
        ))
        
        if len(self.messages) == 0 or (len(self.messages) == 1 and self.messages[0].id == "DOCUMENTS_ACCESS"):
            self.messages.insert(0, AssistantMessage(
                id="ALL_CLEAR",
                severity=MessageSeverity.INFO,
                text="Pas de deadline urgente. Bon travail !",
                cta=None
            ))
    
    # ============== ARTIST_USER ==============
    async def _generate_artist_user(self):
        """Generate messages for Artist User cockpit"""
        
        # Find artist record linked to user
        artist = await self.db.artists.find_one({
            "tenant_id": self.workspace_id,
            "user_id": self.user_id
        })
        
        artist_id = artist["id"] if artist else None
        
        # My releases
        if artist_id:
            my_releases = await self.db.releases.find({
                "tenant_id": self.workspace_id,
                "artist_id": artist_id
            }, {"_id": 0, "id": 1, "title": 1, "release_date": 1, "status": 1}).to_list(10)
            
            self.counters["my_releases"] = len(my_releases)
            
            # Next release
            upcoming = [r for r in my_releases if r.get("release_date") and r["release_date"] >= self.now.isoformat()]
            upcoming.sort(key=lambda x: x.get("release_date", ""))
            
            if upcoming:
                next_release = upcoming[0]
                release_date = datetime.fromisoformat(next_release["release_date"].replace("Z", "+00:00"))
                days_until = (release_date - self.now).days
                
                severity = MessageSeverity.CRITICAL if days_until <= 3 else MessageSeverity.WARNING if days_until <= 7 else MessageSeverity.INFO
                
                self.messages.append(AssistantMessage(
                    id="NEXT_RELEASE",
                    severity=severity,
                    text=f"Ta release \"{next_release['title']}\" sort dans {days_until} jour(s).",
                    cta=CTAButton(label="Voir ma release", href=f"/dsp-ops?release={next_release['id']}")
                ))
            
            # QC status for my releases
            qc_failures = await self.db.metadata_qc.count_documents({
                "workspace_id": self.workspace_id,
                "entity_type": "release",
                "entity_id": {"$in": [r["id"] for r in my_releases]},
                "passed": False
            })
            self.counters["qc_failures"] = qc_failures
            
            if qc_failures > 0:
                self.messages.append(AssistantMessage(
                    id="QC_ISSUES",
                    severity=MessageSeverity.WARNING,
                    text=f"{qc_failures} release(s) avec problèmes QC à corriger.",
                    cta=CTAButton(label="Voir les détails", href="/dsp-ops")
                ))
        else:
            self.counters["my_releases"] = 0
            self.messages.append(AssistantMessage(
                id="NO_ARTIST_PROFILE",
                severity=MessageSeverity.INFO,
                text="Profil artiste non lié. Contacte l'admin pour associer ton compte.",
                cta=None
            ))
        
        # My tasks
        my_tasks = await self._count_my_tasks()
        self.counters["my_tasks"] = my_tasks
        
        if my_tasks > 0:
            self.messages.append(AssistantMessage(
                id="MY_TASKS",
                severity=MessageSeverity.INFO,
                text=f"{my_tasks} tâche(s) assignée(s).",
                cta=CTAButton(label="Mes tâches", href="/pms?tab=tasks&filter=mine")
            ))
        
        if len(self.messages) == 0:
            self.messages.append(AssistantMessage(
                id="ALL_CLEAR",
                severity=MessageSeverity.INFO,
                text="Aucune action requise pour le moment.",
                cta=None
            ))
    
    # ============== FINANCE_RESTRICT ==============
    async def _generate_finance(self):
        """Generate messages for Finance cockpit"""
        
        # Tasks assigned to finance user
        my_tasks = await self._count_my_tasks()
        self.counters["my_tasks"] = my_tasks
        
        if my_tasks > 0:
            self.messages.append(AssistantMessage(
                id="MY_TASKS",
                severity=MessageSeverity.INFO,
                text=f"{my_tasks} tâche(s) à traiter.",
                cta=CTAButton(label="Mes tâches", href="/pms?tab=tasks&filter=mine")
            ))
        
        # Finance-tagged tasks (if tag exists)
        finance_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "tags": {"$in": ["finance", "Finance", "FINANCE", "budget", "Budget"]},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        self.counters["finance_tasks"] = finance_tasks
        
        if finance_tasks > 0:
            self.messages.append(AssistantMessage(
                id="FINANCE_TASKS",
                severity=MessageSeverity.WARNING,
                text=f"{finance_tasks} tâche(s) liées aux finances en cours.",
                cta=CTAButton(label="Voir les tâches", href="/pms?tab=tasks")
            ))
        
        # Legal vault documents accessible
        docs_count = await self.db.legal_vault_documents.count_documents({
            "workspace_id": self.workspace_id,
            "access_level": {"$in": ["all", "finance", "admin_only"]}
        })
        self.counters["legal_documents"] = docs_count
        
        self.messages.append(AssistantMessage(
            id="LEGAL_DOCUMENTS",
            severity=MessageSeverity.INFO,
            text=f"{docs_count} document(s) dans le Legal Vault.",
            cta=CTAButton(label="Legal Vault", href="/legal-vault")
        ))
        
        if len(self.messages) == 1:
            self.messages.insert(0, AssistantMessage(
                id="ALL_CLEAR",
                severity=MessageSeverity.INFO,
                text="Aucune action urgente côté finance.",
                cta=None
            ))
    
    # ============== PARTNER_VIEW ==============
    async def _generate_partner(self):
        """Generate messages for Partner cockpit (read-only)"""
        
        # Documents shared (visible to partner)
        docs_count = await self.db.legal_vault_documents.count_documents({
            "workspace_id": self.workspace_id,
            "access_level": {"$in": ["all", "partner", "external"]}
        })
        self.counters["shared_documents"] = docs_count
        
        if docs_count > 0:
            self.messages.append(AssistantMessage(
                id="SHARED_DOCUMENTS",
                severity=MessageSeverity.INFO,
                text=f"{docs_count} document(s) partagé(s) avec vous.",
                cta=CTAButton(label="Voir les documents", href="/legal-vault")
            ))
        
        # Projects visible (if any shared)
        projects_count = await self.db.projects.count_documents({
            "tenant_id": self.workspace_id
        })
        self.counters["visible_projects"] = projects_count
        
        if projects_count > 0:
            self.messages.append(AssistantMessage(
                id="VISIBLE_PROJECTS",
                severity=MessageSeverity.INFO,
                text=f"{projects_count} projet(s) accessible(s).",
                cta=CTAButton(label="Projets", href="/projects")
            ))
        
        if len(self.messages) == 0:
            self.messages.append(AssistantMessage(
                id="NO_CONTENT",
                severity=MessageSeverity.INFO,
                text="Aucun contenu partagé pour le moment.",
                cta=None
            ))
    
    # ============== DEFAULT ==============
    async def _generate_default(self):
        """Fallback for unknown roles"""
        self.messages.append(AssistantMessage(
            id="WELCOME",
            severity=MessageSeverity.INFO,
            text="Bienvenue sur LabelOS.",
            cta=CTAButton(label="Dashboard", href="/")
        ))
    
    # ============== HELPER METHODS ==============
    async def _add_critical_tasks_message(self, hours_ahead: int = 48):
        """Add message about critical/overdue tasks"""
        # Overdue tasks
        overdue_count = await self.db.tasks.count_documents({
            "tenant_id": self.workspace_id,
            "due_date": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        })
        
        overdue_pms = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "deadline": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        
        total_overdue = overdue_count + overdue_pms
        self.counters["overdue_tasks"] = total_overdue
        
        if total_overdue > 0:
            self.messages.append(AssistantMessage(
                id="TASKS_OVERDUE",
                severity=MessageSeverity.CRITICAL,
                text=f"{total_overdue} tâche(s) en retard. Action immédiate requise.",
                cta=CTAButton(label="Voir les retards", href="/pms?tab=tasks&filter=overdue")
            ))
        
        # Tasks due soon
        deadline = (self.now + timedelta(hours=hours_ahead)).isoformat()
        
        due_soon_count = await self.db.tasks.count_documents({
            "tenant_id": self.workspace_id,
            "due_date": {"$gte": self.now.isoformat(), "$lte": deadline},
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        })
        
        due_soon_pms = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "deadline": {"$gte": self.now.isoformat(), "$lte": deadline},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        
        total_due_soon = due_soon_count + due_soon_pms
        self.counters["tasks_due_soon"] = total_due_soon
        
        if total_due_soon > 0:
            hours_text = f"{hours_ahead}h" if hours_ahead < 72 else f"{hours_ahead // 24} jours"
            self.messages.append(AssistantMessage(
                id="TASKS_DUE_SOON",
                severity=MessageSeverity.WARNING,
                text=f"{total_due_soon} tâche(s) à traiter dans les {hours_text}.",
                cta=CTAButton(label="Voir les tâches", href="/pms?tab=tasks")
            ))
    
    async def _count_my_tasks(self) -> int:
        """Count tasks assigned to current user"""
        count1 = await self.db.tasks.count_documents({
            "tenant_id": self.workspace_id,
            "assigned_to": self.user_id,
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        })
        
        count2 = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        
        return count1 + count2
    
    async def _count_overdue_tasks_for_user(self) -> int:
        """Count overdue tasks for current user"""
        count1 = await self.db.tasks.count_documents({
            "tenant_id": self.workspace_id,
            "assigned_to": self.user_id,
            "due_date": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["COMPLETED", "CANCELLED"]}
        })
        
        count2 = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "assigned_to": self.user_id,
            "deadline": {"$lt": self.now.isoformat()},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        
        return count1 + count2


# ============== ROUTES FACTORY ==============

def create_cockpit_assistant_routes(db):
    """Create cockpit assistant API routes with tenant isolation and RBAC"""
    from auth_enhanced import decode_token
    
    async def get_current_user_with_membership(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Get current user with active workspace membership"""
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
        
        # Get active membership for role
        membership = await db.workspace_memberships.find_one({
            "user_id": user_id,
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        }, {"_id": 0})
        
        if not membership:
            raise HTTPException(status_code=403, detail="No active workspace membership")
        
        # Get workspace info
        workspace = await db.tenants.find_one({"id": workspace_id}, {"_id": 0})
        
        return {
            "user": user,
            "membership": membership,
            "workspace": workspace
        }
    
    @cockpit_assistant_router.get("/assistant/today", response_model=AssistantTodayResponse)
    async def get_assistant_today(
        auth_data: dict = Depends(get_current_user_with_membership)
    ):
        """
        Get today's assistant messages for the current user's cockpit.
        Deterministic, computed from real workspace data.
        """
        user = auth_data["user"]
        membership = auth_data["membership"]
        workspace = auth_data["workspace"]
        
        workspace_id = workspace["id"]
        user_id = user["id"]
        role = membership.get("role", user.get("system_role", "PARTNER_VIEW"))
        
        # Generate messages
        generator = AssistantMessageGenerator(db, workspace_id, user_id, role)
        messages, counters = await generator.generate()
        
        # Audit log
        now = datetime.now(timezone.utc).isoformat()
        await db.audit_logs.insert_one({
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "user_id": user_id,
            "action": AuditAction.ASSISTANT_TODAY_VIEWED.value,
            "resource_type": "cockpit_assistant",
            "resource_id": role,
            "details": {
                "role": role,
                "counters_snapshot": counters,
                "message_count": len(messages)
            },
            "timestamp": now
        })
        
        return AssistantTodayResponse(
            workspace_id=workspace_id,
            workspace_name=workspace.get("name", "Unknown"),
            role=role,
            department=membership.get("department"),
            generated_at=now,
            messages=messages,
            counters=counters
        )
    
    return cockpit_assistant_router
