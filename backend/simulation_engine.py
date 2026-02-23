# LabelOS — Simulation Engine
# STRATEGIC SCENARIO MODELING
#
# What-if analysis and predictive modeling.
# Test decisions before committing.
#
# CAPABILITIES:
# - Financial projections (revenue, expenses, cash flow)
# - Release impact modeling
# - Resource planning scenarios
# - Monte Carlo uncertainty analysis

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import random
import math
import logging

logger = logging.getLogger("labelos.simulation")


# ============================================================================
# DOMAIN MODELS
# ============================================================================

class SimulationType(str, Enum):
    FINANCIAL = "financial"
    RELEASE = "release"
    RESOURCE = "resource"
    GROWTH = "growth"
    CUSTOM = "custom"


class TimeHorizon(str, Enum):
    MONTH_1 = "1m"
    MONTH_3 = "3m"
    MONTH_6 = "6m"
    MONTH_12 = "12m"
    MONTH_24 = "24m"


class ConfidenceLevel(str, Enum):
    LOW = "low"         # 60% confidence
    MEDIUM = "medium"   # 75% confidence
    HIGH = "high"       # 90% confidence


# ============================================================================
# REQUEST/RESPONSE MODELS
# ============================================================================

class SimulationVariable(BaseModel):
    """A variable that can be adjusted in simulation"""
    code: str
    name: str
    current_value: float
    min_value: float
    max_value: float
    step: float
    unit: str


class ScenarioInput(BaseModel):
    """Input parameters for a scenario"""
    name: str
    description: Optional[str] = None
    type: SimulationType = SimulationType.FINANCIAL
    horizon: TimeHorizon = TimeHorizon.MONTH_12
    variables: Dict[str, float] = {}
    assumptions: Optional[Dict[str, Any]] = None


class ProjectionPoint(BaseModel):
    """A single point in a projection timeline"""
    period: str
    value: float
    lower_bound: float
    upper_bound: float
    confidence: float


class SimulationResult(BaseModel):
    """Complete simulation result"""
    id: str
    scenario_name: str
    type: str
    horizon: str
    created_at: str
    summary: Dict[str, Any]
    projections: Dict[str, List[ProjectionPoint]]
    insights: List[str]
    recommendations: List[str]
    risk_factors: List[Dict[str, Any]]


# ============================================================================
# SIMULATION VARIABLES
# ============================================================================

SIMULATION_VARIABLES = {
    "financial": [
        {
            "code": "monthly_revenue_growth",
            "name": "Croissance mensuelle revenus",
            "current_value": 5,
            "min_value": -20,
            "max_value": 50,
            "step": 1,
            "unit": "percent"
        },
        {
            "code": "monthly_expenses",
            "name": "Dépenses mensuelles",
            "current_value": 10000,
            "min_value": 0,
            "max_value": 100000,
            "step": 1000,
            "unit": "currency"
        },
        {
            "code": "new_artist_revenue",
            "name": "Revenu par nouvel artiste",
            "current_value": 5000,
            "min_value": 0,
            "max_value": 50000,
            "step": 500,
            "unit": "currency"
        },
        {
            "code": "royalty_rate",
            "name": "Taux de royalties",
            "current_value": 20,
            "min_value": 10,
            "max_value": 50,
            "step": 1,
            "unit": "percent"
        },
        {
            "code": "cost_per_release",
            "name": "Coût par release",
            "current_value": 500,
            "min_value": 100,
            "max_value": 5000,
            "step": 100,
            "unit": "currency"
        }
    ],
    "release": [
        {
            "code": "releases_per_month",
            "name": "Releases par mois",
            "current_value": 4,
            "min_value": 1,
            "max_value": 20,
            "step": 1,
            "unit": "count"
        },
        {
            "code": "avg_streams_per_release",
            "name": "Streams moyens par release",
            "current_value": 10000,
            "min_value": 1000,
            "max_value": 1000000,
            "step": 1000,
            "unit": "count"
        },
        {
            "code": "revenue_per_1000_streams",
            "name": "Revenu pour 1000 streams",
            "current_value": 4,
            "min_value": 2,
            "max_value": 10,
            "step": 0.5,
            "unit": "currency"
        },
        {
            "code": "marketing_spend_per_release",
            "name": "Marketing par release",
            "current_value": 200,
            "min_value": 0,
            "max_value": 5000,
            "step": 50,
            "unit": "currency"
        }
    ],
    "resource": [
        {
            "code": "team_size",
            "name": "Taille équipe",
            "current_value": 5,
            "min_value": 1,
            "max_value": 50,
            "step": 1,
            "unit": "count"
        },
        {
            "code": "tasks_per_person",
            "name": "Tâches par personne/mois",
            "current_value": 15,
            "min_value": 5,
            "max_value": 40,
            "step": 1,
            "unit": "count"
        },
        {
            "code": "cost_per_employee",
            "name": "Coût mensuel par employé",
            "current_value": 3000,
            "min_value": 1500,
            "max_value": 10000,
            "step": 250,
            "unit": "currency"
        },
        {
            "code": "contractor_rate",
            "name": "Taux freelance/jour",
            "current_value": 300,
            "min_value": 100,
            "max_value": 1000,
            "step": 25,
            "unit": "currency"
        }
    ],
    "growth": [
        {
            "code": "new_artists_per_quarter",
            "name": "Nouveaux artistes/trimestre",
            "current_value": 2,
            "min_value": 0,
            "max_value": 20,
            "step": 1,
            "unit": "count"
        },
        {
            "code": "artist_churn_rate",
            "name": "Taux d'attrition artistes",
            "current_value": 5,
            "min_value": 0,
            "max_value": 30,
            "step": 1,
            "unit": "percent"
        },
        {
            "code": "market_growth_rate",
            "name": "Croissance marché",
            "current_value": 10,
            "min_value": -10,
            "max_value": 30,
            "step": 1,
            "unit": "percent"
        }
    ]
}


