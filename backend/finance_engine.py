# LabelOS Enterprise - Finance Engine
# Phase 5: ERP-lite Financial Management System
#
# DESIGN PRINCIPLES:
# - Project-level budget tracking
# - Full expense lifecycle with approvals
# - Revenue tracking by source
# - Locked periods for accounting integrity
# - Audit trail on every financial action
# - Export capability for accounting integration

from fastapi import APIRouter, HTTPException, Depends, Request, Query, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
from datetime import datetime, timezone, date
from enum import Enum
from decimal import Decimal
from money import to_minor_units
import uuid
import logging

logger = logging.getLogger("labelos.finance")

finance_router = APIRouter(prefix="/api/finance", tags=["finance"])
security = HTTPBearer(auto_error=False)


# ============== ENUMS ==============

class BudgetStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    EXCEEDED = "exceeded"
    CLOSED = "closed"
    ARCHIVED = "archived"


class ExpenseStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAID = "paid"
    CANCELLED = "cancelled"


class ExpenseCategory(str, Enum):
    PRODUCTION = "production"
    MARKETING = "marketing"
    DISTRIBUTION = "distribution"
    LEGAL = "legal"
    TRAVEL = "travel"
    EQUIPMENT = "equipment"
    SOFTWARE = "software"
    TALENT = "talent"
    ROYALTIES = "royalties"
    ADMINISTRATIVE = "administrative"
    OTHER = "other"


class RevenueSource(str, Enum):
    STREAMING = "streaming"
    DOWNLOADS = "downloads"
    SYNC = "sync"
    MERCHANDISE = "merchandise"
    TOURING = "touring"
    LICENSING = "licensing"
    ADVANCES = "advances"
    GRANTS = "grants"
    OTHER = "other"


class RevenueStatus(str, Enum):
    PROJECTED = "projected"
    CONFIRMED = "confirmed"
    RECEIVED = "received"


class PeriodStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    LOCKED = "locked"


# ============== MODELS ==============

class BudgetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    project_id: Optional[str] = None
    artist_id: Optional[str] = None
    description: Optional[str] = None
    total_amount: Decimal = Field(..., gt=0)
    currency: str = "EUR"
    start_date: str
    end_date: str
    categories: Dict[str, Decimal] = Field(default_factory=dict)
    alert_threshold: float = Field(default=0.8)  # Alert at 80% spent


class BudgetUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    total_amount: Optional[Decimal] = None
    categories: Optional[Dict[str, Decimal]] = None
    alert_threshold: Optional[float] = None
    status: Optional[str] = None


class ExpenseCreate(BaseModel):
    description: str = Field(..., min_length=1, max_length=500)
    amount: Decimal = Field(..., gt=0)
    currency: str = "EUR"
    category: str = ExpenseCategory.OTHER
    budget_id: Optional[str] = None
    project_id: Optional[str] = None
    artist_id: Optional[str] = None
    vendor: Optional[str] = None
    invoice_number: Optional[str] = None
    expense_date: str
    due_date: Optional[str] = None
    notes: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class ExpenseUpdate(BaseModel):
    description: Optional[str] = None
    amount: Optional[Decimal] = None
    category: Optional[str] = None
    vendor: Optional[str] = None
    invoice_number: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class RevenueCreate(BaseModel):
    description: str = Field(..., min_length=1, max_length=500)
    amount: Decimal = Field(..., gt=0)
    currency: str = "EUR"
    source: str = RevenueSource.OTHER
    project_id: Optional[str] = None
    artist_id: Optional[str] = None
    payer: Optional[str] = None
    reference_number: Optional[str] = None
    revenue_date: str
    status: str = RevenueStatus.PROJECTED
    notes: Optional[str] = None


class RevenueUpdate(BaseModel):
    description: Optional[str] = None
    amount: Optional[Decimal] = None
    source: Optional[str] = None
    status: Optional[str] = None
    payer: Optional[str] = None
    notes: Optional[str] = None


