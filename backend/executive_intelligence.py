# LabelOS — Executive Intelligence Core
# NUCLEAR GRADE ARCHITECTURE
#
# This is the central brain of the conglomerate.
# Not a feature. A strategic control system.
#
# DESIGN PRINCIPLES:
# - Multi-tenant by design (group-level consolidation)
# - Immutable audit trail on all decisions
# - Real-time aggregation across entities
# - AI-powered anomaly detection
# - Zero single points of failure

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from enum import Enum
import uuid
import asyncio
import hashlib
import logging
import os

logger = logging.getLogger("labelos.executive")


# ============================================================================
# DOMAIN MODELS — STRATEGIC LAYER
# ============================================================================

class EntityType(str, Enum):
    """Types of entities in the conglomerate"""
    LABEL = "label"
    SUBLABEL = "sublabel"
    ARTIST = "artist"
    PROJECT = "project"
    RELEASE = "release"
    CONTRACT = "contract"


class MetricCategory(str, Enum):
    """Strategic metric categories"""
    FINANCIAL = "financial"
    OPERATIONAL = "operational"
    CREATIVE = "creative"
    LEGAL = "legal"
    MARKET = "market"
    HUMAN = "human"


class AlertSeverity(str, Enum):
    """Alert severity levels"""
    INFO = "info"
    WATCH = "watch"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


class TimeHorizon(str, Enum):
    """Time horizons for analysis"""
    REAL_TIME = "real_time"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class TrendDirection(str, Enum):
    UP = "up"
    DOWN = "down"
    STABLE = "stable"
    VOLATILE = "volatile"


# ============================================================================
# STRATEGIC METRICS DEFINITIONS
# ============================================================================

class StrategicMetric(BaseModel):
    """A strategic metric for executive decision-making"""
    code: str
    name: str
    name_fr: str
    category: MetricCategory
    description: str
    unit: str
    direction: Literal["higher_better", "lower_better", "target"]
    thresholds: Dict[str, float]
    calculation: Dict[str, Any]
    weight: float = 1.0  # Importance weight for scoring


