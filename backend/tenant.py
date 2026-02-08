# Multi-tenant Data Layer for LabelOS SaaS
# Provides tenant isolation for all data operations
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone

class TenantService:
    """Service for tenant-isolated data operations"""
    
    def __init__(self, db, user: dict):
        self.db = db
        self.user = user
        self.tenant_id = user.get("tenant_id")
        self.role = user.get("role", "viewer")
        self.is_super_admin = self.role == "super_admin"
    
    def get_filter(self, additional_filter: dict = None) -> dict:
        """Get base filter with tenant isolation"""
        if self.is_super_admin:
            base_filter = {}
        else:
            base_filter = {"tenant_id": self.tenant_id}
        
        if additional_filter:
            base_filter.update(additional_filter)
        
        return base_filter
    
    def add_tenant_id(self, document: dict) -> dict:
        """Add tenant_id to a document before insert"""
        document["tenant_id"] = self.tenant_id
        return document
    
    async def find_one(self, collection: str, filter: dict, projection: dict = None) -> Optional[dict]:
        """Find one document with tenant isolation"""
        full_filter = self.get_filter(filter)
        if projection:
            projection["_id"] = 0
        else:
            projection = {"_id": 0}
        return await self.db[collection].find_one(full_filter, projection)
    
    async def find_many(self, collection: str, filter: dict = None, limit: int = 100, sort: list = None) -> List[dict]:
        """Find many documents with tenant isolation"""
        full_filter = self.get_filter(filter or {})
        cursor = self.db[collection].find(full_filter, {"_id": 0}).limit(limit)
        if sort:
            cursor = cursor.sort(sort)
        return await cursor.to_list(limit)
    
    async def insert_one(self, collection: str, document: dict) -> dict:
        """Insert one document with tenant_id"""
        doc = self.add_tenant_id(document.copy())
        doc["created_by"] = self.user.get("id")
        doc["created_at"] = datetime.now(timezone.utc).isoformat()
        doc["updated_at"] = datetime.now(timezone.utc).isoformat()
        await self.db[collection].insert_one(doc)
        doc.pop("_id", None)
        return doc
    
    async def update_one(self, collection: str, filter: dict, update: dict) -> bool:
        """Update one document with tenant isolation"""
        full_filter = self.get_filter(filter)
        update["updated_at"] = datetime.now(timezone.utc).isoformat()
        update["updated_by"] = self.user.get("id")
        result = await self.db[collection].update_one(full_filter, {"$set": update})
        return result.modified_count > 0
    
    async def delete_one(self, collection: str, filter: dict) -> bool:
        """Delete one document with tenant isolation"""
        full_filter = self.get_filter(filter)
        result = await self.db[collection].delete_one(full_filter)
        return result.deleted_count > 0
    
    async def count(self, collection: str, filter: dict = None) -> int:
        """Count documents with tenant isolation"""
        full_filter = self.get_filter(filter or {})
        return await self.db[collection].count_documents(full_filter)


# ============== TENANT MANAGEMENT ==============
async def get_tenant(db, tenant_id: str) -> Optional[dict]:
    """Get tenant by ID"""
    return await db.tenants.find_one({"id": tenant_id}, {"_id": 0})

async def get_tenant_limits(db, tenant_id: str) -> dict:
    """Get tenant's plan limits"""
    tenant = await get_tenant(db, tenant_id)
    if not tenant:
        return {"max_users": 1, "max_artists": 5, "max_projects": 10}
    
    settings = tenant.get("settings", {})
    plan = tenant.get("subscription_plan")
    
    # Default limits based on plan
    plan_limits = {
        None: {"max_users": 5, "max_artists": 10, "max_projects": 20},
        "starter": {"max_users": 5, "max_artists": 25, "max_projects": 50},
        "pro": {"max_users": 20, "max_artists": 100, "max_projects": 200},
        "enterprise": {"max_users": 100, "max_artists": 1000, "max_projects": 2000}
    }
    
    defaults = plan_limits.get(plan, plan_limits[None])
    return {**defaults, **settings}

async def check_tenant_limit(db, tenant_id: str, resource: str) -> tuple:
    """Check if tenant is within limits for a resource"""
    limits = await get_tenant_limits(db, tenant_id)
    
    resource_map = {
        "users": ("users", "max_users"),
        "artists": ("artists", "max_artists"),
        "projects": ("projects", "max_projects"),
    }
    
    if resource not in resource_map:
        return True, 0, 0
    
    collection, limit_key = resource_map[resource]
    current = await db[collection].count_documents({"tenant_id": tenant_id})
    max_allowed = limits.get(limit_key, 999999)
    
    return current < max_allowed, current, max_allowed


# ============== TEAM MANAGEMENT ==============
async def invite_team_member(db, tenant_id: str, email: str, role: str, invited_by: str) -> dict:
    """Create team invitation"""
    import uuid
    import secrets
    from datetime import timedelta
    
    # Check limits
    can_add, current, max_users = await check_tenant_limit(db, tenant_id, "users")
    if not can_add:
        raise Exception(f"User limit reached ({current}/{max_users})")
    
    # Check if user already exists
    existing = await db.users.find_one({"email": email, "tenant_id": tenant_id})
    if existing:
        raise Exception("User already in team")
    
    invitation = {
        "id": str(uuid.uuid4()),
        "tenant_id": tenant_id,
        "email": email,
        "role": role,
        "token": secrets.token_urlsafe(32),
        "invited_by": invited_by,
        "status": "pending",
        "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.invitations.insert_one(invitation)
    return invitation

async def accept_invitation(db, token: str, name: str, password: str) -> dict:
    """Accept team invitation and create user"""
    import uuid
    from auth_enhanced import hash_password
    
    invitation = await db.invitations.find_one({"token": token, "status": "pending"})
    if not invitation:
        raise Exception("Invalid or expired invitation")
    
    expires = datetime.fromisoformat(invitation["expires_at"])
    if expires < datetime.now(timezone.utc):
        raise Exception("Invitation expired")
    
    # Check if email already registered
    existing = await db.users.find_one({"email": invitation["email"]})
    if existing:
        raise Exception("Email already registered")
    
    # Create user
    user_id = str(uuid.uuid4())
    user = {
        "id": user_id,
        "email": invitation["email"],
        "name": name,
        "password": hash_password(password),
        "role": invitation["role"],
        "tenant_id": invitation["tenant_id"],
        "email_verified": True,  # Verified via invitation
        "subscription_status": "active",  # Inherits tenant subscription
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "invited_by": invitation["invited_by"]
    }
    
    await db.users.insert_one(user)
    
    # Mark invitation as accepted
    await db.invitations.update_one(
        {"token": token},
        {"$set": {"status": "accepted", "accepted_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    return user
