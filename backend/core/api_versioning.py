# LabelOS Enterprise - API Versioning System
# Phase: Enterprise Hardening
#
# DESIGN PRINCIPLES:
# - Explicit version in URL (/api/v1/, /api/v2/)
# - Version negotiation via header (Accept-Version)
# - Deprecation warnings with sunset dates
# - Backward compatibility layer
# - Migration guides for breaking changes

from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional, Dict, List, Callable
from datetime import datetime, timezone, date
from enum import Enum
from functools import wraps
import logging
import re

logger = logging.getLogger("labelos.api_versioning")


# ============== VERSION DEFINITIONS ==============

class APIVersion(str, Enum):
    """Supported API versions"""
    V1 = "v1"
    V2 = "v2"  # Future
    
    @classmethod
    def current(cls) -> "APIVersion":
        return cls.V1
    
    @classmethod
    def supported(cls) -> List[str]:
        return [v.value for v in cls]


class VersionStatus(str, Enum):
    """Version lifecycle status"""
    CURRENT = "current"
    STABLE = "stable"
    DEPRECATED = "deprecated"
    SUNSET = "sunset"


# Version metadata
VERSION_INFO = {
    "v1": {
        "status": VersionStatus.CURRENT,
        "released": "2024-01-01",
        "sunset_date": None,
        "description": "Current stable API",
        "changelog_url": "/api/v1/changelog"
    },
    "v2": {
        "status": VersionStatus.STABLE,
        "released": None,  # Not yet released
        "sunset_date": None,
        "description": "Next generation API (preview)",
        "changelog_url": "/api/v2/changelog"
    }
}


# ============== DEPRECATION REGISTRY ==============

class DeprecationRegistry:
    """
    Track deprecated endpoints and features.
    """
    
    _deprecations: Dict[str, Dict] = {}
    
    @classmethod
    def register(
        cls,
        path: str,
        version: str,
        sunset_date: str,
        replacement: Optional[str] = None,
        reason: Optional[str] = None
    ):
        """Register a deprecated endpoint"""
        cls._deprecations[f"{version}:{path}"] = {
            "path": path,
            "version": version,
            "sunset_date": sunset_date,
            "replacement": replacement,
            "reason": reason,
            "registered_at": datetime.now(timezone.utc).isoformat()
        }
    
    @classmethod
    def get_deprecation(cls, path: str, version: str) -> Optional[Dict]:
        """Get deprecation info for a path"""
        return cls._deprecations.get(f"{version}:{path}")
    
    @classmethod
    def all_deprecations(cls) -> List[Dict]:
        """Get all registered deprecations"""
        return list(cls._deprecations.values())


# ============== VERSION ROUTER ==============

class VersionedAPIRouter(APIRouter):
    """
    API Router with built-in versioning support.
    """
    
    def __init__(
        self,
        version: APIVersion,
        *args,
        **kwargs
    ):
        self.api_version = version
        prefix = kwargs.pop("prefix", "")
        super().__init__(
            prefix=f"/api/{version.value}{prefix}",
            *args,
            **kwargs
        )
    
    def deprecated(
        self,
        sunset_date: str,
        replacement: Optional[str] = None,
        reason: Optional[str] = None
    ):
        """Decorator to mark an endpoint as deprecated"""
        def decorator(func):
            # Register deprecation
            path = getattr(func, "__path__", func.__name__)
            DeprecationRegistry.register(
                path=path,
                version=self.api_version.value,
                sunset_date=sunset_date,
                replacement=replacement,
                reason=reason
            )
            
            @wraps(func)
            async def wrapper(*args, **kwargs):
                response = await func(*args, **kwargs)
                # Add deprecation headers (handled by middleware)
                return response
            
            wrapper._deprecated = True
            wrapper._sunset_date = sunset_date
            wrapper._replacement = replacement
            return wrapper
        
        return decorator


# ============== MIDDLEWARE ==============

