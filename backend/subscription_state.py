# LabelOS Phase 7 - Subscription State Machine
# Strict separation: DEMO / TRIAL / PRODUCTION
# No cross-mode leakage. Hard isolation.

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Set, Callable
from datetime import datetime, timezone, timedelta
from enum import Enum
import logging

logger = logging.getLogger("labelos.subscription")

# ============== WORKSPACE STATES ==============

class WorkspaceState(str, Enum):
    """
    Strict workspace states. No ambiguity.
    
    DEMO: Isolated sandbox. Never converts. Auto-deletes after 24h.
    TRIAL: Time-limited (3-14 days). Can convert to ACTIVE.
    ACTIVE: Paid subscription. Full access.
    PAST_DUE: Payment failed. Grace period (7 days).
    SUSPENDED: Grace period expired. Read-only.
    CANCELLED: User cancelled. Data retained 30 days.
    """
    DEMO = "DEMO"
    TRIAL = "TRIAL"
    ACTIVE = "ACTIVE"
    PAST_DUE = "PAST_DUE"
    SUSPENDED = "SUSPENDED"
    CANCELLED = "CANCELLED"


class SubscriptionTier(str, Enum):
    """Subscription tiers for commercial workspaces"""
    NONE = "none"
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


# ============== STATE PERMISSIONS ==============

# What each state can do
STATE_PERMISSIONS: Dict[WorkspaceState, Dict[str, bool]] = {
    WorkspaceState.DEMO: {
        "read": True,
        "write": True,  # Can edit demo data
        "invite": False,
        "billing": False,
        "export": False,
        "api_access": False,
        "integrations": False,
        "convert_to_paid": False,  # DEMO CANNOT CONVERT
    },
    WorkspaceState.TRIAL: {
        "read": True,
        "write": True,
        "invite": True,  # Limited to 3 users
        "billing": True,  # Can upgrade
        "export": False,
        "api_access": False,
        "integrations": False,
        "convert_to_paid": True,
    },
    WorkspaceState.ACTIVE: {
        "read": True,
        "write": True,
        "invite": True,
        "billing": True,
        "export": True,
        "api_access": True,
        "integrations": True,
        "convert_to_paid": False,  # Already paid
    },
    WorkspaceState.PAST_DUE: {
        "read": True,
        "write": True,  # Grace period - can still work
        "invite": False,
        "billing": True,  # Can fix payment
        "export": True,  # Can export before lockout
        "api_access": False,
        "integrations": False,
        "convert_to_paid": True,
    },
    WorkspaceState.SUSPENDED: {
        "read": True,  # Read-only access
        "write": False,
        "invite": False,
        "billing": True,  # Can reactivate
        "export": True,  # Can export data
        "api_access": False,
        "integrations": False,
        "convert_to_paid": True,
    },
    WorkspaceState.CANCELLED: {
        "read": True,  # Read-only for 30 days
        "write": False,
        "invite": False,
        "billing": True,  # Can reactivate
        "export": True,  # Can export
        "api_access": False,
        "integrations": False,
        "convert_to_paid": True,
    },
}

# Routes that bypass subscription enforcement
SUBSCRIPTION_BYPASS_ROUTES: Set[str] = {
    "/api/health",
    "/api/version",
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/logout",
    "/api/auth/me",
    "/api/billing/plans",
    "/api/billing/checkout",
    "/api/billing/status",
    "/api/billing/check-access",
    "/api/demo/start",
    "/api/demo/status",
    "/api/entry/workspaces/lookup",
    "/api/entry/membership-status",
    "/api/webhook/stripe",
}

# Routes that require write permission
WRITE_ROUTES_PREFIXES: Set[str] = {
    "POST",
    "PUT",
    "PATCH",
    "DELETE",
}


# ============== MODELS ==============

