from fastapi import FastAPI, APIRouter, HTTPException, Query, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection with graceful error handling
mongo_url = os.environ.get('MONGO_URL')
db_name = os.environ.get('DB_NAME', 'labelos')

if not mongo_url:
    logging.warning("⚠️ MONGO_URL not set - running in limited mode")
    mongo_url = "mongodb://localhost:27017"
    
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]

# Create the main app
app = FastAPI(
    title="LabelOS API", 
    version="2.0.0",
    description="Enterprise Music Label Management Platform"
)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Security
security = HTTPBearer(auto_error=False)

# ============== ENTERPRISE CORE (Phase 1) ==============
from core import (
    TenantMiddleware,
    TenantContext,
    get_tenant_context,
    require_tenant,
    get_tenant_query,
    EventBus,
    EventType,
    create_event_bus,
    RBACEngine,
    create_rbac_engine,
    ImmutableAuditService,
    create_audit_service,
    AuditCategory,
    # Phase 2: Enterprise Hardening
    create_rate_limiter,
    RateLimitMiddleware,
    setup_api_versioning,
    create_ledger_routes,
    create_crypto_ledger
)

# Initialize Enterprise Core Services
event_bus = create_event_bus(db)
rbac_engine = create_rbac_engine(db)
audit_service = create_audit_service(db)

# Initialize Rate Limiter
rate_limiter = create_rate_limiter(db)

# Initialize Crypto Ledger
crypto_ledger = create_crypto_ledger(db)

# Import OpenAPI documentation
from core import setup_partner_documentation

# Add Tenant Isolation Middleware
app.add_middleware(TenantMiddleware)

# ============== PHASE 7: SUBSCRIPTION STATE MACHINE ==============
from subscription_state import (
    create_subscription_routes,
    SubscriptionStateMachine,
    SubscriptionEnforcerMiddleware,
    BillingLockService,
    DemoIsolationService,
    WorkspaceState
)

# Initialize Phase 7 services
subscription_router, subscription_state_machine, billing_lock_service, demo_isolation_service = create_subscription_routes(db)

# Add Subscription Enforcer Middleware (AFTER TenantMiddleware)
app.add_middleware(SubscriptionEnforcerMiddleware, db=db)

# ============== SECURITY MODULE (Phase A - Legacy) ==============
from security import (
    create_security_routes, limiter, RATE_LIMITS,
    AuditLogger, AuditAction, RBACChecker, Permission, Scope,
    SecureFileHandler
)

# Initialize security components (legacy, to be migrated)
security_router, audit_logger, rbac_checker, file_handler = create_security_routes(db)

# Add rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ============== SAAS MODULES (Additive) ==============
from auth_enhanced import create_enhanced_auth_routes, get_tenant_filter, decode_token
from billing_system import create_billing_routes
from admin_panel import create_admin_routes
from settings_api import create_settings_routes
from tenant import TenantService, check_tenant_limit
from workspace import create_workspace_routes
from invitations import create_invite_routes
from legal_vault import create_legal_vault_routes
from gdpr import create_gdpr_routes
from dsp_ops import create_dsp_ops_routes
from pms_core import create_pms_routes
from org_import import create_org_import_routes
from security_enterprise import create_security_v2_routes
from workspace_membership import create_membership_routes
from workspace_mode import create_workspace_mode_routes, WorkspaceModeResolver
from enterprise_access import create_enterprise_access_routes
from demo_data.generator import create_demo_routes
from communication import create_communication_routes
from workflow_engine import create_workflow_routes
from press_relations import create_press_routes
from cockpit_assistants import create_cockpit_assistant_routes
from cockpit_assistants_v2 import create_cockpit_v2_routes
from ai_chat import create_ai_chat_routes
from entry_system import create_entry_routes
from demo_system import create_demo_routes as create_demo_system_routes
from finance_engine import create_finance_routes
from communication_core import create_communication_core_routes

# Phase 11: AI Systems Suite
from ai_orchestrator import create_ai_orchestrator_routes
from kpi_engine import create_kpi_routes
from report_scheduler import create_report_routes
from department_prompts import create_department_prompt_routes

# Phase 12: AI Operating System - Strategic Layer
from executive_intelligence import create_executive_routes
from risk_engine import create_risk_routes
from simulation_engine import create_simulation_routes

# Phase 8: Enterprise Billing Service
from billing_service import create_billing_routes_v2, BillingService

# Phase 9: Onboarding System
from onboarding_system import create_onboarding_routes

