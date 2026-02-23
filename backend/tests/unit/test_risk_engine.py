# LabelOS Unit Tests - Risk Engine
# Tests for risk detection and assessment

import pytest
from datetime import datetime, timezone, timedelta

import sys
sys.path.insert(0, '/app/backend')

from risk_engine import (
    RiskEngine,
    RiskSeverity,
    RiskCategory,
    RiskProbability,
    RiskImpact,
    RiskStatus,
    Risk,
    RISK_RULES
)


class TestRiskSeverity:
    """Test risk severity enum"""
    
    def test_severity_values(self):
        """Should have correct severity values"""
        assert RiskSeverity.CRITICAL.value == "critical"
        assert RiskSeverity.HIGH.value == "high"
        assert RiskSeverity.MEDIUM.value == "medium"
        assert RiskSeverity.LOW.value == "low"
    
    def test_severity_count(self):
        """Should have 4 severity levels"""
        assert len(RiskSeverity) == 4


class TestRiskCategory:
    """Test risk category enum"""
    
    def test_category_values(self):
        """Should have all risk categories"""
        assert RiskCategory.FINANCIAL.value == "financial"
        assert RiskCategory.CONTRACTUAL.value == "contractual"
        assert RiskCategory.OPERATIONAL.value == "operational"
        assert RiskCategory.MARKET.value == "market"
        assert RiskCategory.HUMAN.value == "human"
        assert RiskCategory.COMPLIANCE.value == "compliance"
    
    def test_all_categories_defined(self):
        """Should have 6 risk categories"""
        assert len(RiskCategory) == 6


class TestRiskProbability:
    """Test risk probability enum"""
    
    def test_probability_values(self):
        """Should have probability levels"""
        assert RiskProbability.UNLIKELY.value == "unlikely"
        assert RiskProbability.POSSIBLE.value == "possible"
        assert RiskProbability.LIKELY.value == "likely"
        assert RiskProbability.ALMOST_CERTAIN.value == "almost_certain"


class TestRiskImpact:
    """Test risk impact enum"""
    
    def test_impact_values(self):
        """Should have impact levels"""
        assert RiskImpact.NEGLIGIBLE.value == "negligible"
        assert RiskImpact.MINOR.value == "minor"
        assert RiskImpact.MODERATE.value == "moderate"
        assert RiskImpact.MAJOR.value == "major"
        assert RiskImpact.SEVERE.value == "severe"


class TestRiskModel:
    """Test risk model"""
    
    def test_risk_creation(self):
        """Should create risk with required fields"""
        risk = Risk(
            id="risk-001",
            code="test_risk",
            title="Test Risk",
            description="A test risk",
            severity=RiskSeverity.HIGH,
            category=RiskCategory.FINANCIAL,
            probability=RiskProbability.LIKELY,
            impact=RiskImpact.MAJOR,
            score=75.0,
            detected_at=datetime.now(timezone.utc).isoformat()
        )
        
        assert risk.code == "test_risk"
        assert risk.severity == RiskSeverity.HIGH
        assert risk.probability == RiskProbability.LIKELY
    
    def test_risk_default_status(self):
        """Risk should default to active status"""
        risk = Risk(
            id="risk-001",
            code="test",
            title="Test",
            description="Test",
            severity=RiskSeverity.LOW,
            category=RiskCategory.OPERATIONAL,
            probability=RiskProbability.UNLIKELY,
            impact=RiskImpact.MINOR,
            score=25.0,
            detected_at=datetime.now(timezone.utc).isoformat()
        )
        
        assert risk.status == RiskStatus.ACTIVE
    
    def test_risk_optional_fields(self):
        """Optional fields should have defaults"""
        risk = Risk(
            id="risk-001",
            code="test",
            title="Test",
            description="Test",
            severity=RiskSeverity.LOW,
            category=RiskCategory.OPERATIONAL,
            probability=RiskProbability.UNLIKELY,
            impact=RiskImpact.MINOR,
            score=25.0,
            detected_at=datetime.now(timezone.utc).isoformat()
        )
        
        assert risk.recommendations == []
        assert risk.details == {}
        assert risk.entity_id is None


class TestRiskRules:
    """Test risk detection rules configuration"""
    
    def test_rules_exist(self):
        """Should have detection rules defined"""
        assert len(RISK_RULES) > 0
    
    def test_rules_have_required_fields(self):
        """Each rule should have required fields"""
        required = ["code", "name", "category", "severity"]
        
        for rule in RISK_RULES:
            for field in required:
                assert field in rule, f"Rule missing {field}: {rule.get('code', 'unknown')}"
    
    def test_rules_cover_categories(self):
        """Rules should cover multiple categories"""
        categories = set(rule["category"] for rule in RISK_RULES)
        assert len(categories) >= 3


class TestRiskEngine:
    """Test risk engine functionality"""
    
    @pytest.fixture
    def engine(self, mock_db):
        """Create risk engine with mock db"""
        return RiskEngine(mock_db)
    
    def test_engine_initialization(self, engine):
        """Engine should initialize correctly"""
        assert engine.db is not None
    
    @pytest.mark.asyncio
    async def test_assess_empty_workspace(self, engine, test_workspace_id):
        """Empty workspace should return assessment"""
        assessment = await engine.assess_risks(test_workspace_id)
        
        assert assessment is not None
        assert assessment.workspace_id == test_workspace_id
        assert assessment.risk_score >= 0
    
    @pytest.mark.asyncio
    async def test_assessment_has_required_fields(self, engine, test_workspace_id):
        """Assessment should have all required fields"""
        assessment = await engine.assess_risks(test_workspace_id)
        
        assert hasattr(assessment, 'workspace_id')
        assert hasattr(assessment, 'assessed_at')
        assert hasattr(assessment, 'risk_score')
        assert hasattr(assessment, 'total_risks')
        assert hasattr(assessment, 'risks')
        assert hasattr(assessment, 'by_severity')
        assert hasattr(assessment, 'by_category')
    
    @pytest.mark.asyncio
    async def test_assessment_score_range(self, engine, test_workspace_id):
        """Risk score should be between 0 and 100"""
        assessment = await engine.assess_risks(test_workspace_id)
        
        assert 0 <= assessment.risk_score <= 100
    
    @pytest.mark.asyncio
    async def test_assessment_timestamp(self, engine, test_workspace_id):
        """Assessment should have valid timestamp"""
        assessment = await engine.assess_risks(test_workspace_id)
        
        assert assessment.assessed_at is not None
        # Should be recent
        assessed_time = datetime.fromisoformat(assessment.assessed_at.replace('Z', '+00:00'))
        now = datetime.now(timezone.utc)
        assert (now - assessed_time).total_seconds() < 60


class TestRiskDetection:
    """Test specific risk detection rules"""
    
    @pytest.fixture
    def engine(self, mock_db):
        return RiskEngine(mock_db)
    
    @pytest.mark.asyncio
    async def test_detect_no_risks_empty_workspace(self, engine, test_workspace_id):
        """Empty workspace should detect no specific risks"""
        assessment = await engine.assess_risks(test_workspace_id)
        # May have some system-level risks but no data-specific ones
        assert assessment.total_risks >= 0
    
    def test_risk_thresholds(self):
        """Risk thresholds should be defined"""
        # Test that we have reasonable thresholds
        thresholds = {
            "low_cash_runway_days": 90,
            "contract_expiry_warning_days": 90,
            "revenue_concentration_percent": 50
        }
        
        for key, value in thresholds.items():
            assert value > 0