class WorkspaceSubscriptionState(BaseModel):
    """Complete subscription state for a workspace"""
    workspace_id: str
    state: str  # WorkspaceState
    tier: str = "none"  # SubscriptionTier
    
    # Dates
    created_at: str
    trial_ends_at: Optional[str] = None
    subscription_ends_at: Optional[str] = None
    grace_period_ends_at: Optional[str] = None
    
    # Flags
    is_demo: bool = False
    is_internal: bool = False  # Internal mode bypasses all billing
    payment_failed: bool = False
    
    # Limits
    max_users: int = 5
    max_artists: int = 10
    max_projects: int = 20
    
    # Permissions
    permissions: Dict[str, bool] = {}


class StateTransitionRequest(BaseModel):
    """Request to transition workspace state"""
    target_state: str
    reason: Optional[str] = None


# ============== SUBSCRIPTION STATE MACHINE ==============

class SubscriptionStateMachine:
    """
    Manages workspace subscription state transitions.
    Enforces strict rules. No backdoors.
    """
    
    # Valid state transitions
    VALID_TRANSITIONS: Dict[WorkspaceState, Set[WorkspaceState]] = {
        WorkspaceState.DEMO: set(),  # DEMO CANNOT TRANSITION - it's isolated
        WorkspaceState.TRIAL: {
            WorkspaceState.ACTIVE,     # Upgrade (payment successful)
            WorkspaceState.SUSPENDED,  # Trial expired (auto)
            WorkspaceState.CANCELLED,  # Give up
        },
        WorkspaceState.ACTIVE: {
            WorkspaceState.PAST_DUE,   # Payment failed
            WorkspaceState.CANCELLED,  # User cancels
        },
        WorkspaceState.PAST_DUE: {
            WorkspaceState.ACTIVE,     # Payment fixed
            WorkspaceState.SUSPENDED,  # Grace period expired
        },
        WorkspaceState.SUSPENDED: {
            WorkspaceState.ACTIVE,     # Reactivated
            WorkspaceState.CANCELLED,  # Give up
        },
        WorkspaceState.CANCELLED: {
            WorkspaceState.ACTIVE,     # Reactivate within 30 days
        },
    }
    
    def __init__(self, db):
        self.db = db
    
    async def get_state(self, workspace_id: str) -> WorkspaceSubscriptionState:
        """Get current subscription state for workspace"""
        workspace = await self.db.tenants.find_one(
            {"id": workspace_id},
            {"_id": 0}
        )
        
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Check for internal mode (bypasses all subscription logic)
        if workspace.get("workspace_mode") == "internal":
            return WorkspaceSubscriptionState(
                workspace_id=workspace_id,
                state=WorkspaceState.ACTIVE.value,
                tier=SubscriptionTier.ENTERPRISE.value,
                created_at=workspace.get("created_at", ""),
                is_internal=True,
                max_users=999999,
                max_artists=999999,
                max_projects=999999,
                permissions=STATE_PERMISSIONS[WorkspaceState.ACTIVE]
            )
        
        # Check for demo
        if workspace.get("workspace_mode") == "DEMO" or workspace_id.startswith("demo-"):
            return WorkspaceSubscriptionState(
                workspace_id=workspace_id,
                state=WorkspaceState.DEMO.value,
                tier=SubscriptionTier.NONE.value,
                created_at=workspace.get("created_at", ""),
                is_demo=True,
                max_users=1,
                max_artists=10,
                max_projects=10,
                permissions=STATE_PERMISSIONS[WorkspaceState.DEMO]
            )
        
        # Get subscription state
        raw_state = workspace.get("subscription_state", workspace.get("subscription_status"))
        state = self._normalize_state(raw_state)
        
        # Check trial expiration
        if state == WorkspaceState.TRIAL:
            trial_ends = workspace.get("trial_ends_at")
            if trial_ends:
                try:
                    end_date = datetime.fromisoformat(trial_ends.replace("Z", "+00:00"))
                    if datetime.now(timezone.utc) > end_date:
                        # Trial expired - auto-transition to SUSPENDED
                        await self.transition(workspace_id, WorkspaceState.SUSPENDED, "trial_expired")
                        state = WorkspaceState.SUSPENDED
                except:
                    pass
        
        # Check grace period expiration
        if state == WorkspaceState.PAST_DUE:
            grace_ends = workspace.get("grace_period_ends_at")
            if grace_ends:
                try:
                    end_date = datetime.fromisoformat(grace_ends.replace("Z", "+00:00"))
                    if datetime.now(timezone.utc) > end_date:
                        await self.transition(workspace_id, WorkspaceState.SUSPENDED, "grace_period_expired")
                        state = WorkspaceState.SUSPENDED
                except:
                    pass
        
        # Get tier
        tier = workspace.get("subscription_plan") or SubscriptionTier.NONE.value
        
        # Get limits based on tier
        limits = self._get_tier_limits(tier)
        
        return WorkspaceSubscriptionState(
            workspace_id=workspace_id,
            state=state.value,
            tier=tier,
            created_at=workspace.get("created_at", ""),
            trial_ends_at=workspace.get("trial_ends_at"),
            subscription_ends_at=workspace.get("subscription_ends_at"),
            grace_period_ends_at=workspace.get("grace_period_ends_at"),
            payment_failed=workspace.get("payment_failed", False),
            max_users=limits["max_users"],
            max_artists=limits["max_artists"],
            max_projects=limits["max_projects"],
            permissions=STATE_PERMISSIONS.get(state, {})
        )
    
    def _normalize_state(self, raw_state: Optional[str]) -> WorkspaceState:
        """Normalize various state strings to WorkspaceState enum"""
        if not raw_state:
            return WorkspaceState.TRIAL
        
        state_map = {
            "demo": WorkspaceState.DEMO,
            "DEMO": WorkspaceState.DEMO,
            "trial": WorkspaceState.TRIAL,
            "TRIAL": WorkspaceState.TRIAL,
            "trialing": WorkspaceState.TRIAL,
            "active": WorkspaceState.ACTIVE,
            "ACTIVE": WorkspaceState.ACTIVE,
            "past_due": WorkspaceState.PAST_DUE,
            "PAST_DUE": WorkspaceState.PAST_DUE,
            "suspended": WorkspaceState.SUSPENDED,
            "SUSPENDED": WorkspaceState.SUSPENDED,
            "expired": WorkspaceState.SUSPENDED,
            "cancelled": WorkspaceState.CANCELLED,
            "CANCELLED": WorkspaceState.CANCELLED,
            "canceled": WorkspaceState.CANCELLED,
        }
        
        return state_map.get(raw_state, WorkspaceState.TRIAL)
    
    def _get_tier_limits(self, tier: str) -> Dict[str, int]:
        """Get resource limits for tier"""
        tier_limits = {
            "none": {"max_users": 5, "max_artists": 10, "max_projects": 20},
            "starter": {"max_users": 5, "max_artists": 25, "max_projects": 50},
            "pro": {"max_users": 20, "max_artists": 100, "max_projects": 200},
            "enterprise": {"max_users": 100, "max_artists": 1000, "max_projects": 2000},
        }
        return tier_limits.get(tier, tier_limits["none"])
    
    async def transition(
        self, 
        workspace_id: str, 
        target_state: WorkspaceState,
        reason: str = None
    ) -> bool:
        """
        Attempt state transition. Enforces rules strictly.
        Returns True if transition successful.
        """
        current = await self.get_state(workspace_id)
        current_state = WorkspaceState(current.state)
        
        # Check if transition is valid
        valid_targets = self.VALID_TRANSITIONS.get(current_state, set())
        
        if target_state not in valid_targets:
            logger.warning(
                f"Invalid state transition: {current_state} -> {target_state} "
                f"for workspace {workspace_id}"
            )
            raise HTTPException(
                status_code=400,
                detail=f"Cannot transition from {current_state.value} to {target_state.value}"
            )
        
        # CRITICAL: Demo cannot transition
        if current_state == WorkspaceState.DEMO:
            raise HTTPException(
                status_code=400,
                detail="Demo workspaces cannot be converted. Create a new workspace."
            )
        
        now = datetime.now(timezone.utc)
        
        # Build update
        update = {
            "subscription_state": target_state.value,
            "state_changed_at": now.isoformat(),
            "state_change_reason": reason,
            "updated_at": now.isoformat()
        }
        
        # State-specific updates
        if target_state == WorkspaceState.PAST_DUE:
            # Set grace period (7 days)
            update["grace_period_ends_at"] = (now + timedelta(days=7)).isoformat()
            update["payment_failed"] = True
        
        elif target_state == WorkspaceState.ACTIVE:
            # Clear failure flags
            update["payment_failed"] = False
            update["grace_period_ends_at"] = None
        
        elif target_state == WorkspaceState.CANCELLED:
            # Set data retention period (30 days)
            update["data_deletion_at"] = (now + timedelta(days=30)).isoformat()
        
        # Apply update
        result = await self.db.tenants.update_one(
            {"id": workspace_id},
            {"$set": update}
        )
        
        if result.modified_count > 0:
            logger.info(
                f"State transition: {current_state} -> {target_state} "
                f"for workspace {workspace_id} (reason: {reason})"
            )
            
            # Log to audit
            await self._log_state_change(workspace_id, current_state, target_state, reason)
            
            return True
        
        return False
    
    async def _log_state_change(
        self, 
        workspace_id: str, 
        from_state: WorkspaceState, 
        to_state: WorkspaceState,
        reason: str
    ):
        """Log state change to audit log"""
        import uuid
        
        audit_entry = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "action": "SUBSCRIPTION_STATE_CHANGE",
            "from_state": from_state.value,
            "to_state": to_state.value,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "immutable": True
        }
        
        await self.db.audit_logs.insert_one(audit_entry)
    
    def can_perform(self, state: WorkspaceSubscriptionState, action: str) -> bool:
        """Check if action is allowed in current state"""
        # Internal mode bypasses all checks
        if state.is_internal:
            return True
        
        return state.permissions.get(action, False)
    
    async def check_write_access(self, workspace_id: str) -> bool:
        """Check if workspace has write access"""
        state = await self.get_state(workspace_id)
        return self.can_perform(state, "write")
    
    async def check_read_access(self, workspace_id: str) -> bool:
        """Check if workspace has read access"""
        state = await self.get_state(workspace_id)
        return self.can_perform(state, "read")