# Phase 10: Production Readiness
from production_readiness import (
    create_production_routes,
    ErrorBoundaryMiddleware,
    prod_logger
)

# Initialize SaaS routes with db
auth_router = create_enhanced_auth_routes(db)
billing_router, webhook_router = create_billing_routes(db)
admin_router = create_admin_routes(db)
settings_router = create_settings_routes(db)
workspace_router = create_workspace_routes(db)
invite_router = create_invite_routes(db)

# Initialize Phase 8 Enterprise Billing
billing_router_v2, billing_admin_router, billing_webhook_router, billing_service, webhook_handler = create_billing_routes_v2(db)

# Initialize Phase 9 Onboarding
onboarding_router, onboarding_service = create_onboarding_routes(db)

# Initialize Phase 10 Production Readiness
production_router, health_service, crash_recovery, task_runner = create_production_routes(db)

# Field Testing: Telemetry
from telemetry import create_telemetry_routes, TelemetryService
telemetry_router, telemetry_service = create_telemetry_routes(db)

# LCX: Certified Export System
from certified_export import create_export_routes
export_router, export_service = create_export_routes(db)

# Initialize Enterprise Finance Engine (Phase 5)
finance_engine_router = create_finance_routes(db, event_bus, audit_service)

# Initialize Phase 11: AI Systems Suite
ai_orchestrator_router, ai_orchestrator = create_ai_orchestrator_routes(db)
kpi_router, kpi_engine = create_kpi_routes(db)
report_router, report_scheduler = create_report_routes(db)
department_prompts_router, department_prompts = create_department_prompt_routes(db)

# Initialize Phase 12: AI Operating System - Strategic Layer
executive_router, executive_intelligence = create_executive_routes(db)
risk_router, risk_engine = create_risk_routes(db)
simulation_router, simulation_engine = create_simulation_routes(db)

# Initialize Phase B routes (Legal Vault + GDPR)
legal_vault_router = create_legal_vault_routes(db, audit_logger, rbac_checker, file_handler)
gdpr_router = create_gdpr_routes(db, audit_logger)

# Initialize Phase C routes (DSP Ops)
dsp_ops_router = create_dsp_ops_routes(db, audit_logger, rbac_checker, file_handler)

# Initialize Phase PMS routes (Task System, Alerts, Planning, Dashboard)
pms_router = create_pms_routes(db, audit_logger, rbac_checker)

# Initialize Org Import routes (Team Matrix, Import)
org_import_router = create_org_import_routes(db, audit_logger)

# Initialize Enterprise Security V2 routes (Hardening)
security_v2_router, admin_v2_router, security_v2_services = create_security_v2_routes(db)

# Initialize Workspace Membership routes
membership_router, admin_membership_router = create_membership_routes(db)

# Initialize Workspace Mode routes (Dual mode: internal/commercial)
workspace_mode_router, workspace_mode_resolver = create_workspace_mode_routes(db)

# Initialize Enterprise Access routes (strict enterprise membership)
enterprise_access_router = create_enterprise_access_routes(db)

# Demo router initialized later after auth helpers are defined

# ============== AUTH HELPER ==============
async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from token, returns None if not authenticated"""
    if not credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            return None
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        return user
    except:
        return None

async def get_current_user_required(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current user from token, raises 401 if not authenticated"""
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except HTTPException:
        raise
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

# Initialize Demo Data routes (now that auth helpers are defined)
demo_router = create_demo_routes(db, get_current_user_required)

# Initialize Communication routes (comments, activity, notifications)
communication_router = create_communication_routes(db, get_current_user_required)

# Initialize Workflow Engine routes (automation, triggers, analytics)
workflow_router = create_workflow_routes(db, get_current_user_required)

# Initialize Cockpit Assistant routes (department assistants)
cockpit_assistant_router = create_cockpit_assistant_routes(db)

# Initialize Cockpit Assistant V2 routes (enhanced assistants with missions, risks, handoffs)
cockpit_v2_router = create_cockpit_v2_routes(db)

# Initialize AI Chat routes (conversational assistant powered by Claude)
ai_chat_router = create_ai_chat_routes(db)

# Initialize Entry System routes (P0: /welcome hub, join requests, approvals)
entry_router = create_entry_routes(db)

# Initialize Demo System routes (demo workspaces with pre-filled data)
demo_system_router = create_demo_system_routes(db)

