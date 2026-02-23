# LabelOS Enterprise - OpenAPI Documentation for Partners
# Phase: Enterprise Hardening
#
# DESIGN PRINCIPLES:
# - Clear, structured documentation
# - Partner-focused endpoints
# - Security best practices
# - SDKs generation ready

from fastapi import APIRouter, FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse, HTMLResponse
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
import json


# ============== OPENAPI METADATA ==============

OPENAPI_TAGS = [
    {
        "name": "Authentication",
        "description": "API authentication and authorization endpoints. All API requests require authentication via Bearer token or API key.",
    },
    {
        "name": "Artists",
        "description": "Manage artist profiles, contracts, and releases.",
    },
    {
        "name": "Releases",
        "description": "Digital music release management and distribution.",
    },
    {
        "name": "Finance",
        "description": "Financial operations, royalties, and reporting.",
    },
    {
        "name": "Analytics",
        "description": "Performance analytics and insights.",
    },
    {
        "name": "Webhooks",
        "description": "Event notifications and webhook management.",
    },
    {
        "name": "System",
        "description": "System health, versioning, and metadata.",
    },
]


# ============== RESPONSE SCHEMAS ==============

class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict] = Field(None, description="Additional error details")
    request_id: Optional[str] = Field(None, description="Request ID for support")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "invalid_request",
                "message": "The request body is missing required fields",
                "details": {"missing_fields": ["name", "email"]},
                "request_id": "req_abc123"
            }
        }


class PaginatedResponse(BaseModel):
    """Paginated list response"""
    data: List[Dict] = Field(..., description="List of items")
    total: int = Field(..., description="Total number of items")
    page: int = Field(..., description="Current page number")
    per_page: int = Field(..., description="Items per page")
    has_next: bool = Field(..., description="Whether there are more pages")


class HealthResponse(BaseModel):
    """API health check response"""
    status: str = Field(..., description="API status (healthy/degraded/unhealthy)")
    version: str = Field(..., description="API version")
    timestamp: str = Field(..., description="Server timestamp")


class RateLimitInfo(BaseModel):
    """Rate limit information"""
    limit: int = Field(..., description="Maximum requests allowed")
    remaining: int = Field(..., description="Remaining requests in window")
    reset: int = Field(..., description="Unix timestamp when limit resets")
    tier: str = Field(..., description="Your rate limit tier")


# ============== AUTHENTICATION SCHEMAS ==============

class APIKeyCreate(BaseModel):
    """Create API key request"""
    name: str = Field(..., description="Friendly name for the API key")
    scopes: List[str] = Field(
        default=["read"],
        description="Permission scopes: read, write, delete, admin"
    )
    expires_in_days: Optional[int] = Field(
        default=365,
        description="Key expiration in days (max 730)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Production Integration",
                "scopes": ["read", "write"],
                "expires_in_days": 365
            }
        }


class APIKeyResponse(BaseModel):
    """API key response"""
    id: str = Field(..., description="Key ID")
    key: str = Field(..., description="API key (only shown once)")
    name: str = Field(..., description="Key name")
    scopes: List[str] = Field(..., description="Permission scopes")
    created_at: str = Field(..., description="Creation timestamp")
    expires_at: str = Field(..., description="Expiration timestamp")


# ============== WEBHOOK SCHEMAS ==============

class WebhookEvent(str, Enum):
    """Available webhook events"""
    ARTIST_CREATED = "artist.created"
    ARTIST_UPDATED = "artist.updated"
    RELEASE_CREATED = "release.created"
    RELEASE_DELIVERED = "release.delivered"
    CONTRACT_SIGNED = "contract.signed"
    CONTRACT_EXPIRING = "contract.expiring"
    PAYMENT_RECEIVED = "payment.received"
    ROYALTY_CALCULATED = "royalty.calculated"


class WebhookCreate(BaseModel):
    """Create webhook subscription"""
    url: str = Field(..., description="HTTPS URL to receive events")
    events: List[WebhookEvent] = Field(..., description="Events to subscribe to")
    secret: Optional[str] = Field(None, description="Shared secret for signature verification")

    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://your-app.com/webhooks/labelos",
                "events": ["artist.created", "release.delivered"],
                "secret": "whsec_your_secret_key"
            }
        }


