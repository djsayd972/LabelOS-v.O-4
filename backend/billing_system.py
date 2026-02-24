# LabelOS Billing System
# Stripe integration for subscriptions + credits
# Mandatory card registration before workspace access

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import os
import logging
from dotenv import load_dotenv

load_dotenv()

# Conditional import for emergentintegrations
try:
    from emergentintegrations.payments.stripe.checkout import (
        StripeCheckout, 
        CheckoutSessionResponse, 
        CheckoutStatusResponse, 
        CheckoutSessionRequest
    )
    STRIPE_IMPORTS_AVAILABLE = True
except ImportError:
    logging.getLogger(__name__).warning("emergentintegrations not available - billing_system will use mock mode")
    StripeCheckout = None
    CheckoutSessionResponse = None
    CheckoutStatusResponse = None
    CheckoutSessionRequest = None
    STRIPE_IMPORTS_AVAILABLE = False

billing_router = APIRouter(prefix="/api/billing", tags=["billing"])
webhook_router = APIRouter(tags=["webhooks"])
security = HTTPBearer(auto_error=False)

STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY', 'sk_test_emergent')
BILLING_SYSTEM_ENABLED = bool(STRIPE_API_KEY) and STRIPE_IMPORTS_AVAILABLE

# ============== SUBSCRIPTION PLANS ==============

class PlanType(str, Enum):
    TRIAL = "trial"          # 3 days with card
    STARTER = "starter"      # Monthly basic
    PRO = "pro"              # Monthly pro
    ENTERPRISE = "enterprise" # Annual

SUBSCRIPTION_PLANS = {
    "trial": {
        "name": "Essai Gratuit",
        "description": "3 jours d'accès complet",
        "price": 0.0,
        "currency": "eur",
        "duration_days": 3,
        "features": ["Accès complet", "3 jours", "Carte bancaire requise"],
        "requires_card": True,
        "is_trial": True
    },
    "starter": {
        "name": "Starter",
        "description": "Pour les labels indépendants",
        "price": 29.00,
        "currency": "eur",
        "duration_days": 30,
        "features": ["5 utilisateurs", "10 artistes", "Support email"],
        "requires_card": True,
        "is_trial": False
    },
    "pro": {
        "name": "Pro",
        "description": "Pour les labels en croissance",
        "price": 79.00,
        "currency": "eur",
        "duration_days": 30,
        "features": ["15 utilisateurs", "50 artistes", "Support prioritaire", "API access"],
        "requires_card": True,
        "is_trial": False
    },
    "enterprise": {
        "name": "Enterprise",
        "description": "Pour les grandes structures",
        "price": 790.00,
        "currency": "eur",
        "duration_days": 365,
        "features": ["Utilisateurs illimités", "Artistes illimités", "Support dédié", "SLA"],
        "requires_card": True,
        "is_trial": False
    }
}

# ============== CREDIT PACKAGES ==============

CREDIT_PACKAGES = {
    "small": {
        "name": "Pack 100 Crédits",
        "credits": 100,
        "price": 10.00,
        "currency": "eur",
        "bonus": 0
    },
    "medium": {
        "name": "Pack 500 Crédits",
        "credits": 500,
        "price": 45.00,
        "currency": "eur",
        "bonus": 50  # 10% bonus
    },
    "large": {
        "name": "Pack 1000 Crédits",
        "credits": 1000,
        "price": 80.00,
        "currency": "eur",
        "bonus": 200  # 20% bonus
    }
}

# ============== MODELS ==============

class SubscriptionCheckoutRequest(BaseModel):
    plan_id: str = Field(..., description="Plan ID: trial, starter, pro, enterprise")
    origin_url: str = Field(..., description="Frontend origin URL")

class CreditCheckoutRequest(BaseModel):
    package_id: str = Field(..., description="Package ID: small, medium, large")
    origin_url: str = Field(..., description="Frontend origin URL")

