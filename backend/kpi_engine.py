# LabelOS - KPI Engine
# Collects, calculates, and aggregates key performance indicators
# Provides real-time metrics and historical trends
#
# ARCHITECTURE:
# - Modular KPI definitions
# - Real-time + batch calculation modes
# - Snapshot system for historical tracking
# - Category-based organization

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import asyncio
import logging

logger = logging.getLogger(__name__)


# ============== ENUMS ==============

class KPICategory(str, Enum):
    FINANCE = "finance"
    OPS = "ops"
    RELEASES = "releases"
    ARTISTS = "artists"
    LEGAL = "legal"
    TEAM = "team"
    CUSTOM = "custom"


class KPIType(str, Enum):
    NUMBER = "number"
    CURRENCY = "currency"
    PERCENTAGE = "percentage"
    RATIO = "ratio"
    DURATION = "duration"


class CalculationMethod(str, Enum):
    COUNT = "count"
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    RATIO = "ratio"
    PERCENTAGE = "percentage"
    CUSTOM = "custom"


class Granularity(str, Enum):
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class TrendDirection(str, Enum):
    UP = "up"
    DOWN = "down"
    STABLE = "stable"


class KPIStatus(str, Enum):
    NORMAL = "normal"
    WARNING = "warning"
    CRITICAL = "critical"
    EXCELLENT = "excellent"


# ============== MODELS ==============

