# LabelOS Enterprise Core - Multi-tenant Isolation Layer
# Phase 1.1: Strict tenant isolation middleware
# 
# DESIGN PRINCIPLES:
# - Every request MUST have tenant context (except public routes)
# - No cross-tenant data leakage possible
# - Tenant validation at middleware level, not route level
# - Immutable tenant context in request state

from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional, Set, Callable
from datetime import datetime, timezone
import jwt
import os
import logging

logger = logging.getLogger("labelos.tenant")

# JWT Configuration (shared with auth)
JWT_SECRET = os.environ.get('JWT_SECRET', 'labelos-secret-key-change-in-production')
JWT_ALGORITHM = "HS256"

# Routes that don't require tenant context
PUBLIC_ROUTES: Set[str] = {
    # Health & version
    "/api/health",
    "/api/version",
    "/api/",
    
    # Authentication
    "/api/auth/login",
    "/api/auth/register",
    "/api/auth/refresh",
    "/api/auth/password-reset",
    "/api/auth/password-reset/confirm",
    "/api/auth/verify-email",
    
    # Public entry system
    "/api/entry/workspaces/lookup",
    "/api/entry/membership-status",
    
    # Billing (public plans)
    "/api/billing/plans",
    
    # Demo system (creates isolated tenant)
    "/api/demo/start",
    
    # Webhooks
    "/api/webhook/stripe",
    
    # Legal pages
    "/api/terms",
    "/api/privacy",
    
    # Database test (dev only)
    "/api/db/test"
}

# Routes that allow tenant_id = "pending" (new users without workspace)
PENDING_TENANT_ROUTES: Set[str] = {
    "/api/auth/me",
    "/api/auth/logout",
    "/api/auth/sessions",
    "/api/billing/plans",
    "/api/billing/checkout/subscription",
    "/api/billing/checkout/credits",
    "/api/billing/checkout/status",
    "/api/billing/status",
    "/api/billing/check-access",
    "/api/billing/create-workspace",
    "/api/entry/membership-status",
    "/api/entry/memberships/my-requests",
}


class TenantContext:
    """
    Immutable tenant context attached to each request.
    This is the single source of truth for tenant isolation.
    """
    __slots__ = ('_tenant_id', '_user_id', '_user_role', '_session_id', '_is_system', '_timestamp')
    
    def __init__(
        self,
        tenant_id: str,
        user_id: Optional[str] = None,
        user_role: Optional[str] = None,
        session_id: Optional[str] = None,
        is_system: bool = False
    ):
        object.__setattr__(self, '_tenant_id', tenant_id)
        object.__setattr__(self, '_user_id', user_id)
        object.__setattr__(self, '_user_role', user_role)
        object.__setattr__(self, '_session_id', session_id)
        object.__setattr__(self, '_is_system', is_system)
        object.__setattr__(self, '_timestamp', datetime.now(timezone.utc).isoformat())
    
    def __setattr__(self, name, value):
        raise AttributeError("TenantContext is immutable")
    
    def __delattr__(self, name):
        raise AttributeError("TenantContext is immutable")
    
    @property
    def tenant_id(self) -> str:
        return self._tenant_id
    
    @property
    def user_id(self) -> Optional[str]:
        return self._user_id
    
    @property
    def user_role(self) -> Optional[str]:
        return self._user_role
    
    @property
    def session_id(self) -> Optional[str]:
        return self._session_id
    
    @property
    def is_system(self) -> bool:
        return self._is_system
    
    @property
    def timestamp(self) -> str:
        return self._timestamp
    
    @property
    def is_super_admin(self) -> bool:
        return self._user_role == "super_admin"
    
    @property
    def is_pending(self) -> bool:
        return self._tenant_id == "pending"
    
    def to_dict(self) -> dict:
        return {
            "tenant_id": self._tenant_id,
            "user_id": self._user_id,
            "user_role": self._user_role,
            "session_id": self._session_id,
            "is_system": self._is_system,
            "timestamp": self._timestamp
        }
    
    def get_db_filter(self) -> dict:
        """
        Get MongoDB filter for tenant isolation.
        Super admins can see all data.
        """
        if self.is_super_admin:
            return {}
        return {"tenant_id": self._tenant_id}
    
    def __repr__(self):
        return f"TenantContext(tenant={self._tenant_id}, user={self._user_id}, role={self._user_role})"


def get_tenant_context(request: Request) -> TenantContext:
    """
    Get tenant context from request state.
    Raises HTTPException if not available.
    """
    context = getattr(request.state, 'tenant_context', None)
    if not context:
        raise HTTPException(
            status_code=401,
            detail="Tenant context not available. Authentication required."
        )
    return context