# ============== SUBSCRIPTION ENFORCER MIDDLEWARE ==============

class SubscriptionEnforcerMiddleware(BaseHTTPMiddleware):
    """
    Middleware that enforces subscription state on every request.
    Blocks access if workspace is suspended/cancelled for write operations.
    """
    
    def __init__(self, app, db):
        super().__init__(app)
        self.db = db
        self.state_machine = SubscriptionStateMachine(db)
    
    async def dispatch(self, request: Request, call_next: Callable):
        path = request.url.path
        method = request.method
        
        # Skip enforcement for bypass routes
        if self._should_bypass(path):
            return await call_next(request)
        
        # Get tenant context
        tenant_ctx = getattr(request.state, 'tenant_context', None)
        
        if not tenant_ctx or tenant_ctx.is_system:
            return await call_next(request)
        
        tenant_id = tenant_ctx.tenant_id
        
        # Skip for pending users (no workspace yet)
        if tenant_id == "pending":
            return await call_next(request)
        
        try:
            # Get subscription state
            state = await self.state_machine.get_state(tenant_id)
            
            # Internal mode - always allow
            if state.is_internal:
                return await call_next(request)
            
            # Check read access
            if not state.permissions.get("read", False):
                raise HTTPException(
                    status_code=403,
                    detail="Workspace access suspended. Please contact support."
                )
            
            # Check write access for mutating operations
            if method in WRITE_ROUTES_PREFIXES:
                if not state.permissions.get("write", False):
                    raise HTTPException(
                        status_code=403,
                        detail=f"Workspace is in {state.state} state. Write operations disabled."
                    )
            
            # Attach state to request for downstream use
            request.state.subscription_state = state
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Subscription enforcement error: {e}")
            # Fail open for internal errors (don't block legitimate users)
        
        return await call_next(request)
    
    def _should_bypass(self, path: str) -> bool:
        """Check if path should bypass subscription enforcement"""
        for bypass_path in SUBSCRIPTION_BYPASS_ROUTES:
            if path.startswith(bypass_path):
                return True
        return False