class KPIDefinition(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    category: KPICategory
    type: KPIType = KPIType.NUMBER
    calculation: Dict[str, Any]
    thresholds: Optional[Dict[str, float]] = None
    refresh_interval: int = 3600
    enabled: bool = True


class KPIValue(BaseModel):
    kpi_code: str
    name: str
    category: str
    type: str
    value: float
    formatted_value: str
    previous_value: Optional[float] = None
    change: Optional[float] = None
    change_formatted: Optional[str] = None
    trend: Optional[str] = None
    status: str = "normal"
    timestamp: str


class KPIDashboard(BaseModel):
    workspace_id: str
    generated_at: str
    summary: Dict[str, Any]
    by_category: Dict[str, List[Dict[str, Any]]]
    alerts: List[Dict[str, Any]]


# ============== DEFAULT KPI DEFINITIONS ==============

DEFAULT_KPIS = [
    # Finance KPIs
    {
        "code": "finance_revenue_mtd",
        "name": "Revenue MTD",
        "name_fr": "Revenus du mois",
        "category": "finance",
        "type": "currency",
        "calculation": {
            "method": "sum",
            "collection": "finance_revenues",
            "field": "amount",
            "filters": {"status": "received"},
            "period": "mtd"
        },
        "thresholds": {"warning": 5000, "critical": 1000, "target": 50000}
    },
    {
        "code": "finance_expenses_mtd",
        "name": "Expenses MTD",
        "name_fr": "Dépenses du mois",
        "category": "finance",
        "type": "currency",
        "calculation": {
            "method": "sum",
            "collection": "finance_expenses",
            "field": "amount",
            "period": "mtd"
        }
    },
    {
        "code": "finance_pending_approvals",
        "name": "Pending Approvals",
        "name_fr": "Approbations en attente",
        "category": "finance",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "finance_expenses",
            "filters": {"status": "pending"}
        },
        "thresholds": {"warning": 10, "critical": 25}
    },
    {
        "code": "finance_budget_utilization",
        "name": "Budget Utilization",
        "name_fr": "Utilisation budget",
        "category": "finance",
        "type": "percentage",
        "calculation": {
            "method": "custom",
            "custom_func": "budget_utilization"
        },
        "thresholds": {"warning": 80, "critical": 95}
    },
    
    # Operations KPIs
    {
        "code": "ops_tasks_open",
        "name": "Open Tasks",
        "name_fr": "Tâches ouvertes",
        "category": "ops",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "pms_tasks",
            "filters": {"status": {"$nin": ["done", "COMPLETED", "cancelled"]}}
        }
    },
    {
        "code": "ops_tasks_overdue",
        "name": "Overdue Tasks",
        "name_fr": "Tâches en retard",
        "category": "ops",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "pms_tasks",
            "filters": {
                "status": {"$nin": ["done", "COMPLETED", "cancelled"]},
                "deadline": {"$lt": "$$NOW"}
            }
        },
        "thresholds": {"warning": 5, "critical": 15}
    },
    {
        "code": "ops_completion_rate_7d",
        "name": "Completion Rate (7d)",
        "name_fr": "Taux complétion (7j)",
        "category": "ops",
        "type": "percentage",
        "calculation": {
            "method": "custom",
            "custom_func": "task_completion_rate",
            "params": {"days": 7}
        }
    },
    {
        "code": "ops_avg_task_duration",
        "name": "Avg Task Duration",
        "name_fr": "Durée moyenne tâche",
        "category": "ops",
        "type": "duration",
        "calculation": {
            "method": "custom",
            "custom_func": "avg_task_duration"
        }
    },
    
    # Releases KPIs
    {
        "code": "releases_pipeline",
        "name": "Releases in Pipeline",
        "name_fr": "Releases en cours",
        "category": "releases",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "releases",
            "filters": {"status": {"$nin": ["DELIVERED", "delivered", "cancelled"]}}
        }
    },
    {
        "code": "releases_delivered_mtd",
        "name": "Delivered MTD",
        "name_fr": "Livrées ce mois",
        "category": "releases",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "releases",
            "filters": {"status": {"$in": ["DELIVERED", "delivered"]}},
            "period": "mtd"
        }
    },
    {
        "code": "releases_qc_pending",
        "name": "QC Pending",
        "name_fr": "En attente QC",
        "category": "releases",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "releases",
            "filters": {"status": {"$in": ["DRAFT", "QC_PENDING", "qc_pending"]}}
        },
        "thresholds": {"warning": 10, "critical": 20}
    },
    {
        "code": "releases_upcoming_30d",
        "name": "Upcoming (30d)",
        "name_fr": "Sorties à venir (30j)",
        "category": "releases",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "releases",
            "filters": {
                "status": {"$nin": ["DELIVERED", "delivered", "cancelled"]},
                "release_date": {"$gte": "$$NOW", "$lte": "$$NOW+30d"}
            }
        }
    },
    
    # Artists KPIs
    {
        "code": "artists_active",
        "name": "Active Artists",
        "name_fr": "Artistes actifs",
        "category": "artists",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "artists",
            "filters": {"status": "active"}
        }
    },
    {
        "code": "artists_total",
        "name": "Total Artists",
        "name_fr": "Artistes total",
        "category": "artists",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "artists"
        }
    },
    {
        "code": "artists_releases_avg",
        "name": "Avg Releases/Artist",
        "name_fr": "Moy. releases/artiste",
        "category": "artists",
        "type": "number",
        "calculation": {
            "method": "custom",
            "custom_func": "avg_releases_per_artist"
        }
    },
    
    # Legal KPIs
    {
        "code": "legal_contracts_expiring_90d",
        "name": "Contracts Expiring (90d)",
        "name_fr": "Contrats expirant (90j)",
        "category": "legal",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "contracts",
            "filters": {
                "status": "active",
                "end_date": {"$lte": "$$NOW+90d", "$gte": "$$NOW"}
            }
        },
        "thresholds": {"warning": 5, "critical": 10}
    },
    {
        "code": "legal_pending_signatures",
        "name": "Pending Signatures",
        "name_fr": "Signatures en attente",
        "category": "legal",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "contracts",
            "filters": {"status": "pending_signature"}
        },
        "thresholds": {"warning": 3, "critical": 10}
    },
    {
        "code": "legal_active_contracts",
        "name": "Active Contracts",
        "name_fr": "Contrats actifs",
        "category": "legal",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "contracts",
            "filters": {"status": "active"}
        }
    },
    
    # Team KPIs
    {
        "code": "team_active_members",
        "name": "Active Members",
        "name_fr": "Membres actifs",
        "category": "team",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "workspace_memberships",
            "filters": {"status": "ACTIVE"}
        }
    },
    {
        "code": "team_pending_invites",
        "name": "Pending Invites",
        "name_fr": "Invitations en attente",
        "category": "team",
        "type": "number",
        "calculation": {
            "method": "count",
            "collection": "workspace_memberships",
            "filters": {"status": "PENDING"}
        }
    }
]


# ============== KPI ENGINE ==============

