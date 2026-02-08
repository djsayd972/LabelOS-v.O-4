# Super Admin Panel for LabelOS SaaS Platform
# Platform-level administration for super admins only
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timezone, timedelta
from auth_enhanced import decode_token, require_roles

admin_router = APIRouter(prefix="/api/admin", tags=["admin"])
security = HTTPBearer(auto_error=False)

# ============== MODELS ==============
class PlatformStats(BaseModel):
    total_tenants: int
    total_users: int
    active_subscriptions: int
    trial_users: int
    total_artists: int
    total_projects: int
    total_revenue_estimate: float
    new_users_today: int
    new_users_week: int

class TenantOverview(BaseModel):
    id: str
    name: str
    owner_email: str
    user_count: int
    subscription_status: str
    subscription_plan: Optional[str]
    created_at: datetime

class UserOverview(BaseModel):
    id: str
    email: str
    name: str
    role: str
    tenant_name: str
    subscription_status: str
    last_login: Optional[datetime]
    created_at: datetime

# ============== ADMIN ROUTES FACTORY ==============
def create_admin_routes(db):
    
    @admin_router.get("/stats", response_model=PlatformStats)
    async def get_platform_stats(_: dict = Depends(require_roles("super_admin"))):
        """Get platform-wide statistics (super admin only)"""
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=7)
        
        total_tenants = await db.tenants.count_documents({})
        total_users = await db.users.count_documents({})
        active_subs = await db.users.count_documents({"subscription_status": "active"})
        trial_users = await db.users.count_documents({"subscription_status": "trialing"})
        total_artists = await db.artists.count_documents({})
        total_projects = await db.projects.count_documents({})
        
        new_today = await db.users.count_documents({
            "created_at": {"$gte": today_start.isoformat()}
        })
        new_week = await db.users.count_documents({
            "created_at": {"$gte": week_start.isoformat()}
        })
        
        # Estimate revenue (simplified)
        plan_prices = {"starter": 29, "pro": 79, "enterprise": 199}
        revenue = 0
        async for user in db.users.find({"subscription_status": "active"}):
            plan = user.get("subscription_plan")
            if plan in plan_prices:
                revenue += plan_prices[plan]
        
        return PlatformStats(
            total_tenants=total_tenants,
            total_users=total_users,
            active_subscriptions=active_subs,
            trial_users=trial_users,
            total_artists=total_artists,
            total_projects=total_projects,
            total_revenue_estimate=revenue,
            new_users_today=new_today,
            new_users_week=new_week
        )
    
    @admin_router.get("/tenants", response_model=List[TenantOverview])
    async def list_tenants(
        status: Optional[str] = None,
        limit: int = 100,
        _: dict = Depends(require_roles("super_admin"))
    ):
        """List all tenants (super admin only)"""
        query = {}
        if status:
            query["subscription_status"] = status
        
        tenants = await db.tenants.find(query, {"_id": 0}).limit(limit).to_list(limit)
        result = []
        
        for tenant in tenants:
            owner = await db.users.find_one({"id": tenant.get("owner_id")})
            user_count = await db.users.count_documents({"tenant_id": tenant["id"]})
            
            result.append(TenantOverview(
                id=tenant["id"],
                name=tenant["name"],
                owner_email=owner["email"] if owner else "Unknown",
                user_count=user_count,
                subscription_status=tenant.get("subscription_status", "none"),
                subscription_plan=tenant.get("subscription_plan"),
                created_at=datetime.fromisoformat(tenant["created_at"])
            ))
        
        return result
    
    @admin_router.get("/tenants/{tenant_id}")
    async def get_tenant_details(
        tenant_id: str,
        _: dict = Depends(require_roles("super_admin"))
    ):
        """Get detailed tenant info (super admin only)"""
        tenant = await db.tenants.find_one({"id": tenant_id}, {"_id": 0})
        if not tenant:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        # Get users
        users = await db.users.find(
            {"tenant_id": tenant_id},
            {"_id": 0, "password": 0}
        ).to_list(100)
        
        # Get resource counts
        artists_count = await db.artists.count_documents({"tenant_id": tenant_id})
        projects_count = await db.projects.count_documents({"tenant_id": tenant_id})
        documents_count = await db.documents.count_documents({"tenant_id": tenant_id})
        
        return {
            "tenant": tenant,
            "users": users,
            "resources": {
                "artists": artists_count,
                "projects": projects_count,
                "documents": documents_count
            }
        }
    
    @admin_router.patch("/tenants/{tenant_id}")
    async def update_tenant(
        tenant_id: str,
        updates: dict,
        _: dict = Depends(require_roles("super_admin"))
    ):
        """Update tenant settings (super admin only)"""
        allowed_fields = ["name", "subscription_status", "subscription_plan", "settings"]
        update_data = {k: v for k, v in updates.items() if k in allowed_fields}
        
        if not update_data:
            raise HTTPException(status_code=400, detail="No valid fields to update")
        
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        result = await db.tenants.update_one(
            {"id": tenant_id},
            {"$set": update_data}
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Tenant not found")
        
        return {"message": "Tenant updated"}
    
    @admin_router.get("/users", response_model=List[UserOverview])
    async def list_all_users(
        role: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 100,
        _: dict = Depends(require_roles("super_admin"))
    ):
        """List all users across tenants (super admin only)"""
        query = {}
        if role:
            query["role"] = role
        if status:
            query["subscription_status"] = status
        
        users = await db.users.find(query, {"_id": 0, "password": 0}).limit(limit).to_list(limit)
        result = []
        
        for user in users:
            tenant = await db.tenants.find_one({"id": user.get("tenant_id")})
            result.append(UserOverview(
                id=user["id"],
                email=user["email"],
                name=user["name"],
                role=user["role"],
                tenant_name=tenant["name"] if tenant else "Unknown",
                subscription_status=user.get("subscription_status", "none"),
                last_login=datetime.fromisoformat(user["last_login"]) if user.get("last_login") else None,
                created_at=datetime.fromisoformat(user["created_at"])
            ))
        
        return result
    
    @admin_router.patch("/users/{user_id}")
    async def admin_update_user(
        user_id: str,
        updates: dict,
        _: dict = Depends(require_roles("super_admin"))
    ):
        """Update any user (super admin only)"""
        allowed_fields = ["role", "subscription_status", "email_verified"]
        update_data = {k: v for k, v in updates.items() if k in allowed_fields}
        
        if not update_data:
            raise HTTPException(status_code=400, detail="No valid fields to update")
        
        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        result = await db.users.update_one({"id": user_id}, {"$set": update_data})
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": "User updated"}
    
    @admin_router.delete("/users/{user_id}")
    async def admin_delete_user(
        user_id: str,
        admin_payload: dict = Depends(require_roles("super_admin"))
    ):
        """Delete any user (super admin only)"""
        # Prevent self-deletion
        if admin_payload.get("sub") == user_id:
            raise HTTPException(status_code=400, detail="Cannot delete yourself")
        
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Check if user is tenant owner
        tenant = await db.tenants.find_one({"owner_id": user_id})
        if tenant:
            raise HTTPException(status_code=400, detail="Cannot delete tenant owner. Delete tenant first.")
        
        # Delete user's sessions
        await db.sessions.delete_many({"user_id": user_id})
        
        # Delete user
        await db.users.delete_one({"id": user_id})
        
        return {"message": "User deleted"}
    
    @admin_router.get("/subscriptions")
    async def get_subscription_overview(_: dict = Depends(require_roles("super_admin"))):
        """Get subscription analytics (super admin only)"""
        pipeline = [
            {"$group": {
                "_id": "$subscription_status",
                "count": {"$sum": 1}
            }}
        ]
        
        by_status = {}
        async for doc in db.users.aggregate(pipeline):
            by_status[doc["_id"] or "none"] = doc["count"]
        
        plan_pipeline = [
            {"$match": {"subscription_status": "active"}},
            {"$group": {
                "_id": "$subscription_plan",
                "count": {"$sum": 1}
            }}
        ]
        
        by_plan = {}
        async for doc in db.users.aggregate(plan_pipeline):
            by_plan[doc["_id"] or "none"] = doc["count"]
        
        return {
            "by_status": by_status,
            "by_plan": by_plan
        }
    
    @admin_router.get("/activity")
    async def get_recent_activity(
        limit: int = 50,
        _: dict = Depends(require_roles("super_admin"))
    ):
        """Get recent platform activity (super admin only)"""
        # Get recent registrations
        recent_users = await db.users.find(
            {},
            {"_id": 0, "password": 0, "verification_token": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        # Get recent logins
        recent_sessions = await db.sessions.find(
            {},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return {
            "recent_registrations": recent_users[:20],
            "recent_logins": recent_sessions[:30]
        }
    
    return admin_router