# ============== DEMO ISOLATION ==============

class DemoIsolationService:
    """
    Ensures complete isolation of demo workspaces.
    Demo data NEVER touches production.
    """
    
    def __init__(self, db):
        self.db = db
    
    def is_demo_workspace(self, workspace_id: str) -> bool:
        """Check if workspace is demo"""
        return workspace_id.startswith("demo-")
    
    async def cleanup_expired_demos(self) -> int:
        """Delete expired demo workspaces and all their data"""
        now = datetime.now(timezone.utc)
        
        # Find expired demos
        expired_demos = await self.db.tenants.find({
            "$or": [
                {"workspace_mode": "DEMO"},
                {"id": {"$regex": "^demo-"}}
            ],
            "demo_expires_at": {"$lt": now.isoformat()}
        }, {"id": 1, "_id": 0}).to_list(1000)
        
        deleted_count = 0
        
        for demo in expired_demos:
            workspace_id = demo["id"]
            await self._delete_workspace_data(workspace_id)
            deleted_count += 1
        
        logger.info(f"Cleaned up {deleted_count} expired demo workspaces")
        return deleted_count
    
    async def _delete_workspace_data(self, workspace_id: str):
        """Delete all data for a workspace"""
        collections = [
            "tenants",
            "users",
            "workspace_memberships",
            "artists",
            "projects",
            "releases",
            "tasks",
            "documents",
            "planning_events",
            "activity_feed",
            "comm_notifications",
            "comm_service_notes",
        ]
        
        for collection in collections:
            await self.db[collection].delete_many({"tenant_id": workspace_id})
        
        # Delete workspace itself
        await self.db.tenants.delete_one({"id": workspace_id})
        
        logger.info(f"Deleted all data for workspace {workspace_id}")


