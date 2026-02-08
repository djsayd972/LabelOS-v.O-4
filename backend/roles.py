# Roles and RBAC module for LabelOS SaaS
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from functools import wraps
from auth import decode_token, security

# ============== ROLE DEFINITIONS ==============
ROLES = {
    "admin": {
        "level": 100,
        "permissions": ["read", "write", "delete", "manage_users", "manage_billing", "manage_settings"]
    },
    "manager": {
        "level": 50,
        "permissions": ["read", "write", "delete"]
    },
    "viewer": {
        "level": 10,
        "permissions": ["read"]
    }
}

# ============== PERMISSION CHECKS ==============
def has_permission(role: str, permission: str) -> bool:
    """Check if role has specific permission"""
    role_data = ROLES.get(role, ROLES["viewer"])
    return permission in role_data["permissions"]

def has_role_level(role: str, min_level: int) -> bool:
    """Check if role meets minimum level"""
    role_data = ROLES.get(role, ROLES["viewer"])
    return role_data["level"] >= min_level

# ============== ROLE DEPENDENCIES ==============
def require_permission(permission: str):
    """Dependency to require specific permission"""
    async def permission_checker(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        role = payload.get("role", "viewer")
        
        if not has_permission(role, permission):
            raise HTTPException(
                status_code=403, 
                detail=f"Permission '{permission}' required"
            )
        
        return payload
    return permission_checker

def require_roles(*roles):
    """Dependency to require one of specified roles"""
    async def role_checker(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user_role = payload.get("role", "viewer")
        
        if user_role not in roles:
            raise HTTPException(
                status_code=403, 
                detail=f"Required role: {', '.join(roles)}"
            )
        
        return payload
    return role_checker

def require_admin():
    """Dependency to require admin role"""
    return require_roles("admin")

def require_write_access():
    """Dependency to require write permission"""
    return require_permission("write")

def require_delete_access():
    """Dependency to require delete permission"""
    return require_permission("delete")

# ============== USER MANAGEMENT (Admin only) ==============
def create_user_management_routes(db):
    from fastapi import APIRouter
    from pydantic import BaseModel
    from typing import Optional, List
    from datetime import datetime, timezone
    
    users_router = APIRouter(prefix="/api/users", tags=["users"])
    
    class UserUpdate(BaseModel):
        name: Optional[str] = None
        role: Optional[str] = None
        subscription_status: Optional[str] = None
    
    class UserListResponse(BaseModel):
        id: str
        email: str
        name: str
        role: str
        subscription_status: str
        created_at: str
    
    @users_router.get("/", response_model=List[UserListResponse])
    async def list_users(
        _: dict = Depends(require_admin())
    ):
        """List all users (admin only)"""
        users = await db.users.find({}, {"_id": 0, "password": 0}).to_list(1000)
        return users
    
    @users_router.get("/{user_id}")
    async def get_user(
        user_id: str,
        _: dict = Depends(require_admin())
    ):
        """Get user details (admin only)"""
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    
    @users_router.patch("/{user_id}")
    async def update_user(
        user_id: str,
        data: UserUpdate,
        _: dict = Depends(require_admin())
    ):
        """Update user (admin only)"""
        user = await db.users.find_one({"id": user_id})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        update_data = {}
        if data.name:
            update_data["name"] = data.name
        if data.role and data.role in ROLES:
            update_data["role"] = data.role
        if data.subscription_status:
            update_data["subscription_status"] = data.subscription_status
        
        if update_data:
            update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
            await db.users.update_one({"id": user_id}, {"$set": update_data})
        
        updated = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        return updated
    
    @users_router.delete("/{user_id}")
    async def delete_user(
        user_id: str,
        admin: dict = Depends(require_admin())
    ):
        """Delete user (admin only)"""
        # Prevent self-deletion
        if admin["sub"] == user_id:
            raise HTTPException(status_code=400, detail="Cannot delete yourself")
        
        result = await db.users.delete_one({"id": user_id})
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {"message": "User deleted"}
    
    return users_router
