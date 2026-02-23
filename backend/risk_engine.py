# LabelOS — Risk Engine
# NUCLEAR GRADE RISK DETECTION
#
# Proactive risk identification and scoring system.
# Anticipates problems before they become crises.
#
# RISK CATEGORIES:
# - Financial: Cash flow, exposure, concentration
# - Contractual: Expirations, clauses, compliance
# - Operational: Deadlines, resources, bottlenecks
# - Market: DSP dependency, platform changes
# - Human: Key person, capacity, turnover

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import asyncio
import logging

logger = logging.getLogger("labelos.risk")


# ============================================================================
# DOMAIN MODELS
# ============================================================================

class RiskCategory(str, Enum):
    FINANCIAL = "financial"
    CONTRACTUAL = "contractual"
    OPERATIONAL = "operational"
    MARKET = "market"
    HUMAN = "human"
    COMPLIANCE = "compliance"
    STRATEGIC = "strategic"


class RiskSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RiskStatus(str, Enum):
    ACTIVE = "active"
    MITIGATED = "mitigated"
    ACCEPTED = "accepted"
    MONITORING = "monitoring"
    RESOLVED = "resolved"


class RiskProbability(str, Enum):
    UNLIKELY = "unlikely"      # < 20%
    POSSIBLE = "possible"      # 20-50%
    LIKELY = "likely"          # 50-80%
    ALMOST_CERTAIN = "almost_certain"  # > 80%


class RiskImpact(str, Enum):
    NEGLIGIBLE = "negligible"  # < 1% impact
    MINOR = "minor"            # 1-5% impact
    MODERATE = "moderate"      # 5-15% impact
    MAJOR = "major"            # 15-30% impact
    SEVERE = "severe"          # > 30% impact


# ============================================================================
# RISK MODELS
# ============================================================================

class Risk(BaseModel):
    id: str
    code: str
    title: str
    description: str
    category: RiskCategory
    severity: RiskSeverity
    probability: RiskProbability
    impact: RiskImpact
    score: float  # 0-100 combined score
    status: RiskStatus = RiskStatus.ACTIVE
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    detected_at: str
    details: Dict[str, Any] = {}
    recommendations: List[str] = []
    deadline: Optional[str] = None


class RiskAssessment(BaseModel):
    workspace_id: str
    assessed_at: str
    total_risks: int
    by_severity: Dict[str, int]
    by_category: Dict[str, int]
    risk_score: float  # Overall risk score (lower = better)
    risks: List[Risk]
    trend: str


# ============================================================================
# RISK DETECTION RULES
# ============================================================================