class KPIEngine:
    """
    Engine for KPI collection, calculation, and aggregation.
    Provides real-time metrics and historical snapshots.
    """
    
    def __init__(self, db):
        self.db = db
        self.kpi_definitions = {kpi["code"]: kpi for kpi in DEFAULT_KPIS}
    
    async def initialize_workspace_kpis(self, workspace_id: str):
        """Initialize default KPIs for a new workspace"""
        for kpi in DEFAULT_KPIS:
            existing = await self.db.kpi_definitions.find_one({
                "workspace_id": workspace_id,
                "code": kpi["code"]
            })
            
            if not existing:
                await self.db.kpi_definitions.insert_one({
                    "id": str(uuid.uuid4()),
                    "workspace_id": workspace_id,
                    **kpi,
                    "enabled": True,
                    "created_at": datetime.now(timezone.utc).isoformat()
                })
        
        logger.info(f"Initialized {len(DEFAULT_KPIS)} KPIs for workspace {workspace_id}")
    
    async def get_kpi(self, workspace_id: str, kpi_code: str) -> Optional[KPIValue]:
        """Get current value of a single KPI"""
        # Get definition
        definition = self.kpi_definitions.get(kpi_code)
        if not definition:
            # Check custom definitions
            definition = await self.db.kpi_definitions.find_one({
                "workspace_id": workspace_id,
                "code": kpi_code,
                "enabled": True
            }, {"_id": 0})
        
        if not definition:
            return None
        
        # Calculate value
        value = await self._calculate_kpi(workspace_id, definition)
        
        # Get previous value for trend
        previous = await self._get_previous_value(workspace_id, kpi_code)
        
        # Calculate change and trend
        change = None
        change_formatted = None
        trend = None
        if previous is not None and previous != 0:
            change = ((value - previous) / abs(previous)) * 100
            change_formatted = f"{'+' if change > 0 else ''}{change:.1f}%"
            if change > 1:
                trend = TrendDirection.UP.value
            elif change < -1:
                trend = TrendDirection.DOWN.value
            else:
                trend = TrendDirection.STABLE.value
        
        # Determine status based on thresholds
        status = self._evaluate_status(value, definition.get("thresholds"))
        
        # Format value based on type
        formatted_value = self._format_value(value, definition.get("type", "number"))
        
        return KPIValue(
            kpi_code=kpi_code,
            name=definition.get("name_fr") or definition.get("name"),
            category=definition.get("category", "custom"),
            type=definition.get("type", "number"),
            value=round(value, 2),
            formatted_value=formatted_value,
            previous_value=round(previous, 2) if previous else None,
            change=round(change, 2) if change else None,
            change_formatted=change_formatted,
            trend=trend,
            status=status,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
    
    async def get_all_kpis(self, workspace_id: str, category: str = None) -> List[KPIValue]:
        """Get all KPIs for a workspace"""
        kpis = []
        
        # Filter definitions by category if specified
        definitions = list(self.kpi_definitions.values())
        if category:
            definitions = [d for d in definitions if d.get("category") == category]
        
        for definition in definitions:
            try:
                kpi = await self.get_kpi(workspace_id, definition["code"])
                if kpi:
                    kpis.append(kpi)
            except Exception as e:
                logger.error(f"Error calculating KPI {definition['code']}: {e}")
        
        return kpis
    
    async def get_dashboard(self, workspace_id: str) -> KPIDashboard:
        """Get complete KPI dashboard"""
        all_kpis = await self.get_all_kpis(workspace_id)
        
        # Group by category
        by_category = {}
        for kpi in all_kpis:
            if kpi.category not in by_category:
                by_category[kpi.category] = []
            by_category[kpi.category].append(kpi)
        
        # Build alerts (KPIs in warning or critical status)
        alerts = []
        for kpi in all_kpis:
            if kpi.status in [KPIStatus.WARNING.value, KPIStatus.CRITICAL.value]:
                alerts.append({
                    "kpi_code": kpi.kpi_code,
                    "name": kpi.name,
                    "value": kpi.formatted_value,
                    "status": kpi.status,
                    "category": kpi.category
                })
        
        # Summary stats
        summary = {
            "total_kpis": len(all_kpis),
            "normal": sum(1 for k in all_kpis if k.status == KPIStatus.NORMAL.value),
            "warning": sum(1 for k in all_kpis if k.status == KPIStatus.WARNING.value),
            "critical": sum(1 for k in all_kpis if k.status == KPIStatus.CRITICAL.value),
            "categories": list(by_category.keys())
        }
        
        return KPIDashboard(
            workspace_id=workspace_id,
            generated_at=datetime.now(timezone.utc).isoformat(),
            summary=summary,
            by_category={cat: [k.model_dump() for k in kpis] for cat, kpis in by_category.items()},
            alerts=alerts
        )
    
    async def create_snapshot(self, workspace_id: str, granularity: str = "daily"):
        """Create a snapshot of all KPIs"""
        kpis = await self.get_all_kpis(workspace_id)
        
        now = datetime.now(timezone.utc)
        period = self._get_period_string(now, granularity)
        
        for kpi in kpis:
            await self.db.kpi_snapshots.insert_one({
                "id": str(uuid.uuid4()),
                "workspace_id": workspace_id,
                "kpi_code": kpi.kpi_code,
                "value": kpi.value,
                "previous_value": kpi.previous_value,
                "change": kpi.change,
                "trend": kpi.trend,
                "status": kpi.status,
                "period": period,
                "granularity": granularity,
                "timestamp": now.isoformat()
            })
        
        logger.info(f"Created snapshot for {len(kpis)} KPIs in workspace {workspace_id}")
    
    async def get_kpi_history(
        self,
        workspace_id: str,
        kpi_code: str,
        granularity: str = "daily",
        limit: int = 30
    ) -> List[Dict]:
        """Get historical values for a KPI"""
        history = await self.db.kpi_snapshots.find(
            {
                "workspace_id": workspace_id,
                "kpi_code": kpi_code,
                "granularity": granularity
            },
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        return list(reversed(history))
    
    async def _calculate_kpi(self, workspace_id: str, definition: Dict) -> float:
        """Calculate KPI value based on definition"""
        calc = definition.get("calculation", {})
        method = calc.get("method", "count")
        
        # Handle custom calculations
        if method == "custom":
            custom_func = calc.get("custom_func")
            params = calc.get("params", {})
            return await self._calculate_custom(workspace_id, custom_func, params)
        
        collection_name = calc.get("collection")
        field = calc.get("field")
        filters = calc.get("filters", {})
        period = calc.get("period")
        
        if not collection_name:
            return 0
        
        collection = self.db[collection_name]
        
        # Build query with tenant isolation
        query = self._build_query(workspace_id, filters, period)
        
        if method == "count":
            return await collection.count_documents(query)
        
        elif method == "sum":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "total": {"$sum": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["total"] if result else 0
        
        elif method == "avg":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "average": {"$avg": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["average"] if result else 0
        
        elif method == "min":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "minimum": {"$min": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["minimum"] if result else 0
        
        elif method == "max":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "maximum": {"$max": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["maximum"] if result else 0
        
        return 0
    
    async def _calculate_custom(self, workspace_id: str, func_name: str, params: Dict) -> float:
        """Execute custom calculation functions"""
        
        if func_name == "budget_utilization":
            # Calculate budget utilization percentage
            budgets = await self.db.finance_budgets.find(
                {"workspace_id": workspace_id},
                {"_id": 0, "total_amount": 1, "spent_amount": 1}
            ).to_list(100)
            
            total_budget = sum(b.get("total_amount", 0) or 0 for b in budgets)
            total_spent = sum(b.get("spent_amount", 0) or 0 for b in budgets)
            
            if total_budget == 0:
                return 0
            return (total_spent / total_budget) * 100
        
        elif func_name == "task_completion_rate":
            days = params.get("days", 7)
            cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
            
            completed = await self.db.pms_tasks.count_documents({
                "workspace_id": workspace_id,
                "status": {"$in": ["done", "COMPLETED"]},
                "completed_at": {"$gte": cutoff}
            })
            
            total = await self.db.pms_tasks.count_documents({
                "workspace_id": workspace_id,
                "created_at": {"$gte": cutoff}
            })
            
            if total == 0:
                return 100
            return (completed / total) * 100
        
        elif func_name == "avg_task_duration":
            # Average task duration in days
            pipeline = [
                {"$match": {
                    "workspace_id": workspace_id,
                    "status": {"$in": ["done", "COMPLETED"]},
                    "completed_at": {"$exists": True},
                    "created_at": {"$exists": True}
                }},
                {"$limit": 100}
            ]
            tasks = await self.db.pms_tasks.aggregate(pipeline).to_list(100)
            
            if not tasks:
                return 0
            
            durations = []
            for task in tasks:
                try:
                    created = datetime.fromisoformat(task["created_at"].replace("Z", "+00:00"))
                    completed = datetime.fromisoformat(task["completed_at"].replace("Z", "+00:00"))
                    duration = (completed - created).days
                    durations.append(max(0, duration))
                except (ValueError, KeyError, TypeError):
                    pass
            
            return sum(durations) / len(durations) if durations else 0
        
        elif func_name == "avg_releases_per_artist":
            artists = await self.db.artists.count_documents({
                "tenant_id": workspace_id,
                "status": "active"
            })
            releases = await self.db.releases.count_documents({
                "tenant_id": workspace_id
            })
            
            if artists == 0:
                return 0
            return releases / artists
        
        return 0
    
    def _build_query(self, workspace_id: str, filters: Dict, period: str = None) -> Dict:
        """Build MongoDB query with tenant isolation and filters"""
        # Start with tenant isolation - check both field names
        query = {"$or": [
            {"workspace_id": workspace_id},
            {"tenant_id": workspace_id}
        ]}
        
        # Resolve special filter values
        resolved_filters = self._resolve_filters(filters)
        
        # Merge filters
        if resolved_filters:
            query = {"$and": [query, resolved_filters]}
        
        # Add period filter
        if period:
            period_filter = self._get_period_filter(period)
            if period_filter:
                query = {"$and": [query, period_filter]} if "$and" in query else {"$and": [query, period_filter]}
        
        return query
    
    def _resolve_filters(self, filters: Dict) -> Dict:
        """Resolve special filter values like $$NOW"""
        if not filters:
            return {}
        
        resolved = {}
        now = datetime.now(timezone.utc)
        
        for key, value in filters.items():
            if isinstance(value, str):
                if value == "$$NOW":
                    resolved[key] = {"$lt": now.isoformat()}
                elif value.startswith("$$NOW+"):
                    # Parse offset like $$NOW+30d, $$NOW+90d
                    offset_str = value[6:]
                    days = int(offset_str.replace("d", ""))
                    resolved[key] = {"$lte": (now + timedelta(days=days)).isoformat()}
                else:
                    resolved[key] = value
            elif isinstance(value, dict):
                resolved_dict = {}
                for k, v in value.items():
                    if isinstance(v, str) and v.startswith("$$NOW"):
                        if v == "$$NOW":
                            resolved_dict[k] = now.isoformat()
                        elif "+" in v:
                            days = int(v.split("+")[1].replace("d", ""))
                            resolved_dict[k] = (now + timedelta(days=days)).isoformat()
                    else:
                        resolved_dict[k] = v
                resolved[key] = resolved_dict
            else:
                resolved[key] = value
        
        return resolved
    
    def _get_period_filter(self, period: str) -> Dict:
        """Get date filter for period"""
        now = datetime.now(timezone.utc)
        
        if period == "mtd":
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "qtd":
            quarter_start_month = ((now.month - 1) // 3) * 3 + 1
            start = now.replace(month=quarter_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "ytd":
            start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "last_30d":
            start = now - timedelta(days=30)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "last_7d":
            start = now - timedelta(days=7)
            return {"created_at": {"$gte": start.isoformat()}}
        
        return {}
    
    async def _get_previous_value(self, workspace_id: str, kpi_code: str) -> Optional[float]:
        """Get previous snapshot value for comparison"""
        snapshot = await self.db.kpi_snapshots.find_one(
            {"workspace_id": workspace_id, "kpi_code": kpi_code},
            {"_id": 0, "value": 1},
            sort=[("timestamp", -1)]
        )
        
        return snapshot["value"] if snapshot else None
    
    def _evaluate_status(self, value: float, thresholds: Optional[Dict]) -> str:
        """Evaluate KPI status based on thresholds"""
        if not thresholds:
            return KPIStatus.NORMAL.value
        
        critical = thresholds.get("critical")
        warning = thresholds.get("warning")
        target = thresholds.get("target")
        
        # For metrics where lower is worse (revenue, completion rate)
        if critical is not None and value <= critical:
            return KPIStatus.CRITICAL.value
        if warning is not None and value <= warning:
            return KPIStatus.WARNING.value
        if target is not None and value >= target:
            return KPIStatus.EXCELLENT.value
        
        return KPIStatus.NORMAL.value
    
    def _format_value(self, value: float, kpi_type: str) -> str:
        """Format value based on KPI type"""
        if kpi_type == "currency":
            return f"{value:,.0f} €"
        elif kpi_type == "percentage":
            return f"{value:.1f}%"
        elif kpi_type == "duration":
            return f"{value:.1f} jours"
        elif kpi_type == "ratio":
            return f"{value:.2f}"
        else:
            return f"{value:,.0f}"
    
    def _get_period_string(self, dt: datetime, granularity: str) -> str:
        """Get period string based on granularity"""
        if granularity == "hourly":
            return dt.strftime("%Y-%m-%d-%H")
        elif granularity == "daily":
            return dt.strftime("%Y-%m-%d")
        elif granularity == "weekly":
            return dt.strftime("%Y-W%W")
        elif granularity == "monthly":
            return dt.strftime("%Y-%m")
        return dt.strftime("%Y-%m-%d")


# ============== ROUTES ==============

def create_kpi_routes(db):
    """Create KPI Engine API routes"""
    router = APIRouter(prefix="/api/kpi", tags=["kpi-engine"])
    
    from auth_enhanced import get_current_user
    
    engine = KPIEngine(db)
    
    @router.get("/")
    async def get_all_kpis(
        category: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """Get all KPIs for the workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        kpis = await engine.get_all_kpis(workspace_id, category)
        return {"kpis": [kpi.model_dump() for kpi in kpis]}
    
    @router.get("/dashboard")
    async def get_kpi_dashboard(user: dict = Depends(get_current_user)):
        """Get complete KPI dashboard"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        dashboard = await engine.get_dashboard(workspace_id)
        return dashboard.model_dump()
    
    @router.get("/by-category")
    async def get_kpis_by_category(user: dict = Depends(get_current_user)):
        """Get KPIs grouped by category"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        dashboard = await engine.get_dashboard(workspace_id)
        return {"categories": dashboard.by_category}
    
    @router.get("/alerts")
    async def get_kpi_alerts(user: dict = Depends(get_current_user)):
        """Get KPIs in warning or critical status"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        dashboard = await engine.get_dashboard(workspace_id)
        return {"alerts": dashboard.alerts, "count": len(dashboard.alerts)}
    
    @router.get("/{kpi_code}")
    async def get_kpi(
        kpi_code: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a specific KPI value"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        kpi = await engine.get_kpi(workspace_id, kpi_code)
        if not kpi:
            raise HTTPException(status_code=404, detail="KPI not found")
        
        return kpi.model_dump()
    
    @router.get("/{kpi_code}/history")
    async def get_kpi_history(
        kpi_code: str,
        granularity: str = "daily",
        limit: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get historical values for a KPI"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        history = await engine.get_kpi_history(workspace_id, kpi_code, granularity, limit)
        return {"kpi_code": kpi_code, "history": history, "count": len(history)}
    
    @router.post("/snapshot")
    async def create_snapshot(
        granularity: str = "daily",
        background_tasks: BackgroundTasks = None,
        user: dict = Depends(get_current_user)
    ):
        """Manually trigger a KPI snapshot"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        # Check permission - normalize role format
        role = (user.get("system_role") or user.get("role") or "").upper().replace("-", "_")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "OPS_MANAGER"]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        
        await engine.create_snapshot(workspace_id, granularity)
        return {"status": "snapshot_created", "granularity": granularity}
    
    @router.post("/initialize")
    async def initialize_kpis(user: dict = Depends(get_current_user)):
        """Initialize default KPIs for workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        role = (user.get("system_role") or user.get("role") or "").upper().replace("-", "_")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        await engine.initialize_workspace_kpis(workspace_id)
        return {"status": "initialized", "kpi_count": len(DEFAULT_KPIS)}
    
    @router.get("/definitions/list")
    async def list_kpi_definitions(user: dict = Depends(get_current_user)):
        """List all available KPI definitions"""
        return {
            "definitions": [
                {
                    "code": kpi["code"],
                    "name": kpi.get("name_fr") or kpi.get("name"),
                    "category": kpi["category"],
                    "type": kpi["type"],
                    "description": kpi.get("description")
                }
                for kpi in DEFAULT_KPIS
            ]
        }
    
    return router, engine