class ApprovalAction(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")
    comment: Optional[str] = None


class PeriodLockRequest(BaseModel):
    year: int
    month: int
    reason: Optional[str] = None


# ============== ROUTE FACTORY ==============

def create_finance_routes(db, event_bus=None, audit_service=None):
    from auth_enhanced import decode_token
    from core import get_tenant_context, require_tenant, EventType, AuditCategory
    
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
    
    def get_tenant_filter(user: dict) -> dict:
        if user.get("role") == "super_admin":
            return {}
        return {"tenant_id": user.get("tenant_id")}
    
    async def check_finance_permission(user: dict, action: str):
        """Check if user has finance permission"""
        role = user.get("system_role") or user.get("role", "")
        
        # Roles that can read finance
        read_roles = ["SYSTEM_ADMIN", "LABEL_ADMIN", "FINANCE_ADMIN", "FINANCE_RESTRICT", "OPS_MANAGER", "admin", "super_admin"]
        # Roles that can write/approve finance
        write_roles = ["SYSTEM_ADMIN", "LABEL_ADMIN", "FINANCE_ADMIN", "admin", "super_admin"]
        # Roles that can lock periods
        admin_roles = ["SYSTEM_ADMIN", "FINANCE_ADMIN", "super_admin"]
        
        if action == "read" and role not in read_roles:
            raise HTTPException(status_code=403, detail="Finance read access denied")
        if action in ["create", "update", "delete", "approve"] and role not in write_roles:
            raise HTTPException(status_code=403, detail="Finance write access denied")
        if action in ["lock"] and role not in admin_roles:
            raise HTTPException(status_code=403, detail="Finance admin access denied")
    
    async def check_period_locked(tenant_id: str, date_str: str):
        """Check if period is locked for modifications"""
        try:
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            period_key = f"{dt.year}-{dt.month:02d}"
            
            locked = await db.finance_periods.find_one({
                "tenant_id": tenant_id,
                "period_key": period_key,
                "status": PeriodStatus.LOCKED
            })
            
            if locked:
                raise HTTPException(
                    status_code=403,
                    detail=f"Period {period_key} is locked. Cannot modify financial records."
                )
        except ValueError:
            pass  # Invalid date format, let other validation handle it
    
    async def emit_event(event_type: str, tenant_id: str, user_id: str, resource_type: str, 
                         resource_id: str, data: dict, before: dict = None, after: dict = None):
        """Emit finance event"""
        if event_bus:
            await event_bus.publish(
                event_type=event_type,
                tenant_id=tenant_id,
                user_id=user_id,
                resource_type=resource_type,
                resource_id=resource_id,
                data=data,
                before=before,
                after=after
            )
    
    async def log_audit(tenant_id: str, user_id: str, user_email: str, action: str,
                        resource_type: str, resource_id: str, before: dict = None, 
                        after: dict = None, metadata: dict = None):
        """Log finance action to immutable audit"""
        if audit_service:
            await audit_service.log(
                tenant_id=tenant_id,
                action=action,
                category=AuditCategory.FINANCE,
                severity="info",
                user_id=user_id,
                user_email=user_email,
                resource_type=resource_type,
                resource_id=resource_id,
                before_state=before,
                after_state=after,
                metadata=metadata,
                compliance_flags=["FINANCIAL"]
            )
    
    # ==================== BUDGETS ====================
    
    @finance_router.get("/budgets")
    async def list_budgets(
        request: Request,
        project_id: Optional[str] = None,
        artist_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = Query(default=50, le=200),
        offset: int = 0,
        user: dict = Depends(get_current_user)
    ):
        """List all budgets with filters"""
        await check_finance_permission(user, "read")
        
        query = get_tenant_filter(user)
        if project_id:
            query["project_id"] = project_id
        if artist_id:
            query["artist_id"] = artist_id
        if status:
            query["status"] = status
        
        total = await db.finance_budgets.count_documents(query)
        budgets = await db.finance_budgets.find(
            query, {"_id": 0}
        ).sort("created_at", -1).skip(offset).limit(limit).to_list(limit)
        
        # Calculate spent amounts for each budget
        for budget in budgets:
            spent = await db.finance_expenses.aggregate([
                {"$match": {
                    "budget_id": budget["id"],
                    "status": {"$in": ["approved", "paid"]}
                }},
                {"$group": {"_id": None, "total": {"$sum": "$amount_minor"}}}
            ]).to_list(1)
            budget["spent_amount"] = spent[0]["total"] if spent else 0
            budget["remaining_amount"] = budget["total_amount_minor"] - budget["spent_amount"]
            budget["utilization_percent"] = (budget["spent_amount"] / budget["total_amount_minor"] * 100) if budget["total_amount_minor"] > 0 else 0
        
        return {
            "budgets": budgets,
            "total": total,
            "limit": limit,
            "offset": offset
        }
    
    @finance_router.post("/budgets")
    async def create_budget(
        request: Request,
        data: BudgetCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a new budget"""
        await check_finance_permission(user, "create")
        
        tenant_id = user.get("tenant_id")
        now = datetime.now(timezone.utc).isoformat()
        
        # Validate category allocations don't exceed total
        if data.categories:
            total_allocated = sum(data.categories.values())
            if total_allocated > data.total_amount:
                raise HTTPException(
                    status_code=400,
                    detail=f"Category allocations ({total_allocated}) exceed total budget ({data.total_amount})"
                )
        
        budget = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "name": data.name,
            "description": data.description,
            "project_id": data.project_id,
            "artist_id": data.artist_id,
            "total_amount_minor": to_minor_units(data.total_amount, data.currency),
            "currency": data.currency,
            "start_date": data.start_date,
            "end_date": data.end_date,
            "categories_minor": {key: to_minor_units(value, data.currency) for key, value in data.categories.items()},
            "alert_threshold": data.alert_threshold,
            "status": BudgetStatus.ACTIVE,
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now
        }
        
        await db.finance_budgets.insert_one(budget)
        
        # Emit event and log audit
        await emit_event(
            EventType.BUDGET_CREATED, tenant_id, user["id"],
            "budget", budget["id"],
            {"name": budget["name"], "amount_minor": budget["total_amount_minor"], "currency": budget["currency"]}
        )
        await log_audit(
            tenant_id, user["id"], user["email"], "budget.created",
            "budget", budget["id"], after=budget
        )
        
        return {"message": "Budget created", "budget": {k: v for k, v in budget.items() if k != "_id"}}
    
    @finance_router.get("/budgets/{budget_id}")
    async def get_budget(
        request: Request,
        budget_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get budget details with spending breakdown"""
        await check_finance_permission(user, "read")
        
        query = {**get_tenant_filter(user), "id": budget_id}
        budget = await db.finance_budgets.find_one(query, {"_id": 0})
        
        if not budget:
            raise HTTPException(status_code=404, detail="Budget not found")
        
        # Get expenses for this budget
        expenses = await db.finance_expenses.find(
            {"budget_id": budget_id},
            {"_id": 0}
        ).sort("expense_date", -1).to_list(500)
        
        # Calculate category spending
        category_spending = {}
        for exp in expenses:
            if exp["status"] in ["approved", "paid"]:
                cat = exp.get("category", "other")
                category_spending[cat] = category_spending.get(cat, 0) + exp["amount_minor"]
        
        # Calculate totals
        approved_total = sum(e["amount_minor"] for e in expenses if e["status"] in ["approved", "paid"])
        pending_total = sum(e["amount_minor"] for e in expenses if e["status"] == "pending")
        
        return {
            "budget": budget,
            "expenses": expenses[:20],  # Last 20
            "expense_count": len(expenses),
            "totals": {
                "approved": approved_total,
                "pending": pending_total,
                "remaining": budget["total_amount_minor"] - approved_total,
                "utilization_percent": (approved_total / budget["total_amount_minor"] * 100) if budget["total_amount_minor"] > 0 else 0
            },
            "category_spending": category_spending,
            "category_budgets": budget.get("categories_minor", {})
        }
    
    @finance_router.put("/budgets/{budget_id}")
    async def update_budget(
        request: Request,
        budget_id: str,
        data: BudgetUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a budget"""
        await check_finance_permission(user, "update")
        
        tenant_id = user.get("tenant_id")
        query = {**get_tenant_filter(user), "id": budget_id}
        
        budget = await db.finance_budgets.find_one(query, {"_id": 0})
        if not budget:
            raise HTTPException(status_code=404, detail="Budget not found")
        
        if budget["status"] == BudgetStatus.LOCKED:
            raise HTTPException(status_code=403, detail="Cannot modify locked budget")
        
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        if "total_amount" in updates:
            updates["total_amount_minor"] = to_minor_units(updates.pop("total_amount"), budget["currency"])
        if "categories" in updates:
            updates["categories_minor"] = {key: to_minor_units(value, budget["currency"]) for key, value in updates.pop("categories").items()}
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        updates["updated_by"] = user["id"]
        
        await db.finance_budgets.update_one(query, {"$set": updates})
        
        updated = await db.finance_budgets.find_one(query, {"_id": 0})
        
        await log_audit(
            tenant_id, user["id"], user["email"], "budget.updated",
            "budget", budget_id, before=budget, after=updated
        )
        
        return {"message": "Budget updated", "budget": updated}
    
    # ==================== EXPENSES ====================
    
    @finance_router.get("/expenses")
    async def list_expenses(
        request: Request,
        budget_id: Optional[str] = None,
        project_id: Optional[str] = None,
        artist_id: Optional[str] = None,
        category: Optional[str] = None,
        status: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = Query(default=50, le=200),
        offset: int = 0,
        user: dict = Depends(get_current_user)
    ):
        """List expenses with filters"""
        await check_finance_permission(user, "read")
        
        query = get_tenant_filter(user)
        if budget_id:
            query["budget_id"] = budget_id
        if project_id:
            query["project_id"] = project_id
        if artist_id:
            query["artist_id"] = artist_id
        if category:
            query["category"] = category
        if status:
            query["status"] = status
        if start_date:
            query["expense_date"] = {"$gte": start_date}
        if end_date:
            query.setdefault("expense_date", {})["$lte"] = end_date
        
        total = await db.finance_expenses.count_documents(query)
        expenses = await db.finance_expenses.find(
            query, {"_id": 0}
        ).sort("expense_date", -1).skip(offset).limit(limit).to_list(limit)
        
        # Calculate totals by status
        totals_pipeline = [
            {"$match": get_tenant_filter(user)},
            {"$group": {
                "_id": "$status",
                "total": {"$sum": "$amount_minor"},
                "count": {"$sum": 1}
            }}
        ]
        totals_result = await db.finance_expenses.aggregate(totals_pipeline).to_list(20)
        totals = {item["_id"]: {"amount": item["total"], "count": item["count"]} for item in totals_result}
        
        return {
            "expenses": expenses,
            "total": total,
            "limit": limit,
            "offset": offset,
            "totals_by_status": totals
        }
    
    @finance_router.post("/expenses")
    async def create_expense(
        request: Request,
        data: ExpenseCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a new expense"""
        await check_finance_permission(user, "create")
        
        tenant_id = user.get("tenant_id")
        
        # Check if period is locked
        await check_period_locked(tenant_id, data.expense_date)
        
        now = datetime.now(timezone.utc).isoformat()
        
        expense = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "description": data.description,
            "amount_minor": to_minor_units(data.amount, data.currency),
            "currency": data.currency,
            "category": data.category,
            "budget_id": data.budget_id,
            "project_id": data.project_id,
            "artist_id": data.artist_id,
            "vendor": data.vendor,
            "invoice_number": data.invoice_number,
            "expense_date": data.expense_date,
            "due_date": data.due_date,
            "notes": data.notes,
            "tags": data.tags,
            "status": ExpenseStatus.PENDING,
            "receipt_url": None,
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now
        }
        
        await db.finance_expenses.insert_one(expense)
        
        # Check if budget is exceeded
        if data.budget_id:
            await check_budget_alert(db, data.budget_id, tenant_id, user["id"], event_bus)
        
        await emit_event(
            EventType.EXPENSE_CREATED, tenant_id, user["id"],
            "expense", expense["id"],
            {"description": expense["description"], "amount_minor": expense["amount_minor"], "category": expense["category"]}
        )
        await log_audit(
            tenant_id, user["id"], user["email"], "expense.created",
            "expense", expense["id"], after=expense
        )
        
        return {"message": "Expense created", "expense": {k: v for k, v in expense.items() if k != "_id"}}
    
    @finance_router.get("/expenses/{expense_id}")
    async def get_expense(
        request: Request,
        expense_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get expense details"""
        await check_finance_permission(user, "read")
        
        query = {**get_tenant_filter(user), "id": expense_id}
        expense = await db.finance_expenses.find_one(query, {"_id": 0})
        
        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        # Get approval history
        approvals = await db.finance_approvals.find(
            {"expense_id": expense_id},
            {"_id": 0}
        ).sort("created_at", -1).to_list(20)
        
        return {
            "expense": expense,
            "approval_history": approvals
        }
    
    @finance_router.put("/expenses/{expense_id}")
    async def update_expense(
        request: Request,
        expense_id: str,
        data: ExpenseUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update an expense (only if not approved/paid)"""
        await check_finance_permission(user, "update")
        
        tenant_id = user.get("tenant_id")
        query = {**get_tenant_filter(user), "id": expense_id}
        
        expense = await db.finance_expenses.find_one(query, {"_id": 0})
        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        if expense["status"] in [ExpenseStatus.APPROVED, ExpenseStatus.PAID]:
            raise HTTPException(status_code=403, detail="Cannot modify approved/paid expense")
        
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        if "amount" in updates:
            updates["amount_minor"] = to_minor_units(updates.pop("amount"), expense["currency"])
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        updates["updated_by"] = user["id"]
        
        await db.finance_expenses.update_one(query, {"$set": updates})
        
        updated = await db.finance_expenses.find_one(query, {"_id": 0})
        
        await log_audit(
            tenant_id, user["id"], user["email"], "expense.updated",
            "expense", expense_id, before=expense, after=updated
        )
        
        return {"message": "Expense updated", "expense": updated}
    
    @finance_router.post("/expenses/{expense_id}/approve")
    async def approve_expense(
        request: Request,
        expense_id: str,
        data: ApprovalAction,
        user: dict = Depends(get_current_user)
    ):
        """Approve or reject an expense"""
        await check_finance_permission(user, "approve")
        
        tenant_id = user.get("tenant_id")
        query = {**get_tenant_filter(user), "id": expense_id}
        
        expense = await db.finance_expenses.find_one(query, {"_id": 0})
        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        if expense["status"] != ExpenseStatus.PENDING:
            raise HTTPException(status_code=400, detail="Expense is not pending approval")
        
        now = datetime.now(timezone.utc).isoformat()
        new_status = ExpenseStatus.APPROVED if data.action == "approve" else ExpenseStatus.REJECTED
        
        # Update expense
        await db.finance_expenses.update_one(query, {"$set": {
            "status": new_status,
            "approved_by": user["id"],
            "approved_at": now,
            "approval_comment": data.comment,
            "updated_at": now
        }})
        
        # Record approval action
        approval = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "expense_id": expense_id,
            "action": data.action,
            "comment": data.comment,
            "performed_by": user["id"],
            "performed_by_name": user.get("name"),
            "created_at": now
        }
        await db.finance_approvals.insert_one(approval)
        
        # Emit event
        event_type = EventType.EXPENSE_APPROVED if data.action == "approve" else EventType.EXPENSE_REJECTED
        await emit_event(
            event_type, tenant_id, user["id"],
            "expense", expense_id,
            {"description": expense["description"], "amount_minor": expense["amount_minor"], "action": data.action}
        )
        
        await log_audit(
            tenant_id, user["id"], user["email"], f"expense.{data.action}d",
            "expense", expense_id,
            before={"status": expense["status"]},
            after={"status": new_status},
            metadata={"comment": data.comment}
        )
        
        # Check budget alert after approval
        if data.action == "approve" and expense.get("budget_id"):
            await check_budget_alert(db, expense["budget_id"], tenant_id, user["id"], event_bus)
        
        return {"message": f"Expense {data.action}d", "new_status": new_status}
    
    @finance_router.post("/expenses/{expense_id}/receipt")
    async def upload_receipt(
        request: Request,
        expense_id: str,
        file: UploadFile = File(...),
        user: dict = Depends(get_current_user)
    ):
        """Upload receipt for expense"""
        await check_finance_permission(user, "update")
        
        tenant_id = user.get("tenant_id")
        query = {**get_tenant_filter(user), "id": expense_id}
        
        expense = await db.finance_expenses.find_one(query, {"_id": 0})
        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        # In production, upload to S3/GCS. For now, store metadata
        receipt_id = str(uuid.uuid4())
        receipt_record = {
            "id": receipt_id,
            "expense_id": expense_id,
            "filename": file.filename,
            "content_type": file.content_type,
            "size": file.size,
            "uploaded_by": user["id"],
            "uploaded_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.finance_receipts.insert_one(receipt_record)
        
        # Update expense with receipt reference
        await db.finance_expenses.update_one(query, {"$set": {
            "receipt_id": receipt_id,
            "receipt_filename": file.filename,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }})
        
        return {"message": "Receipt uploaded", "receipt_id": receipt_id}
    
    # ==================== REVENUES ====================
    
    @finance_router.get("/revenues")
    async def list_revenues(
        request: Request,
        project_id: Optional[str] = None,
        artist_id: Optional[str] = None,
        source: Optional[str] = None,
        status: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = Query(default=50, le=200),
        offset: int = 0,
        user: dict = Depends(get_current_user)
    ):
        """List revenues with filters"""
        await check_finance_permission(user, "read")
        
        query = get_tenant_filter(user)
        if project_id:
            query["project_id"] = project_id
        if artist_id:
            query["artist_id"] = artist_id
        if source:
            query["source"] = source
        if status:
            query["status"] = status
        if start_date:
            query["revenue_date"] = {"$gte": start_date}
        if end_date:
            query.setdefault("revenue_date", {})["$lte"] = end_date
        
        total = await db.finance_revenues.count_documents(query)
        revenues = await db.finance_revenues.find(
            query, {"_id": 0}
        ).sort("revenue_date", -1).skip(offset).limit(limit).to_list(limit)
        
        # Calculate totals by source
        totals_pipeline = [
            {"$match": get_tenant_filter(user)},
            {"$group": {
                "_id": "$source",
                "total": {"$sum": "$amount_minor"},
                "count": {"$sum": 1}
            }}
        ]
        totals_result = await db.finance_revenues.aggregate(totals_pipeline).to_list(20)
        totals = {item["_id"]: {"amount": item["total"], "count": item["count"]} for item in totals_result}
        
        return {
            "revenues": revenues,
            "total": total,
            "limit": limit,
            "offset": offset,
            "totals_by_source": totals
        }
    
    @finance_router.post("/revenues")
    async def create_revenue(
        request: Request,
        data: RevenueCreate,
        user: dict = Depends(get_current_user)
    ):
        """Record a revenue entry"""
        await check_finance_permission(user, "create")
        
        tenant_id = user.get("tenant_id")
        await check_period_locked(tenant_id, data.revenue_date)
        
        now = datetime.now(timezone.utc).isoformat()
        
        revenue = {
            "id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "description": data.description,
            "amount_minor": to_minor_units(data.amount, data.currency),
            "currency": data.currency,
            "source": data.source,
            "project_id": data.project_id,
            "artist_id": data.artist_id,
            "payer": data.payer,
            "reference_number": data.reference_number,
            "revenue_date": data.revenue_date,
            "status": data.status,
            "notes": data.notes,
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now
        }
        
        await db.finance_revenues.insert_one(revenue)
        
        await emit_event(
            EventType.REVENUE_RECORDED, tenant_id, user["id"],
            "revenue", revenue["id"],
            {"description": revenue["description"], "amount_minor": revenue["amount_minor"], "source": revenue["source"]}
        )
        await log_audit(
            tenant_id, user["id"], user["email"], "revenue.created",
            "revenue", revenue["id"], after=revenue
        )
        
        return {"message": "Revenue recorded", "revenue": {k: v for k, v in revenue.items() if k != "_id"}}
    
    @finance_router.put("/revenues/{revenue_id}")
    async def update_revenue(
        request: Request,
        revenue_id: str,
        data: RevenueUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update a revenue entry"""
        await check_finance_permission(user, "update")
        
        tenant_id = user.get("tenant_id")
        query = {**get_tenant_filter(user), "id": revenue_id}
        
        revenue = await db.finance_revenues.find_one(query, {"_id": 0})
        if not revenue:
            raise HTTPException(status_code=404, detail="Revenue not found")
        
        await check_period_locked(tenant_id, revenue["revenue_date"])
        
        updates = {k: v for k, v in data.model_dump().items() if v is not None}
        if "amount" in updates:
            updates["amount_minor"] = to_minor_units(updates.pop("amount"), revenue["currency"])
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        updates["updated_by"] = user["id"]
        
        await db.finance_revenues.update_one(query, {"$set": updates})
        
        updated = await db.finance_revenues.find_one(query, {"_id": 0})
        
        await log_audit(
            tenant_id, user["id"], user["email"], "revenue.updated",
            "revenue", revenue_id, before=revenue, after=updated
        )
        
        return {"message": "Revenue updated", "revenue": updated}
    
    # ==================== REPORTS ====================
    
    @finance_router.get("/reports/cashflow")
    async def get_cashflow_report(
        request: Request,
        start_date: str = Query(...),
        end_date: str = Query(...),
        group_by: str = Query(default="month", pattern="^(day|week|month)$"),
        user: dict = Depends(get_current_user)
    ):
        """Get cash flow report (in/out)"""
        await check_finance_permission(user, "read")
        
        tenant_filter = get_tenant_filter(user)
        
        # Get approved expenses in date range
        expenses = await db.finance_expenses.find({
            **tenant_filter,
            "status": {"$in": ["approved", "paid"]},
            "expense_date": {"$gte": start_date, "$lte": end_date}
        }, {"_id": 0, "amount_minor": 1, "expense_date": 1, "category": 1}).to_list(10000)
        
        # Get confirmed/received revenues in date range
        revenues = await db.finance_revenues.find({
            **tenant_filter,
            "status": {"$in": ["confirmed", "received"]},
            "revenue_date": {"$gte": start_date, "$lte": end_date}
        }, {"_id": 0, "amount_minor": 1, "revenue_date": 1, "source": 1}).to_list(10000)
        
        total_in = sum(r["amount_minor"] for r in revenues)
        total_out = sum(e["amount_minor"] for e in expenses)
        net = total_in - total_out
        
        # Group by category/source
        expenses_by_category = {}
        for e in expenses:
            cat = e.get("category", "other")
            expenses_by_category[cat] = expenses_by_category.get(cat, 0) + e["amount_minor"]
        
        revenues_by_source = {}
        for r in revenues:
            src = r.get("source", "other")
            revenues_by_source[src] = revenues_by_source.get(src, 0) + r["amount_minor"]
        
        return {
            "period": {"start": start_date, "end": end_date},
            "summary": {
                "total_in": total_in,
                "total_out": total_out,
                "net": net,
                "margin_percent": (net / total_in * 100) if total_in > 0 else 0
            },
            "expenses_by_category": expenses_by_category,
            "revenues_by_source": revenues_by_source,
            "expense_count": len(expenses),
            "revenue_count": len(revenues)
        }
    
    @finance_router.get("/reports/monthly")
    async def get_monthly_summary(
        request: Request,
        year: int = Query(...),
        month: int = Query(..., ge=1, le=12),
        user: dict = Depends(get_current_user)
    ):
        """Get monthly financial summary"""
        await check_finance_permission(user, "read")
        
        tenant_filter = get_tenant_filter(user)
        
        start_date = f"{year}-{month:02d}-01"
        if month == 12:
            end_date = f"{year + 1}-01-01"
        else:
            end_date = f"{year}-{month + 1:02d}-01"
        
        # Expenses
        expenses_pipeline = [
            {"$match": {
                **tenant_filter,
                "expense_date": {"$gte": start_date, "$lt": end_date},
                "status": {"$in": ["approved", "paid"]}
            }},
            {"$group": {
                "_id": "$category",
                "total": {"$sum": "$amount_minor"},
                "count": {"$sum": 1}
            }}
        ]
        expenses_by_cat = await db.finance_expenses.aggregate(expenses_pipeline).to_list(20)
        
        # Revenues
        revenues_pipeline = [
            {"$match": {
                **tenant_filter,
                "revenue_date": {"$gte": start_date, "$lt": end_date},
                "status": {"$in": ["confirmed", "received"]}
            }},
            {"$group": {
                "_id": "$source",
                "total": {"$sum": "$amount_minor"},
                "count": {"$sum": 1}
            }}
        ]
        revenues_by_source = await db.finance_revenues.aggregate(revenues_pipeline).to_list(20)
        
        # Pending approvals
        pending = await db.finance_expenses.count_documents({
            **tenant_filter,
            "status": "pending"
        })
        
        # Period status
        period_key = f"{year}-{month:02d}"
        period = await db.finance_periods.find_one({
            "tenant_id": tenant_filter.get("tenant_id"),
            "period_key": period_key
        }, {"_id": 0})
        
        total_expenses = sum(e["total"] for e in expenses_by_cat)
        total_revenues = sum(r["total"] for r in revenues_by_source)
        
        return {
            "period": {"year": year, "month": month, "key": period_key},
            "period_status": period.get("status", "open") if period else "open",
            "totals": {
                "expenses": total_expenses,
                "revenues": total_revenues,
                "net": total_revenues - total_expenses
            },
            "expenses_by_category": {e["_id"]: e for e in expenses_by_cat},
            "revenues_by_source": {r["_id"]: r for r in revenues_by_source},
            "pending_approvals": pending
        }
    
    # ==================== PERIOD MANAGEMENT ====================
    
    @finance_router.get("/periods")
    async def list_periods(
        request: Request,
        year: Optional[int] = None,
        user: dict = Depends(get_current_user)
    ):
        """List financial periods with status"""
        await check_finance_permission(user, "read")
        
        query = get_tenant_filter(user)
        if year:
            query["period_key"] = {"$regex": f"^{year}"}
        
        periods = await db.finance_periods.find(
            query, {"_id": 0}
        ).sort("period_key", -1).to_list(100)
        
        return {"periods": periods}
    
    @finance_router.post("/periods/lock")
    async def lock_period(
        request: Request,
        data: PeriodLockRequest,
        user: dict = Depends(get_current_user)
    ):
        """Lock a financial period (no more modifications)"""
        await check_finance_permission(user, "lock")
        
        tenant_id = user.get("tenant_id")
        period_key = f"{data.year}-{data.month:02d}"
        now = datetime.now(timezone.utc).isoformat()
        
        # Check for pending expenses in this period
        start_date = f"{data.year}-{data.month:02d}-01"
        if data.month == 12:
            end_date = f"{data.year + 1}-01-01"
        else:
            end_date = f"{data.year}-{data.month + 1:02d}-01"
        
        pending_count = await db.finance_expenses.count_documents({
            "tenant_id": tenant_id,
            "expense_date": {"$gte": start_date, "$lt": end_date},
            "status": "pending"
        })
        
        if pending_count > 0:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot lock period with {pending_count} pending expenses"
            )
        
        # Create or update period
        period = {
            "tenant_id": tenant_id,
            "period_key": period_key,
            "year": data.year,
            "month": data.month,
            "status": PeriodStatus.LOCKED,
            "locked_by": user["id"],
            "locked_at": now,
            "lock_reason": data.reason,
            "updated_at": now
        }
        
        await db.finance_periods.update_one(
            {"tenant_id": tenant_id, "period_key": period_key},
            {"$set": period},
            upsert=True
        )
        
        await emit_event(
            EventType.PERIOD_LOCKED, tenant_id, user["id"],
            "period", period_key,
            {"year": data.year, "month": data.month, "reason": data.reason}
        )
        await log_audit(
            tenant_id, user["id"], user["email"], "period.locked",
            "period", period_key,
            after={"status": "locked"},
            metadata={"reason": data.reason}
        )
        
        return {"message": f"Period {period_key} locked", "period": period}
    
    # ==================== EXPORT ====================
    
    @finance_router.get("/export/expenses")
    async def export_expenses(
        request: Request,
        start_date: str = Query(...),
        end_date: str = Query(...),
        format: str = Query(default="json", pattern="^(json|csv)$"),
        user: dict = Depends(get_current_user)
    ):
        """Export expenses for accounting"""
        await check_finance_permission(user, "read")
        
        expenses = await db.finance_expenses.find({
            **get_tenant_filter(user),
            "expense_date": {"$gte": start_date, "$lte": end_date}
        }, {"_id": 0}).sort("expense_date", 1).to_list(10000)
        
        if format == "csv":
            # Return CSV-ready structure
            headers = ["id", "date", "description", "amount_minor", "currency", "category",
                      "vendor", "invoice", "status", "budget_id", "project_id"]
            rows = [[
                e.get("id"), e.get("expense_date"), e.get("description"),
                e.get("amount_minor"), e.get("currency"), e.get("category"),
                e.get("vendor"), e.get("invoice_number"), e.get("status"),
                e.get("budget_id"), e.get("project_id")
            ] for e in expenses]
            return {"headers": headers, "rows": rows, "count": len(expenses)}
        
        return {"expenses": expenses, "count": len(expenses)}
    
    @finance_router.get("/export/revenues")
    async def export_revenues(
        request: Request,
        start_date: str = Query(...),
        end_date: str = Query(...),
        format: str = Query(default="json", pattern="^(json|csv)$"),
        user: dict = Depends(get_current_user)
    ):
        """Export revenues for accounting"""
        await check_finance_permission(user, "read")
        
        revenues = await db.finance_revenues.find({
            **get_tenant_filter(user),
            "revenue_date": {"$gte": start_date, "$lte": end_date}
        }, {"_id": 0}).sort("revenue_date", 1).to_list(10000)
        
        if format == "csv":
            headers = ["id", "date", "description", "amount_minor", "currency", "source",
                      "payer", "reference", "status", "project_id", "artist_id"]
            rows = [[
                r.get("id"), r.get("revenue_date"), r.get("description"),
                r.get("amount_minor"), r.get("currency"), r.get("source"),
                r.get("payer"), r.get("reference_number"), r.get("status"),
                r.get("project_id"), r.get("artist_id")
            ] for r in revenues]
            return {"headers": headers, "rows": rows, "count": len(revenues)}
        
        return {"revenues": revenues, "count": len(revenues)}
    
    return finance_router


# ==================== HELPERS ====================

async def check_budget_alert(db, budget_id: str, tenant_id: str, user_id: str, event_bus):
    """Check if budget alert threshold is exceeded"""
    budget = await db.finance_budgets.find_one({"id": budget_id}, {"_id": 0})
    if not budget:
        return
    
    # Calculate spent
    spent = await db.finance_expenses.aggregate([
        {"$match": {
            "budget_id": budget_id,
            "status": {"$in": ["approved", "paid"]}
        }},
        {"$group": {"_id": None, "total": {"$sum": "$amount_minor"}}}
    ]).to_list(1)
    
    spent_amount = spent[0]["total"] if spent else 0
    utilization = spent_amount / budget["total_amount_minor"] if budget["total_amount_minor"] > 0 else 0
    
    # Check threshold
    threshold = budget.get("alert_threshold", 0.8)
    
    if utilization >= 1.0:
        # Budget exceeded
        await db.finance_budgets.update_one(
            {"id": budget_id},
            {"$set": {"status": BudgetStatus.EXCEEDED}}
        )
        if event_bus:
            from core import EventType
            await event_bus.publish(
                event_type=EventType.BUDGET_EXCEEDED,
                tenant_id=tenant_id,
                user_id=user_id,
                resource_type="budget",
                resource_id=budget_id,
                data={
                    "name": budget["name"],
                    "project_name": budget.get("project_id"),
                    "total": budget["total_amount_minor"],
                    "spent": spent_amount,
                    "utilization_percent": utilization * 100
                }
            )
    elif utilization >= threshold:
        # Approaching threshold - could emit warning event
        logger.warning(f"Budget {budget_id} at {utilization*100:.1f}% utilization")