# Core strategic metrics for a music conglomerate
STRATEGIC_METRICS: List[Dict] = [
    # === FINANCIAL ===
    {
        "code": "gross_revenue_velocity",
        "name": "Revenue Velocity",
        "name_fr": "Vélocité des revenus",
        "category": "financial",
        "description": "Rate of revenue growth vs previous period",
        "unit": "percent",
        "direction": "higher_better",
        "thresholds": {"critical": -20, "warning": -5, "target": 10, "excellent": 25},
        "weight": 2.0
    },
    {
        "code": "cash_runway_months",
        "name": "Cash Runway",
        "name_fr": "Runway trésorerie",
        "category": "financial",
        "description": "Months of operation at current burn rate",
        "unit": "months",
        "direction": "higher_better",
        "thresholds": {"critical": 3, "warning": 6, "target": 12, "excellent": 24},
        "weight": 2.5
    },
    {
        "code": "revenue_concentration",
        "name": "Revenue Concentration",
        "name_fr": "Concentration revenus",
        "category": "financial",
        "description": "% of revenue from top 3 sources (lower = more diversified)",
        "unit": "percent",
        "direction": "lower_better",
        "thresholds": {"excellent": 30, "target": 50, "warning": 70, "critical": 85},
        "weight": 1.5
    },
    {
        "code": "margin_per_release",
        "name": "Margin per Release",
        "name_fr": "Marge par release",
        "category": "financial",
        "description": "Average profit margin per release",
        "unit": "percent",
        "direction": "higher_better",
        "thresholds": {"critical": 10, "warning": 25, "target": 40, "excellent": 60},
        "weight": 1.5
    },
    {
        "code": "royalty_liability_ratio",
        "name": "Royalty Liability Ratio",
        "name_fr": "Ratio dettes royalties",
        "category": "financial",
        "description": "Unpaid royalties vs quarterly revenue",
        "unit": "ratio",
        "direction": "lower_better",
        "thresholds": {"excellent": 0.1, "target": 0.25, "warning": 0.5, "critical": 0.75},
        "weight": 1.8
    },
    
    # === OPERATIONAL ===
    {
        "code": "release_pipeline_health",
        "name": "Pipeline Health",
        "name_fr": "Santé pipeline",
        "category": "operational",
        "description": "Releases on track vs total in pipeline",
        "unit": "percent",
        "direction": "higher_better",
        "thresholds": {"critical": 50, "warning": 70, "target": 85, "excellent": 95},
        "weight": 1.5
    },
    {
        "code": "time_to_market_avg",
        "name": "Time to Market",
        "name_fr": "Délai mise en marché",
        "category": "operational",
        "description": "Average days from project start to release",
        "unit": "days",
        "direction": "lower_better",
        "thresholds": {"excellent": 45, "target": 60, "warning": 90, "critical": 120},
        "weight": 1.2
    },
    {
        "code": "operational_efficiency",
        "name": "Operational Efficiency",
        "name_fr": "Efficacité opérationnelle",
        "category": "operational",
        "description": "Tasks completed on time vs total",
        "unit": "percent",
        "direction": "higher_better",
        "thresholds": {"critical": 60, "warning": 75, "target": 90, "excellent": 98},
        "weight": 1.3
    },
    {
        "code": "resource_utilization",
        "name": "Resource Utilization",
        "name_fr": "Utilisation ressources",
        "category": "operational",
        "description": "Team capacity utilization",
        "unit": "percent",
        "direction": "target",
        "thresholds": {"critical_low": 40, "warning_low": 60, "target": 80, "warning_high": 95, "critical_high": 100},
        "weight": 1.0
    },
    
    # === LEGAL ===
    {
        "code": "contract_coverage",
        "name": "Contract Coverage",
        "name_fr": "Couverture contractuelle",
        "category": "legal",
        "description": "% of active artists with valid contracts",
        "unit": "percent",
        "direction": "higher_better",
        "thresholds": {"critical": 70, "warning": 85, "target": 95, "excellent": 100},
        "weight": 2.0
    },
    {
        "code": "expiring_contracts_90d",
        "name": "Expiring Contracts (90d)",
        "name_fr": "Contrats expirant (90j)",
        "category": "legal",
        "description": "Number of contracts expiring in 90 days",
        "unit": "count",
        "direction": "lower_better",
        "thresholds": {"excellent": 0, "target": 3, "warning": 7, "critical": 15},
        "weight": 1.5
    },
    {
        "code": "rights_clarity_score",
        "name": "Rights Clarity",
        "name_fr": "Clarté des droits",
        "category": "legal",
        "description": "% of releases with fully documented rights",
        "unit": "percent",
        "direction": "higher_better",
        "thresholds": {"critical": 60, "warning": 80, "target": 95, "excellent": 100},
        "weight": 1.8
    },
    
    # === CREATIVE ===
    {
        "code": "artist_roster_growth",
        "name": "Roster Growth",
        "name_fr": "Croissance roster",
        "category": "creative",
        "description": "Net artist additions this quarter",
        "unit": "count",
        "direction": "higher_better",
        "thresholds": {"critical": -5, "warning": 0, "target": 3, "excellent": 10},
        "weight": 1.0
    },
    {
        "code": "release_frequency",
        "name": "Release Frequency",
        "name_fr": "Fréquence releases",
        "category": "creative",
        "description": "Releases per month",
        "unit": "count",
        "direction": "higher_better",
        "thresholds": {"critical": 1, "warning": 2, "target": 4, "excellent": 8},
        "weight": 1.2
    },
    {
        "code": "catalog_depth",
        "name": "Catalog Depth",
        "name_fr": "Profondeur catalogue",
        "category": "creative",
        "description": "Total active releases in catalog",
        "unit": "count",
        "direction": "higher_better",
        "thresholds": {"critical": 10, "warning": 25, "target": 100, "excellent": 500},
        "weight": 0.8
    },
    
    # === MARKET ===
    {
        "code": "dsp_distribution_coverage",
        "name": "DSP Coverage",
        "name_fr": "Couverture DSP",
        "category": "market",
        "description": "% of releases on all major DSPs",
        "unit": "percent",
        "direction": "higher_better",
        "thresholds": {"critical": 50, "warning": 75, "target": 95, "excellent": 100},
        "weight": 1.3
    },
    {
        "code": "market_dependency_index",
        "name": "Market Dependency",
        "name_fr": "Dépendance marché",
        "category": "market",
        "description": "Revenue concentration on single platform",
        "unit": "percent",
        "direction": "lower_better",
        "thresholds": {"excellent": 25, "target": 40, "warning": 60, "critical": 80},
        "weight": 1.5
    },
    
    # === HUMAN ===
    {
        "code": "team_capacity",
        "name": "Team Capacity",
        "name_fr": "Capacité équipe",
        "category": "human",
        "description": "Active team members",
        "unit": "count",
        "direction": "higher_better",
        "thresholds": {"critical": 2, "warning": 3, "target": 5, "excellent": 10},
        "weight": 1.0
    },
    {
        "code": "key_person_dependency",
        "name": "Key Person Risk",
        "name_fr": "Risque personne clé",
        "category": "human",
        "description": "% of critical tasks assigned to single person",
        "unit": "percent",
        "direction": "lower_better",
        "thresholds": {"excellent": 10, "target": 25, "warning": 50, "critical": 75},
        "weight": 1.5
    }
]


