# Workspace Mode System for LabelOS
# Dual mode: INTERNAL (full OS, no SaaS) vs COMMERCIAL (SaaS billing + limits)
# Non-breaking extension layer on top of existing multi-tenant system

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime, timezone
from enum import Enum

workspace_mode_router = APIRouter(prefix="/api/workspaces", tags=["workspace-mode"])
security = HTTPBearer(auto_error=False)

# ============== ENUMS & CONSTANTS ==============

class WorkspaceMode(str, Enum):
    INTERNAL = "internal"      # Full OS, no SaaS restrictions (Factory Maker Studio)
    COMMERCIAL = "commercial"  # SaaS billing + trial + limits

# Mode configurations
MODE_CONFIGS = {
    WorkspaceMode.INTERNAL: {
        "billing_enabled": False,
        "limits_enabled": False,
        "marketing_ui": False,
        "trial_enforced": False,
        "subscription_required": False,
        "feature_limits": None  # No limits
    },
    WorkspaceMode.COMMERCIAL: {
        "billing_enabled": True,
        "limits_enabled": True,
        "marketing_ui": True,
        "trial_enforced": True,
        "subscription_required": True,
        "feature_limits": {
            "starter": {"max_users": 5, "max_artists": 25, "max_projects": 50},
            "pro": {"max_users": 20, "max_artists": 100, "max_projects": 200},
            "enterprise": {"max_users": 100, "max_artists": 1000, "max_projects": 2000},
            "trial": {"max_users": 5, "max_artists": 10, "max_projects": 20}
        }
    }
}

# ============== MODELS ==============

class WorkspaceModeInfo(BaseModel):
    workspace_id: str
    workspace_name: str
    workspace_mode: str
    billing_enabled: bool
    limits_enabled: bool
    marketing_ui: bool
    trial_enforced: bool
    subscription_required: bool
    # Preserve existing fields for backward compatibility
    subscription_status: Optional[str] = None
    subscription_plan: Optional[str] = None
    trial_ends_at: Optional[str] = None

class WorkspaceModeConfig(BaseModel):
    billing_enabled: bool
    limits_enabled: bool
    marketing_ui: bool
    trial_enforced: bool
    subscription_required: bool
    has_unlimited_access: bool
    feature_limits: Optional[dict] = None

# ============== WORKSPACE MODE RESOLVER ==============