# ============== BILLING LOCK ==============

class BillingLockService:
    """
    Manages billing lock when payment fails.
    Progressive lockdown: warning -> grace -> suspended -> data deletion
    """
    
    GRACE_PERIOD_DAYS = 7
    DATA_RETENTION_DAYS = 30
    
    def __init__(self, db):
        self.db = db
        self.state_machine = SubscriptionStateMachine(db)
    
    async def handle_payment_failed(self, workspace_id: str) -> Dict:
        """Handle payment failure - start grace period"""
        current = await self.state_machine.get_state(workspace_id)
        
        # Already in failure state
        if current.state in [WorkspaceState.PAST_DUE.value, WorkspaceState.SUSPENDED.value]:
            return {"status": "already_locked", "state": current.state}
        
        # Demo workspaces don't have billing
        if current.is_demo:
            return {"status": "demo_no_billing"}
        
        # Internal workspaces don't have billing
        if current.is_internal:
            return {"status": "internal_no_billing"}
        
        # Transition to PAST_DUE
        await self.state_machine.transition(
            workspace_id, 
            WorkspaceState.PAST_DUE,
            "payment_failed"
        )
        
        return {
            "status": "grace_period_started",
            "state": WorkspaceState.PAST_DUE.value,
            "grace_ends_at": (datetime.now(timezone.utc) + timedelta(days=self.GRACE_PERIOD_DAYS)).isoformat()
        }
    
    async def handle_payment_success(self, workspace_id: str) -> Dict:
        """Handle successful payment - reactivate workspace"""
        current = await self.state_machine.get_state(workspace_id)
        
        if current.state == WorkspaceState.ACTIVE.value:
            return {"status": "already_active"}
        
        if current.is_demo:
            return {"status": "demo_cannot_activate", "error": True}
        
        # Transition to ACTIVE
        await self.state_machine.transition(
            workspace_id,
            WorkspaceState.ACTIVE,
            "payment_success"
        )
        
        return {
            "status": "reactivated",
            "state": WorkspaceState.ACTIVE.value
        }
    
    async def check_and_suspend_overdue(self) -> int:
        """Check for workspaces past grace period and suspend them"""
        now = datetime.now(timezone.utc)
        
        # Find PAST_DUE workspaces with expired grace period
        overdue = await self.db.tenants.find({
            "subscription_state": WorkspaceState.PAST_DUE.value,
            "grace_period_ends_at": {"$lt": now.isoformat()}
        }, {"id": 1, "_id": 0}).to_list(1000)
        
        suspended_count = 0
        
        for workspace in overdue:
            await self.state_machine.transition(
                workspace["id"],
                WorkspaceState.SUSPENDED,
                "grace_period_expired_auto"
            )
            suspended_count += 1
        
        logger.info(f"Suspended {suspended_count} workspaces due to expired grace period")
        return suspended_count


