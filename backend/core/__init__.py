# LabelOS Enterprise Core
# Phase 1: Infrastructure & Security Foundation
#
# This module contains the foundational enterprise components:
# - Tenant isolation middleware
# - Event-driven architecture
# - RBAC permissions engine
# - Immutable audit logging
# - Rate limiting
# - API versioning
# - Cryptographic ledger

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

from .rate_limiter import (
    RateLimiterEngine,
    RateLimitTier,
    RateLimitMiddleware,
    TokenBucket,
    create_rate_limiter,
    create_rate_limit_dependency
)

from .api_versioning import (
    APIVersion,
    VersionStatus,
    VersionedAPIRouter,
    APIVersionMiddleware,
    DeprecationRegistry,
    APIMigrationGuide,
    setup_api_versioning,
    create_public_api_router,
    create_internal_api_router,
    VERSION_INFO
)

from .crypto_ledger import (
    CryptoLedger,
    LedgerEntry,
    LedgerEntryType,
    MerkleTree,
    MerkleBlock,
    VerificationProof,
    create_ledger_routes,
    create_crypto_ledger
)

from .openapi_docs import (
    setup_partner_documentation,
    create_docs_router,
    custom_openapi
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
    "audit_action",
    
    # Rate Limiting
    "RateLimiterEngine",
    "RateLimitTier",
    "RateLimitMiddleware",
    "TokenBucket",
    "create_rate_limiter",
    "create_rate_limit_dependency",
    
    # API Versioning
    "APIVersion",
    "VersionStatus",
    "VersionedAPIRouter",
    "APIVersionMiddleware",
    "DeprecationRegistry",
    "APIMigrationGuide",
    "setup_api_versioning",
    "create_public_api_router",
    "create_internal_api_router",
    "VERSION_INFO",
    
    # Crypto Ledger
    "CryptoLedger",
    "LedgerEntry",
    "LedgerEntryType",
    "MerkleTree",
    "MerkleBlock",
    "VerificationProof",
    "create_ledger_routes",
    "create_crypto_ledger",
    
    # OpenAPI Documentation
    "setup_partner_documentation",
    "create_docs_router",
    "custom_openapi"
]

__version__ = "1.1.0"