class WorkspaceModeResolver:
    """
    Central middleware to resolve workspace mode and determine access rules.
    All billing/limits checks MUST go through this resolver.
    """
    
    def __init__(self, db):
        self.db = db
        self._cache = {}  # Simple in-memory cache
    
    async def resolve(self, workspace_id: str) -> WorkspaceModeConfig:
        """
        Resolve workspace mode and return configuration.
        
        IF workspace_mode = internal:
            - ignore trial
            - ignore subscription status
            - disable Stripe checks
            - remove feature limits
            - return unlimited access
        
        IF workspace_mode = commercial:
            - enforce trial
            - enforce subscription
            - enforce limits
        """
        # Get workspace from DB
        workspace = await self.db.tenants.find_one(
            {"id": workspace_id},
            {"_id": 0}
        )
        
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Get mode (default to commercial for backward compatibility)
        mode = workspace.get("workspace_mode", WorkspaceMode.COMMERCIAL.value)
        
        if mode == WorkspaceMode.INTERNAL.value:
            return WorkspaceModeConfig(
                billing_enabled=False,
                limits_enabled=False,
                marketing_ui=False,
                trial_enforced=False,
                subscription_required=False,
                has_unlimited_access=True,
                feature_limits=None
            )
        else:
            # Commercial mode - get plan limits
            plan = workspace.get("subscription_plan") or "trial"
            limits = MODE_CONFIGS[WorkspaceMode.COMMERCIAL]["feature_limits"].get(
                plan, 
                MODE_CONFIGS[WorkspaceMode.COMMERCIAL]["feature_limits"]["trial"]
            )
            
            return WorkspaceModeConfig(
                billing_enabled=True,
                limits_enabled=True,
                marketing_ui=True,
                trial_enforced=True,
                subscription_required=True,
                has_unlimited_access=False,
                feature_limits=limits
            )
    
    async def is_internal(self, workspace_id: str) -> bool:
        """Quick check if workspace is in internal mode"""
        workspace = await self.db.tenants.find_one(
            {"id": workspace_id},
            {"_id": 0, "workspace_mode": 1}
        )
        return workspace and workspace.get("workspace_mode") == WorkspaceMode.INTERNAL.value
    
    async def should_enforce_billing(self, workspace_id: str) -> bool:
        """Check if billing should be enforced for this workspace"""
        config = await self.resolve(workspace_id)
        return config.billing_enabled
    
    async def should_enforce_limits(self, workspace_id: str) -> bool:
        """Check if limits should be enforced for this workspace"""
        config = await self.resolve(workspace_id)
        return config.limits_enabled
    
    async def get_limits(self, workspace_id: str) -> Optional[dict]:
        """Get feature limits for workspace (None if unlimited)"""
        config = await self.resolve(workspace_id)
        if config.has_unlimited_access:
            return None
        return config.feature_limits
    
    async def check_limit(self, workspace_id: str, resource: str, current_count: int) -> tuple:
        """
        Check if workspace is within limits for a resource.
        Returns: (within_limit: bool, current: int, max: int or None)
        """
        config = await self.resolve(workspace_id)
        
        if config.has_unlimited_access:
            return (True, current_count, None)
        
        if not config.feature_limits:
            return (True, current_count, None)
        
        limit_key = f"max_{resource}"
        max_allowed = config.feature_limits.get(limit_key, 999999)
        
        return (current_count < max_allowed, current_count, max_allowed)
    
    async def should_show_trial_banner(self, workspace_id: str) -> bool:
        """Check if trial banner should be shown"""
        config = await self.resolve(workspace_id)
        if not config.trial_enforced:
            return False
        
        workspace = await self.db.tenants.find_one(
            {"id": workspace_id},
            {"_id": 0, "subscription_status": 1}
        )
        
        return workspace and workspace.get("subscription_status") in ["trial", "trialing"]
    
    async def should_show_upgrade_prompt(self, workspace_id: str) -> bool:
        """Check if upgrade prompts should be shown"""
        config = await self.resolve(workspace_id)
        return config.marketing_ui
    
    async def is_subscription_active(self, workspace_id: str) -> bool:
        """
        Check if subscription is active.
        Internal workspaces are always considered active.
        """
        config = await self.resolve(workspace_id)
        
        if config.has_unlimited_access:
            return True  # Internal = always active
        
        workspace = await self.db.tenants.find_one(
            {"id": workspace_id},
            {"_id": 0, "subscription_status": 1, "trial_ends_at": 1}
        )
        
        if not workspace:
            return False
        
        status = workspace.get("subscription_status", "")
        
        if status == "active":
            return True
        
        if status in ["trial", "trialing"]:
            # Check if trial expired
            trial_ends = workspace.get("trial_ends_at")
            if trial_ends:
                try:
                    trial_end = datetime.fromisoformat(trial_ends.replace("Z", "+00:00"))
                    return datetime.now(timezone.utc) < trial_end
                except:
                    pass
            return True  # No expiry set = still valid
        
        return False  # expired, cancelled, etc.


# ============== ROUTES FACTORY ==============