# Initialize Communication Core routes (Phase 6: Notifications, Feed, Mentions, WebSocket)
communication_core_router = create_communication_core_routes(db, event_bus)

# ============== MODELS ==============

class ArtistBase(BaseModel):
    stage_name: str
    legal_name: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    status: str = "active"
    main_genre: Optional[str] = None
    sub_genres: Optional[str] = None
    language: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    spotify_profile_url: Optional[str] = None
    instagram_handle: Optional[str] = None
    notes: Optional[str] = None

class Artist(ArtistBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProjectBase(BaseModel):
    title: str
    type: str = "album"
    status: str = "planning"
    main_artist_id: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    budget_estimated: Optional[float] = None
    budget_spent: Optional[float] = None
    description: Optional[str] = None

class Project(ProjectBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PartnerBase(BaseModel):
    name: str
    type: str = "media"
    status: str = "active"
    email: Optional[str] = None
    phone: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    website: Optional[str] = None
    notes: Optional[str] = None

class Partner(PartnerBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DocumentBase(BaseModel):
    title: str
    project_id: Optional[str] = None
    partner_id: Optional[str] = None
    status: str = "draft"
    file_url: Optional[str] = None
    version: Optional[str] = "1.0"
    description: Optional[str] = None

class Document(DocumentBase):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class DashboardStats(BaseModel):
    total_artists: int
    total_projects: int
    total_partners: int
    total_documents: int
    active_artists: int
    projects_in_progress: int
    recent_activity: List[dict]

# ============== HEALTH & VERSION ==============

@app.get("/")
async def app_root():
    """Root endpoint - API welcome"""
    return {
        "service": "LabelOS API",
        "status": "running",
        "docs": "/docs",
        "health": "/api/health"
    }

@api_router.get("/health")
async def health_check():
    return {"status": "ok", "service": "LabelOS API", "timestamp": datetime.now(timezone.utc).isoformat()}

@api_router.get("/version")
async def get_version():
    return {
        "app": "LabelOS", 
        "version": "2.0.0", 
        "api_version": "v2",
        "enterprise": True,
        "features": ["multi_tenant", "event_driven", "rbac", "audit_compliance"]
    }

@api_router.get("/")
async def root():
    return {"message": "Welcome to LabelOS Enterprise API", "docs": "/docs"}

# ============== ENTERPRISE CORE ROUTES ==============

@api_router.get("/enterprise/rbac/roles")
async def get_rbac_roles(request: Request):
    """Get all available roles and permissions"""
    tenant_ctx = getattr(request.state, 'tenant_context', None)
    tenant_id = tenant_ctx.tenant_id if tenant_ctx and not tenant_ctx.is_pending else None
    return rbac_engine.export_permissions_matrix(tenant_id)

@api_router.get("/enterprise/rbac/check")
async def check_permission(
    request: Request,
    module: str,
    action: str,
    user: dict = Depends(get_current_user_required)
):
    """Check if current user has permission for action on module"""
    role = user.get("system_role") or user.get("role", "PARTNER_VIEW")
    scope = rbac_engine.check_permission(role, module, action, user.get("tenant_id"))
    return {
        "role": role,
        "module": module,
        "action": action,
        "scope": scope.value if hasattr(scope, 'value') else str(scope),
        "allowed": scope != "none"
    }

@api_router.get("/enterprise/services/status")
async def get_enterprise_services_status(
    user: dict = Depends(get_current_user_required)
):
    """Get status of enterprise services (Redis, Storage, etc.)"""
    role = user.get("system_role") or user.get("role")
    if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    status = {
        "redis": {"type": "unknown", "available": False},
        "storage": {"initialized": False, "buckets": []},
        "websocket": {"active": True},
        "database": {"connected": True}
    }
    
    try:
        from services.redis_service import get_redis_stats
        status["redis"] = get_redis_stats()
    except Exception as e:
        status["redis"]["error"] = str(e)
    
    try:
        from services.storage_service import get_storage_status
        status["storage"] = get_storage_status()
    except Exception as e:
        status["storage"]["error"] = str(e)
    
    return status

@api_router.get("/enterprise/audit/logs")
async def get_audit_logs(
    request: Request,
    action: Optional[str] = None,
    category: Optional[str] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = Query(default=50, le=500),
    offset: int = 0,
    user: dict = Depends(get_current_user_required)
):
    """Query immutable audit logs"""
    tenant_ctx = get_tenant_context(request)
    
    # Check permission for audit access
    role = user.get("system_role") or user.get("role")
    if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "FINANCE_ADMIN", "LEGAL_ADMIN"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions for audit access")
    
    return await audit_service.query(
        tenant_id=tenant_ctx.tenant_id,
        action=action,
        category=category,
        resource_type=resource_type,
        resource_id=resource_id,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        offset=offset
    )

@api_router.get("/enterprise/audit/verify")
async def verify_audit_integrity(
    request: Request,
    limit: int = Query(default=1000, le=10000),
    user: dict = Depends(get_current_user_required)
):
    """Verify audit log integrity (chain hash verification)"""
    tenant_ctx = get_tenant_context(request)
    
    role = user.get("system_role") or user.get("role")
    if role not in ["SYSTEM_ADMIN"]:
        raise HTTPException(status_code=403, detail="Only system admins can verify audit integrity")
    
    return await audit_service.verify_integrity(tenant_ctx.tenant_id, limit)

@api_router.get("/enterprise/audit/summary")
async def get_audit_summary(
    request: Request,
    days: int = Query(default=30, le=365),
    user: dict = Depends(get_current_user_required)
):
    """Get audit activity summary"""
    tenant_ctx = get_tenant_context(request)
    return await audit_service.get_activity_summary(tenant_ctx.tenant_id, days)

@api_router.get("/enterprise/events/recent")
async def get_recent_events(
    request: Request,
    event_types: Optional[str] = None,  # comma-separated
    resource_type: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    user: dict = Depends(get_current_user_required)
):
    """Get recent events from event bus"""
    tenant_ctx = get_tenant_context(request)
    
    types_list = event_types.split(",") if event_types else None
    
    return await event_bus.get_events(
        tenant_id=tenant_ctx.tenant_id,
        event_types=types_list,
        resource_type=resource_type,
        limit=limit
    )

@api_router.get("/enterprise/events/metrics")
async def get_event_metrics(
    request: Request,
    user: dict = Depends(get_current_user_required)
):
    """Get event bus metrics"""
    role = user.get("system_role") or user.get("role")
    if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    
    return event_bus.get_metrics().model_dump()

# ============== DASHBOARD ==============

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(user: dict = Depends(get_current_user_required)):
    tenant_filter = get_tenant_filter(user)
    total_artists = await db.artists.count_documents(tenant_filter)
    total_projects = await db.projects.count_documents(tenant_filter)
    total_partners = await db.partners.count_documents(tenant_filter)
    total_documents = await db.documents.count_documents(tenant_filter)
    active_filter = {**tenant_filter, "status": "active"}
    active_artists = await db.artists.count_documents(active_filter)
    progress_filter = {**tenant_filter, "status": {"$in": ["planning", "production", "postprod"]}}
    projects_in_progress = await db.projects.count_documents(progress_filter)
    
    # Get recent activity (last 5 items from each collection)
    recent_artists = await db.artists.find(tenant_filter, {"_id": 0}).sort("created_at", -1).limit(3).to_list(3)
    recent_projects = await db.projects.find(tenant_filter, {"_id": 0}).sort("created_at", -1).limit(3).to_list(3)
    
    recent_activity = []
    for a in recent_artists:
        recent_activity.append({"type": "artist", "name": a.get("stage_name"), "action": "created"})
    for p in recent_projects:
        recent_activity.append({"type": "project", "name": p.get("title"), "action": "created"})
    
    return DashboardStats(
        total_artists=total_artists,
        total_projects=total_projects,
        total_partners=total_partners,
        total_documents=total_documents,
        active_artists=active_artists,
        projects_in_progress=projects_in_progress,
        recent_activity=recent_activity[:5]
    )

# ============== ARTISTS CRUD ==============

@api_router.get("/artists", response_model=List[Artist])
async def get_artists(
    status: Optional[str] = None, 
    limit: int = Query(100, le=1000),
    user: dict = Depends(get_current_user_required)
):
    query = get_tenant_filter(user)
    if status:
        query["status"] = status
    artists = await db.artists.find(query, {"_id": 0}).limit(limit).to_list(limit)
    for a in artists:
        if isinstance(a.get('created_at'), str):
            a['created_at'] = datetime.fromisoformat(a['created_at'])
        if isinstance(a.get('updated_at'), str):
            a['updated_at'] = datetime.fromisoformat(a['updated_at'])
    return artists

@api_router.get("/artists/{artist_id}", response_model=Artist)
async def get_artist(artist_id: str, user: dict = Depends(get_current_user_required)):
    query = get_tenant_filter(user)
    query["id"] = artist_id
    artist = await db.artists.find_one(query, {"_id": 0})
    if not artist:
        raise HTTPException(status_code=404, detail="Artist not found")
    if isinstance(artist.get('created_at'), str):
        artist['created_at'] = datetime.fromisoformat(artist['created_at'])
    if isinstance(artist.get('updated_at'), str):
        artist['updated_at'] = datetime.fromisoformat(artist['updated_at'])
    return artist

@api_router.post("/artists", response_model=Artist)
async def create_artist(input: ArtistBase, user: dict = Depends(get_current_user_required)):
    artist = Artist(**input.model_dump())
    doc = artist.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    doc['tenant_id'] = user.get('tenant_id')
    doc['created_by'] = user.get('id')
    await db.artists.insert_one(doc)
    return artist

@api_router.patch("/artists/{artist_id}", response_model=Artist)
async def update_artist(artist_id: str, input: ArtistBase, user: dict = Depends(get_current_user_required)):
    query = get_tenant_filter(user)
    query["id"] = artist_id
    existing = await db.artists.find_one(query)
    if not existing:
        raise HTTPException(status_code=404, detail="Artist not found")
    update_data = input.model_dump(exclude_unset=True)
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    update_data['updated_by'] = user.get('id')
    await db.artists.update_one(query, {"$set": update_data})
    return await get_artist(artist_id, user)

@api_router.delete("/artists/{artist_id}")
async def delete_artist(artist_id: str, user: dict = Depends(get_current_user_required)):
    query = get_tenant_filter(user)
    query["id"] = artist_id
    result = await db.artists.delete_one(query)
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Artist not found")
    return {"message": "Artist deleted", "id": artist_id}

# ============== PROJECTS CRUD ==============

@api_router.get("/projects", response_model=List[Project])
async def get_projects(
    status: Optional[str] = None, 
    limit: int = Query(100, le=1000),
    user: dict = Depends(get_current_user_required)
):
    query = get_tenant_filter(user)
    if status:
        query["status"] = status
    projects = await db.projects.find(query, {"_id": 0}).limit(limit).to_list(limit)
    for p in projects:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
        if isinstance(p.get('updated_at'), str):
            p['updated_at'] = datetime.fromisoformat(p['updated_at'])
    return projects

@api_router.get("/projects/{project_id}", response_model=Project)
async def get_project(project_id: str, user: dict = Depends(get_current_user_required)):
    query = get_tenant_filter(user)
    query["id"] = project_id
    project = await db.projects.find_one(query, {"_id": 0})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if isinstance(project.get('created_at'), str):
        project['created_at'] = datetime.fromisoformat(project['created_at'])
    if isinstance(project.get('updated_at'), str):
        project['updated_at'] = datetime.fromisoformat(project['updated_at'])
    return project

@api_router.post("/projects", response_model=Project)
async def create_project(input: ProjectBase, user: dict = Depends(get_current_user_required)):
    project = Project(**input.model_dump())
    doc = project.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    doc['tenant_id'] = user.get('tenant_id')
    doc['created_by'] = user.get('id')
    await db.projects.insert_one(doc)
    return project

@api_router.patch("/projects/{project_id}", response_model=Project)
async def update_project(project_id: str, input: ProjectBase, user: dict = Depends(get_current_user_required)):
    query = get_tenant_filter(user)
    query["id"] = project_id
    existing = await db.projects.find_one(query)
    if not existing:
        raise HTTPException(status_code=404, detail="Project not found")
    update_data = input.model_dump(exclude_unset=True)
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    update_data['updated_by'] = user.get('id')
    await db.projects.update_one(query, {"$set": update_data})
    return await get_project(project_id, user)

@api_router.delete("/projects/{project_id}")
async def delete_project(project_id: str, user: dict = Depends(get_current_user_required)):
    query = get_tenant_filter(user)
    query["id"] = project_id
    result = await db.projects.delete_one(query)
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"message": "Project deleted", "id": project_id}

# ============== PARTNERS CRUD ==============

@api_router.get("/partners", response_model=List[Partner])
async def get_partners(
    status: Optional[str] = None, 
    limit: int = Query(100, le=1000),
    user: dict = Depends(get_current_user_required)
):
    query = get_tenant_filter(user)
    if status:
        query["status"] = status
    partners = await db.partners.find(query, {"_id": 0}).limit(limit).to_list(limit)
    for p in partners:
        if isinstance(p.get('created_at'), str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
        if isinstance(p.get('updated_at'), str):
            p['updated_at'] = datetime.fromisoformat(p['updated_at'])
    return partners

@api_router.post("/partners", response_model=Partner)
async def create_partner(input: PartnerBase, user: dict = Depends(get_current_user_required)):
    partner = Partner(**input.model_dump())
    doc = partner.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    doc['tenant_id'] = user.get('tenant_id')
    doc['created_by'] = user.get('id')
    await db.partners.insert_one(doc)
    return partner

# ============== DOCUMENTS CRUD ==============

@api_router.get("/documents", response_model=List[Document])
async def get_documents(
    status: Optional[str] = None, 
    limit: int = Query(100, le=1000),
    user: dict = Depends(get_current_user_required)
):
    query = get_tenant_filter(user)
    if status:
        query["status"] = status
    documents = await db.documents.find(query, {"_id": 0}).limit(limit).to_list(limit)
    for d in documents:
        if isinstance(d.get('created_at'), str):
            d['created_at'] = datetime.fromisoformat(d['created_at'])
        if isinstance(d.get('updated_at'), str):
            d['updated_at'] = datetime.fromisoformat(d['updated_at'])
    return documents

@api_router.post("/documents", response_model=Document)
async def create_document(input: DocumentBase, user: dict = Depends(get_current_user_required)):
    document = Document(**input.model_dump())
    doc = document.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    doc['tenant_id'] = user.get('tenant_id')
    doc['created_by'] = user.get('id')
    await db.documents.insert_one(doc)
    return document
    return document

# ============== DB TEST ==============

@api_router.get("/db/test")
async def test_db_connection():
    """Test MongoDB connection with read/write"""
    test_doc = {"test_id": str(uuid.uuid4()), "timestamp": datetime.now(timezone.utc).isoformat(), "message": "LabelOS DB test"}
    await db.test_collection.insert_one(test_doc)
    result = await db.test_collection.find_one({"test_id": test_doc["test_id"]}, {"_id": 0})
    await db.test_collection.delete_one({"test_id": test_doc["test_id"]})
    return {"status": "ok", "db_connected": True, "test_write": result}

# Include the router
app.include_router(api_router)

# Include SaaS routers (Additive)
app.include_router(auth_router)
app.include_router(billing_router)
app.include_router(webhook_router)
app.include_router(admin_router)
app.include_router(settings_router)
app.include_router(workspace_router)
app.include_router(invite_router)

# Include Security router (Phase A)
app.include_router(security_router)

# Include Phase B routers (Legal Vault + GDPR)
app.include_router(legal_vault_router)
app.include_router(gdpr_router)

# Include Phase C router (DSP Ops)
app.include_router(dsp_ops_router)

# Include Phase PMS router (Task System, Alerts, Planning, Dashboard)
app.include_router(pms_router)

# Include Org Import router (Team Matrix, Import)
app.include_router(org_import_router)

# Include Enterprise Security V2 routers (Hardening)
app.include_router(security_v2_router)
app.include_router(admin_v2_router)

# Include Workspace Membership routers
app.include_router(membership_router)
app.include_router(admin_membership_router)

# Include Workspace Mode router (Dual mode: internal/commercial)
app.include_router(workspace_mode_router)

# Include Enterprise Access router (strict enterprise membership)
app.include_router(enterprise_access_router)

# Include Demo Data router (templates and sample data)
app.include_router(demo_router)

# Include Communication router (comments, activity, notifications)
app.include_router(communication_router)

# Include Workflow Engine router (automation, triggers, analytics)
app.include_router(workflow_router)

# Include Cockpit Assistant router (department assistants)
app.include_router(cockpit_assistant_router)

# Include Cockpit Assistant V2 router (enhanced with missions, risks, handoffs)
app.include_router(cockpit_v2_router)

# Include AI Chat router (conversational assistant)
app.include_router(ai_chat_router)

# Include Entry System router (P0: /welcome hub, join requests, approvals)
app.include_router(entry_router)

# Include Demo System router (demo workspaces with pre-filled data)
app.include_router(demo_system_router)

# Include Finance Engine router (Phase 5: ERP-lite financial management)
app.include_router(finance_engine_router)

# Include Communication Core router (Phase 6: Real-time notifications, feed, mentions, WebSocket)
app.include_router(communication_core_router)

# Include Subscription State router (Phase 7: Demo/Trial/Production isolation)
app.include_router(subscription_router)

# Include Phase 8 Enterprise Billing routers
app.include_router(billing_router_v2)
app.include_router(billing_admin_router)
app.include_router(billing_webhook_router)

# Include Phase 9 Onboarding router
app.include_router(onboarding_router)

# Include Phase 10 Production Readiness router
app.include_router(production_router)

# Include Telemetry router (Field Testing)
app.include_router(telemetry_router)

# Include LCX Certified Export router
app.include_router(export_router)

# Include Phase 11: AI Systems Suite routers
app.include_router(ai_orchestrator_router)
app.include_router(kpi_router)
app.include_router(report_router)
app.include_router(department_prompts_router)

# Include Phase 12: AI Operating System - Strategic Layer
app.include_router(executive_router)
app.include_router(risk_router)
app.include_router(simulation_router)

# Include Music News Feed Aggregator
from music_news import router as music_news_router
app.include_router(music_news_router)

# Include WebSocket Real-time Manager
from websocket_manager import router as websocket_router
app.include_router(websocket_router)

# Include Phase 13: Enterprise Hardening - Crypto Ledger
ledger_router, _ = create_ledger_routes(db)
app.include_router(ledger_router)

# Press Relations Module
press_router = create_press_routes(db, get_current_user_required)
app.include_router(press_router)

# Setup API Versioning (adds /api/v1/public/ and /api/v1/internal/ routes)
setup_api_versioning(app, db)

# Setup Partner API Documentation
setup_partner_documentation(app, db)

# Add Error Boundary Middleware (Phase 10) - catches all unhandled exceptions
app.add_middleware(ErrorBoundaryMiddleware, db=db)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============== STARTUP: MIGRATIONS & INDEX CREATION ==============

@app.on_event("startup")
async def startup_event():
    """
    Startup event: Run migrations, create indexes, verify connections.
    Critical for production deployment.
    """
    logger.info("🚀 LabelOS Starting up...")
    
    # 1. Verify MongoDB connection
    try:
        await client.admin.command('ping')
        logger.info("✅ MongoDB connection verified")
    except Exception as e:
        logger.error(f"❌ MongoDB connection failed: {e}")
        raise
    
    # 2. Initialize Redis service
    try:
        from services.redis_service import redis_service, get_redis_stats
        stats = get_redis_stats()
        if stats["available"]:
            logger.info(f"✅ Redis initialized ({stats['type']})")
        else:
            logger.warning("⚠️ Redis not available - using in-memory fallback")
    except Exception as e:
        logger.warning(f"⚠️ Redis initialization skipped: {e}")
    
    # 3. Initialize Storage service
    try:
        from services.storage_service import storage_service, get_storage_status
        storage_service.ensure_initialized()
        status = get_storage_status()
        if status["initialized"]:
            logger.info(f"✅ Storage initialized (buckets: {', '.join(status['buckets'])})")
        else:
            logger.warning("⚠️ Storage not initialized - file uploads disabled")
    except Exception as e:
        logger.warning(f"⚠️ Storage initialization skipped: {e}")
    
    # 4. Create indexes for performance and data integrity
    logger.info("📊 Creating MongoDB indexes...")
    
    try:
        # Users collection
        await db.users.create_index("id", unique=True)
        await db.users.create_index("email", unique=True)
        await db.users.create_index("tenant_id")
        
        # Tenants (Workspaces)
        await db.tenants.create_index("id", unique=True)
        await db.tenants.create_index("owner_id")
        await db.tenants.create_index("subscription_state")
        
        # Workspace memberships
        await db.workspace_memberships.create_index([("user_id", 1), ("workspace_id", 1)], unique=True)
        await db.workspace_memberships.create_index("workspace_id")
        await db.workspace_memberships.create_index("status")
        
        # Artists
        await db.artists.create_index("id", unique=True)
        await db.artists.create_index("tenant_id")
        await db.artists.create_index([("tenant_id", 1), ("stage_name", 1)])
        
        # Projects
        await db.projects.create_index("id", unique=True)
        await db.projects.create_index("tenant_id")
        await db.projects.create_index([("tenant_id", 1), ("status", 1)])
        
        # Releases
        await db.releases.create_index("id", unique=True)
        await db.releases.create_index("tenant_id")
        await db.releases.create_index([("tenant_id", 1), ("status", 1)])
        await db.releases.create_index([("tenant_id", 1), ("release_date", 1)])
        
        # Tasks (PMS)
        await db.pms_tasks.create_index("id", unique=True)
        await db.pms_tasks.create_index("workspace_id")
        await db.pms_tasks.create_index([("workspace_id", 1), ("assigned_to", 1)])
        await db.pms_tasks.create_index([("workspace_id", 1), ("status", 1)])
        await db.pms_tasks.create_index([("workspace_id", 1), ("deadline", 1)])
        
        # Audit logs (immutable)
        await db.audit_logs.create_index("id", unique=True)
        await db.audit_logs.create_index("workspace_id")
        await db.audit_logs.create_index([("workspace_id", 1), ("timestamp", -1)])
        await db.audit_logs.create_index([("workspace_id", 1), ("action", 1)])
        
        # Export jobs (LCX)
        await db.export_jobs.create_index("id", unique=True)
        await db.export_jobs.create_index("tenant_id")
        await db.export_jobs.create_index([("tenant_id", 1), ("status", 1)])
        
        # Legal vault documents
        await db.legal_vault_documents.create_index("id", unique=True)
        await db.legal_vault_documents.create_index("workspace_id")
        
        # Finance: Budgets and Expenses
        await db.budgets.create_index("id", unique=True)
        await db.budgets.create_index("workspace_id")
        await db.expenses.create_index("id", unique=True)
        await db.expenses.create_index("workspace_id")
        await db.expenses.create_index([("workspace_id", 1), ("budget_id", 1)])
        
        # Contracts
        await db.contracts.create_index("id", unique=True)
        await db.contracts.create_index("workspace_id")
        
        # Sessions
        await db.sessions.create_index("id", unique=True)
        await db.sessions.create_index("tenant_id")
        await db.sessions.create_index([("user_id", 1), ("revoked", 1)])
        
        # AI Chat
        await db.ai_conversations.create_index("id", unique=True)
        await db.ai_conversations.create_index([("user_id", 1), ("workspace_id", 1)])
        await db.ai_chat_messages.create_index("conversation_id")
        
        # Communication
        await db.communication_posts.create_index("id", unique=True)
        await db.communication_posts.create_index("workspace_id")
        
        # Phase 11: AI Systems Suite indexes
        # AI Orchestrator
        await db.ai_tasks.create_index("id", unique=True)
        await db.ai_tasks.create_index("workspace_id")
        await db.ai_tasks.create_index([("workspace_id", 1), ("status", 1)])
        await db.ai_responses_cache.create_index("cache_key", unique=True)
        await db.ai_responses_cache.create_index("expires_at")
        
        # KPI Engine
        await db.kpi_definitions.create_index([("workspace_id", 1), ("code", 1)], unique=True)
        await db.kpi_snapshots.create_index("workspace_id")
        await db.kpi_snapshots.create_index([("workspace_id", 1), ("kpi_code", 1), ("timestamp", -1)])
        
        # Report Scheduler
        await db.report_templates.create_index([("workspace_id", 1), ("code", 1)], unique=True)
        await db.report_jobs.create_index("workspace_id")
        await db.report_jobs.create_index([("workspace_id", 1), ("status", 1)])
        await db.generated_reports.create_index("id", unique=True)
        await db.generated_reports.create_index([("workspace_id", 1), ("generated_at", -1)])
        
        # Department Prompts
        await db.department_prompts.create_index([("workspace_id", 1), ("department", 1), ("intent", 1)], unique=True)
        
        # Phase 13: Enterprise Hardening - Crypto Ledger
        await db.ledger_entries.create_index("id", unique=True)
        await db.ledger_entries.create_index([("workspace_id", 1), ("sequence", 1)])
        await db.ledger_entries.create_index([("workspace_id", 1), ("entry_type", 1)])
        await db.ledger_entries.create_index("entry_hash")
        await db.ledger_blocks.create_index([("workspace_id", 1), ("block_number", 1)], unique=True)
        await db.ledger_blocks.create_index("merkle_root")
        await db.rate_limit_events.create_index([("identifier", 1), ("timestamp", -1)])
        await db.rate_limit_events.create_index("timestamp", expireAfterSeconds=86400)  # TTL 24h
        
        logger.info("✅ MongoDB indexes created successfully")
        
    except Exception as e:
        logger.error(f"⚠️ Index creation warning (non-fatal): {e}")
    
    # 3. Log startup complete
    logger.info("🎉 LabelOS startup complete - Ready to serve requests")


@app.on_event("shutdown")
async def shutdown_db_client():
    logger.info("👋 LabelOS shutting down...")
    client.close()
