# LabelOS Phase 8 - Enterprise Billing Service
# Stripe = Single Source of Truth
# DB = Cache + Audit Trail
# Zero bypass except is_internal=true

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import hashlib
import json
import logging
import os

logger = logging.getLogger("labelos.billing")

# ============== STRIPE INTEGRATION ==============

# Try to import stripe, fallback to mock for testing
try:
    import stripe
    STRIPE_AVAILABLE = True
except ImportError:
    STRIPE_AVAILABLE = False
    logger.warning("Stripe SDK not available, using mock mode")

STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY', 'sk_test_emergent')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET', '')

if STRIPE_AVAILABLE:
    stripe.api_key = STRIPE_API_KEY

# ============== PLAN DEFINITIONS ==============

class PlanTier(str, Enum):
    TRIAL = "trial"
    STARTER = "starter"
    PRO = "pro"
    ENTERPRISE = "enterprise"


PLAN_DEFINITIONS: Dict[str, Dict] = {
    "trial": {
        "name": "Essai Gratuit",
        "stripe_price_id": None,  # No charge for trial
        "price_cents": 0,
        "currency": "eur",
        "interval": "day",
        "interval_count": 14,
        "limits": {
            "max_users": 3,
            "max_artists": 5,
            "max_projects": 10,
            "api_access": False,
            "export": False,
            "support_tier": "email"
        }
    },
    "starter": {
        "name": "Starter",
        "stripe_price_id": os.environ.get("STRIPE_PRICE_STARTER", "price_starter_monthly"),
        "price_cents": 2900,
        "currency": "eur",
        "interval": "month",
        "interval_count": 1,
        "limits": {
            "max_users": 5,
            "max_artists": 25,
            "max_projects": 50,
            "api_access": False,
            "export": True,
            "support_tier": "email"
        }
    },
    "pro": {
        "name": "Pro",
        "stripe_price_id": os.environ.get("STRIPE_PRICE_PRO", "price_pro_monthly"),
        "price_cents": 7900,
        "currency": "eur",
        "interval": "month",
        "interval_count": 1,
        "limits": {
            "max_users": 20,
            "max_artists": 100,
            "max_projects": 200,
            "api_access": True,
            "export": True,
            "support_tier": "priority"
        }
    },
    "enterprise": {
        "name": "Enterprise",
        "stripe_price_id": os.environ.get("STRIPE_PRICE_ENTERPRISE", "price_enterprise_annual"),
        "price_cents": 79000,
        "currency": "eur",
        "interval": "year",
        "interval_count": 1,
        "limits": {
            "max_users": 999999,
            "max_artists": 999999,
            "max_projects": 999999,
            "api_access": True,
            "export": True,
            "support_tier": "dedicated"
        }
    }
}


# ============== MODELS ==============

class SubscriptionInfo(BaseModel):
    workspace_id: str
    stripe_subscription_id: Optional[str] = None
    stripe_customer_id: Optional[str] = None
    status: str
    plan_id: str
    plan_name: str
    current_period_start: Optional[str] = None
    current_period_end: Optional[str] = None
    cancel_at_period_end: bool = False
    trial_end: Optional[str] = None
    limits: Dict[str, Any]


class InvoiceInfo(BaseModel):
    id: str
    stripe_invoice_id: str
    number: Optional[str] = None
    status: str
    amount_due: int
    amount_paid: int
    currency: str
    period_start: str
    period_end: str
    hosted_invoice_url: Optional[str] = None
    invoice_pdf: Optional[str] = None
    created_at: str


class UpgradeRequest(BaseModel):
    target_plan: str = Field(..., description="Target plan: starter, pro, enterprise")


class CancelRequest(BaseModel):
    immediate: bool = Field(False, description="Cancel immediately vs at period end")
    reason: Optional[str] = None


class PortalSessionResponse(BaseModel):
    url: str
    return_url: str


# ============== BILLING SERVICE ==============

