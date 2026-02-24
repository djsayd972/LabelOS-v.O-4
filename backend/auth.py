# Auth module for LabelOS SaaS
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import os
import uuid
import logging

# JWT Configuration - Use default for development/testing, production should set it
JWT_SECRET = os.environ.get('JWT_SECRET', 'labelos-dev-secret-change-in-production')
if JWT_SECRET == 'labelos-dev-secret-change-in-production':
    logging.getLogger(__name__).warning("⚠️ Using default JWT_SECRET - set JWT_SECRET env var in production!")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

auth_router = APIRouter(prefix="/api/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)

# ============== MODELS ==============
class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    name: str = Field(..., min_length=2)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    subscription_status: str
    created_at: datetime

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6)

# ============== HELPER FUNCTIONS ==============
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(user_id: str, email: str, role: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS),
        "iat": datetime.now(timezone.utc)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# ============== AUTH DEPENDENCY ==============
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db=None):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    
    if db:
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    
    return {
        "id": user_id,
        "email": payload.get("email"),
        "role": payload.get("role")
    }

async def get_optional_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        return {
            "id": payload.get("sub"),
            "email": payload.get("email"),
            "role": payload.get("role")
        }
    except:
        return None

# ============== ROLE CHECKER ==============
def require_role(allowed_roles: list):
    async def role_checker(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        role = payload.get("role", "viewer")
        
        if role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        return payload
    return role_checker

# ============== SUBSCRIPTION CHECKER ==============
def require_active_subscription():
    async def subscription_checker(credentials: HTTPAuthorizationCredentials = Depends(security), db=None):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user_id = payload.get("sub")
        
        if db:
            user = await db.users.find_one({"id": user_id})
            if user and user.get("subscription_status") not in ["active", "trialing"]:
                raise HTTPException(
                    status_code=402, 
                    detail="Active subscription required",
                    headers={"X-Subscription-Required": "true"}
                )
        
        return payload
    return subscription_checker

# ============== AUTH ROUTES FACTORY ==============
def create_auth_routes(db):
    
    @auth_router.post("/register", response_model=TokenResponse)
    async def register(user_data: UserRegister):
        # Check if user exists
        existing = await db.users.find_one({"email": user_data.email})
        if existing:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Create user
        user = {
            "id": str(uuid.uuid4()),
            "email": user_data.email,
            "name": user_data.name,
            "password": hash_password(user_data.password),
            "role": "admin",  # First user is admin, others are viewers by default
            "subscription_status": "trialing",  # 14-day trial
            "trial_ends_at": (datetime.now(timezone.utc) + timedelta(days=14)).isoformat(),
            "stripe_customer_id": None,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        # Check if this is the first user
        user_count = await db.users.count_documents({})
        if user_count > 0:
            user["role"] = "viewer"
        
        await db.users.insert_one(user)
        
        # Create token
        token = create_access_token(user["id"], user["email"], user["role"])
        
        return TokenResponse(
            access_token=token,
            user=UserResponse(
                id=user["id"],
                email=user["email"],
                name=user["name"],
                role=user["role"],
                subscription_status=user["subscription_status"],
                created_at=datetime.fromisoformat(user["created_at"])
            )
        )
    
    @auth_router.post("/login", response_model=TokenResponse)
    async def login(credentials: UserLogin):
        user = await db.users.find_one({"email": credentials.email})
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not verify_password(credentials.password, user["password"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        # Check trial expiration
        if user.get("subscription_status") == "trialing":
            trial_ends = datetime.fromisoformat(user.get("trial_ends_at", datetime.now(timezone.utc).isoformat()))
            if trial_ends < datetime.now(timezone.utc):
                await db.users.update_one(
                    {"id": user["id"]},
                    {"$set": {"subscription_status": "expired"}}
                )
                user["subscription_status"] = "expired"
        
        token = create_access_token(user["id"], user["email"], user["role"])
        
        return TokenResponse(
            access_token=token,
            user=UserResponse(
                id=user["id"],
                email=user["email"],
                name=user["name"],
                role=user["role"],
                subscription_status=user["subscription_status"],
                created_at=datetime.fromisoformat(user["created_at"])
            )
        )
    
    @auth_router.get("/me", response_model=UserResponse)
    async def get_me(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            subscription_status=user["subscription_status"],
            created_at=datetime.fromisoformat(user["created_at"])
        )
    
    @auth_router.post("/logout")
    async def logout():
        # JWT is stateless, client just removes token
        return {"message": "Logged out successfully"}
    
    @auth_router.put("/change-password")
    async def change_password(
        data: PasswordChange,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]})
        
        if not verify_password(data.current_password, user["password"]):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        
        await db.users.update_one(
            {"id": payload["sub"]},
            {"$set": {
                "password": hash_password(data.new_password),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {"message": "Password changed successfully"}
    
    return auth_router