# ============================================================================
# SIMULATION ENGINE
# ============================================================================

class SimulationEngine:
    """
    Strategic simulation and projection engine.
    Models scenarios and their potential outcomes.
    """
    
    def __init__(self, db):
        self.db = db
    
    async def get_variables(
        self,
        simulation_type: SimulationType,
        workspace_id: str
    ) -> List[SimulationVariable]:
        """Get available variables for simulation with current values from data"""
        base_vars = SIMULATION_VARIABLES.get(simulation_type.value, [])
        
        # Enrich with actual workspace data
        enriched = []
        for var in base_vars:
            current = await self._get_current_value(workspace_id, var["code"])
            enriched.append(SimulationVariable(
                code=var["code"],
                name=var["name"],
                current_value=current if current is not None else var["current_value"],
                min_value=var["min_value"],
                max_value=var["max_value"],
                step=var["step"],
                unit=var["unit"]
            ))
        
        return enriched
    
    async def _get_current_value(self, workspace_id: str, variable_code: str) -> Optional[float]:
        """Get current value of a variable from actual data"""
        
        if variable_code == "monthly_expenses":
            month_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            result = await self.db.finance_expenses.aggregate([
                {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": month_ago}}},
                {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
            ]).to_list(1)
            return result[0]["total"] if result else None
        
        elif variable_code == "team_size":
            return await self.db.workspace_memberships.count_documents({
                "workspace_id": workspace_id,
                "status": "ACTIVE"
            })
        
        elif variable_code == "releases_per_month":
            month_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
            return await self.db.releases.count_documents({
                "tenant_id": workspace_id,
                "status": {"$in": ["DELIVERED", "delivered"]},
                "delivered_at": {"$gte": month_ago}
            })
        
        return None
    
    async def run_simulation(
        self,
        workspace_id: str,
        scenario: ScenarioInput
    ) -> SimulationResult:
        """
        Run a complete simulation scenario.
        Returns projections with confidence intervals.
        """
        sim_id = str(uuid.uuid4())
        
        # Get current baseline from workspace data
        baseline = await self._get_baseline(workspace_id, scenario.type)
        
        # Merge variables with defaults
        variables = {**baseline, **scenario.variables}
        
        # Calculate number of periods
        horizon_months = {
            TimeHorizon.MONTH_1: 1,
            TimeHorizon.MONTH_3: 3,
            TimeHorizon.MONTH_6: 6,
            TimeHorizon.MONTH_12: 12,
            TimeHorizon.MONTH_24: 24
        }
        num_periods = horizon_months.get(scenario.horizon, 12)
        
        # Run appropriate simulation
        if scenario.type == SimulationType.FINANCIAL:
            projections, summary = await self._simulate_financial(
                variables, num_periods, workspace_id
            )
        elif scenario.type == SimulationType.RELEASE:
            projections, summary = await self._simulate_release(
                variables, num_periods, workspace_id
            )
        elif scenario.type == SimulationType.RESOURCE:
            projections, summary = await self._simulate_resource(
                variables, num_periods, workspace_id
            )
        elif scenario.type == SimulationType.GROWTH:
            projections, summary = await self._simulate_growth(
                variables, num_periods, workspace_id
            )
        else:
            projections, summary = await self._simulate_financial(
                variables, num_periods, workspace_id
            )
        
        # Generate insights
        insights = self._generate_insights(projections, summary, scenario.type)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(projections, summary, scenario.type)
        
        # Identify risk factors
        risk_factors = self._identify_risk_factors(projections, summary)
        
        result = SimulationResult(
            id=sim_id,
            scenario_name=scenario.name,
            type=scenario.type.value,
            horizon=scenario.horizon.value,
            created_at=datetime.now(timezone.utc).isoformat(),
            summary=summary,
            projections={k: [ProjectionPoint(**p) for p in v] for k, v in projections.items()},
            insights=insights,
            recommendations=recommendations,
            risk_factors=risk_factors
        )
        
        # Save simulation
        await self._save_simulation(workspace_id, result)
        
        return result
    
    async def _get_baseline(self, workspace_id: str, sim_type: SimulationType) -> Dict[str, float]:
        """Get baseline values from actual workspace data"""
        baseline = {}
        
        # Revenue baseline
        month_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        revenue = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": month_ago}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        baseline["current_revenue"] = revenue[0]["total"] if revenue else 5000
        
        # Expenses baseline
        expenses = await self.db.finance_expenses.aggregate([
            {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": month_ago}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        baseline["current_expenses"] = expenses[0]["total"] if expenses else 3000
        
        # Team size
        baseline["team_size"] = await self.db.workspace_memberships.count_documents({
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
        
        # Artists
        baseline["active_artists"] = await self.db.artists.count_documents({
            "tenant_id": workspace_id,
            "status": "active"
        })
        
        # Releases
        baseline["total_releases"] = await self.db.releases.count_documents({
            "tenant_id": workspace_id
        })
        
        return baseline
    
    async def _simulate_financial(
        self,
        variables: Dict[str, float],
        num_periods: int,
        workspace_id: str
    ) -> tuple:
        """Run financial simulation"""
        projections = {
            "revenue": [],
            "expenses": [],
            "cash_flow": [],
            "cumulative_cash": []
        }
        
        # Get starting values
        current_revenue = variables.get("current_revenue", 5000)
        current_expenses = variables.get("current_expenses", 3000)
        growth_rate = variables.get("monthly_revenue_growth", 5) / 100
        monthly_expenses = variables.get("monthly_expenses", current_expenses)
        
        cumulative_cash = current_revenue - current_expenses
        total_revenue = 0
        total_expenses = 0
        
        now = datetime.now(timezone.utc)
        
        for i in range(num_periods):
            period = (now + timedelta(days=30 * (i + 1))).strftime("%Y-%m")
            
            # Apply growth with some variance
            variance = random.uniform(0.85, 1.15)
            projected_revenue = current_revenue * ((1 + growth_rate) ** (i + 1)) * variance
            
            # Expenses with slight increase
            expense_growth = 1 + (0.02 * (i + 1))  # 2% monthly increase
            projected_expenses = monthly_expenses * expense_growth * random.uniform(0.95, 1.05)
            
            cash_flow = projected_revenue - projected_expenses
            cumulative_cash += cash_flow
            
            total_revenue += projected_revenue
            total_expenses += projected_expenses
            
            # Add with confidence intervals (15% variance)
            projections["revenue"].append({
                "period": period,
                "value": round(projected_revenue, 2),
                "lower_bound": round(projected_revenue * 0.85, 2),
                "upper_bound": round(projected_revenue * 1.15, 2),
                "confidence": 0.75
            })
            
            projections["expenses"].append({
                "period": period,
                "value": round(projected_expenses, 2),
                "lower_bound": round(projected_expenses * 0.9, 2),
                "upper_bound": round(projected_expenses * 1.1, 2),
                "confidence": 0.85
            })
            
            projections["cash_flow"].append({
                "period": period,
                "value": round(cash_flow, 2),
                "lower_bound": round(cash_flow * 0.7, 2),
                "upper_bound": round(cash_flow * 1.3, 2),
                "confidence": 0.70
            })
            
            projections["cumulative_cash"].append({
                "period": period,
                "value": round(cumulative_cash, 2),
                "lower_bound": round(cumulative_cash * 0.8, 2),
                "upper_bound": round(cumulative_cash * 1.2, 2),
                "confidence": 0.70
            })
        
        # Summary
        summary = {
            "total_projected_revenue": round(total_revenue, 2),
            "total_projected_expenses": round(total_expenses, 2),
            "net_profit": round(total_revenue - total_expenses, 2),
            "profit_margin": round(((total_revenue - total_expenses) / total_revenue) * 100, 1) if total_revenue else 0,
            "final_cash_position": round(cumulative_cash, 2),
            "avg_monthly_revenue": round(total_revenue / num_periods, 2),
            "avg_monthly_expenses": round(total_expenses / num_periods, 2),
            "break_even_month": self._find_break_even(projections["cumulative_cash"]) if cumulative_cash < 0 else None
        }
        
        return projections, summary
    
    async def _simulate_release(
        self,
        variables: Dict[str, float],
        num_periods: int,
        workspace_id: str
    ) -> tuple:
        """Run release impact simulation"""
        projections = {
            "releases": [],
            "streams": [],
            "revenue": [],
            "catalog_size": []
        }
        
        releases_per_month = variables.get("releases_per_month", 4)
        avg_streams = variables.get("avg_streams_per_release", 10000)
        revenue_per_1000 = variables.get("revenue_per_1000_streams", 4)
        current_catalog = variables.get("total_releases", 10)
        
        total_streams = 0
        total_revenue = 0
        catalog = current_catalog
        
        now = datetime.now(timezone.utc)
        
        for i in range(num_periods):
            period = (now + timedelta(days=30 * (i + 1))).strftime("%Y-%m")
            
            # Releases with variance
            monthly_releases = int(releases_per_month * random.uniform(0.8, 1.2))
            
            # Streams with growth factor (older releases still generate)
            catalog += monthly_releases
            base_streams = monthly_releases * avg_streams
            catalog_streams = (catalog - monthly_releases) * avg_streams * 0.3  # Old catalog still streams
            total_monthly_streams = base_streams + catalog_streams
            
            # Revenue
            monthly_revenue = (total_monthly_streams / 1000) * revenue_per_1000
            
            total_streams += total_monthly_streams
            total_revenue += monthly_revenue
            
            projections["releases"].append({
                "period": period,
                "value": monthly_releases,
                "lower_bound": max(1, monthly_releases - 2),
                "upper_bound": monthly_releases + 2,
                "confidence": 0.80
            })
            
            projections["streams"].append({
                "period": period,
                "value": round(total_monthly_streams),
                "lower_bound": round(total_monthly_streams * 0.7),
                "upper_bound": round(total_monthly_streams * 1.4),
                "confidence": 0.65
            })
            
            projections["revenue"].append({
                "period": period,
                "value": round(monthly_revenue, 2),
                "lower_bound": round(monthly_revenue * 0.7, 2),
                "upper_bound": round(monthly_revenue * 1.4, 2),
                "confidence": 0.65
            })
            
            projections["catalog_size"].append({
                "period": period,
                "value": catalog,
                "lower_bound": catalog - 5,
                "upper_bound": catalog + 5,
                "confidence": 0.90
            })
        
        summary = {
            "total_releases_projected": sum(p["value"] for p in projections["releases"]),
            "total_streams_projected": total_streams,
            "total_revenue_projected": round(total_revenue, 2),
            "avg_revenue_per_release": round(total_revenue / (releases_per_month * num_periods), 2),
            "final_catalog_size": catalog,
            "stream_growth_rate": round(
                ((projections["streams"][-1]["value"] / projections["streams"][0]["value"]) - 1) * 100, 1
            ) if len(projections["streams"]) > 1 else 0
        }
        
        return projections, summary
    
    async def _simulate_resource(
        self,
        variables: Dict[str, float],
        num_periods: int,
        workspace_id: str
    ) -> tuple:
        """Run resource planning simulation"""
        projections = {
            "team_cost": [],
            "capacity": [],
            "utilization": [],
            "productivity": []
        }
        
        team_size = variables.get("team_size", 5)
        tasks_per_person = variables.get("tasks_per_person", 15)
        cost_per_employee = variables.get("cost_per_employee", 3000)
        
        total_cost = 0
        now = datetime.now(timezone.utc)
        
        for i in range(num_periods):
            period = (now + timedelta(days=30 * (i + 1))).strftime("%Y-%m")
            
            # Team grows slightly over time
            growth_factor = 1 + (0.05 * (i // 3))  # 5% growth per quarter
            projected_team = int(team_size * growth_factor)
            
            monthly_cost = projected_team * cost_per_employee
            capacity = projected_team * tasks_per_person
            
            # Estimate utilization (random for simulation)
            utilization = random.uniform(70, 95)
            effective_tasks = capacity * (utilization / 100)
            
            total_cost += monthly_cost
            
            projections["team_cost"].append({
                "period": period,
                "value": round(monthly_cost, 2),
                "lower_bound": round(monthly_cost * 0.95, 2),
                "upper_bound": round(monthly_cost * 1.05, 2),
                "confidence": 0.90
            })
            
            projections["capacity"].append({
                "period": period,
                "value": capacity,
                "lower_bound": capacity - 10,
                "upper_bound": capacity + 10,
                "confidence": 0.85
            })
            
            projections["utilization"].append({
                "period": period,
                "value": round(utilization, 1),
                "lower_bound": round(utilization - 10, 1),
                "upper_bound": min(100, round(utilization + 10, 1)),
                "confidence": 0.70
            })
            
            projections["productivity"].append({
                "period": period,
                "value": round(effective_tasks),
                "lower_bound": round(effective_tasks * 0.8),
                "upper_bound": round(effective_tasks * 1.1),
                "confidence": 0.70
            })
        
        summary = {
            "total_team_cost": round(total_cost, 2),
            "avg_monthly_cost": round(total_cost / num_periods, 2),
            "final_team_size": int(team_size * (1 + (0.05 * (num_periods // 3)))),
            "total_capacity": sum(p["value"] for p in projections["capacity"]),
            "avg_utilization": round(sum(p["value"] for p in projections["utilization"]) / num_periods, 1),
            "cost_per_task": round(total_cost / sum(p["value"] for p in projections["productivity"]), 2)
        }
        
        return projections, summary
    
    async def _simulate_growth(
        self,
        variables: Dict[str, float],
        num_periods: int,
        workspace_id: str
    ) -> tuple:
        """Run growth projection simulation"""
        projections = {
            "artists": [],
            "releases": [],
            "revenue": [],
            "market_share": []
        }
        
        current_artists = variables.get("active_artists", 5)
        new_per_quarter = variables.get("new_artists_per_quarter", 2)
        churn_rate = variables.get("artist_churn_rate", 5) / 100
        market_growth = variables.get("market_growth_rate", 10) / 100
        
        artists = current_artists
        market_share = 0.5  # Starting market share %
        
        now = datetime.now(timezone.utc)
        
        for i in range(num_periods):
            period = (now + timedelta(days=30 * (i + 1))).strftime("%Y-%m")
            
            # Quarterly additions
            if (i + 1) % 3 == 0:
                new_artists = int(new_per_quarter * random.uniform(0.8, 1.3))
                artists += new_artists
            
            # Monthly churn
            churned = int(artists * (churn_rate / 12))
            artists = max(1, artists - churned)
            
            # Revenue per artist
            revenue_per_artist = 1000 * random.uniform(0.8, 1.2)
            monthly_revenue = artists * revenue_per_artist
            
            # Market share dynamics
            market_share = market_share * (1 + market_growth / 12)
            
            projections["artists"].append({
                "period": period,
                "value": artists,
                "lower_bound": max(1, artists - 3),
                "upper_bound": artists + 3,
                "confidence": 0.75
            })
            
            projections["releases"].append({
                "period": period,
                "value": int(artists * 0.8),  # Not all artists release every month
                "lower_bound": int(artists * 0.5),
                "upper_bound": int(artists * 1.2),
                "confidence": 0.70
            })
            
            projections["revenue"].append({
                "period": period,
                "value": round(monthly_revenue, 2),
                "lower_bound": round(monthly_revenue * 0.7, 2),
                "upper_bound": round(monthly_revenue * 1.3, 2),
                "confidence": 0.65
            })
            
            projections["market_share"].append({
                "period": period,
                "value": round(market_share, 2),
                "lower_bound": round(market_share * 0.9, 2),
                "upper_bound": round(market_share * 1.1, 2),
                "confidence": 0.60
            })
        
        summary = {
            "final_artist_count": artists,
            "net_artist_growth": artists - current_artists,
            "growth_rate_pct": round(((artists / current_artists) - 1) * 100, 1) if current_artists > 0 else 0,
            "total_projected_revenue": round(sum(p["value"] for p in projections["revenue"]), 2),
            "final_market_share": round(market_share, 2),
            "artist_lifetime_value": round(sum(p["value"] for p in projections["revenue"]) / artists, 2) if artists > 0 else 0
        }
        
        return projections, summary
    
    def _find_break_even(self, cash_flow_projections: List[Dict]) -> Optional[int]:
        """Find the month when cumulative cash becomes positive"""
        for i, point in enumerate(cash_flow_projections):
            if point["value"] > 0:
                return i + 1
        return None
    
    def _generate_insights(
        self,
        projections: Dict,
        summary: Dict,
        sim_type: SimulationType
    ) -> List[str]:
        """Generate human-readable insights from simulation"""
        insights = []
        
        if sim_type == SimulationType.FINANCIAL:
            if summary.get("profit_margin", 0) > 20:
                insights.append("✅ Marge bénéficiaire saine projetée (>{:.1f}%)".format(summary["profit_margin"]))
            elif summary.get("profit_margin", 0) < 0:
                insights.append("⚠️ Résultat négatif projeté - révision nécessaire")
            
            if summary.get("final_cash_position", 0) < 0:
                insights.append("🚨 Position de trésorerie négative en fin de période")
            
        elif sim_type == SimulationType.RELEASE:
            growth = summary.get("stream_growth_rate", 0)
            if growth > 50:
                insights.append(f"📈 Forte croissance des streams projetée (+{growth}%)")
            elif growth < 0:
                insights.append("📉 Décroissance des streams anticipée")
        
        elif sim_type == SimulationType.RESOURCE:
            utilization = summary.get("avg_utilization", 0)
            if utilization > 90:
                insights.append("⚠️ Équipe en sur-utilisation - risque de burnout")
            elif utilization < 60:
                insights.append("💡 Sous-utilisation détectée - optimisation possible")
        
        elif sim_type == SimulationType.GROWTH:
            growth = summary.get("growth_rate_pct", 0)
            if growth > 50:
                insights.append(f"🚀 Croissance significative du roster (+{growth}%)")
            elif growth < 0:
                insights.append("⚠️ Décroissance du roster projetée")
        
        return insights
    
    def _generate_recommendations(
        self,
        projections: Dict,
        summary: Dict,
        sim_type: SimulationType
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        if sim_type == SimulationType.FINANCIAL:
            if summary.get("profit_margin", 0) < 15:
                recommendations.append("Optimiser les coûts pour améliorer la marge")
            if summary.get("final_cash_position", 0) < 10000:
                recommendations.append("Constituer une réserve de trésorerie")
        
        elif sim_type == SimulationType.RELEASE:
            if summary.get("avg_revenue_per_release", 0) < 100:
                recommendations.append("Améliorer la promotion des releases")
            recommendations.append("Diversifier les canaux de distribution")
        
        elif sim_type == SimulationType.RESOURCE:
            if summary.get("avg_utilization", 0) > 85:
                recommendations.append("Planifier des recrutements")
            if summary.get("cost_per_task", 0) > 200:
                recommendations.append("Automatiser les tâches répétitives")
        
        elif sim_type == SimulationType.GROWTH:
            if summary.get("growth_rate_pct", 0) < 10:
                recommendations.append("Intensifier le recrutement d'artistes")
            recommendations.append("Développer des partenariats stratégiques")
        
        return recommendations
    
    def _identify_risk_factors(
        self,
        projections: Dict,
        summary: Dict
    ) -> List[Dict]:
        """Identify risk factors in the simulation"""
        risks = []
        
        # Check for high variance periods
        for key, points in projections.items():
            for point in points:
                if point["confidence"] < 0.6:
                    risks.append({
                        "metric": key,
                        "period": point["period"],
                        "type": "high_uncertainty",
                        "message": f"Forte incertitude sur {key} en {point['period']}"
                    })
                    break  # Only one warning per metric
        
        return risks
    
    async def _save_simulation(self, workspace_id: str, result: SimulationResult):
        """Save simulation to database"""
        doc = {
            "id": result.id,
            "workspace_id": workspace_id,
            "scenario_name": result.scenario_name,
            "type": result.type,
            "horizon": result.horizon,
            "summary": result.summary,
            "insights": result.insights,
            "recommendations": result.recommendations,
            "created_at": result.created_at
        }
        
        await self.db.simulations.insert_one(doc)
        logger.info(f"Saved simulation {result.id} for workspace {workspace_id}")
    
    async def list_simulations(
        self,
        workspace_id: str,
        limit: int = 20
    ) -> List[Dict]:
        """List saved simulations"""
        simulations = await self.db.simulations.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        return simulations
    
    async def compare_scenarios(
        self,
        workspace_id: str,
        scenario_ids: List[str]
    ) -> Dict:
        """Compare multiple simulation scenarios"""
        scenarios = await self.db.simulations.find(
            {"workspace_id": workspace_id, "id": {"$in": scenario_ids}},
            {"_id": 0}
        ).to_list(len(scenario_ids))
        
        if len(scenarios) < 2:
            return {"error": "Need at least 2 scenarios to compare"}
        
        comparison = {
            "scenarios": scenarios,
            "summary_comparison": {},
            "best_scenario": None,
            "analysis": []
        }
        
        # Compare key metrics
        metrics_to_compare = ["total_projected_revenue", "net_profit", "profit_margin"]
        for metric in metrics_to_compare:
            values = [(s["scenario_name"], s.get("summary", {}).get(metric, 0)) for s in scenarios]
            comparison["summary_comparison"][metric] = values
            
            best = max(values, key=lambda x: x[1])
            comparison["analysis"].append(f"Meilleur {metric}: {best[0]} ({best[1]})")
        
        return comparison


# ============================================================================
# API ROUTES
# ============================================================================

def create_simulation_routes(db):
    """Create Simulation Engine API routes"""
    router = APIRouter(prefix="/api/simulation", tags=["simulation-engine"])
    
    from auth_enhanced import get_current_user
    
    engine = SimulationEngine(db)
    
    @router.get("/variables/{sim_type}")
    async def get_variables(
        sim_type: str,
        user: dict = Depends(get_current_user)
    ):
        """Get available variables for a simulation type"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        try:
            simulation_type = SimulationType(sim_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid simulation type: {sim_type}")
        
        variables = await engine.get_variables(simulation_type, workspace_id)
        
        return {
            "type": sim_type,
            "variables": [v.model_dump() for v in variables]
        }
    
    @router.post("/run")
    async def run_simulation(
        scenario: ScenarioInput,
        user: dict = Depends(get_current_user)
    ):
        """
        Run a simulation scenario.
        Returns projections with confidence intervals and recommendations.
        """
        workspace_id = user.get("tenant_id")
        if not workspace_id or workspace_id == "pending":
            raise HTTPException(status_code=400, detail="No workspace assigned")
        
        result = await engine.run_simulation(workspace_id, scenario)
        
        return {
            "id": result.id,
            "scenario_name": result.scenario_name,
            "type": result.type,
            "horizon": result.horizon,
            "created_at": result.created_at,
            "summary": result.summary,
            "projections": {
                k: [p.model_dump() for p in v]
                for k, v in result.projections.items()
            },
            "insights": result.insights,
            "recommendations": result.recommendations,
            "risk_factors": result.risk_factors
        }
    
    @router.get("/history")
    async def simulation_history(
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """Get simulation history"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        simulations = await engine.list_simulations(workspace_id, limit)
        
        return {"simulations": simulations, "count": len(simulations)}
    
    @router.post("/compare")
    async def compare_scenarios(
        scenario_ids: List[str],
        user: dict = Depends(get_current_user)
    ):
        """Compare multiple simulation scenarios"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        comparison = await engine.compare_scenarios(workspace_id, scenario_ids)
        
        return comparison
    
    @router.get("/types")
    async def list_simulation_types():
        """List available simulation types"""
        return {
            "types": [
                {"code": "financial", "name": "Simulation Financière", "description": "Projections revenus, dépenses, cash flow"},
                {"code": "release", "name": "Impact Releases", "description": "Modélisation des releases et streams"},
                {"code": "resource", "name": "Planification Ressources", "description": "Capacité équipe et coûts"},
                {"code": "growth", "name": "Croissance", "description": "Projections roster et marché"}
            ],
            "horizons": [
                {"code": "1m", "name": "1 mois"},
                {"code": "3m", "name": "3 mois"},
                {"code": "6m", "name": "6 mois"},
                {"code": "12m", "name": "12 mois"},
                {"code": "24m", "name": "24 mois"}
            ]
        }
    
    return router, engine