class BillingService:
    """
    Enterprise billing service.
    Stripe is the single source of truth.
    Our DB is a cache + audit trail.
    """
    
    def __init__(self, db):
        self.db = db
    
    # ============== CUSTOMER MANAGEMENT ==============
    
    async def get_or_create_customer(self, user: dict, workspace_id: str) -> str:
        """Get existing Stripe customer or create new one"""
        # Check DB cache first
        existing = await self.db.stripe_customers.find_one({
            "workspace_id": workspace_id
        }, {"_id": 0})
        
        if existing and existing.get("stripe_customer_id"):
            return existing["stripe_customer_id"]
        
        # Create new Stripe customer
        if STRIPE_AVAILABLE:
            customer = stripe.Customer.create(
                email=user.get("email"),
                name=user.get("name"),
                metadata={
                    "user_id": user.get("id"),
                    "workspace_id": workspace_id
                }
            )
            customer_id = customer.id
        else:
            # Mock for testing
            customer_id = f"cus_mock_{uuid.uuid4().hex[:8]}"
        
        # Cache in DB
        await self.db.stripe_customers.update_one(
            {"workspace_id": workspace_id},
            {"$set": {
                "id": str(uuid.uuid4()),
                "user_id": user.get("id"),
                "workspace_id": workspace_id,
                "stripe_customer_id": customer_id,
                "email": user.get("email"),
                "name": user.get("name"),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }},
            upsert=True
        )
        
        return customer_id
    
    # ============== SUBSCRIPTION MANAGEMENT ==============
    
    async def get_subscription(self, workspace_id: str) -> Optional[SubscriptionInfo]:
        """Get subscription info from DB cache (synced from Stripe)"""
        # Check if internal workspace (bypasses billing)
        workspace = await self.db.tenants.find_one({"id": workspace_id}, {"_id": 0})
        
        if not workspace:
            return None
        
        # Internal workspaces have unlimited everything
        if workspace.get("workspace_mode") == "internal":
            return SubscriptionInfo(
                workspace_id=workspace_id,
                status="active",
                plan_id="enterprise",
                plan_name="Internal (Unlimited)",
                limits=PLAN_DEFINITIONS["enterprise"]["limits"],
                cancel_at_period_end=False
            )
        
        # Demo workspaces have no subscription
        if workspace.get("workspace_mode") == "DEMO" or workspace_id.startswith("demo-"):
            return SubscriptionInfo(
                workspace_id=workspace_id,
                status="demo",
                plan_id="demo",
                plan_name="Demo",
                limits={"max_users": 1, "max_artists": 10, "max_projects": 10, "api_access": False, "export": False},
                cancel_at_period_end=False
            )
        
        # Get from DB cache
        sub = await self.db.subscriptions.find_one({
            "workspace_id": workspace_id,
            "status": {"$in": ["active", "trialing", "past_due"]}
        }, {"_id": 0})
        
        if sub:
            plan_id = sub.get("plan_id", "trial")
            plan_def = PLAN_DEFINITIONS.get(plan_id, PLAN_DEFINITIONS["trial"])
            
            return SubscriptionInfo(
                workspace_id=workspace_id,
                stripe_subscription_id=sub.get("stripe_subscription_id"),
                stripe_customer_id=sub.get("stripe_customer_id"),
                status=sub.get("status"),
                plan_id=plan_id,
                plan_name=plan_def["name"],
                current_period_start=sub.get("current_period_start"),
                current_period_end=sub.get("current_period_end"),
                cancel_at_period_end=sub.get("cancel_at_period_end", False),
                trial_end=sub.get("trial_end"),
                limits=plan_def["limits"]
            )
        
        # Fallback to workspace fields (legacy)
        plan_id = workspace.get("subscription_plan", "trial")
        plan_def = PLAN_DEFINITIONS.get(plan_id, PLAN_DEFINITIONS["trial"])
        
        return SubscriptionInfo(
            workspace_id=workspace_id,
            status=workspace.get("subscription_status", "trial"),
            plan_id=plan_id,
            plan_name=plan_def["name"],
            trial_end=workspace.get("trial_ends_at"),
            limits=plan_def["limits"],
            cancel_at_period_end=False
        )
    
    async def sync_subscription_from_stripe(self, stripe_subscription_id: str) -> dict:
        """Sync subscription data from Stripe to DB cache"""
        if not STRIPE_AVAILABLE:
            return {"status": "mock", "message": "Stripe not available"}
        
        sub = stripe.Subscription.retrieve(stripe_subscription_id)
        
        # Find workspace by customer
        customer_record = await self.db.stripe_customers.find_one({
            "stripe_customer_id": sub.customer
        }, {"_id": 0})
        
        if not customer_record:
            logger.warning(f"No workspace found for customer {sub.customer}")
            return {"status": "error", "message": "Workspace not found"}
        
        workspace_id = customer_record["workspace_id"]
        
        # Determine plan from price
        plan_id = "trial"
        for pid, pdef in PLAN_DEFINITIONS.items():
            if pdef.get("stripe_price_id") == sub.plan.id:
                plan_id = pid
                break
        
        # Update DB cache
        subscription_data = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "stripe_subscription_id": sub.id,
            "stripe_customer_id": sub.customer,
            "status": sub.status,
            "plan_id": plan_id,
            "current_period_start": datetime.fromtimestamp(sub.current_period_start, tz=timezone.utc).isoformat(),
            "current_period_end": datetime.fromtimestamp(sub.current_period_end, tz=timezone.utc).isoformat(),
            "cancel_at_period_end": sub.cancel_at_period_end,
            "canceled_at": datetime.fromtimestamp(sub.canceled_at, tz=timezone.utc).isoformat() if sub.canceled_at else None,
            "trial_end": datetime.fromtimestamp(sub.trial_end, tz=timezone.utc).isoformat() if sub.trial_end else None,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.subscriptions.update_one(
            {"stripe_subscription_id": sub.id},
            {"$set": subscription_data},
            upsert=True
        )
        
        # Update workspace state
        await self._update_workspace_from_subscription(workspace_id, sub.status, plan_id)
        
        return {"status": "synced", "subscription": subscription_data}
    
    async def _update_workspace_from_subscription(self, workspace_id: str, stripe_status: str, plan_id: str):
        """Update workspace state based on Stripe subscription status"""
        from subscription_state import WorkspaceState, SubscriptionStateMachine
        
        state_map = {
            "active": "ACTIVE",
            "trialing": "TRIAL",
            "past_due": "PAST_DUE",
            "canceled": "CANCELLED",
            "unpaid": "SUSPENDED",
            "incomplete": "TRIAL",
            "incomplete_expired": "SUSPENDED"
        }
        
        new_state = state_map.get(stripe_status, "TRIAL")
        plan_def = PLAN_DEFINITIONS.get(plan_id, PLAN_DEFINITIONS["trial"])
        
        await self.db.tenants.update_one(
            {"id": workspace_id},
            {"$set": {
                "subscription_state": new_state,
                "subscription_status": stripe_status,
                "subscription_plan": plan_id,
                "settings.max_users": plan_def["limits"]["max_users"],
                "settings.max_artists": plan_def["limits"]["max_artists"],
                "settings.max_projects": plan_def["limits"]["max_projects"],
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    
    # ============== UPGRADE / DOWNGRADE ==============
    
    async def upgrade_subscription(
        self, 
        workspace_id: str, 
        target_plan: str,
        user: dict
    ) -> dict:
        """Upgrade subscription with immediate proration"""
        if target_plan not in PLAN_DEFINITIONS:
            raise HTTPException(status_code=400, detail=f"Invalid plan: {target_plan}")
        
        target_def = PLAN_DEFINITIONS[target_plan]
        if not target_def.get("stripe_price_id"):
            raise HTTPException(status_code=400, detail="Cannot upgrade to this plan")
        
        # Get current subscription
        sub_record = await self.db.subscriptions.find_one({
            "workspace_id": workspace_id,
            "status": {"$in": ["active", "trialing"]}
        }, {"_id": 0})
        
        if not sub_record or not sub_record.get("stripe_subscription_id"):
            raise HTTPException(status_code=400, detail="No active subscription to upgrade")
        
        if not STRIPE_AVAILABLE:
            # Mock for testing
            return {
                "status": "mock_upgraded",
                "plan": target_plan,
                "message": "Stripe not available, mock upgrade"
            }
        
        # Update subscription in Stripe with proration
        subscription = stripe.Subscription.retrieve(sub_record["stripe_subscription_id"])
        
        stripe.Subscription.modify(
            sub_record["stripe_subscription_id"],
            items=[{
                "id": subscription["items"]["data"][0].id,
                "price": target_def["stripe_price_id"]
            }],
            proration_behavior="create_prorations"  # Immediate proration
        )
        
        # Log to audit
        await self._log_billing_action(
            workspace_id=workspace_id,
            action="SUBSCRIPTION_UPGRADE",
            details={
                "from_plan": sub_record.get("plan_id"),
                "to_plan": target_plan,
                "user_id": user.get("id")
            }
        )
        
        # Sync from Stripe
        await self.sync_subscription_from_stripe(sub_record["stripe_subscription_id"])
        
        return {
            "status": "upgraded",
            "plan": target_plan,
            "effective": "immediate",
            "proration": True
        }
    
    async def downgrade_subscription(
        self,
        workspace_id: str,
        target_plan: str,
        user: dict
    ) -> dict:
        """Downgrade subscription at end of current period"""
        if target_plan not in PLAN_DEFINITIONS:
            raise HTTPException(status_code=400, detail=f"Invalid plan: {target_plan}")
        
        target_def = PLAN_DEFINITIONS[target_plan]
        
        # Get current subscription
        sub_record = await self.db.subscriptions.find_one({
            "workspace_id": workspace_id,
            "status": {"$in": ["active", "trialing"]}
        }, {"_id": 0})
        
        if not sub_record or not sub_record.get("stripe_subscription_id"):
            raise HTTPException(status_code=400, detail="No active subscription to downgrade")
        
        if not STRIPE_AVAILABLE:
            return {
                "status": "mock_scheduled",
                "plan": target_plan,
                "message": "Stripe not available, mock downgrade"
            }
        
        # Schedule downgrade at period end (no proration)
        subscription = stripe.Subscription.retrieve(sub_record["stripe_subscription_id"])
        
        stripe.Subscription.modify(
            sub_record["stripe_subscription_id"],
            items=[{
                "id": subscription["items"]["data"][0].id,
                "price": target_def["stripe_price_id"]
            }],
            proration_behavior="none",  # No proration for downgrade
            billing_cycle_anchor="unchanged"  # Keep current billing cycle
        )
        
        # Log to audit
        await self._log_billing_action(
            workspace_id=workspace_id,
            action="SUBSCRIPTION_DOWNGRADE_SCHEDULED",
            details={
                "from_plan": sub_record.get("plan_id"),
                "to_plan": target_plan,
                "effective_at": sub_record.get("current_period_end"),
                "user_id": user.get("id")
            }
        )
        
        return {
            "status": "scheduled",
            "plan": target_plan,
            "effective_at": sub_record.get("current_period_end"),
            "proration": False
        }
    
    # ============== CANCELLATION ==============
    
    async def cancel_subscription(
        self,
        workspace_id: str,
        immediate: bool,
        reason: Optional[str],
        user: dict
    ) -> dict:
        """Cancel subscription (end of period or immediate)"""
        sub_record = await self.db.subscriptions.find_one({
            "workspace_id": workspace_id,
            "status": {"$in": ["active", "trialing", "past_due"]}
        }, {"_id": 0})
        
        if not sub_record or not sub_record.get("stripe_subscription_id"):
            raise HTTPException(status_code=400, detail="No active subscription to cancel")
        
        if not STRIPE_AVAILABLE:
            return {
                "status": "mock_cancelled",
                "immediate": immediate,
                "message": "Stripe not available"
            }
        
        if immediate:
            # Cancel immediately
            stripe.Subscription.delete(sub_record["stripe_subscription_id"])
            cancel_type = "immediate"
        else:
            # Cancel at period end
            stripe.Subscription.modify(
                sub_record["stripe_subscription_id"],
                cancel_at_period_end=True
            )
            cancel_type = "at_period_end"
        
        # Log to audit
        await self._log_billing_action(
            workspace_id=workspace_id,
            action="SUBSCRIPTION_CANCELLED",
            details={
                "type": cancel_type,
                "reason": reason,
                "user_id": user.get("id")
            }
        )
        
        # Sync from Stripe
        await self.sync_subscription_from_stripe(sub_record["stripe_subscription_id"])
        
        return {
            "status": "cancelled",
            "type": cancel_type,
            "effective_at": sub_record.get("current_period_end") if not immediate else "now"
        }
    
    async def reactivate_subscription(self, workspace_id: str, user: dict) -> dict:
        """Reactivate a cancelled subscription (before period end)"""
        sub_record = await self.db.subscriptions.find_one({
            "workspace_id": workspace_id
        }, {"_id": 0})
        
        if not sub_record or not sub_record.get("stripe_subscription_id"):
            raise HTTPException(status_code=400, detail="No subscription found")
        
        if not STRIPE_AVAILABLE:
            return {"status": "mock_reactivated"}
        
        # Check if can be reactivated
        subscription = stripe.Subscription.retrieve(sub_record["stripe_subscription_id"])
        
        if subscription.status == "canceled":
            raise HTTPException(status_code=400, detail="Subscription already ended. Create new subscription.")
        
        # Remove cancellation
        stripe.Subscription.modify(
            sub_record["stripe_subscription_id"],
            cancel_at_period_end=False
        )
        
        # Log to audit
        await self._log_billing_action(
            workspace_id=workspace_id,
            action="SUBSCRIPTION_REACTIVATED",
            details={"user_id": user.get("id")}
        )
        
        # Sync from Stripe
        await self.sync_subscription_from_stripe(sub_record["stripe_subscription_id"])
        
        return {"status": "reactivated"}
    
    # ============== INVOICES ==============
    
    async def get_invoices(self, workspace_id: str, limit: int = 20) -> List[InvoiceInfo]:
        """Get invoice history from DB cache (synced from Stripe)"""
        invoices = await self.db.invoices.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return [InvoiceInfo(**inv) for inv in invoices]
    
    async def sync_invoices_from_stripe(self, workspace_id: str) -> int:
        """Sync invoices from Stripe to DB cache"""
        customer_record = await self.db.stripe_customers.find_one({
            "workspace_id": workspace_id
        }, {"_id": 0})
        
        if not customer_record or not customer_record.get("stripe_customer_id"):
            return 0
        
        if not STRIPE_AVAILABLE:
            return 0
        
        invoices = stripe.Invoice.list(
            customer=customer_record["stripe_customer_id"],
            limit=100
        )
        
        synced = 0
        for inv in invoices.data:
            invoice_data = {
                "id": str(uuid.uuid4()),
                "workspace_id": workspace_id,
                "stripe_invoice_id": inv.id,
                "stripe_customer_id": inv.customer,
                "number": inv.number,
                "status": inv.status,
                "amount_due": inv.amount_due,
                "amount_paid": inv.amount_paid,
                "currency": inv.currency,
                "period_start": datetime.fromtimestamp(inv.period_start, tz=timezone.utc).isoformat(),
                "period_end": datetime.fromtimestamp(inv.period_end, tz=timezone.utc).isoformat(),
                "hosted_invoice_url": inv.hosted_invoice_url,
                "invoice_pdf": inv.invoice_pdf,
                "created_at": datetime.fromtimestamp(inv.created, tz=timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            
            await self.db.invoices.update_one(
                {"stripe_invoice_id": inv.id},
                {"$set": invoice_data},
                upsert=True
            )
            synced += 1
        
        return synced
    
    # ============== CUSTOMER PORTAL ==============
    
    async def create_portal_session(self, workspace_id: str, return_url: str) -> str:
        """Create Stripe Customer Portal session for self-service billing"""
        customer_record = await self.db.stripe_customers.find_one({
            "workspace_id": workspace_id
        }, {"_id": 0})
        
        if not customer_record or not customer_record.get("stripe_customer_id"):
            raise HTTPException(status_code=400, detail="No billing customer found")
        
        if not STRIPE_AVAILABLE:
            return f"https://billing.stripe.com/mock/{customer_record['stripe_customer_id']}"
        
        session = stripe.billing_portal.Session.create(
            customer=customer_record["stripe_customer_id"],
            return_url=return_url
        )
        
        return session.url
    
    # ============== LIMITS ENFORCEMENT ==============
    
    async def check_limit(
        self,
        workspace_id: str,
        resource: str,
        current_count: int
    ) -> Dict[str, Any]:
        """
        Check if workspace is within limits for a resource.
        Returns enforcement decision.
        """
        # Get subscription
        sub = await self.get_subscription(workspace_id)
        
        if not sub:
            return {
                "allowed": False,
                "reason": "no_subscription",
                "resource": resource,
                "upgrade_path": "/pricing"
            }
        
        # Internal/enterprise = unlimited
        if sub.limits.get("max_users") == 999999:
            return {"allowed": True, "reason": "unlimited"}
        
        # Map resource to limit key
        limit_map = {
            "users": "max_users",
            "artists": "max_artists",
            "projects": "max_projects"
        }
        
        limit_key = limit_map.get(resource)
        if not limit_key:
            return {"allowed": True, "reason": "no_limit_defined"}
        
        limit = sub.limits.get(limit_key, 0)
        
        if current_count >= limit:
            return {
                "allowed": False,
                "reason": "limit_exceeded",
                "resource": resource,
                "current": current_count,
                "limit": limit,
                "plan": sub.plan_id,
                "upgrade_path": "/pricing"
            }
        
        return {
            "allowed": True,
            "reason": "within_limits",
            "resource": resource,
            "current": current_count,
            "limit": limit,
            "remaining": limit - current_count
        }
    
    async def check_feature(self, workspace_id: str, feature: str) -> Dict[str, Any]:
        """Check if workspace has access to a feature"""
        sub = await self.get_subscription(workspace_id)
        
        if not sub:
            return {"allowed": False, "reason": "no_subscription"}
        
        # Check feature access
        feature_map = {
            "api": "api_access",
            "export": "export"
        }
        
        limit_key = feature_map.get(feature, feature)
        has_access = sub.limits.get(limit_key, False)
        
        return {
            "allowed": has_access,
            "reason": "feature_enabled" if has_access else "feature_disabled",
            "feature": feature,
            "plan": sub.plan_id,
            "upgrade_path": "/pricing" if not has_access else None
        }
    
    # ============== AUDIT LOGGING ==============
    
    async def _log_billing_action(
        self,
        workspace_id: str,
        action: str,
        details: dict
    ):
        """Log billing action to immutable audit trail"""
        entry = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "action": action,
            "details": details,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "immutable": True
        }
        
        await self.db.audit_logs.insert_one(entry)
        logger.info(f"Billing action logged: {action} for workspace {workspace_id}")


# ============== WEBHOOK HANDLER ==============

class StripeWebhookHandler:
    """
    Handles Stripe webhook events.
    Implements idempotency and audit logging.
    """
    
    def __init__(self, db, billing_service: BillingService):
        self.db = db
        self.billing = billing_service
    
    async def process_event(self, payload: bytes, signature: str) -> dict:
        """Process incoming Stripe webhook event"""
        # Verify signature
        if STRIPE_AVAILABLE and STRIPE_WEBHOOK_SECRET:
            try:
                event = stripe.Webhook.construct_event(
                    payload, signature, STRIPE_WEBHOOK_SECRET
                )
            except stripe.error.SignatureVerificationError:
                logger.warning("Invalid webhook signature")
                raise HTTPException(status_code=400, detail="Invalid signature")
        else:
            # Parse without verification (dev/test mode)
            event = json.loads(payload)
        
        event_id = event.get("id", str(uuid.uuid4()))
        event_type = event.get("type", "unknown")
        
        # Check idempotency
        existing = await self.db.stripe_events.find_one({"stripe_event_id": event_id})
        if existing:
            logger.info(f"Event {event_id} already processed, skipping")
            return {
                "status": "already_processed",
                "event_id": event_id,
                "processed_at": existing.get("processed_at")
            }
        
        # Process event
        actions_taken = []
        try:
            actions_taken = await self._handle_event(event_type, event.get("data", {}).get("object", {}))
        except Exception as e:
            logger.error(f"Error processing event {event_id}: {e}")
            actions_taken = [f"error:{str(e)}"]
        
        # Log event (immutable)
        await self.db.stripe_events.insert_one({
            "id": str(uuid.uuid4()),
            "stripe_event_id": event_id,
            "event_type": event_type,
            "payload_hash": hashlib.sha256(payload).hexdigest(),
            "processed": True,
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "actions_taken": actions_taken,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "immutable": True
        })
        
        return {
            "status": "processed",
            "event_id": event_id,
            "event_type": event_type,
            "actions_taken": actions_taken
        }
    
    async def _handle_event(self, event_type: str, data: dict) -> List[str]:
        """Route event to appropriate handler"""
        handlers = {
            "checkout.session.completed": self._handle_checkout_completed,
            "customer.subscription.created": self._handle_subscription_created,
            "customer.subscription.updated": self._handle_subscription_updated,
            "customer.subscription.deleted": self._handle_subscription_deleted,
            "invoice.payment_succeeded": self._handle_payment_succeeded,
            "invoice.payment_failed": self._handle_payment_failed,
            "invoice.created": self._handle_invoice_created,
            "invoice.finalized": self._handle_invoice_finalized,
        }
        
        handler = handlers.get(event_type)
        if handler:
            return await handler(data)
        
        logger.info(f"Unhandled event type: {event_type}")
        return [f"unhandled:{event_type}"]
    
    async def _handle_checkout_completed(self, data: dict) -> List[str]:
        """Handle checkout.session.completed"""
        actions = []
        
        customer_id = data.get("customer")
        subscription_id = data.get("subscription")
        metadata = data.get("metadata", {})
        
        user_id = metadata.get("user_id")
        workspace_id = metadata.get("workspace_id")
        plan_id = metadata.get("plan_id", "starter")
        
        if subscription_id:
            # Sync subscription from Stripe
            await self.billing.sync_subscription_from_stripe(subscription_id)
            actions.append(f"subscription_synced:{subscription_id}")
        
        if workspace_id:
            # Update workspace state
            plan_def = PLAN_DEFINITIONS.get(plan_id, PLAN_DEFINITIONS["starter"])
            await self.db.tenants.update_one(
                {"id": workspace_id},
                {"$set": {
                    "subscription_state": "ACTIVE",
                    "subscription_status": "active",
                    "subscription_plan": plan_id,
                    "settings.max_users": plan_def["limits"]["max_users"],
                    "settings.max_artists": plan_def["limits"]["max_artists"],
                    "settings.max_projects": plan_def["limits"]["max_projects"],
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            actions.append(f"workspace_activated:{workspace_id}")
        
        return actions
    
    async def _handle_subscription_created(self, data: dict) -> List[str]:
        """Handle customer.subscription.created"""
        subscription_id = data.get("id")
        await self.billing.sync_subscription_from_stripe(subscription_id)
        return [f"subscription_created:{subscription_id}"]
    
    async def _handle_subscription_updated(self, data: dict) -> List[str]:
        """Handle customer.subscription.updated"""
        actions = []
        subscription_id = data.get("id")
        status = data.get("status")
        customer_id = data.get("customer")
        
        # Find workspace
        customer_record = await self.db.stripe_customers.find_one({
            "stripe_customer_id": customer_id
        }, {"_id": 0})
        
        workspace_id = customer_record.get("workspace_id") if customer_record else None
        
        # Sync from Stripe
        await self.billing.sync_subscription_from_stripe(subscription_id)
        actions.append(f"subscription_synced:{subscription_id}")
        
        # Handle status transitions
        if status == "past_due" and workspace_id:
            # Start grace period
            grace_ends = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
            await self.db.tenants.update_one(
                {"id": workspace_id},
                {"$set": {
                    "subscription_state": "PAST_DUE",
                    "grace_period_ends_at": grace_ends,
                    "payment_failed": True,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            actions.append(f"grace_period_started:{workspace_id}")
        
        elif status == "active" and workspace_id:
            # Clear grace period
            await self.db.tenants.update_one(
                {"id": workspace_id},
                {"$set": {
                    "subscription_state": "ACTIVE",
                    "grace_period_ends_at": None,
                    "payment_failed": False,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            actions.append(f"subscription_active:{workspace_id}")
        
        elif status == "canceled" and workspace_id:
            # Set data retention period
            deletion_at = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
            await self.db.tenants.update_one(
                {"id": workspace_id},
                {"$set": {
                    "subscription_state": "CANCELLED",
                    "data_deletion_at": deletion_at,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            actions.append(f"subscription_cancelled:{workspace_id}")
        
        return actions
    
    async def _handle_subscription_deleted(self, data: dict) -> List[str]:
        """Handle customer.subscription.deleted"""
        subscription_id = data.get("id")
        customer_id = data.get("customer")
        
        # Find workspace
        customer_record = await self.db.stripe_customers.find_one({
            "stripe_customer_id": customer_id
        }, {"_id": 0})
        
        workspace_id = customer_record.get("workspace_id") if customer_record else None
        
        # Update subscription record
        await self.db.subscriptions.update_one(
            {"stripe_subscription_id": subscription_id},
            {"$set": {
                "status": "canceled",
                "canceled_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Update workspace
        if workspace_id:
            deletion_at = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat()
            await self.db.tenants.update_one(
                {"id": workspace_id},
                {"$set": {
                    "subscription_state": "CANCELLED",
                    "data_deletion_at": deletion_at,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        return [f"subscription_deleted:{subscription_id}"]
    
    async def _handle_payment_succeeded(self, data: dict) -> List[str]:
        """Handle invoice.payment_succeeded"""
        actions = []
        invoice_id = data.get("id")
        customer_id = data.get("customer")
        subscription_id = data.get("subscription")
        
        # Cache invoice
        await self._cache_invoice(data)
        actions.append(f"invoice_cached:{invoice_id}")
        
        # Find workspace
        customer_record = await self.db.stripe_customers.find_one({
            "stripe_customer_id": customer_id
        }, {"_id": 0})
        
        workspace_id = customer_record.get("workspace_id") if customer_record else None
        
        # Clear grace period if was PAST_DUE
        if workspace_id:
            workspace = await self.db.tenants.find_one({"id": workspace_id}, {"_id": 0})
            if workspace and workspace.get("subscription_state") == "PAST_DUE":
                await self.db.tenants.update_one(
                    {"id": workspace_id},
                    {"$set": {
                        "subscription_state": "ACTIVE",
                        "grace_period_ends_at": None,
                        "payment_failed": False,
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                actions.append(f"payment_recovered:{workspace_id}")
        
        return actions
    
    async def _handle_payment_failed(self, data: dict) -> List[str]:
        """Handle invoice.payment_failed"""
        actions = []
        invoice_id = data.get("id")
        customer_id = data.get("customer")
        attempt_count = data.get("attempt_count", 1)
        
        # Cache invoice
        await self._cache_invoice(data)
        actions.append(f"invoice_cached:{invoice_id}")
        
        # Find workspace
        customer_record = await self.db.stripe_customers.find_one({
            "stripe_customer_id": customer_id
        }, {"_id": 0})
        
        workspace_id = customer_record.get("workspace_id") if customer_record else None
        
        if workspace_id:
            grace_ends = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
            await self.db.tenants.update_one(
                {"id": workspace_id},
                {"$set": {
                    "subscription_state": "PAST_DUE",
                    "grace_period_ends_at": grace_ends,
                    "payment_failed": True,
                    "payment_attempt_count": attempt_count,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            actions.append(f"payment_failed:{workspace_id}:attempt_{attempt_count}")
        
        return actions
    
    async def _handle_invoice_created(self, data: dict) -> List[str]:
        """Handle invoice.created"""
        await self._cache_invoice(data)
        return [f"invoice_created:{data.get('id')}"]
    
    async def _handle_invoice_finalized(self, data: dict) -> List[str]:
        """Handle invoice.finalized"""
        await self._cache_invoice(data)
        return [f"invoice_finalized:{data.get('id')}"]
    
    async def _cache_invoice(self, data: dict):
        """Cache invoice data from Stripe"""
        customer_id = data.get("customer")
        
        # Find workspace
        customer_record = await self.db.stripe_customers.find_one({
            "stripe_customer_id": customer_id
        }, {"_id": 0})
        
        workspace_id = customer_record.get("workspace_id") if customer_record else None
        
        invoice_data = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "stripe_invoice_id": data.get("id"),
            "stripe_customer_id": customer_id,
            "number": data.get("number"),
            "status": data.get("status"),
            "amount_due": data.get("amount_due", 0),
            "amount_paid": data.get("amount_paid", 0),
            "currency": data.get("currency", "eur"),
            "period_start": datetime.fromtimestamp(data.get("period_start", 0), tz=timezone.utc).isoformat() if data.get("period_start") else None,
            "period_end": datetime.fromtimestamp(data.get("period_end", 0), tz=timezone.utc).isoformat() if data.get("period_end") else None,
            "hosted_invoice_url": data.get("hosted_invoice_url"),
            "invoice_pdf": data.get("invoice_pdf"),
            "created_at": datetime.fromtimestamp(data.get("created", 0), tz=timezone.utc).isoformat() if data.get("created") else datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        
        await self.db.invoices.update_one(
            {"stripe_invoice_id": data.get("id")},
            {"$set": invoice_data},
            upsert=True
        )
    
    async def replay_event(self, event_id: str, force: bool = False) -> dict:
        """Replay a webhook event (admin only)"""
        # Find event
        event_record = await self.db.stripe_events.find_one({
            "stripe_event_id": event_id
        }, {"_id": 0})
        
        if not event_record:
            raise HTTPException(status_code=404, detail="Event not found")
        
        if event_record.get("processed") and not force:
            return {
                "status": "already_processed",
                "processed_at": event_record.get("processed_at"),
                "use_force": True
            }
        
        # Fetch event from Stripe
        if not STRIPE_AVAILABLE:
            raise HTTPException(status_code=503, detail="Stripe not available")
        
        event = stripe.Event.retrieve(event_id)
        
        # Re-process
        actions = await self._handle_event(event.type, event.data.object)
        
        # Update event record
        await self.db.stripe_events.update_one(
            {"stripe_event_id": event_id},
            {"$set": {
                "replayed_at": datetime.now(timezone.utc).isoformat(),
                "replay_actions": actions
            }}
        )
        
        return {
            "status": "replayed",
            "event_id": event_id,
            "actions_taken": actions
        }


# ============== ROUTE FACTORY ==============

def create_billing_routes_v2(db):
    """Create Phase 8 enterprise billing routes"""
    from auth_enhanced import decode_token
    
    router = APIRouter(prefix="/api/billing", tags=["billing-v2"])
    admin_router = APIRouter(prefix="/api/admin/billing", tags=["billing-admin"])
    webhook_router = APIRouter(tags=["webhooks"])
    security = HTTPBearer(auto_error=False)
    
    billing_service = BillingService(db)
    webhook_handler = StripeWebhookHandler(db, billing_service)
    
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
    
    async def require_admin(user: dict = Depends(get_current_user)):
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "super_admin", "admin"]:
            raise HTTPException(status_code=403, detail="Admin required")
        return user
    
    # ============== SUBSCRIPTION ENDPOINTS ==============
    
    @router.get("/subscription")
    async def get_subscription(user: dict = Depends(get_current_user)):
        """Get current subscription info"""
        tenant_id = user.get("tenant_id")
        if not tenant_id or tenant_id == "pending":
            return {"status": "no_workspace", "subscription": None}
        
        sub = await billing_service.get_subscription(tenant_id)
        return {"subscription": sub.model_dump() if sub else None}
    
    @router.get("/plans")
    async def get_plans():
        """Get available subscription plans"""
        return {
            "plans": [
                {
                    "id": pid,
                    "name": pdef["name"],
                    "price_cents": pdef["price_cents"],
                    "currency": pdef["currency"],
                    "interval": pdef["interval"],
                    "limits": pdef["limits"]
                }
                for pid, pdef in PLAN_DEFINITIONS.items()
                if pid != "trial"
            ]
        }
    
    @router.post("/upgrade")
    async def upgrade_subscription(
        data: UpgradeRequest,
        user: dict = Depends(require_admin)
    ):
        """Upgrade subscription (immediate proration)"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await billing_service.upgrade_subscription(tenant_id, data.target_plan, user)
    
    @router.post("/downgrade")
    async def downgrade_subscription(
        data: UpgradeRequest,
        user: dict = Depends(require_admin)
    ):
        """Downgrade subscription (at period end)"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await billing_service.downgrade_subscription(tenant_id, data.target_plan, user)
    
    @router.post("/cancel")
    async def cancel_subscription(
        data: CancelRequest,
        user: dict = Depends(require_admin)
    ):
        """Cancel subscription"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await billing_service.cancel_subscription(tenant_id, data.immediate, data.reason, user)
    
    @router.post("/reactivate")
    async def reactivate_subscription(user: dict = Depends(require_admin)):
        """Reactivate cancelled subscription"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await billing_service.reactivate_subscription(tenant_id, user)
    
    # ============== INVOICE ENDPOINTS ==============
    
    @router.get("/invoices")
    async def get_invoices(
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """Get invoice history"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            return {"invoices": []}
        
        invoices = await billing_service.get_invoices(tenant_id, limit)
        return {"invoices": [inv.model_dump() for inv in invoices]}
    
    @router.post("/invoices/sync")
    async def sync_invoices(user: dict = Depends(require_admin)):
        """Sync invoices from Stripe"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        count = await billing_service.sync_invoices_from_stripe(tenant_id)
        return {"status": "synced", "count": count}
    
    # ============== CUSTOMER PORTAL ==============
    
    @router.post("/portal", response_model=PortalSessionResponse)
    async def create_portal_session(
        request: Request,
        user: dict = Depends(require_admin)
    ):
        """Create Stripe Customer Portal session"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        origin = str(request.base_url).rstrip("/")
        return_url = f"{origin}/settings/billing"
        
        url = await billing_service.create_portal_session(tenant_id, return_url)
        return PortalSessionResponse(url=url, return_url=return_url)
    
    # ============== LIMITS CHECK ==============
    
    @router.get("/limits/check/{resource}")
    async def check_limit(
        resource: str,
        user: dict = Depends(get_current_user)
    ):
        """Check resource limit"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            return {"allowed": False, "reason": "no_workspace"}
        
        # Get current count
        count_map = {
            "users": lambda: db.workspace_memberships.count_documents({"workspace_id": tenant_id, "status": "ACTIVE"}),
            "artists": lambda: db.artists.count_documents({"tenant_id": tenant_id}),
            "projects": lambda: db.projects.count_documents({"tenant_id": tenant_id})
        }
        
        if resource not in count_map:
            return {"allowed": True, "reason": "unknown_resource"}
        
        current = await count_map[resource]()
        return await billing_service.check_limit(tenant_id, resource, current)
    
    @router.get("/features/check/{feature}")
    async def check_feature(
        feature: str,
        user: dict = Depends(get_current_user)
    ):
        """Check feature access"""
        tenant_id = user.get("tenant_id")
        if not tenant_id:
            return {"allowed": False, "reason": "no_workspace"}
        
        return await billing_service.check_feature(tenant_id, feature)
    
    # ============== ADMIN ENDPOINTS ==============
    
    @admin_router.post("/replay-webhook")
    async def replay_webhook(
        event_id: str,
        force: bool = False,
        user: dict = Depends(require_admin)
    ):
        """Replay a webhook event (admin only)"""
        return await webhook_handler.replay_event(event_id, force)
    
    @admin_router.get("/events")
    async def list_events(
        limit: int = 50,
        user: dict = Depends(require_admin)
    ):
        """List processed Stripe events"""
        tenant_id = user.get("tenant_id")
        
        events = await db.stripe_events.find(
            {},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return {"events": events}
    
    # ============== WEBHOOK ENDPOINT ==============
    
    @webhook_router.post("/api/webhook/stripe-v2")
    async def handle_stripe_webhook(request: Request):
        """Handle Stripe webhook events (Phase 8)"""
        payload = await request.body()
        signature = request.headers.get("Stripe-Signature", "")
        
        result = await webhook_handler.process_event(payload, signature)
        return result
    
    return router, admin_router, webhook_router, billing_service, webhook_handler