class WebhookPayload(BaseModel):
    """Webhook event payload"""
    id: str = Field(..., description="Event ID")
    type: str = Field(..., description="Event type")
    created_at: str = Field(..., description="Event timestamp")
    data: Dict = Field(..., description="Event data")

    class Config:
        json_schema_extra = {
            "example": {
                "id": "evt_abc123",
                "type": "release.delivered",
                "created_at": "2024-01-15T10:30:00Z",
                "data": {
                    "release_id": "rel_xyz789",
                    "title": "Album Title",
                    "delivery_status": "completed"
                }
            }
        }


# ============== OPENAPI GENERATOR ==============

def custom_openapi(app: FastAPI) -> Dict:
    """
    Generate custom OpenAPI schema for partners.
    """
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="LabelOS Partner API",
        version="1.0.0",
        description="""
# LabelOS Partner API

Welcome to the LabelOS Partner API documentation. This API provides programmatic access to LabelOS's music label management platform.

## Authentication

All API requests require authentication using either:

1. **Bearer Token** - For user-based access
   ```
   Authorization: Bearer <your_token>
   ```

2. **API Key** - For server-to-server integrations
   ```
   X-API-Key: <your_api_key>
   ```

## Rate Limiting

API requests are rate-limited based on your subscription tier:

| Tier | Requests/min | Requests/hour | Requests/day |
|------|--------------|---------------|--------------|
| Free | 30 | 300 | 1,000 |
| Pro | 100 | 2,000 | 10,000 |
| Business | 300 | 10,000 | 50,000 |
| Enterprise | 1,000 | 50,000 | 200,000 |

Rate limit headers are included in all responses:
- `X-RateLimit-Limit` - Your limit
- `X-RateLimit-Remaining` - Remaining requests
- `X-RateLimit-Reset` - Reset timestamp

## Versioning

The API is versioned via URL path (`/api/v1/`). Breaking changes are introduced in new major versions only.

Current version: **v1**

## Webhooks

Subscribe to real-time events via webhooks. All webhook payloads include an HMAC signature for verification.

## SDKs

Official SDKs are available for:
- Python: `pip install labelos`
- JavaScript: `npm install @labelos/sdk`

## Support

- Documentation: https://docs.labelos.io
- API Status: https://status.labelos.io
- Support: api-support@labelos.io
        """,
        routes=app.routes,
        tags=OPENAPI_TAGS,
    )
    
    # Add security schemes
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT token obtained from login endpoint"
        },
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "API key for server-to-server integration"
        }
    }
    
    # Add global security requirement
    openapi_schema["security"] = [
        {"BearerAuth": []},
        {"ApiKeyAuth": []}
    ]
    
    # Add servers
    openapi_schema["servers"] = [
        {
            "url": "https://api.labelos.io",
            "description": "Production server"
        },
        {
            "url": "https://sandbox.api.labelos.io",
            "description": "Sandbox server (for testing)"
        }
    ]
    
    # Add response schemas to components
    openapi_schema["components"]["schemas"]["ErrorResponse"] = ErrorResponse.model_json_schema()
    openapi_schema["components"]["schemas"]["PaginatedResponse"] = PaginatedResponse.model_json_schema()
    openapi_schema["components"]["schemas"]["HealthResponse"] = HealthResponse.model_json_schema()
    openapi_schema["components"]["schemas"]["RateLimitInfo"] = RateLimitInfo.model_json_schema()
    openapi_schema["components"]["schemas"]["WebhookPayload"] = WebhookPayload.model_json_schema()
    
    # Add common responses
    openapi_schema["components"]["responses"] = {
        "BadRequest": {
            "description": "Bad Request - Invalid input",
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                }
            }
        },
        "Unauthorized": {
            "description": "Unauthorized - Invalid or missing authentication",
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                }
            }
        },
        "Forbidden": {
            "description": "Forbidden - Insufficient permissions",
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                }
            }
        },
        "NotFound": {
            "description": "Not Found - Resource doesn't exist",
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                }
            }
        },
        "RateLimited": {
            "description": "Too Many Requests - Rate limit exceeded",
            "content": {
                "application/json": {
                    "schema": {"$ref": "#/components/schemas/ErrorResponse"}
                }
            },
            "headers": {
                "Retry-After": {
                    "description": "Seconds to wait before retrying",
                    "schema": {"type": "integer"}
                },
                "X-RateLimit-Limit": {
                    "description": "Request limit",
                    "schema": {"type": "integer"}
                },
                "X-RateLimit-Remaining": {
                    "description": "Remaining requests",
                    "schema": {"type": "integer"}
                }
            }
        }
    }
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema


