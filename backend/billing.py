# Billing module for LabelOS SaaS - Stripe Integration
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, Dict
from datetime import datetime, timezone
import os
import uuid
import logging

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
    logging.getLogger(__name__).warning("emergentintegrations not available - Stripe billing disabled")
    StripeCheckout = None
    CheckoutSessionResponse = None
    CheckoutStatusResponse = None
    CheckoutSessionRequest = None
    STRIPE_IMPORTS_AVAILABLE = False

from auth import decode_token, security

billing_router = APIRouter(prefix="/api/billing", tags=["billing"])

# Stripe Configuration (optional in INTERNAL mode)
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY', '').strip()
BILLING_ENABLED = bool(STRIPE_API_KEY) and STRIPE_IMPORTS_AVAILABLE

if not BILLING_ENABLED:
    logging.getLogger(__name__).warning("Billing disabled - missing STRIPE_API_KEY or emergentintegrations")

# ============== SUBSCRIPTION PLANS ==============
SUBSCRIPTION_PLANS = {
    "starter": {
        "name": "Starter",
        "price": 29.00,
        "features": ["5 Artists", "10 Projects", "Basic Support"]
    },
    "pro": {
        "name": "Professional",
        "price": 79.00,
        "features": ["Unlimited Artists", "Unlimited Projects", "Priority Support", "API Access"]
    },
    "enterprise": {
        "name": "Enterprise",
        "price": 199.00,
        "features": ["Everything in Pro", "Custom Integrations", "Dedicated Support", "SLA"]
    }
}

# ============== MODELS ==============
class CreateCheckoutRequest(BaseModel):
    plan_id: str
    origin_url: str

class CheckoutStatusRequest(BaseModel):
    session_id: str

class SubscriptionResponse(BaseModel):
    status: str
    plan: Optional[str]
    trial_ends_at: Optional[str]
    current_period_end: Optional[str]

# ============== BILLING ROUTES FACTORY ==============
def create_billing_routes(db):
    
    @billing_router.get("/plans")
    async def get_plans():
        """Get available subscription plans"""
        return SUBSCRIPTION_PLANS
    
    @billing_router.post("/checkout")
    async def create_checkout(
        request: Request,
        data: CreateCheckoutRequest,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        """Create Stripe checkout session"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user_id = payload["sub"]
        email = payload["email"]
        
        # Validate plan
        if data.plan_id not in SUBSCRIPTION_PLANS:
            raise HTTPException(status_code=400, detail="Invalid plan")
        
        plan = SUBSCRIPTION_PLANS[data.plan_id]
        
        # Initialize Stripe
        host_url = str(request.base_url).rstrip('/')
        webhook_url = f"{host_url}/api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        # Create checkout session
        success_url = f"{data.origin_url}/billing/success?session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{data.origin_url}/billing"
        
        checkout_request = CheckoutSessionRequest(
            amount=plan["price"],
            currency="usd",
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": user_id,
                "email": email,
                "plan_id": data.plan_id,
                "plan_name": plan["name"]
            }
        )
        
        session: CheckoutSessionResponse = await stripe_checkout.create_checkout_session(checkout_request)
        
        # Create payment transaction record
        transaction = {
            "id": str(uuid.uuid4()),
            "session_id": session.session_id,
            "user_id": user_id,
            "email": email,
            "plan_id": data.plan_id,
            "amount": plan["price"],
            "currency": "usd",
            "payment_status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.payment_transactions.insert_one(transaction)
        
        return {
            "checkout_url": session.url,
            "session_id": session.session_id
        }
    
    @billing_router.get("/checkout/status/{session_id}")
    async def get_checkout_status(
        request: Request,
        session_id: str,
        credentials: HTTPAuthorizationCredentials = Depends(security)
    ):
        """Get checkout session status and update subscription"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user_id = payload["sub"]
        
        # Initialize Stripe
        host_url = str(request.base_url).rstrip('/')
        webhook_url = f"{host_url}/api/webhook/stripe"
        stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
        
        # Get status
        status: CheckoutStatusResponse = await stripe_checkout.get_checkout_status(session_id)
        
        # Update transaction
        transaction = await db.payment_transactions.find_one({"session_id": session_id})
        
        if transaction and transaction.get("payment_status") != "paid":
            if status.payment_status == "paid":
                # Update transaction
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {
                        "payment_status": "paid",
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                
                # Update user subscription
                plan_id = status.metadata.get("plan_id", "starter")
                await db.users.update_one(
                    {"id": user_id},
                    {"$set": {
                        "subscription_status": "active",
                        "subscription_plan": plan_id,
                        "subscription_updated_at": datetime.now(timezone.utc).isoformat(),
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
            elif status.status == "expired":
                await db.payment_transactions.update_one(
                    {"session_id": session_id},
                    {"$set": {
                        "payment_status": "expired",
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
        
        return {
            "status": status.status,
            "payment_status": status.payment_status,
            "amount": status.amount_total / 100,  # Convert from cents
            "currency": status.currency
        }
    
    @billing_router.get("/subscription")
    async def get_subscription(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Get current user's subscription status"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0})
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return SubscriptionResponse(
            status=user.get("subscription_status", "none"),
            plan=user.get("subscription_plan"),
            trial_ends_at=user.get("trial_ends_at"),
            current_period_end=user.get("subscription_updated_at")
        )
    
    return billing_router


# ============== WEBHOOK HANDLER ==============
def create_webhook_routes(db):
    webhook_router = APIRouter(tags=["webhooks"])
    
    @webhook_router.post("/api/webhook/stripe")
    async def stripe_webhook(request: Request):
        """Handle Stripe webhook events"""
        body = await request.body()
        signature = request.headers.get("Stripe-Signature")
        
        try:
            host_url = str(request.base_url).rstrip('/')
            webhook_url = f"{host_url}/api/webhook/stripe"
            stripe_checkout = StripeCheckout(api_key=STRIPE_API_KEY, webhook_url=webhook_url)
            
            webhook_response = await stripe_checkout.handle_webhook(body, signature)
            
            # Process webhook event
            if webhook_response.payment_status == "paid":
                user_id = webhook_response.metadata.get("user_id")
                plan_id = webhook_response.metadata.get("plan_id", "starter")
                
                if user_id:
                    # Update user subscription
                    await db.users.update_one(
                        {"id": user_id},
                        {"$set": {
                            "subscription_status": "active",
                            "subscription_plan": plan_id,
                            "subscription_updated_at": datetime.now(timezone.utc).isoformat(),
                            "updated_at": datetime.now(timezone.utc).isoformat()
                        }}
                    )
                
                # Update transaction
                await db.payment_transactions.update_one(
                    {"session_id": webhook_response.session_id},
                    {"$set": {
                        "payment_status": "paid",
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
            
            return {"status": "ok"}
        
        except Exception as e:
            print(f"Webhook error: {e}")
            return {"status": "error", "message": str(e)}
    
    return webhook_router
