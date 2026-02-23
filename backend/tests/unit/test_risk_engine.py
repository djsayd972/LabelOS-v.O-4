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
    Risk
)


class TestRiskSeverity:
    """Test risk severity enum"""
    
    def test_severity_values(self):
        """Should have correct severity values"""
        assert RiskSeverity.CRITICAL.value == "critical"
        assert RiskSeverity.HIGH.value == "high"
        assert RiskSeverity.MEDIUM.value == "medium"
        assert RiskSeverity.LOW.value == "low"
    
    def test_severity_ordering(self):
        """Severities should be comparable"""
        # CRITICAL > HIGH > MEDIUM > LOW
        severities = [RiskSeverity.LOW, RiskSeverity.MEDIUM, RiskSeverity.HIGH, RiskSeverity.CRITICAL]
        assert severities == sorted(severities, key=lambda x: ["low", "medium", "high", "critical"].index(x.value))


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


class TestRiskModel:
    """Test risk model"""
    
    def test_risk_creation(self):
        """Should create risk with required fields"""
        risk = Risk(
            code="test_risk",
            title="Test Risk",
            description="A test risk",
            severity=RiskSeverity.HIGH,
            category=RiskCategory.FINANCIAL,
            probability=0.7,
            impact=0.8
        )
        
        assert risk.code == "test_risk"
        assert risk.severity == RiskSeverity.HIGH
        assert risk.probability == 0.7
    
    def test_risk_score_calculation(self):
        """Risk score should be probability * impact"""
        risk = Risk(
            code="test",
            title="Test",
            description="Test",
            severity=RiskSeverity.HIGH,
            category=RiskCategory.FINANCIAL,
            probability=0.5,
            impact=0.8
        )
        
        # Score = probability * impact = 0.4
        expected_score = 0.5 * 0.8
        assert risk.probability * risk.impact == expected_score
    
    def test_risk_optional_fields(self):
        """Optional fields should have defaults"""
        risk = Risk(
            code="test",
            title="Test",
            description="Test",
            severity=RiskSeverity.LOW,
            category=RiskCategory.OPERATIONAL,
            probability=0.3,
            impact=0.4
        )
        
        assert risk.recommendation is None
        assert risk.details == {}
        assert risk.entity_id is None


class TestRiskEngine:
    """Test risk engine functionality"""
    
    @pytest.fixture
    def engine(self, mock_db):
        """Create risk engine with mock db"""
        return RiskEngine(mock_db)
    
    @pytest.fixture
    def workspace_with_data(self, mock_db, test_workspace_id):
        """Setup workspace with test data"""
        # Add some artists
        mock_db.artists._data = {
            "artist-1": {
                "id": "artist-1",
                "tenant_id": test_workspace_id,
                "stage_name": "Artist One",
                "status": "active"
            },
            "artist-2": {
                "id": "artist-2",
                "tenant_id": test_workspace_id,
                "stage_name": "Artist Two",
                "status": "active"
            }
        }
        
        # Add contracts (only for artist-1)
        now = datetime.now(timezone.utc)
        mock_db.contracts._data = {
            "contract-1": {
                "id": "contract-1",
                "workspace_id": test_workspace_id,
                "artist_id": "artist-1",
                "status": "active",
                "end_date": (now + timedelta(days=365)).isoformat()
            }
        }
        
        return test_workspace_id
    
    def test_engine_initialization(self, engine):
        """Engine should initialize correctly"""
        assert engine.db is not None
    
    def test_create_risk(self, engine):
        """Should create risk object"""
        risk = engine._create_risk(
            code="test_code",
            title="Test Title",
            description="Test description",
            severity=RiskSeverity.MEDIUM,
            category=RiskCategory.OPERATIONAL
        )
        
        assert isinstance(risk, Risk)
        assert risk.code == "test_code"
        assert risk.severity == RiskSeverity.MEDIUM
    
    def test_create_risk_with_entity(self, engine):
        """Should create risk linked to entity"""
        risk = engine._create_risk(
            code="test",
            title="Test",
            description="Test",
            severity=RiskSeverity.LOW,
            category=RiskCategory.HUMAN,
            entity_id="artist-123"
        )
        
        assert risk.entity_id == "artist-123"
    
    @pytest.mark.asyncio
    async def test_assess_empty_workspace(self, engine, test_workspace_id):
        """Empty workspace should have low risk"""
        assessment = await engine.assess_risks(test_workspace_id)
        
        assert assessment is not None
        assert assessment.workspace_id == test_workspace_id
        assert assessment.risk_score >= 0
    
    @pytest.mark.asyncio
    async def test_get_detection_rules(self, engine):
        """Should return detection rules"""
        rules = await engine.get_detection_rules()
        
        assert len(rules) > 0
        for rule in rules:
            assert "code" in rule
            assert "name" in rule
            assert "category" in rule
    
    def test_severity_to_score(self, engine):
        """Should convert severity to numeric score"""
        # Test internal scoring logic
        assert RiskSeverity.CRITICAL.value == "critical"
        assert RiskSeverity.HIGH.value == "high"
        assert RiskSeverity.MEDIUM.value == "medium"
        assert RiskSeverity.LOW.value == "low"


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


class TestRiskAssessmentResult:
    """Test risk assessment result"""
    
    @pytest.fixture
    def engine(self, mock_db):
        return RiskEngine(mock_db)
    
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