# ============== DOCUMENTATION ROUTES ==============

def create_docs_router() -> APIRouter:
    """Create documentation router"""
    
    router = APIRouter(prefix="/api/v1/docs", tags=["Documentation"])
    
    @router.get("/openapi.json", include_in_schema=False)
    async def get_openapi_spec():
        """Get OpenAPI specification"""
        # This would return the app's OpenAPI schema
        return JSONResponse(content={
            "info": {
                "title": "LabelOS Partner API",
                "version": "1.0.0"
            },
            "openapi": "3.1.0"
        })
    
    @router.get("/changelog")
    async def get_changelog():
        """Get API changelog"""
        return {
            "versions": [
                {
                    "version": "1.0.0",
                    "date": "2024-01-01",
                    "changes": [
                        "Initial public API release",
                        "Artist management endpoints",
                        "Release management endpoints",
                        "Webhook subscriptions"
                    ]
                }
            ]
        }
    
    @router.get("/sdks")
    async def get_sdks():
        """Get SDK information"""
        return {
            "sdks": [
                {
                    "language": "Python",
                    "package": "labelos",
                    "install": "pip install labelos",
                    "repository": "https://github.com/labelos/python-sdk",
                    "documentation": "https://docs.labelos.io/sdk/python"
                },
                {
                    "language": "JavaScript/TypeScript",
                    "package": "@labelos/sdk",
                    "install": "npm install @labelos/sdk",
                    "repository": "https://github.com/labelos/js-sdk",
                    "documentation": "https://docs.labelos.io/sdk/javascript"
                }
            ]
        }
    
    @router.get("/webhooks/events")
    async def list_webhook_events():
        """List available webhook events"""
        return {
            "events": [
                {
                    "type": e.value,
                    "description": f"Triggered when {e.value.replace('.', ' ').replace('_', ' ')}"
                }
                for e in WebhookEvent
            ]
        }
    
    @router.get("/examples/{resource}")
    async def get_examples(resource: str):
        """Get example requests/responses for a resource"""
        examples = {
            "artist": {
                "create": {
                    "request": {
                        "stage_name": "Artist Name",
                        "legal_name": "John Doe",
                        "email": "artist@example.com",
                        "country": "FR"
                    },
                    "response": {
                        "id": "art_abc123",
                        "stage_name": "Artist Name",
                        "status": "active",
                        "created_at": "2024-01-15T10:30:00Z"
                    }
                }
            },
            "release": {
                "create": {
                    "request": {
                        "title": "Album Title",
                        "artist_id": "art_abc123",
                        "release_date": "2024-06-01",
                        "type": "album"
                    },
                    "response": {
                        "id": "rel_xyz789",
                        "title": "Album Title",
                        "status": "draft",
                        "created_at": "2024-01-15T10:30:00Z"
                    }
                }
            }
        }
        
        return examples.get(resource, {"error": "Resource not found"})
    
    return router


# ============== HTML DOCUMENTATION ==============

REDOC_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>LabelOS API Documentation</title>
    <meta charset="utf-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <link href="https://fonts.googleapis.com/css?family=Montserrat:300,400,700|Roboto:300,400,700" rel="stylesheet">
    <style>
        body { margin: 0; padding: 0; }
    </style>
</head>
<body>
    <redoc spec-url='/api/v1/docs/openapi.json'></redoc>
    <script src="https://cdn.redoc.ly/redoc/latest/bundles/redoc.standalone.js"></script>
</body>
</html>
"""


def create_html_docs_route(app: FastAPI):
    """Add HTML documentation route"""
    
    @app.get("/api/v1/docs", include_in_schema=False)
    async def get_redoc():
        """Serve ReDoc documentation"""
        return HTMLResponse(content=REDOC_HTML)


# ============== FACTORY ==============

def setup_partner_documentation(app: FastAPI, db):
    """
    Setup partner API documentation.
    """
    # Add custom OpenAPI schema
    app.openapi = lambda: custom_openapi(app)
    
    # Add documentation routes
    docs_router = create_docs_router()
    app.include_router(docs_router)
    
    # Add HTML docs
    create_html_docs_route(app)
    
    return docs_router