# ============== ROUTE FACTORY ==============

def create_subscription_routes(db):
    """Create Phase 7 subscription management routes"""
    from auth_enhanced import decode_token
    
    router = APIRouter(prefix="/api/subscription", tags=["subscription"])
    security = HTTPBearer(auto_error=False)
    
    state_machine = SubscriptionStateMachine(db)
    billing_lock = BillingLockService(db)
    demo_isolation = DemoIsolationService(db)
    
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
    
    @router.get("/state")
    async def get_subscription_state(user: dict = Depends(get_current_user)):
        """Get current workspace subscription state"""
        tenant_id = user.get("tenant_id")
        
        if not tenant_id or tenant_id == "pending":
            return {
                "state": "NO_WORKSPACE",
                "message": "No active workspace. Please subscribe or join a workspace."
            }
        
        state = await state_machine.get_state(tenant_id)
        return state.model_dump()
    
    @router.get("/permissions")
    async def get_permissions(user: dict = Depends(get_current_user)):
        """Get current workspace permissions"""
        tenant_id = user.get("tenant_id")
        
        if not tenant_id or tenant_id == "pending":
            return {"permissions": {}, "state": "NO_WORKSPACE"}
        
        state = await state_machine.get_state(tenant_id)
        return {
            "state": state.state,
            "permissions": state.permissions,
            "is_demo": state.is_demo,
            "is_internal": state.is_internal
        }
    
    @router.post("/transition")
    async def transition_state(
        data: StateTransitionRequest,
        user: dict = Depends(get_current_user)
    ):
        """Manually transition workspace state (admin only)"""
        tenant_id = user.get("tenant_id")
        role = user.get("system_role") or user.get("role")
        
        if role not in ["SYSTEM_ADMIN", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin only")
        
        try:
            target = WorkspaceState(data.target_state)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid state: {data.target_state}")
        
        success = await state_machine.transition(tenant_id, target, data.reason)
        
        if success:
            return {"status": "success", "new_state": target.value}
        else:
            return {"status": "failed", "message": "Transition failed"}
    
    @router.get("/valid-transitions")
    async def get_valid_transitions(user: dict = Depends(get_current_user)):
        """Get valid state transitions from current state"""
        tenant_id = user.get("tenant_id")
        
        if not tenant_id or tenant_id == "pending":
            return {"current": "NO_WORKSPACE", "valid_transitions": []}
        
        state = await state_machine.get_state(tenant_id)
        current = WorkspaceState(state.state)
        
        valid = state_machine.VALID_TRANSITIONS.get(current, set())
        
        return {
            "current": current.value,
            "valid_transitions": [s.value for s in valid]
        }
    
    @router.get("/demo/is-demo")
    async def check_is_demo(user: dict = Depends(get_current_user)):
        """Check if current workspace is demo"""
        tenant_id = user.get("tenant_id", "")
        return {
            "is_demo": demo_isolation.is_demo_workspace(tenant_id),
            "workspace_id": tenant_id
        }
    
    return router, state_machine, billing_lock, demo_isolation