RISK_RULES = [
    # === FINANCIAL RISKS ===
    {
        "code": "low_cash_runway",
        "title": "Runway trésorerie insuffisant",
        "category": "financial",
        "description": "Le runway de trésorerie est inférieur au seuil de sécurité",
        "detector": "detect_low_runway",
        "thresholds": {"critical": 3, "high": 6, "medium": 9},
        "recommendations": [
            "Réduire les dépenses non essentielles",
            "Accélérer les recouvrements",
            "Rechercher des financements d'urgence"
        ]
    },
    {
        "code": "revenue_concentration",
        "title": "Concentration des revenus",
        "category": "financial",
        "description": "Dépendance excessive à un nombre limité de sources de revenus",
        "detector": "detect_revenue_concentration",
        "thresholds": {"critical": 85, "high": 70, "medium": 55},
        "recommendations": [
            "Diversifier les sources de revenus",
            "Développer de nouveaux artistes",
            "Explorer de nouveaux marchés"
        ]
    },
    {
        "code": "high_expense_ratio",
        "title": "Ratio dépenses élevé",
        "category": "financial",
        "description": "Les dépenses dépassent les revenus de manière significative",
        "detector": "detect_expense_ratio",
        "thresholds": {"critical": 120, "high": 100, "medium": 85},
        "recommendations": [
            "Audit des dépenses",
            "Renégocier les contrats fournisseurs",
            "Reporter les investissements non urgents"
        ]
    },
    {
        "code": "pending_royalties",
        "title": "Royalties en attente élevées",
        "category": "financial",
        "description": "Montant important de royalties non versées",
        "detector": "detect_pending_royalties",
        "thresholds": {"critical": 50000, "high": 25000, "medium": 10000},
        "recommendations": [
            "Planifier les versements",
            "Provisionner les fonds nécessaires",
            "Communiquer avec les artistes"
        ]
    },
    
    # === CONTRACTUAL RISKS ===
    {
        "code": "contracts_expiring_soon",
        "title": "Contrats expirant bientôt",
        "category": "contractual",
        "description": "Plusieurs contrats arrivent à échéance prochainement",
        "detector": "detect_expiring_contracts",
        "thresholds": {"critical": 30, "high": 60, "medium": 90},  # days
        "recommendations": [
            "Initier les négociations de renouvellement",
            "Préparer les alternatives",
            "Documenter les conditions actuelles"
        ]
    },
    {
        "code": "unsigned_contracts",
        "title": "Contrats non signés",
        "category": "contractual",
        "description": "Des contrats importants sont en attente de signature",
        "detector": "detect_unsigned_contracts",
        "thresholds": {"critical": 5, "high": 3, "medium": 1},
        "recommendations": [
            "Relancer les parties concernées",
            "Vérifier les blocages potentiels",
            "Proposer des amendements si nécessaire"
        ]
    },
    {
        "code": "artists_without_contracts",
        "title": "Artistes sans contrat",
        "category": "contractual",
        "description": "Des artistes actifs n'ont pas de contrat valide",
        "detector": "detect_artists_without_contracts",
        "thresholds": {"critical": 3, "high": 2, "medium": 1},
        "recommendations": [
            "Régulariser la situation contractuelle",
            "Suspendre les nouvelles releases si nécessaire",
            "Clarifier le statut de chaque artiste"
        ]
    },
    
    # === OPERATIONAL RISKS ===
    {
        "code": "overdue_tasks",
        "title": "Tâches en retard",
        "category": "operational",
        "description": "Nombre significatif de tâches en retard",
        "detector": "detect_overdue_tasks",
        "thresholds": {"critical": 20, "high": 10, "medium": 5},
        "recommendations": [
            "Prioriser et réassigner les tâches critiques",
            "Identifier les blocages",
            "Ajuster les deadlines si nécessaire"
        ]
    },
    {
        "code": "release_delays",
        "title": "Releases en retard",
        "category": "operational",
        "description": "Des releases ont dépassé leur date prévue",
        "detector": "detect_release_delays",
        "thresholds": {"critical": 5, "high": 3, "medium": 1},
        "recommendations": [
            "Communiquer les nouveaux délais",
            "Identifier les causes des retards",
            "Renforcer le suivi des prochaines releases"
        ]
    },
    {
        "code": "pipeline_congestion",
        "title": "Congestion du pipeline",
        "category": "operational",
        "description": "Trop de releases en simultané par rapport à la capacité",
        "detector": "detect_pipeline_congestion",
        "thresholds": {"critical": 30, "high": 20, "medium": 15},
        "recommendations": [
            "Étaler les dates de release",
            "Augmenter temporairement les ressources",
            "Prioriser les releases stratégiques"
        ]
    },
    
    # === MARKET RISKS ===
    {
        "code": "dsp_dependency",
        "title": "Dépendance DSP unique",
        "category": "market",
        "description": "Revenus trop concentrés sur une seule plateforme",
        "detector": "detect_dsp_dependency",
        "thresholds": {"critical": 70, "high": 55, "medium": 40},  # % of revenue
        "recommendations": [
            "Diversifier la présence sur les plateformes",
            "Développer les canaux directs",
            "Négocier des accords multi-plateformes"
        ]
    },
    {
        "code": "low_dsp_coverage",
        "title": "Couverture DSP insuffisante",
        "category": "market",
        "description": "Releases non distribuées sur toutes les plateformes majeures",
        "detector": "detect_low_dsp_coverage",
        "thresholds": {"critical": 50, "high": 70, "medium": 85},  # % coverage
        "recommendations": [
            "Vérifier les distributions en cours",
            "Corriger les rejets DSP",
            "Compléter les métadonnées manquantes"
        ]
    },
    
    # === HUMAN RISKS ===
    {
        "code": "key_person_risk",
        "title": "Risque personne clé",
        "category": "human",
        "description": "Dépendance excessive à une seule personne pour les tâches critiques",
        "detector": "detect_key_person_risk",
        "thresholds": {"critical": 60, "high": 45, "medium": 30},  # % of critical tasks
        "recommendations": [
            "Documenter les processus",
            "Former des backup",
            "Répartir les responsabilités"
        ]
    },
    {
        "code": "team_overload",
        "title": "Surcharge équipe",
        "category": "human",
        "description": "L'équipe est en surcharge de travail",
        "detector": "detect_team_overload",
        "thresholds": {"critical": 150, "high": 120, "medium": 100},  # % utilization
        "recommendations": [
            "Prioriser les tâches essentielles",
            "Recruter ou externaliser",
            "Reporter les tâches non critiques"
        ]
    },
    {
        "code": "understaffed_team",
        "title": "Équipe sous-dimensionnée",
        "category": "human",
        "description": "L'équipe est insuffisante pour le volume d'activité",
        "detector": "detect_understaffed",
        "thresholds": {"critical": 2, "high": 3, "medium": 4},  # minimum members
        "recommendations": [
            "Recruter des renforts",
            "Externaliser certaines fonctions",
            "Automatiser les tâches répétitives"
        ]
    },
    
    # === COMPLIANCE RISKS ===
    {
        "code": "missing_documentation",
        "title": "Documentation manquante",
        "category": "compliance",
        "description": "Des releases n'ont pas la documentation requise",
        "detector": "detect_missing_docs",
        "thresholds": {"critical": 20, "high": 10, "medium": 5},  # % of releases
        "recommendations": [
            "Auditer les releases concernées",
            "Compléter les métadonnées",
            "Améliorer les processus de validation"
        ]
    },
    {
        "code": "rights_unclear",
        "title": "Droits non clarifiés",
        "category": "compliance",
        "description": "Les droits ne sont pas clairement documentés pour certaines releases",
        "detector": "detect_unclear_rights",
        "thresholds": {"critical": 15, "high": 8, "medium": 3},  # count
        "recommendations": [
            "Clarifier les splits avec les artistes",
            "Documenter tous les ayants droit",
            "Vérifier les sample clearances"
        ]
    }
]