class APIVersionMiddleware(BaseHTTPMiddleware):
    """
    Middleware that handles API versioning.
    """
    
    VERSION_PATTERN = re.compile(r"/api/(v\d+)/")
    
    async def dispatch(self, request: Request, call_next):
        # Extract version from URL
        match = self.VERSION_PATTERN.match(request.url.path)
        
        if match:
            version = match.group(1)
            
            # Check if version is supported
            if version not in APIVersion.supported():
                return JSONResponse(
                    status_code=400,
                    content={
                        "error": "unsupported_api_version",
                        "message": f"API version '{version}' is not supported",
                        "supported_versions": APIVersion.supported(),
                        "current_version": APIVersion.current().value
                    }
                )
            
            # Check version status
            version_info = VERSION_INFO.get(version, {})
            status = version_info.get("status")
            
            # Store version in request state
            request.state.api_version = version
            
            # Process request
            response = await call_next(request)
            
            # Add version headers
            response.headers["X-API-Version"] = version
            response.headers["X-API-Version-Status"] = status.value if status else "unknown"
            
            # Add deprecation warning if applicable
            if status == VersionStatus.DEPRECATED:
                sunset = version_info.get("sunset_date", "unknown")
                response.headers["Deprecation"] = "true"
                response.headers["Sunset"] = sunset
                response.headers["X-Deprecation-Notice"] = (
                    f"This API version is deprecated and will be removed on {sunset}. "
                    f"Please migrate to {APIVersion.current().value}."
                )
            
            # Check for endpoint-specific deprecation
            deprecation = DeprecationRegistry.get_deprecation(
                request.url.path, version
            )
            if deprecation:
                response.headers["Deprecation"] = "true"
                response.headers["Sunset"] = deprecation["sunset_date"]
                if deprecation.get("replacement"):
                    response.headers["Link"] = (
                        f'<{deprecation["replacement"]}>; rel="successor-version"'
                    )
            
            return response
        
        # Non-versioned API paths (legacy support)
        if request.url.path.startswith("/api/"):
            # Add header indicating unversioned endpoint
            response = await call_next(request)
            response.headers["X-API-Version"] = "unversioned"
            response.headers["X-API-Version-Warning"] = (
                "This endpoint is not versioned. Consider using /api/v1/ prefix."
            )
            return response
        
        return await call_next(request)


# ============== PUBLIC API ROUTER ==============

def create_public_api_router(db) -> APIRouter:
    """
    Create the public API router (v1).
    This is the official external API for partners.
    """
    
    router = VersionedAPIRouter(
        version=APIVersion.V1,
        prefix="/public",
        tags=["public-api"]
    )
    
    @router.get("/info")
    async def api_info():
        """Get API information and version details"""
        return {
            "name": "LabelOS Public API",
            "version": APIVersion.current().value,
            "status": "stable",
            "documentation": "/api/v1/docs",
            "supported_versions": APIVersion.supported(),
            "version_details": VERSION_INFO
        }
    
    @router.get("/versions")
    async def list_versions():
        """List all API versions and their status"""
        return {
            "current": APIVersion.current().value,
            "supported": APIVersion.supported(),
            "versions": VERSION_INFO,
            "deprecations": DeprecationRegistry.all_deprecations()
        }
    
    @router.get("/health")
    async def public_health():
        """Public health check endpoint"""
        return {
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "version": APIVersion.current().value
        }
    
    return router


# ============== INTERNAL API ROUTER ==============

def create_internal_api_router(db) -> APIRouter:
    """
    Create the internal API router.
    Higher rate limits, no public documentation.
    """
    
    router = VersionedAPIRouter(
        version=APIVersion.V1,
        prefix="/internal",
        tags=["internal-api"]
    )
    
    @router.get("/status")
    async def internal_status():
        """Internal system status"""
        return {
            "status": "operational",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "internal": True
        }
    
    return router


# ============== MIGRATION HELPERS ==============

class APIMigrationGuide:
    """
    Helper for API version migrations.
    """
    
    @staticmethod
    def v1_to_v2() -> Dict:
        """Migration guide from v1 to v2"""
        return {
            "from_version": "v1",
            "to_version": "v2",
            "breaking_changes": [
                # Add breaking changes here when v2 is released
            ],
            "deprecated_endpoints": DeprecationRegistry.all_deprecations(),
            "new_features": [
                # Add new v2 features here
            ],
            "migration_steps": [
                "1. Update API base URL from /api/v1/ to /api/v2/",
                "2. Review breaking changes above",
                "3. Update client code for changed response formats",
                "4. Test thoroughly in staging environment",
                "5. Deploy to production"
            ]
        }


# ============== FACTORY ==============

def setup_api_versioning(app, db):
    """
    Setup API versioning for the application.
    """
    
    # Add middleware
    app.add_middleware(APIVersionMiddleware)
    
    # Create and include routers
    public_router = create_public_api_router(db)
    internal_router = create_internal_api_router(db)
    
    app.include_router(public_router)
    app.include_router(internal_router)
    
    logger.info(f"API versioning initialized. Current version: {APIVersion.current().value}")
    
    return {
        "public_router": public_router,
        "internal_router": internal_router
    }