def require_tenant(request: Request) -> TenantContext:
    """
    Dependency that requires valid (non-pending) tenant context.
    Use for routes that need an active workspace.
    """
    context = get_tenant_context(request)
    if context.is_pending:
        raise HTTPException(
            status_code=403,
            detail="Active workspace required. Please complete subscription."
        )
    return context


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Enterprise-grade tenant isolation middleware.
    
    Every request passes through this middleware which:
    1. Extracts JWT token from Authorization header
    2. Validates token and extracts tenant_id
    3. Creates immutable TenantContext
    4. Attaches context to request.state
    5. Enforces tenant isolation at middleware level
    """
    
    async def dispatch(self, request: Request, call_next: Callable):
        path = request.url.path
        
        # Check if route is public
        if self._is_public_route(path):
            # Create system context for public routes
            request.state.tenant_context = TenantContext(
                tenant_id="system",
                is_system=True
            )
            return await call_next(request)
        
        # Extract and validate token
        auth_header = request.headers.get("Authorization", "")
        
        if not auth_header.startswith("Bearer "):
            # No token - check if route allows unauthenticated access
            if self._is_public_route(path):
                request.state.tenant_context = TenantContext(
                    tenant_id="system",
                    is_system=True
                )
                return await call_next(request)
            
            raise HTTPException(
                status_code=401,
                detail="Authentication required"
            )
        
        token = auth_header.split(" ")[1]
        
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Validate token type
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        # Extract tenant context
        tenant_id = payload.get("tenant_id")
        user_id = payload.get("sub")
        user_role = payload.get("role")
        session_id = payload.get("session_id")
        
        # Validate tenant_id
        if not tenant_id:
            raise HTTPException(
                status_code=401,
                detail="Invalid token: missing tenant context"
            )
        
        # Check if pending tenant is allowed for this route
        if tenant_id == "pending":
            if not self._allows_pending_tenant(path):
                raise HTTPException(
                    status_code=403,
                    detail="Active workspace required. Please complete subscription."
                )
        
        # Create immutable tenant context
        context = TenantContext(
            tenant_id=tenant_id,
            user_id=user_id,
            user_role=user_role,
            session_id=session_id
        )
        
        # Attach to request state
        request.state.tenant_context = context
        
        # Log tenant access (for audit trail)
        logger.debug(f"Tenant access: {context}")
        
        return await call_next(request)
    
    def _is_public_route(self, path: str) -> bool:
        """Check if route is public (no auth required)"""
        # Exact match
        if path in PUBLIC_ROUTES:
            return True
        
        # Prefix match for parametrized routes
        for public_path in PUBLIC_ROUTES:
            if path.startswith(public_path.rstrip("/")):
                return True
        
        return False
    
    def _allows_pending_tenant(self, path: str) -> bool:
        """Check if route allows pending tenant"""
        # Exact match
        if path in PENDING_TENANT_ROUTES:
            return True
        
        # Prefix match
        for pending_path in PENDING_TENANT_ROUTES:
            if path.startswith(pending_path.rstrip("/")):
                return True
        
        return False


class TenantQueryBuilder:
    """
    Safe query builder that enforces tenant isolation.
    Use this instead of manual query construction.
    """
    
    def __init__(self, context: TenantContext):
        self.context = context
    
    def filter(self, additional: dict = None) -> dict:
        """
        Build query filter with tenant isolation.
        Super admins bypass tenant filter.
        """
        base_filter = self.context.get_db_filter()
        
        if additional:
            return {**base_filter, **additional}
        
        return base_filter
    
    def filter_by_id(self, resource_id: str, id_field: str = "id") -> dict:
        """Get filter for specific resource by ID with tenant isolation"""
        return self.filter({id_field: resource_id})
    
    def insert_document(self, doc: dict) -> dict:
        """
        Prepare document for insertion with tenant_id.
        Automatically adds tenant_id and metadata.
        """
        if self.context.is_pending:
            raise ValueError("Cannot insert document with pending tenant")
        
        return {
            **doc,
            "tenant_id": self.context.tenant_id,
            "created_by": self.context.user_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
    
    def update_document(self, updates: dict) -> dict:
        """
        Prepare update with metadata.
        Adds updated_by and updated_at.
        """
        return {
            **updates,
            "updated_by": self.context.user_id,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }


# Helper function for routes that need tenant-isolated queries
def get_tenant_query(request: Request) -> TenantQueryBuilder:
    """
    Get a TenantQueryBuilder for the current request.
    Use this in routes instead of manual query construction.
    """
    context = get_tenant_context(request)
    return TenantQueryBuilder(context)


# Validation helpers
def validate_tenant_access(context: TenantContext, resource: dict) -> bool:
    """
    Validate that tenant context has access to resource.
    Returns True if access is allowed.
    """
    # Super admin has access to all
    if context.is_super_admin:
        return True
    
    # Resource must belong to same tenant
    resource_tenant = resource.get("tenant_id") or resource.get("workspace_id")
    return resource_tenant == context.tenant_id


def enforce_tenant_access(context: TenantContext, resource: dict, resource_type: str = "resource"):
    """
    Enforce tenant access. Raises HTTPException if not allowed.
    """
    if not validate_tenant_access(context, resource):
        logger.warning(
            f"Cross-tenant access attempt: user={context.user_id} "
            f"attempted to access {resource_type} from tenant={resource.get('tenant_id')}"
        )
        raise HTTPException(
            status_code=404,
            detail=f"{resource_type.capitalize()} not found"  # Don't reveal cross-tenant attempt
        )