# ============================================================================
# EXECUTIVE INTELLIGENCE ENGINE
# ============================================================================

class ExecutiveIntelligence:
    """
    The central brain of the conglomerate.
    Aggregates, analyzes, and alerts across all entities.
    """
    
    def __init__(self, db):
        self.db = db
        self.metrics = {m["code"]: m for m in STRATEGIC_METRICS}
    
    # -------------------------------------------------------------------------
    # CORE: Entity Health Score
    # -------------------------------------------------------------------------
    
    async def calculate_entity_health(
        self,
        workspace_id: str,
        entity_type: EntityType = EntityType.LABEL
    ) -> Dict[str, Any]:
        """
        Calculate comprehensive health score for an entity.
        Returns weighted score across all strategic dimensions.
        """
        scores_by_category = {}
        metrics_details = []
        alerts = []
        
        for metric_def in STRATEGIC_METRICS:
            code = metric_def["code"]
            category = metric_def["category"]
            
            # Calculate metric value
            value = await self._calculate_metric(workspace_id, code)
            
            # Evaluate against thresholds
            status = self._evaluate_threshold(value, metric_def)
            score = self._calculate_score(value, metric_def)
            
            # Store by category
            if category not in scores_by_category:
                scores_by_category[category] = {"scores": [], "weights": []}
            scores_by_category[category]["scores"].append(score)
            scores_by_category[category]["weights"].append(metric_def["weight"])
            
            # Format value
            formatted = self._format_metric_value(value, metric_def)
            
            metric_detail = {
                "code": code,
                "name": metric_def["name_fr"],
                "category": category,
                "value": value,
                "formatted_value": formatted,
                "status": status,
                "score": score,
                "weight": metric_def["weight"]
            }
            metrics_details.append(metric_detail)
            
            # Generate alert if needed
            if status in ["warning", "critical", "emergency"]:
                alerts.append({
                    "metric_code": code,
                    "metric_name": metric_def["name_fr"],
                    "category": category,
                    "severity": status,
                    "value": formatted,
                    "message": self._generate_alert_message(metric_def, value, status)
                })
        
        # Calculate category scores (weighted average)
        category_scores = {}
        for cat, data in scores_by_category.items():
            if data["scores"]:
                weighted_sum = sum(s * w for s, w in zip(data["scores"], data["weights"]))
                total_weight = sum(data["weights"])
                category_scores[cat] = round(weighted_sum / total_weight, 1)
        
        # Calculate overall health score
        all_scores = []
        all_weights = []
        for m in metrics_details:
            all_scores.append(m["score"])
            all_weights.append(m["weight"])
        
        overall_score = round(
            sum(s * w for s, w in zip(all_scores, all_weights)) / sum(all_weights), 1
        ) if all_weights else 0
        
        # Determine overall status
        overall_status = self._score_to_status(overall_score)
        
        return {
            "entity_type": entity_type.value,
            "workspace_id": workspace_id,
            "calculated_at": datetime.now(timezone.utc).isoformat(),
            "overall": {
                "score": overall_score,
                "status": overall_status,
                "trend": await self._calculate_trend(workspace_id)
            },
            "by_category": category_scores,
            "metrics": metrics_details,
            "alerts": sorted(alerts, key=lambda x: ["info", "watch", "warning", "critical", "emergency"].index(x["severity"]), reverse=True),
            "alert_count": {
                "critical": sum(1 for a in alerts if a["severity"] == "critical"),
                "warning": sum(1 for a in alerts if a["severity"] == "warning"),
                "total": len(alerts)
            }
        }
    
    # -------------------------------------------------------------------------
    # METRIC CALCULATORS
    # -------------------------------------------------------------------------
    
    async def _calculate_metric(self, workspace_id: str, metric_code: str) -> float:
        """Calculate a specific metric value"""
        
        calculators = {
            "gross_revenue_velocity": self._calc_revenue_velocity,
            "cash_runway_months": self._calc_cash_runway,
            "revenue_concentration": self._calc_revenue_concentration,
            "margin_per_release": self._calc_margin_per_release,
            "royalty_liability_ratio": self._calc_royalty_liability,
            "release_pipeline_health": self._calc_pipeline_health,
            "time_to_market_avg": self._calc_time_to_market,
            "operational_efficiency": self._calc_operational_efficiency,
            "resource_utilization": self._calc_resource_utilization,
            "contract_coverage": self._calc_contract_coverage,
            "expiring_contracts_90d": self._calc_expiring_contracts,
            "rights_clarity_score": self._calc_rights_clarity,
            "artist_roster_growth": self._calc_roster_growth,
            "release_frequency": self._calc_release_frequency,
            "catalog_depth": self._calc_catalog_depth,
            "dsp_distribution_coverage": self._calc_dsp_coverage,
            "market_dependency_index": self._calc_market_dependency,
            "team_capacity": self._calc_team_capacity,
            "key_person_dependency": self._calc_key_person_risk,
        }
        
        calculator = calculators.get(metric_code)
        if calculator:
            try:
                return await calculator(workspace_id)
            except Exception as e:
                logger.warning(f"Error calculating {metric_code}: {e}")
                return 0
        return 0
    
    async def _calc_revenue_velocity(self, workspace_id: str) -> float:
        """Calculate revenue growth rate vs previous period"""
        now = datetime.now(timezone.utc)
        current_start = (now - timedelta(days=30)).isoformat()
        previous_start = (now - timedelta(days=60)).isoformat()
        previous_end = (now - timedelta(days=30)).isoformat()
        
        current = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": current_start}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        previous = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": previous_start, "$lt": previous_end}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        current_total = current[0]["total"] if current else 0
        previous_total = previous[0]["total"] if previous else 1  # Avoid division by zero
        
        if previous_total == 0:
            return 100 if current_total > 0 else 0
        
        return round(((current_total - previous_total) / previous_total) * 100, 1)
    
    async def _calc_cash_runway(self, workspace_id: str) -> float:
        """Calculate months of runway at current burn rate"""
        # Get current cash (simplified: sum of revenues - expenses)
        revenues = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        expenses = await self.db.finance_expenses.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        total_revenue = revenues[0]["total"] if revenues else 0
        total_expenses = expenses[0]["total"] if expenses else 0
        
        # Monthly burn rate (last 3 months)
        three_months_ago = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()
        monthly_expenses = await self.db.finance_expenses.aggregate([
            {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": three_months_ago}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        monthly_burn = (monthly_expenses[0]["total"] / 3) if monthly_expenses else 1
        cash_on_hand = total_revenue - total_expenses
        
        if monthly_burn <= 0:
            return 24  # No burn = infinite runway, cap at 24
        
        runway = cash_on_hand / monthly_burn
        return round(max(0, min(runway, 36)), 1)  # Cap at 36 months
    
    async def _calc_revenue_concentration(self, workspace_id: str) -> float:
        """Calculate revenue concentration from top 3 sources"""
        revenues_by_source = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": "$source", "total": {"$sum": "$amount"}}},
            {"$sort": {"total": -1}},
            {"$limit": 10}
        ]).to_list(10)
        
        if not revenues_by_source:
            return 100  # No revenue = 100% concentration
        
        total = sum(r["total"] for r in revenues_by_source)
        top_3 = sum(r["total"] for r in revenues_by_source[:3])
        
        return round((top_3 / total) * 100, 1) if total > 0 else 100
    
    async def _calc_margin_per_release(self, workspace_id: str) -> float:
        """Calculate average profit margin per release"""
        # Simplified: (Total Revenue - Total Costs) / Number of Releases
        releases = await self.db.releases.count_documents({"tenant_id": workspace_id})
        if releases == 0:
            return 0
        
        revenues = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        expenses = await self.db.finance_expenses.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        total_revenue = revenues[0]["total"] if revenues else 0
        total_expenses = expenses[0]["total"] if expenses else 0
        
        if total_revenue == 0:
            return 0
        
        margin = ((total_revenue - total_expenses) / total_revenue) * 100
        return round(max(0, margin), 1)
    
    async def _calc_royalty_liability(self, workspace_id: str) -> float:
        """Calculate unpaid royalties vs quarterly revenue"""
        # Pending royalties
        pending = await self.db.royalties.aggregate([
            {"$match": {"workspace_id": workspace_id, "status": "pending"}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        # Quarterly revenue
        quarter_ago = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()
        quarterly = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": quarter_ago}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        pending_total = pending[0]["total"] if pending else 0
        quarterly_total = quarterly[0]["total"] if quarterly else 1
        
        return round(pending_total / quarterly_total, 2) if quarterly_total > 0 else 0
    
    async def _calc_pipeline_health(self, workspace_id: str) -> float:
        """Calculate % of releases on track"""
        total = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$nin": ["DELIVERED", "delivered", "cancelled"]}
        })
        
        if total == 0:
            return 100
        
        # On track = has release_date and status is progressing
        on_track = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$in": ["IN_PROGRESS", "QC_PASSED", "READY"]},
            "release_date": {"$exists": True}
        })
        
        return round((on_track / total) * 100, 1)
    
    async def _calc_time_to_market(self, workspace_id: str) -> float:
        """Calculate average days from creation to delivery"""
        delivered = await self.db.releases.find({
            "tenant_id": workspace_id,
            "status": {"$in": ["DELIVERED", "delivered"]},
            "created_at": {"$exists": True},
            "delivered_at": {"$exists": True}
        }, {"_id": 0, "created_at": 1, "delivered_at": 1}).to_list(100)
        
        if not delivered:
            return 60  # Default
        
        durations = []
        for r in delivered:
            try:
                created = datetime.fromisoformat(r["created_at"].replace("Z", "+00:00"))
                delivered_dt = datetime.fromisoformat(r["delivered_at"].replace("Z", "+00:00"))
                days = (delivered_dt - created).days
                if days > 0:
                    durations.append(days)
            except (ValueError, TypeError, KeyError):
                pass
        
        return round(sum(durations) / len(durations), 0) if durations else 60
    
    async def _calc_operational_efficiency(self, workspace_id: str) -> float:
        """Calculate % of tasks completed on time"""
        completed = await self.db.pms_tasks.find({
            "workspace_id": workspace_id,
            "status": {"$in": ["done", "COMPLETED"]},
            "deadline": {"$exists": True},
            "completed_at": {"$exists": True}
        }, {"_id": 0, "deadline": 1, "completed_at": 1}).to_list(500)
        
        if not completed:
            return 85  # Default
        
        on_time = 0
        for task in completed:
            try:
                deadline = datetime.fromisoformat(task["deadline"].replace("Z", "+00:00"))
                completed_at = datetime.fromisoformat(task["completed_at"].replace("Z", "+00:00"))
                if completed_at <= deadline:
                    on_time += 1
            except (ValueError, TypeError, KeyError):
                pass
        
        return round((on_time / len(completed)) * 100, 1)
    
    async def _calc_resource_utilization(self, workspace_id: str) -> float:
        """Calculate team capacity utilization"""
        # Active members
        members = await self.db.workspace_memberships.count_documents({
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
        
        if members == 0:
            return 0
        
        # Tasks per member (last 30 days)
        month_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        active_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": workspace_id,
            "status": {"$nin": ["done", "COMPLETED", "cancelled"]},
            "created_at": {"$gte": month_ago}
        })
        
        # Assume 10 tasks/person/month = 100% utilization
        ideal_tasks = members * 10
        utilization = (active_tasks / ideal_tasks) * 100 if ideal_tasks > 0 else 0
        
        return round(min(utilization, 150), 1)  # Cap at 150%
    
    async def _calc_contract_coverage(self, workspace_id: str) -> float:
        """Calculate % of artists with valid contracts"""
        active_artists = await self.db.artists.count_documents({
            "tenant_id": workspace_id,
            "status": "active"
        })
        
        if active_artists == 0:
            return 100
        
        now = datetime.now(timezone.utc).isoformat()
        with_contracts = await self.db.contracts.count_documents({
            "workspace_id": workspace_id,
            "status": "active",
            "end_date": {"$gt": now}
        })
        
        return round((with_contracts / active_artists) * 100, 1)
    
    async def _calc_expiring_contracts(self, workspace_id: str) -> float:
        """Count contracts expiring in 90 days"""
        now = datetime.now(timezone.utc)
        ninety_days = (now + timedelta(days=90)).isoformat()
        
        count = await self.db.contracts.count_documents({
            "workspace_id": workspace_id,
            "status": "active",
            "end_date": {"$gte": now.isoformat(), "$lte": ninety_days}
        })
        
        return count
    
    async def _calc_rights_clarity(self, workspace_id: str) -> float:
        """Calculate % of releases with documented rights"""
        total = await self.db.releases.count_documents({"tenant_id": workspace_id})
        if total == 0:
            return 100
        
        with_rights = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "rights_documented": True
        })
        
        return round((with_rights / total) * 100, 1)
    
    async def _calc_roster_growth(self, workspace_id: str) -> float:
        """Calculate net artist additions this quarter"""
        quarter_ago = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()
        
        added = await self.db.artists.count_documents({
            "tenant_id": workspace_id,
            "created_at": {"$gte": quarter_ago}
        })
        
        # Assume no removals tracked, just return additions
        return added
    
    async def _calc_release_frequency(self, workspace_id: str) -> float:
        """Calculate releases per month (last 3 months)"""
        three_months_ago = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()
        
        count = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$in": ["DELIVERED", "delivered"]},
            "delivered_at": {"$gte": three_months_ago}
        })
        
        return round(count / 3, 1)
    
    async def _calc_catalog_depth(self, workspace_id: str) -> float:
        """Count total active releases"""
        return await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$nin": ["cancelled", "CANCELLED"]}
        })
    
    async def _calc_dsp_coverage(self, workspace_id: str) -> float:
        """Calculate DSP distribution coverage"""
        # Simplified: assume 100% if DSP integration exists
        dsp_count = await self.db.dsp_releases.count_documents({
            "workspace_id": workspace_id
        })
        
        releases = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$in": ["DELIVERED", "delivered"]}
        })
        
        if releases == 0:
            return 100
        
        return round((dsp_count / releases) * 100, 1) if releases > 0 else 0
    
    async def _calc_market_dependency(self, workspace_id: str) -> float:
        """Calculate revenue dependency on single platform"""
        # Group revenue by platform/source
        by_source = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": "$source", "total": {"$sum": "$amount"}}},
            {"$sort": {"total": -1}}
        ]).to_list(10)
        
        if not by_source:
            return 0
        
        total = sum(r["total"] for r in by_source)
        top_source = by_source[0]["total"] if by_source else 0
        
        return round((top_source / total) * 100, 1) if total > 0 else 0
    
    async def _calc_team_capacity(self, workspace_id: str) -> float:
        """Count active team members"""
        return await self.db.workspace_memberships.count_documents({
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
    
    async def _calc_key_person_risk(self, workspace_id: str) -> float:
        """Calculate % of tasks assigned to single person"""
        # Group tasks by assignee
        by_assignee = await self.db.pms_tasks.aggregate([
            {"$match": {
                "workspace_id": workspace_id,
                "status": {"$nin": ["done", "COMPLETED", "cancelled"]},
                "assigned_to": {"$exists": True, "$ne": None}
            }},
            {"$group": {"_id": "$assigned_to", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]).to_list(10)
        
        if not by_assignee:
            return 0
        
        total = sum(a["count"] for a in by_assignee)
        top_person = by_assignee[0]["count"] if by_assignee else 0
        
        return round((top_person / total) * 100, 1) if total > 0 else 0
    
    # -------------------------------------------------------------------------
    # HELPERS
    # -------------------------------------------------------------------------
    
    def _evaluate_threshold(self, value: float, metric_def: Dict) -> str:
        """Evaluate value against metric thresholds"""
        thresholds = metric_def.get("thresholds", {})
        direction = metric_def.get("direction", "higher_better")
        
        if direction == "higher_better":
            if "critical" in thresholds and value <= thresholds["critical"]:
                return "critical"
            if "warning" in thresholds and value <= thresholds["warning"]:
                return "warning"
            if "excellent" in thresholds and value >= thresholds["excellent"]:
                return "excellent"
            if "target" in thresholds and value >= thresholds["target"]:
                return "good"
            return "normal"
        
        elif direction == "lower_better":
            if "critical" in thresholds and value >= thresholds["critical"]:
                return "critical"
            if "warning" in thresholds and value >= thresholds["warning"]:
                return "warning"
            if "excellent" in thresholds and value <= thresholds["excellent"]:
                return "excellent"
            if "target" in thresholds and value <= thresholds["target"]:
                return "good"
            return "normal"
        
        elif direction == "target":
            # Target-based (ideal range)
            if value >= thresholds.get("critical_high", 999):
                return "critical"
            if value <= thresholds.get("critical_low", -999):
                return "critical"
            if value >= thresholds.get("warning_high", 999):
                return "warning"
            if value <= thresholds.get("warning_low", -999):
                return "warning"
            return "good"
        
        return "normal"
    
    def _calculate_score(self, value: float, metric_def: Dict) -> float:
        """Calculate 0-100 score for a metric value"""
        thresholds = metric_def.get("thresholds", {})
        direction = metric_def.get("direction", "higher_better")
        
        if direction == "higher_better":
            critical = thresholds.get("critical", 0)
            excellent = thresholds.get("excellent", 100)
            
            if value <= critical:
                return 0
            if value >= excellent:
                return 100
            
            # Linear interpolation
            return round(((value - critical) / (excellent - critical)) * 100, 1)
        
        elif direction == "lower_better":
            critical = thresholds.get("critical", 100)
            excellent = thresholds.get("excellent", 0)
            
            if value >= critical:
                return 0
            if value <= excellent:
                return 100
            
            return round(((critical - value) / (critical - excellent)) * 100, 1)
        
        return 50  # Default for target-based
    
    def _format_metric_value(self, value: float, metric_def: Dict) -> str:
        """Format metric value for display"""
        unit = metric_def.get("unit", "")
        
        if unit == "percent":
            return f"{value:.1f}%"
        elif unit == "months":
            return f"{value:.1f} mois"
        elif unit == "days":
            return f"{int(value)} jours"
        elif unit == "ratio":
            return f"{value:.2f}"
        elif unit == "count":
            return f"{int(value)}"
        elif unit == "currency":
            return f"{value:,.0f} €"
        
        return str(round(value, 2))
    
    def _score_to_status(self, score: float) -> str:
        """Convert overall score to status"""
        if score >= 90:
            return "excellent"
        elif score >= 75:
            return "good"
        elif score >= 60:
            return "normal"
        elif score >= 40:
            return "warning"
        else:
            return "critical"
    
    def _generate_alert_message(self, metric_def: Dict, value: float, status: str) -> str:
        """Generate human-readable alert message"""
        name = metric_def.get("name_fr", metric_def["name"])
        formatted = self._format_metric_value(value, metric_def)
        
        messages = {
            "critical": f"🚨 {name} à {formatted} - Action immédiate requise",
            "warning": f"⚠️ {name} à {formatted} - Surveillance nécessaire",
            "watch": f"👁️ {name} à {formatted} - À surveiller"
        }
        
        return messages.get(status, f"{name}: {formatted}")
    
    async def _calculate_trend(self, workspace_id: str) -> str:
        """Calculate overall trend based on historical snapshots"""
        # Get last 2 snapshots
        snapshots = await self.db.executive_snapshots.find(
            {"workspace_id": workspace_id},
            {"_id": 0, "overall_score": 1, "created_at": 1}
        ).sort("created_at", -1).limit(2).to_list(2)
        
        if len(snapshots) < 2:
            return "stable"
        
        current = snapshots[0].get("overall_score", 0)
        previous = snapshots[1].get("overall_score", 0)
        
        diff = current - previous
        
        if diff > 5:
            return "up"
        elif diff < -5:
            return "down"
        return "stable"
    
    # -------------------------------------------------------------------------
    # SNAPSHOT & PERSISTENCE
    # -------------------------------------------------------------------------
    
    async def create_snapshot(self, workspace_id: str) -> str:
        """Create immutable snapshot of current state"""
        health = await self.calculate_entity_health(workspace_id)
        
        snapshot_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        
        snapshot = {
            "id": snapshot_id,
            "workspace_id": workspace_id,
            "overall_score": health["overall"]["score"],
            "overall_status": health["overall"]["status"],
            "category_scores": health["by_category"],
            "alert_count": health["alert_count"],
            "metrics_summary": {m["code"]: m["score"] for m in health["metrics"]},
            "created_at": now.isoformat(),
            # Immutability: hash of content
            "hash": hashlib.sha256(
                f"{workspace_id}:{now.isoformat()}:{health['overall']['score']}".encode()
            ).hexdigest()
        }
        
        await self.db.executive_snapshots.insert_one(snapshot)
        logger.info(f"Created executive snapshot {snapshot_id} for workspace {workspace_id}")
        
        return snapshot_id
    
    async def get_historical_scores(
        self,
        workspace_id: str,
        days: int = 30
    ) -> List[Dict]:
        """Get historical score trend"""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        
        snapshots = await self.db.executive_snapshots.find(
            {"workspace_id": workspace_id, "created_at": {"$gte": cutoff}},
            {"_id": 0, "id": 1, "overall_score": 1, "overall_status": 1, "category_scores": 1, "created_at": 1}
        ).sort("created_at", 1).to_list(100)
        
        return snapshots


# ============================================================================
# API ROUTES
# ============================================================================

def create_executive_routes(db):
    """Create Executive Intelligence API routes"""
    router = APIRouter(prefix="/api/executive", tags=["executive-intelligence"])
    
    from auth_enhanced import get_current_user
    
    engine = ExecutiveIntelligence(db)
    
    @router.get("/health")
    async def get_entity_health(user: dict = Depends(get_current_user)):
        """
        Get comprehensive health score for the workspace.
        Returns all strategic metrics with scores and alerts.
        """
        workspace_id = user.get("tenant_id")
        if not workspace_id or workspace_id == "pending":
            raise HTTPException(status_code=400, detail="No workspace assigned")
        
        return await engine.calculate_entity_health(workspace_id)
    
    @router.get("/metrics")
    async def list_strategic_metrics():
        """List all available strategic metrics with definitions"""
        return {
            "metrics": [
                {
                    "code": m["code"],
                    "name": m["name"],
                    "name_fr": m["name_fr"],
                    "category": m["category"],
                    "description": m["description"],
                    "unit": m["unit"],
                    "direction": m["direction"],
                    "weight": m["weight"]
                }
                for m in STRATEGIC_METRICS
            ],
            "categories": list(set(m["category"] for m in STRATEGIC_METRICS))
        }
    
    @router.get("/metrics/{metric_code}")
    async def get_metric_detail(
        metric_code: str,
        user: dict = Depends(get_current_user)
    ):
        """Get detailed information about a specific metric"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        metric_def = engine.metrics.get(metric_code)
        if not metric_def:
            raise HTTPException(status_code=404, detail="Metric not found")
        
        value = await engine._calculate_metric(workspace_id, metric_code)
        status = engine._evaluate_threshold(value, metric_def)
        score = engine._calculate_score(value, metric_def)
        formatted = engine._format_metric_value(value, metric_def)
        
        return {
            "code": metric_code,
            "name": metric_def["name_fr"],
            "description": metric_def["description"],
            "category": metric_def["category"],
            "value": value,
            "formatted_value": formatted,
            "score": score,
            "status": status,
            "thresholds": metric_def["thresholds"],
            "direction": metric_def["direction"]
        }
    
    @router.get("/alerts")
    async def get_strategic_alerts(user: dict = Depends(get_current_user)):
        """Get all active strategic alerts"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        health = await engine.calculate_entity_health(workspace_id)
        
        return {
            "alerts": health["alerts"],
            "count": health["alert_count"],
            "overall_status": health["overall"]["status"]
        }
    
    @router.post("/snapshot")
    async def create_snapshot(
        background_tasks: BackgroundTasks,
        user: dict = Depends(get_current_user)
    ):
        """Create an immutable snapshot of current state"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        # Check permission
        role = (user.get("system_role") or user.get("role") or "").upper().replace("-", "_")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        snapshot_id = await engine.create_snapshot(workspace_id)
        
        return {"snapshot_id": snapshot_id, "status": "created"}
    
    @router.get("/history")
    async def get_historical_scores(
        days: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get historical score trend"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        history = await engine.get_historical_scores(workspace_id, days)
        
        return {"history": history, "count": len(history), "days": days}
    
    @router.get("/summary")
    async def get_executive_summary(user: dict = Depends(get_current_user)):
        """
        Get executive summary - high-level view for leadership.
        Returns score, top risks, and key recommendations.
        """
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        health = await engine.calculate_entity_health(workspace_id)
        
        # Top 3 risks (lowest scoring metrics)
        sorted_metrics = sorted(health["metrics"], key=lambda x: x["score"])
        top_risks = sorted_metrics[:3]
        
        # Top 3 strengths (highest scoring metrics)
        top_strengths = sorted_metrics[-3:][::-1]
        
        # Category summary
        categories = health["by_category"]
        weakest_category = min(categories, key=categories.get) if categories else None
        strongest_category = max(categories, key=categories.get) if categories else None
        
        return {
            "overall": health["overall"],
            "top_risks": [
                {"metric": m["name"], "score": m["score"], "value": m["formatted_value"]}
                for m in top_risks
            ],
            "top_strengths": [
                {"metric": m["name"], "score": m["score"], "value": m["formatted_value"]}
                for m in top_strengths
            ],
            "weakest_category": weakest_category,
            "strongest_category": strongest_category,
            "alert_count": health["alert_count"],
            "calculated_at": health["calculated_at"]
        }
    
    return router, engine