class CheckoutResponse(BaseModel):
    checkout_url: str
    session_id: str
    plan_name: str
    amount: float
    currency: str

class SubscriptionStatus(BaseModel):
    has_active_subscription: bool
    plan: Optional[str]
    status: str
    expires_at: Optional[str]
    credits_balance: int
    card_registered: bool

# ============== ROUTE FACTORY ==============

def create_billing_routes(db):
    from auth_enhanced import decode_token
    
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
    
    async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            return None
        try:
            payload = decode_token(credentials.credentials)
            user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
            return user
        except:
            return None
    
    # ============== GET PLANS ==============
    
    @billing_router.get("/plans")
    async def get_plans():
        """Get all subscription plans"""
        return {
            "plans": [
                {"id": k, **v} for k, v in SUBSCRIPTION_PLANS.items()
            ],
            "credit_packages": [
                {"id": k, **v} for k, v in CREDIT_PACKAGES.items()
            ]
        }
    
    # ============== SUBSCRIPTION STATUS ==============
    
    @billing_router.get("/status", response_model=SubscriptionStatus)
    async def get_subscription_status(user: dict = Depends(get_current_user)):
        """Get current user's subscription status"""
        # Get user's subscription data
        subscription = await db.subscriptions.find_one(
            {"user_id": user["id"], "status": {"$in": ["active", "trialing"]}},
            {"_id": 0}
        )
        
        # Get credit balance
        credits = await db.user_credits.find_one(
            {"user_id": user["id"]},
            {"_id": 0}
        )
        
        # Check card registration
        card_registered = user.get("stripe_customer_id") is not None
        
        if subscription:
            return SubscriptionStatus(
                has_active_subscription=True,
                plan=subscription.get("plan_id"),
                status=subscription.get("status"),
                expires_at=subscription.get("expires_at"),
                credits_balance=credits.get("balance", 0) if credits else 0,
                card_registered=card_registered
            )
        
        return SubscriptionStatus(
            has_active_subscription=False,
            plan=None,
            status="none",
            expires_at=None,
            credits_balance=credits.get("balance", 0) if credits else 0,
            card_registered=card_registered
        )
    
    # ============== CREATE SUBSCRIPTION CHECKOUT ==============
    
    @billing_router.post("/checkout/subscription", response_model=CheckoutResponse)
    async def create_subscription_checkout(
        request: Request,
        data: SubscriptionCheckoutRequest,
        user: dict = Depends(get_current_user)
    ):
        """Create Stripe checkout session for subscription"""
        plan = SUBSCRIPTION_PLANS.get(data.plan_id)
        if not plan:
            raise HTTPException(status_code=400, detail="Invalid plan ID")
        
        # Build URLs
        success_url = f"{data.origin_url}/billing/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{data.origin_url}/pricing"
        
        # Initialize Stripe
        host_url = str(request.base_url)
        webhook_url = f"{host_url}api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        # For trial, we create a $0 checkout but require card for future billing
        # For paid plans, charge immediately
        amount = plan["price"] if not plan.get("is_trial") else 1.00  # Minimum for card validation
        
        checkout_request = CheckoutSessionRequest(
            amount=amount,
            currency=plan["currency"],
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": user["id"],
                "user_email": user["email"],
                "plan_id": data.plan_id,
                "type": "subscription",
                "is_trial": str(plan.get("is_trial", False))
            }
        )
        
        session = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Create pending transaction record
        transaction = {
            "id": str(uuid.uuid4()),
            "session_id": session.session_id,
            "user_id": user["id"],
            "user_email": user["email"],
            "type": "subscription",
            "plan_id": data.plan_id,
            "amount": amount,
            "currency": plan["currency"],
            "status": "pending",
            "payment_status": "initiated",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.payment_transactions.insert_one(transaction)
        
        return CheckoutResponse(
            checkout_url=session.url,
            session_id=session.session_id,
            plan_name=plan["name"],
            amount=amount,
            currency=plan["currency"]
        )
    
    # ============== CREATE CREDIT CHECKOUT ==============
    
    @billing_router.post("/checkout/credits", response_model=CheckoutResponse)
    async def create_credit_checkout(
        request: Request,
        data: CreditCheckoutRequest,
        user: dict = Depends(get_current_user)
    ):
        """Create Stripe checkout session for credits"""
        package = CREDIT_PACKAGES.get(data.package_id)
        if not package:
            raise HTTPException(status_code=400, detail="Invalid package ID")
        
        # Build URLs
        success_url = f"{data.origin_url}/billing/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{data.origin_url}/pricing"
        
        # Initialize Stripe
        host_url = str(request.base_url)
        webhook_url = f"{host_url}api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        checkout_request = CheckoutSessionRequest(
            amount=package["price"],
            currency=package["currency"],
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": user["id"],
                "user_email": user["email"],
                "package_id": data.package_id,
                "type": "credits",
                "credits_amount": str(package["credits"] + package["bonus"])
            }
        )
        
        session = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Create pending transaction record
        transaction = {
            "id": str(uuid.uuid4()),
            "session_id": session.session_id,
            "user_id": user["id"],
            "user_email": user["email"],
            "type": "credits",
            "package_id": data.package_id,
            "credits_amount": package["credits"] + package["bonus"],
            "amount": package["price"],
            "currency": package["currency"],
            "status": "pending",
            "payment_status": "initiated",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.payment_transactions.insert_one(transaction)
        
        return CheckoutResponse(
            checkout_url=session.url,
            session_id=session.session_id,
            plan_name=package["name"],
            amount=package["price"],
            currency=package["currency"]
        )
    
    # ============== CHECK PAYMENT STATUS ==============
    
    @billing_router.get("/checkout/status/{session_id}")
    async def check_payment_status(
        request: Request,
        session_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Check payment status and process if successful"""
        # Find transaction
        transaction = await db.payment_transactions.find_one(
            {"session_id": session_id},
            {"_id": 0}
        )
        
        if not transaction:
            raise HTTPException(status_code=404, detail="Transaction not found")
        
        # If already processed, return cached status
        if transaction.get("payment_status") in ["paid", "completed"]:
            return {
                "status": "complete",
                "payment_status": transaction.get("payment_status"),
                "message": "Payment already processed"
            }
        
        # Initialize Stripe and check status
        host_url = str(request.base_url)
        webhook_url = f"{host_url}api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        try:
            checkout_status = await stripe_checkout.get_checkout_status(session_id)
        except Exception as e:
            return {
                "status": "error",
                "payment_status": "unknown",
                "message": str(e)
            }
        
        # Update transaction status
        now = datetime.now(timezone.utc).isoformat()
        await db.payment_transactions.update_one(
            {"session_id": session_id},
            {"$set": {
                "status": checkout_status.status,
                "payment_status": checkout_status.payment_status,
                "updated_at": now
            }}
        )
        
        # If paid, process the transaction
        if checkout_status.payment_status == "paid":
            await process_successful_payment(db, transaction, user)
        
        return {
            "status": checkout_status.status,
            "payment_status": checkout_status.payment_status,
            "amount_total": checkout_status.amount_total,
            "currency": checkout_status.currency
        }
    
    # ============== PROCESS SUCCESSFUL PAYMENT ==============
    
    async def process_successful_payment(db, transaction: dict, user: dict):
        """Process a successful payment - create subscription or add credits"""
        user_id = transaction["user_id"]
        now = datetime.now(timezone.utc)
        
        # Check if already processed
        existing = await db.payment_transactions.find_one({
            "session_id": transaction["session_id"],
            "processed": True
        })
        if existing:
            return  # Already processed
        
        if transaction["type"] == "subscription":
            plan_id = transaction["plan_id"]
            plan = SUBSCRIPTION_PLANS.get(plan_id, {})
            duration_days = plan.get("duration_days", 30)
            
            # Create or update subscription
            subscription = {
                "id": str(uuid.uuid4()),
                "user_id": user_id,
                "plan_id": plan_id,
                "status": "trialing" if plan.get("is_trial") else "active",
                "started_at": now.isoformat(),
                "expires_at": (now + timedelta(days=duration_days)).isoformat(),
                "card_registered": True,
                "created_at": now.isoformat(),
                "updated_at": now.isoformat()
            }
            
            # Deactivate old subscriptions
            await db.subscriptions.update_many(
                {"user_id": user_id, "status": {"$in": ["active", "trialing"]}},
                {"$set": {"status": "canceled", "updated_at": now.isoformat()}}
            )
            
            await db.subscriptions.insert_one(subscription)
            
            # Update user's subscription status
            await db.users.update_one(
                {"id": user_id},
                {"$set": {
                    "subscription_status": subscription["status"],
                    "subscription_plan": plan_id,
                    "card_registered": True,
                    "updated_at": now.isoformat()
                }}
            )
            
        elif transaction["type"] == "credits":
            credits_amount = transaction.get("credits_amount", 0)
            
            # Add credits to user balance
            existing_credits = await db.user_credits.find_one({"user_id": user_id})
            
            if existing_credits:
                await db.user_credits.update_one(
                    {"user_id": user_id},
                    {"$inc": {"balance": credits_amount}, "$set": {"updated_at": now.isoformat()}}
                )
            else:
                await db.user_credits.insert_one({
                    "id": str(uuid.uuid4()),
                    "user_id": user_id,
                    "balance": credits_amount,
                    "created_at": now.isoformat(),
                    "updated_at": now.isoformat()
                })
        
        # Mark transaction as processed
        await db.payment_transactions.update_one(
            {"session_id": transaction["session_id"]},
            {"$set": {"processed": True, "processed_at": now.isoformat()}}
        )
    
    # ============== STRIPE WEBHOOK ==============
    
    @webhook_router.post("/api/webhook/stripe")
    async def handle_stripe_webhook(request: Request):
        """Handle Stripe webhook events - integrates with Phase 7 Billing Lock"""
        body = await request.body()
        signature = request.headers.get("Stripe-Signature")
        
        host_url = str(request.base_url)
        webhook_url = f"{host_url}api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        # Import Phase 7 billing lock
        try:
            from subscription_state import BillingLockService
            billing_lock = BillingLockService(db)
        except ImportError:
            billing_lock = None
        
        try:
            webhook_response = await stripe_checkout.handle_webhook(body, signature)
            
            # Process webhook event
            if webhook_response.payment_status == "paid":
                session_id = webhook_response.session_id
                transaction = await db.payment_transactions.find_one(
                    {"session_id": session_id},
                    {"_id": 0}
                )
                
                if transaction and not transaction.get("processed"):
                    user = await db.users.find_one(
                        {"id": transaction["user_id"]},
                        {"_id": 0, "password": 0}
                    )
                    if user:
                        await process_successful_payment(db, transaction, user)
                        
                        # Phase 7: Reactivate workspace if payment succeeded
                        if billing_lock and user.get("tenant_id"):
                            await billing_lock.handle_payment_success(user["tenant_id"])
            
            # Handle payment failure
            elif webhook_response.payment_status == "unpaid":
                session_id = webhook_response.session_id
                transaction = await db.payment_transactions.find_one(
                    {"session_id": session_id},
                    {"_id": 0}
                )
                
                if transaction:
                    user = await db.users.find_one(
                        {"id": transaction["user_id"]},
                        {"_id": 0, "password": 0}
                    )
                    if user and billing_lock and user.get("tenant_id"):
                        # Phase 7: Start grace period on payment failure
                        await billing_lock.handle_payment_failed(user["tenant_id"])
            
            return {"status": "success", "event_type": webhook_response.event_type}
            
        except Exception as e:
            print(f"Webhook error: {e}")
            return {"status": "error", "message": str(e)}
    
    # ============== CHECK PAYWALL ==============
    
    @billing_router.get("/check-access")
    async def check_workspace_access(user: dict = Depends(get_current_user)):
        """Check if user has paid access to workspace features"""
        # Check for active subscription
        subscription = await db.subscriptions.find_one({
            "user_id": user["id"],
            "status": {"$in": ["active", "trialing"]},
            "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}
        })
        
        if subscription:
            return {
                "has_access": True,
                "subscription_status": subscription["status"],
                "plan": subscription["plan_id"],
                "expires_at": subscription["expires_at"],
                "requires_payment": False
            }
        
        # No active subscription
        return {
            "has_access": False,
            "subscription_status": "none",
            "plan": None,
            "expires_at": None,
            "requires_payment": True,
            "redirect_to": "/pricing"
        }
    
    # ============== CREATE WORKSPACE AFTER PAYMENT ==============
    
    class CreateWorkspaceRequest(BaseModel):
        workspace_name: str = Field(..., min_length=2, max_length=100)
    
    @billing_router.post("/create-workspace")
    async def create_workspace_after_payment(
        data: CreateWorkspaceRequest,
        user: dict = Depends(get_current_user)
    ):
        """Create workspace after successful subscription payment"""
        # Verify user has active subscription
        subscription = await db.subscriptions.find_one({
            "user_id": user["id"],
            "status": {"$in": ["active", "trialing"]},
            "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}
        })
        
        if not subscription:
            raise HTTPException(
                status_code=402, 
                detail="Subscription required to create workspace"
            )
        
        # Check if user already has a workspace
        existing_membership = await db.workspace_memberships.find_one({
            "user_id": user["id"],
            "status": "ACTIVE"
        })
        
        if existing_membership:
            raise HTTPException(
                status_code=400,
                detail="User already has an active workspace"
            )
        
        now = datetime.now(timezone.utc)
        
        # Create the workspace/tenant
        tenant_id = str(uuid.uuid4())
        plan = SUBSCRIPTION_PLANS.get(subscription["plan_id"], {})
        
        # Phase 7: Set proper subscription state based on plan
        subscription_state = "TRIAL" if subscription["status"] == "trialing" else "ACTIVE"
        
        tenant = {
            "id": tenant_id,
            "name": data.workspace_name,
            "owner_id": user["id"],
            "workspace_mode": "COMMERCIAL",
            "subscription_state": subscription_state,  # Phase 7 state
            "subscription_status": subscription["status"],  # Legacy field
            "subscription_plan": subscription["plan_id"],
            "trial_ends_at": subscription["expires_at"] if subscription["status"] == "trialing" else None,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "settings": {
                "max_users": plan.get("max_users", 5),
                "max_artists": plan.get("max_artists", 5),
                "max_projects": plan.get("max_projects", 10)
            },
            "onboarding": {
                "workspace_created": True,
                "first_artist_added": False,
                "first_project_created": False,
                "team_invited": False,
                "onboarding_completed": False,
                "current_step": 1
            }
        }
        
        await db.tenants.insert_one(tenant)
        
        # Create owner membership
        membership = {
            "id": str(uuid.uuid4()),
            "workspace_id": tenant_id,
            "user_id": user["id"],
            "display_name": user["name"],
            "email": user["email"],
            "role": "SYSTEM_ADMIN",
            "department": "DIRECTION",
            "status": "ACTIVE",
            "invited_by": None,
            "approved_by": None,
            "source": "CREATED",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat()
        }
        
        await db.workspace_memberships.insert_one(membership)
        
        # Update user with tenant_id
        await db.users.update_one(
            {"id": user["id"]},
            {"$set": {
                "tenant_id": tenant_id,
                "role": "admin",
                "user_type": "owner",
                "needs_subscription": False,
                "updated_at": now.isoformat()
            }}
        )
        
        return {
            "success": True,
            "workspace_id": tenant_id,
            "workspace_name": data.workspace_name,
            "redirect_to": "/"
        }
    
    return billing_router, webhook_router