# ============================================================================
# RISK ENGINE
# ============================================================================

class RiskEngine:
    """
    Proactive risk detection and scoring engine.
    Continuously monitors for potential issues.
    """
    
    def __init__(self, db):
        self.db = db
        self.rules = {r["code"]: r for r in RISK_RULES}
    
    async def assess_risks(self, workspace_id: str) -> RiskAssessment:
        """
        Run complete risk assessment for workspace.
        Returns all detected risks with scores and recommendations.
        """
        risks = []
        
        for rule in RISK_RULES:
            detector_name = rule["detector"]
            detector = getattr(self, detector_name, None)
            
            if detector:
                try:
                    detected_risks = await detector(workspace_id, rule)
                    risks.extend(detected_risks)
                except Exception as e:
                    logger.error(f"Error in detector {detector_name}: {e}")
        
        # Sort by severity and score
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        risks.sort(key=lambda r: (severity_order.get(r.severity.value, 4), -r.score))
        
        # Calculate summaries
        by_severity = {}
        by_category = {}
        
        for risk in risks:
            sev = risk.severity.value
            cat = risk.category.value
            by_severity[sev] = by_severity.get(sev, 0) + 1
            by_category[cat] = by_category.get(cat, 0) + 1
        
        # Calculate overall risk score (0-100, lower is better)
        risk_score = self._calculate_overall_score(risks)
        
        # Get trend
        trend = await self._calculate_trend(workspace_id, risk_score)
        
        return RiskAssessment(
            workspace_id=workspace_id,
            assessed_at=datetime.now(timezone.utc).isoformat(),
            total_risks=len(risks),
            by_severity=by_severity,
            by_category=by_category,
            risk_score=risk_score,
            risks=risks,
            trend=trend
        )
    
    def _calculate_overall_score(self, risks: List[Risk]) -> float:
        """Calculate overall risk score from individual risks"""
        if not risks:
            return 0
        
        severity_weights = {
            RiskSeverity.CRITICAL: 4,
            RiskSeverity.HIGH: 3,
            RiskSeverity.MEDIUM: 2,
            RiskSeverity.LOW: 1
        }
        
        total_weight = sum(severity_weights.get(r.severity, 1) for r in risks)
        weighted_score = sum(
            r.score * severity_weights.get(r.severity, 1)
            for r in risks
        )
        
        # Normalize to 0-100
        max_possible = total_weight * 100
        return round((weighted_score / max_possible) * 100, 1) if max_possible > 0 else 0
    
    async def _calculate_trend(self, workspace_id: str, current_score: float) -> str:
        """Calculate risk trend based on history"""
        # Get previous assessment
        previous = await self.db.risk_assessments.find_one(
            {"workspace_id": workspace_id},
            sort=[("assessed_at", -1)]
        )
        
        if not previous:
            return "stable"
        
        prev_score = previous.get("risk_score", 0)
        diff = current_score - prev_score
        
        if diff > 10:
            return "increasing"
        elif diff < -10:
            return "decreasing"
        return "stable"
    
    def _create_risk(
        self,
        rule: Dict,
        severity: RiskSeverity,
        details: Dict = None,
        entity_type: str = None,
        entity_id: str = None,
        deadline: str = None
    ) -> Risk:
        """Create a risk object from rule and detection results"""
        
        # Calculate probability and impact from severity
        prob_map = {
            RiskSeverity.CRITICAL: RiskProbability.ALMOST_CERTAIN,
            RiskSeverity.HIGH: RiskProbability.LIKELY,
            RiskSeverity.MEDIUM: RiskProbability.POSSIBLE,
            RiskSeverity.LOW: RiskProbability.UNLIKELY
        }
        
        impact_map = {
            RiskSeverity.CRITICAL: RiskImpact.SEVERE,
            RiskSeverity.HIGH: RiskImpact.MAJOR,
            RiskSeverity.MEDIUM: RiskImpact.MODERATE,
            RiskSeverity.LOW: RiskImpact.MINOR
        }
        
        # Score: 0-100 based on severity
        score_map = {
            RiskSeverity.CRITICAL: 90,
            RiskSeverity.HIGH: 70,
            RiskSeverity.MEDIUM: 45,
            RiskSeverity.LOW: 20
        }
        
        return Risk(
            id=str(uuid.uuid4()),
            code=rule["code"],
            title=rule["title"],
            description=rule["description"],
            category=RiskCategory(rule["category"]),
            severity=severity,
            probability=prob_map.get(severity, RiskProbability.POSSIBLE),
            impact=impact_map.get(severity, RiskImpact.MODERATE),
            score=score_map.get(severity, 50),
            detected_at=datetime.now(timezone.utc).isoformat(),
            details=details or {},
            recommendations=rule.get("recommendations", []),
            entity_type=entity_type,
            entity_id=entity_id,
            deadline=deadline
        )
    
    # -------------------------------------------------------------------------
    # FINANCIAL RISK DETECTORS
    # -------------------------------------------------------------------------
    
    async def detect_low_runway(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect low cash runway"""
        risks = []
        
        # Calculate runway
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
        cash = total_revenue - total_expenses
        
        # Monthly burn (last 3 months)
        three_months_ago = (datetime.now(timezone.utc) - timedelta(days=90)).isoformat()
        monthly_expenses = await self.db.finance_expenses.aggregate([
            {"$match": {"workspace_id": workspace_id, "created_at": {"$gte": three_months_ago}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        monthly_burn = (monthly_expenses[0]["total"] / 3) if monthly_expenses else 0
        runway = cash / monthly_burn if monthly_burn > 0 else 24
        
        thresholds = rule["thresholds"]
        
        if runway <= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"runway_months": round(runway, 1), "cash": cash, "monthly_burn": monthly_burn}
            ))
        elif runway <= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"runway_months": round(runway, 1), "cash": cash, "monthly_burn": monthly_burn}
            ))
        elif runway <= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"runway_months": round(runway, 1), "cash": cash, "monthly_burn": monthly_burn}
            ))
        
        return risks
    
    async def detect_revenue_concentration(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect revenue concentration risk"""
        risks = []
        
        by_source = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": "$source", "total": {"$sum": "$amount"}}},
            {"$sort": {"total": -1}}
        ]).to_list(10)
        
        if not by_source:
            return risks
        
        total = sum(r["total"] for r in by_source)
        top_3 = sum(r["total"] for r in by_source[:3])
        concentration = (top_3 / total) * 100 if total > 0 else 100
        
        thresholds = rule["thresholds"]
        
        if concentration >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"concentration_pct": round(concentration, 1), "top_sources": by_source[:3]}
            ))
        elif concentration >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"concentration_pct": round(concentration, 1), "top_sources": by_source[:3]}
            ))
        elif concentration >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"concentration_pct": round(concentration, 1)}
            ))
        
        return risks
    
    async def detect_expense_ratio(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect high expense to revenue ratio"""
        risks = []
        
        revenues = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        expenses = await self.db.finance_expenses.aggregate([
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        total_revenue = revenues[0]["total"] if revenues else 1
        total_expenses = expenses[0]["total"] if expenses else 0
        
        ratio = (total_expenses / total_revenue) * 100 if total_revenue > 0 else 0
        
        thresholds = rule["thresholds"]
        
        if ratio >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"expense_ratio_pct": round(ratio, 1), "expenses": total_expenses, "revenue": total_revenue}
            ))
        elif ratio >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"expense_ratio_pct": round(ratio, 1)}
            ))
        elif ratio >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"expense_ratio_pct": round(ratio, 1)}
            ))
        
        return risks
    
    async def detect_pending_royalties(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect high pending royalties"""
        risks = []
        
        pending = await self.db.royalties.aggregate([
            {"$match": {"workspace_id": workspace_id, "status": "pending"}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        
        pending_total = pending[0]["total"] if pending else 0
        
        thresholds = rule["thresholds"]
        
        if pending_total >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"pending_amount": pending_total}
            ))
        elif pending_total >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"pending_amount": pending_total}
            ))
        elif pending_total >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"pending_amount": pending_total}
            ))
        
        return risks
    
    # -------------------------------------------------------------------------
    # CONTRACTUAL RISK DETECTORS
    # -------------------------------------------------------------------------
    
    async def detect_expiring_contracts(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect contracts expiring soon"""
        risks = []
        now = datetime.now(timezone.utc)
        thresholds = rule["thresholds"]
        
        for severity, days in [
            (RiskSeverity.CRITICAL, thresholds["critical"]),
            (RiskSeverity.HIGH, thresholds["high"]),
            (RiskSeverity.MEDIUM, thresholds["medium"])
        ]:
            deadline = (now + timedelta(days=days)).isoformat()
            
            expiring = await self.db.contracts.find({
                "workspace_id": workspace_id,
                "status": "active",
                "end_date": {"$gte": now.isoformat(), "$lte": deadline}
            }, {"_id": 0, "id": 1, "title": 1, "end_date": 1}).to_list(20)
            
            if expiring:
                risks.append(self._create_risk(
                    rule, severity,
                    details={
                        "count": len(expiring),
                        "days_window": days,
                        "contracts": expiring[:5]
                    },
                    deadline=deadline
                ))
                break  # Only report highest severity
        
        return risks
    
    async def detect_unsigned_contracts(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect contracts awaiting signature"""
        risks = []
        
        unsigned = await self.db.contracts.count_documents({
            "workspace_id": workspace_id,
            "status": "pending_signature"
        })
        
        thresholds = rule["thresholds"]
        
        if unsigned >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"unsigned_count": unsigned}
            ))
        elif unsigned >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"unsigned_count": unsigned}
            ))
        elif unsigned >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"unsigned_count": unsigned}
            ))
        
        return risks
    
    async def detect_artists_without_contracts(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect active artists without valid contracts"""
        risks = []
        
        # Get active artists
        active_artists = await self.db.artists.find({
            "tenant_id": workspace_id,
            "status": "active"
        }, {"_id": 0, "id": 1, "stage_name": 1}).to_list(100)
        
        artist_ids = [a["id"] for a in active_artists]
        
        # Get artists with active contracts
        now = datetime.now(timezone.utc).isoformat()
        contracts = await self.db.contracts.find({
            "workspace_id": workspace_id,
            "status": "active",
            "artist_id": {"$in": artist_ids},
            "end_date": {"$gt": now}
        }, {"_id": 0, "artist_id": 1}).to_list(100)
        
        covered_ids = {c["artist_id"] for c in contracts}
        uncovered = [a for a in active_artists if a["id"] not in covered_ids]
        
        count = len(uncovered)
        thresholds = rule["thresholds"]
        
        if count >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"count": count, "artists": uncovered[:5]}
            ))
        elif count >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"count": count, "artists": uncovered[:5]}
            ))
        elif count >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"count": count}
            ))
        
        return risks
    
    # -------------------------------------------------------------------------
    # OPERATIONAL RISK DETECTORS
    # -------------------------------------------------------------------------
    
    async def detect_overdue_tasks(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect overdue tasks"""
        risks = []
        now = datetime.now(timezone.utc).isoformat()
        
        overdue = await self.db.pms_tasks.count_documents({
            "workspace_id": workspace_id,
            "status": {"$nin": ["done", "COMPLETED", "cancelled"]},
            "deadline": {"$lt": now}
        })
        
        thresholds = rule["thresholds"]
        
        if overdue >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"overdue_count": overdue}
            ))
        elif overdue >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"overdue_count": overdue}
            ))
        elif overdue >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"overdue_count": overdue}
            ))
        
        return risks
    
    async def detect_release_delays(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect releases past their scheduled date"""
        risks = []
        now = datetime.now(timezone.utc).isoformat()
        
        delayed = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$nin": ["DELIVERED", "delivered", "cancelled"]},
            "release_date": {"$lt": now}
        })
        
        thresholds = rule["thresholds"]
        
        if delayed >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"delayed_count": delayed}
            ))
        elif delayed >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"delayed_count": delayed}
            ))
        elif delayed >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"delayed_count": delayed}
            ))
        
        return risks
    
    async def detect_pipeline_congestion(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect pipeline congestion"""
        risks = []
        
        in_pipeline = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$nin": ["DELIVERED", "delivered", "cancelled"]}
        })
        
        thresholds = rule["thresholds"]
        
        if in_pipeline >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"pipeline_count": in_pipeline}
            ))
        elif in_pipeline >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"pipeline_count": in_pipeline}
            ))
        elif in_pipeline >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"pipeline_count": in_pipeline}
            ))
        
        return risks
    
    # -------------------------------------------------------------------------
    # MARKET RISK DETECTORS
    # -------------------------------------------------------------------------
    
    async def detect_dsp_dependency(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect single DSP dependency"""
        risks = []
        
        by_dsp = await self.db.finance_revenues.aggregate([
            {"$match": {"workspace_id": workspace_id, "source_type": "dsp"}},
            {"$group": {"_id": "$source", "total": {"$sum": "$amount"}}},
            {"$sort": {"total": -1}}
        ]).to_list(10)
        
        if not by_dsp:
            return risks
        
        total = sum(r["total"] for r in by_dsp)
        top_dsp = by_dsp[0]["total"] if by_dsp else 0
        dependency = (top_dsp / total) * 100 if total > 0 else 0
        
        thresholds = rule["thresholds"]
        
        if dependency >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"dependency_pct": round(dependency, 1), "top_dsp": by_dsp[0]["_id"] if by_dsp else None}
            ))
        elif dependency >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"dependency_pct": round(dependency, 1)}
            ))
        elif dependency >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"dependency_pct": round(dependency, 1)}
            ))
        
        return risks
    
    async def detect_low_dsp_coverage(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect low DSP distribution coverage"""
        risks = []
        
        total_releases = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "status": {"$in": ["DELIVERED", "delivered"]}
        })
        
        if total_releases == 0:
            return risks
        
        distributed = await self.db.dsp_releases.count_documents({
            "workspace_id": workspace_id
        })
        
        coverage = (distributed / total_releases) * 100
        
        thresholds = rule["thresholds"]
        
        if coverage <= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"coverage_pct": round(coverage, 1), "distributed": distributed, "total": total_releases}
            ))
        elif coverage <= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"coverage_pct": round(coverage, 1)}
            ))
        elif coverage <= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"coverage_pct": round(coverage, 1)}
            ))
        
        return risks
    
    # -------------------------------------------------------------------------
    # HUMAN RISK DETECTORS
    # -------------------------------------------------------------------------
    
    async def detect_key_person_risk(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect key person dependency"""
        risks = []
        
        by_assignee = await self.db.pms_tasks.aggregate([
            {"$match": {
                "workspace_id": workspace_id,
                "status": {"$nin": ["done", "COMPLETED", "cancelled"]},
                "priority": {"$in": ["high", "critical", "urgent"]},
                "assigned_to": {"$exists": True, "$ne": None}
            }},
            {"$group": {"_id": "$assigned_to", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]).to_list(10)
        
        if not by_assignee:
            return risks
        
        total = sum(a["count"] for a in by_assignee)
        top_person = by_assignee[0]["count"] if by_assignee else 0
        dependency = (top_person / total) * 100 if total > 0 else 0
        
        thresholds = rule["thresholds"]
        
        if dependency >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"dependency_pct": round(dependency, 1), "key_person": by_assignee[0]["_id"], "tasks": top_person}
            ))
        elif dependency >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"dependency_pct": round(dependency, 1)}
            ))
        elif dependency >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"dependency_pct": round(dependency, 1)}
            ))
        
        return risks
    
    async def detect_team_overload(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect team overload"""
        risks = []
        
        members = await self.db.workspace_memberships.count_documents({
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
        
        if members == 0:
            return risks
        
        month_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        active_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": workspace_id,
            "status": {"$nin": ["done", "COMPLETED", "cancelled"]},
            "created_at": {"$gte": month_ago}
        })
        
        ideal = members * 10  # 10 tasks per person per month
        utilization = (active_tasks / ideal) * 100 if ideal > 0 else 0
        
        thresholds = rule["thresholds"]
        
        if utilization >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"utilization_pct": round(utilization, 1), "tasks": active_tasks, "members": members}
            ))
        elif utilization >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"utilization_pct": round(utilization, 1)}
            ))
        elif utilization >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"utilization_pct": round(utilization, 1)}
            ))
        
        return risks
    
    async def detect_understaffed(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect understaffed team"""
        risks = []
        
        members = await self.db.workspace_memberships.count_documents({
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        })
        
        thresholds = rule["thresholds"]
        
        if members <= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"member_count": members, "minimum_recommended": thresholds["medium"]}
            ))
        elif members <= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"member_count": members}
            ))
        elif members <= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"member_count": members}
            ))
        
        return risks
    
    # -------------------------------------------------------------------------
    # COMPLIANCE RISK DETECTORS
    # -------------------------------------------------------------------------
    
    async def detect_missing_docs(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect releases with missing documentation"""
        risks = []
        
        total = await self.db.releases.count_documents({"tenant_id": workspace_id})
        if total == 0:
            return risks
        
        # Releases without proper metadata
        incomplete = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "$or": [
                {"metadata_complete": False},
                {"metadata_complete": {"$exists": False}}
            ]
        })
        
        pct = (incomplete / total) * 100
        thresholds = rule["thresholds"]
        
        if pct >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"missing_pct": round(pct, 1), "incomplete": incomplete, "total": total}
            ))
        elif pct >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"missing_pct": round(pct, 1)}
            ))
        elif pct >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"missing_pct": round(pct, 1)}
            ))
        
        return risks
    
    async def detect_unclear_rights(self, workspace_id: str, rule: Dict) -> List[Risk]:
        """Detect releases with unclear rights"""
        risks = []
        
        unclear = await self.db.releases.count_documents({
            "tenant_id": workspace_id,
            "$or": [
                {"rights_documented": False},
                {"rights_documented": {"$exists": False}}
            ]
        })
        
        thresholds = rule["thresholds"]
        
        if unclear >= thresholds["critical"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.CRITICAL,
                details={"unclear_count": unclear}
            ))
        elif unclear >= thresholds["high"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.HIGH,
                details={"unclear_count": unclear}
            ))
        elif unclear >= thresholds["medium"]:
            risks.append(self._create_risk(
                rule, RiskSeverity.MEDIUM,
                details={"unclear_count": unclear}
            ))
        
        return risks
    
    # -------------------------------------------------------------------------
    # PERSISTENCE
    # -------------------------------------------------------------------------
    
    async def save_assessment(self, assessment: RiskAssessment):
        """Save risk assessment to history"""
        doc = {
            "id": str(uuid.uuid4()),
            "workspace_id": assessment.workspace_id,
            "assessed_at": assessment.assessed_at,
            "total_risks": assessment.total_risks,
            "by_severity": assessment.by_severity,
            "by_category": assessment.by_category,
            "risk_score": assessment.risk_score,
            "trend": assessment.trend,
            "risk_codes": [r.code for r in assessment.risks]
        }
        
        await self.db.risk_assessments.insert_one(doc)
        logger.info(f"Saved risk assessment for workspace {assessment.workspace_id}")


