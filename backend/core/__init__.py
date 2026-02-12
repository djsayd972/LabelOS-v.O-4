# LabelOS Enterprise Core
# Phase 1: Infrastructure & Security Foundation
#
# This module contains the foundational enterprise components:
# - Tenant isolation middleware
# - Event-driven architecture
# - RBAC permissions engine
# - Immutable audit logging

from .tenant import (
    TenantContext,
    TenantMiddleware,
    TenantQueryBuilder,
    get_tenant_context,
    require_tenant,
    get_tenant_query,
    validate_tenant_access,
    enforce_tenant_access,
    PUBLIC_ROUTES,
    PENDING_TENANT_ROUTES
)

from .events import (
    EventBus,
    Event,
    EventType,
    EventCategory,
    EventConsumer,
    AuditLogConsumer,
    NotificationConsumer,
    ActivityFeedConsumer,
    create_event_bus
)

from .rbac import (
    RBACEngine,
    RoleDefinition,
    Module,
    ActionType,
    AccessScope,
    PermissionLevel,
    DEFAULT_ROLES,
    RESTRICTED_FIELDS,
    create_rbac_engine
)

from .audit import (
    ImmutableAuditService,
    AuditEntry,
    AuditCategory,
    AuditSeverity,
    create_audit_service,
    audit_action
)

__all__ = [
    # Tenant
    "TenantContext",
    "TenantMiddleware", 
    "TenantQueryBuilder",
    "get_tenant_context",
    "require_tenant",
    "get_tenant_query",
    "validate_tenant_access",
    "enforce_tenant_access",
    "PUBLIC_ROUTES",
    "PENDING_TENANT_ROUTES",
    
    # Events
    "EventBus",
    "Event",
    "EventType",
    "EventCategory",
    "EventConsumer",
    "AuditLogConsumer",
    "NotificationConsumer", 
    "ActivityFeedConsumer",
    "create_event_bus",
    
    # RBAC
    "RBACEngine",
    "RoleDefinition",
    "Module",
    "ActionType",
    "AccessScope",
    "PermissionLevel",
    "DEFAULT_ROLES",
    "RESTRICTED_FIELDS",
    "create_rbac_engine",
    
    # Audit
    "ImmutableAuditService",
    "AuditEntry",
    "AuditCategory",
    "AuditSeverity",
    "create_audit_service",
    "audit_action"
]

__version__ = "1.0.0"