def create_workspace_mode_routes(db):
    from auth_enhanced import decode_token
    
    # Create resolver instance
    resolver = WorkspaceModeResolver(db)
    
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
    
    @workspace_mode_router.get("/{workspace_id}/mode", response_model=WorkspaceModeInfo)
    async def get_workspace_mode(
        workspace_id: str,
        user: dict = Depends(get_current_user)
    ):
        """
        Get workspace mode and configuration.
        Returns billing/limits status based on workspace class.
        """
        # Verify user has access to this workspace
        membership = await db.workspace_memberships.find_one({
            "user_id": user["id"],
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
        
        # Also check if user's tenant_id matches (backward compatibility)
        if not membership and user.get("tenant_id") != workspace_id:
            raise HTTPException(status_code=403, detail="No access to this workspace")
        
        workspace = await db.tenants.find_one({"id": workspace_id}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        config = await resolver.resolve(workspace_id)
        
        return WorkspaceModeInfo(
            workspace_id=workspace_id,
            workspace_name=workspace.get("name", "Unknown"),
            workspace_mode=workspace.get("workspace_mode", WorkspaceMode.COMMERCIAL.value),
            billing_enabled=config.billing_enabled,
            limits_enabled=config.limits_enabled,
            marketing_ui=config.marketing_ui,
            trial_enforced=config.trial_enforced,
            subscription_required=config.subscription_required,
            # Preserve existing fields
            subscription_status=workspace.get("subscription_status"),
            subscription_plan=workspace.get("subscription_plan"),
            trial_ends_at=workspace.get("trial_ends_at")
        )
    
    @workspace_mode_router.get("/{workspace_id}/mode/ui-config")
    async def get_ui_config(
        workspace_id: str,
        user: dict = Depends(get_current_user)
    ):
        """
        Get UI configuration for workspace.
        Frontend uses this to show/hide SaaS elements.
        """
        # Verify access
        membership = await db.workspace_memberships.find_one({
            "user_id": user["id"],
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
        
        if not membership and user.get("tenant_id") != workspace_id:
            raise HTTPException(status_code=403, detail="No access to this workspace")
        
        config = await resolver.resolve(workspace_id)
        
        return {
            "show_trial_banner": await resolver.should_show_trial_banner(workspace_id),
            "show_upgrade_prompts": config.marketing_ui,
            "show_billing_ui": config.billing_enabled,
            "show_limits_warnings": config.limits_enabled,
            "show_stripe_elements": config.billing_enabled,
            "subscription_active": await resolver.is_subscription_active(workspace_id),
            "has_unlimited_access": config.has_unlimited_access
        }
    
    @workspace_mode_router.get("/{workspace_id}/mode/limits")
    async def get_workspace_limits(
        workspace_id: str,
        user: dict = Depends(get_current_user)
    ):
        """
        Get current limits and usage for workspace.
        Internal workspaces return unlimited.
        """
        # Verify access
        membership = await db.workspace_memberships.find_one({
            "user_id": user["id"],
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
        
        if not membership and user.get("tenant_id") != workspace_id:
            raise HTTPException(status_code=403, detail="No access to this workspace")
        
        config = await resolver.resolve(workspace_id)
        
        if config.has_unlimited_access:
            return {
                "unlimited": True,
                "limits": None,
                "usage": None
            }
        
        # Get current usage
        users_count = await db.users.count_documents({"tenant_id": workspace_id})
        artists_count = await db.artists.count_documents({"tenant_id": workspace_id})
        projects_count = await db.projects.count_documents({"tenant_id": workspace_id})
        
        return {
            "unlimited": False,
            "limits": config.feature_limits,
            "usage": {
                "users": users_count,
                "artists": artists_count,
                "projects": projects_count
            }
        }
    
    return workspace_mode_router, resolver


# ============== MIGRATION HELPER ==============

async def migrate_workspace_modes(db, laurent_email: str = "factorymaker.records@gmail.com"):
    """
    Non-breaking migration to add workspace_mode fields.
    
    Rules:
    - Existing tenant owned by Laurent → workspace_mode = internal
    - All others → workspace_mode = commercial
    - Default for new tenants = commercial
    """
    now = datetime.now(timezone.utc).isoformat()
    
    # Find Laurent's user
    laurent = await db.users.find_one({"email": laurent_email}, {"_id": 0})
    laurent_tenant_id = laurent.get("tenant_id") if laurent else None
    
    print(f"Migration: Laurent's tenant_id = {laurent_tenant_id}")
    
    migrated = {"internal": 0, "commercial": 0, "skipped": 0}
    
    # Get all tenants
    tenants = await db.tenants.find({}, {"_id": 0}).to_list(1000)
    
    for tenant in tenants:
        tenant_id = tenant.get("id")
        
        # Check if already migrated
        if tenant.get("workspace_mode"):
            migrated["skipped"] += 1
            print(f"  Skipped {tenant.get('name')}: already has mode {tenant.get('workspace_mode')}")
            continue
        
        # Determine mode
        if tenant_id == laurent_tenant_id:
            mode = WorkspaceMode.INTERNAL.value
            update = {
                "workspace_mode": mode,
                "billing_enabled": False,
                "limits_enabled": False,
                "marketing_ui": False,
                "mode_set_at": now
            }
            migrated["internal"] += 1
        else:
            mode = WorkspaceMode.COMMERCIAL.value
            update = {
                "workspace_mode": mode,
                "billing_enabled": True,
                "limits_enabled": True,
                "marketing_ui": True,
                "mode_set_at": now
            }
            migrated["commercial"] += 1
        
        await db.tenants.update_one(
            {"id": tenant_id},
            {"$set": update}
        )
        print(f"  Migrated {tenant.get('name')} → {mode}")
    
    return migrated