# ============================================================================
# API ROUTES
# ============================================================================

def create_risk_routes(db):
    """Create Risk Engine API routes"""
    router = APIRouter(prefix="/api/risk", tags=["risk-engine"])
    
    from auth_enhanced import get_current_user
    
    engine = RiskEngine(db)
    
    @router.get("/assess")
    async def assess_risks(user: dict = Depends(get_current_user)):
        """
        Run comprehensive risk assessment.
        Returns all detected risks with severity and recommendations.
        """
        workspace_id = user.get("tenant_id")
        if not workspace_id or workspace_id == "pending":
            raise HTTPException(status_code=400, detail="No workspace assigned")
        
        assessment = await engine.assess_risks(workspace_id)
        
        # Save to history
        await engine.save_assessment(assessment)
        
        return {
            "workspace_id": assessment.workspace_id,
            "assessed_at": assessment.assessed_at,
            "risk_score": assessment.risk_score,
            "trend": assessment.trend,
            "summary": {
                "total": assessment.total_risks,
                "by_severity": assessment.by_severity,
                "by_category": assessment.by_category
            },
            "risks": [r.model_dump() for r in assessment.risks]
        }
    
    @router.get("/summary")
    async def risk_summary(user: dict = Depends(get_current_user)):
        """Get risk summary without full details"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        assessment = await engine.assess_risks(workspace_id)
        
        return {
            "risk_score": assessment.risk_score,
            "trend": assessment.trend,
            "total_risks": assessment.total_risks,
            "critical": assessment.by_severity.get("critical", 0),
            "high": assessment.by_severity.get("high", 0),
            "by_category": assessment.by_category
        }
    
    @router.get("/critical")
    async def critical_risks(user: dict = Depends(get_current_user)):
        """Get only critical and high severity risks"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        assessment = await engine.assess_risks(workspace_id)
        
        critical_risks = [
            r for r in assessment.risks
            if r.severity in [RiskSeverity.CRITICAL, RiskSeverity.HIGH]
        ]
        
        return {
            "count": len(critical_risks),
            "risks": [r.model_dump() for r in critical_risks]
        }
    
    @router.get("/category/{category}")
    async def risks_by_category(
        category: str,
        user: dict = Depends(get_current_user)
    ):
        """Get risks filtered by category"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        try:
            cat = RiskCategory(category)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
        
        assessment = await engine.assess_risks(workspace_id)
        
        filtered = [r for r in assessment.risks if r.category == cat]
        
        return {
            "category": category,
            "count": len(filtered),
            "risks": [r.model_dump() for r in filtered]
        }
    
    @router.get("/rules")
    async def list_risk_rules():
        """List all risk detection rules"""
        return {
            "rules": [
                {
                    "code": r["code"],
                    "title": r["title"],
                    "category": r["category"],
                    "description": r["description"],
                    "thresholds": r["thresholds"]
                }
                for r in RISK_RULES
            ],
            "categories": list(set(r["category"] for r in RISK_RULES))
        }
    
    @router.get("/history")
    async def risk_history(
        days: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get historical risk assessments"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        
        history = await db.risk_assessments.find(
            {"workspace_id": workspace_id, "assessed_at": {"$gte": cutoff}},
            {"_id": 0}
        ).sort("assessed_at", 1).to_list(100)
        
        return {"history": history, "count": len(history), "days": days}
    
    return router, engine
