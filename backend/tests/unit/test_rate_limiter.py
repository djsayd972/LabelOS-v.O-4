# LabelOS Unit Tests - Rate Limiter
# Tests for rate limiting functionality

import pytest
import asyncio
import time

import sys
sys.path.insert(0, '/app/backend')

from core.rate_limiter import (
    TokenBucket,
    RateLimitTier,
    RateLimiterEngine
)


class TestTokenBucket:
    """Test token bucket algorithm"""
    
    @pytest.mark.asyncio
    async def test_initial_capacity(self):
        """Bucket should start at full capacity"""
        bucket = TokenBucket(rate=10, capacity=100)
        assert bucket.available == 100
    
    @pytest.mark.asyncio
    async def test_consume_tokens(self):
        """Should consume tokens correctly"""
        bucket = TokenBucket(rate=10, capacity=100)
        result = await bucket.consume(10)
        assert result == True
        assert bucket.available == 90
    
    @pytest.mark.asyncio
    async def test_consume_all_tokens(self):
        """Should allow consuming all tokens"""
        bucket = TokenBucket(rate=10, capacity=100)
        result = await bucket.consume(100)
        assert result == True
        assert bucket.available == 0
    
    @pytest.mark.asyncio
    async def test_consume_exceeds_capacity(self):
        """Should reject when exceeding available tokens"""
        bucket = TokenBucket(rate=10, capacity=100)
        await bucket.consume(90)
        result = await bucket.consume(20)  # Only 10 left
        assert result == False
    
    @pytest.mark.asyncio
    async def test_token_refill(self):
        """Tokens should refill over time"""
        bucket = TokenBucket(rate=100, capacity=100)  # 100 tokens/sec
        await bucket.consume(100)
        assert bucket.available == 0
        
        # Wait for refill
        await asyncio.sleep(0.1)  # Should add ~10 tokens
        assert bucket.available >= 9  # Allow some variance
    
    @pytest.mark.asyncio
    async def test_capacity_cap(self):
        """Tokens should not exceed capacity"""
        bucket = TokenBucket(rate=1000, capacity=100)
        await asyncio.sleep(0.2)  # Would add 200 tokens
        assert bucket.available <= 100
    
    @pytest.mark.asyncio
    async def test_concurrent_access(self):
        """Should handle concurrent access safely"""
        bucket = TokenBucket(rate=10, capacity=100)
        
        async def consume_one():
            return await bucket.consume(1)
        
        # Run 50 concurrent consumes
        results = await asyncio.gather(*[consume_one() for _ in range(50)])
        
        # All should succeed
        assert all(results)
        assert bucket.available == 50


class TestRateLimitTier:
    """Test rate limit tier configuration"""
    
    def test_get_anonymous_tier(self):
        """Should return anonymous tier limits"""
        tier = RateLimitTier.get_tier("anonymous")
        assert tier["requests_per_minute"] == 10
        assert tier["requests_per_hour"] == 60
        assert tier["ai_requests_per_day"] == 0
    
    def test_get_free_tier(self):
        """Should return free tier limits"""
        tier = RateLimitTier.get_tier("free")
        assert tier["requests_per_minute"] == 30
        assert tier["ai_requests_per_day"] == 10
    
    def test_get_pro_tier(self):
        """Should return pro tier limits"""
        tier = RateLimitTier.get_tier("pro")
        assert tier["requests_per_minute"] == 100
        assert tier["ai_requests_per_day"] == 100
    
    def test_get_business_tier(self):
        """Should return business tier limits"""
        tier = RateLimitTier.get_tier("business")
        assert tier["requests_per_minute"] == 300
        assert tier["ai_requests_per_day"] == 500
    
    def test_get_enterprise_tier(self):
        """Should return enterprise tier limits"""
        tier = RateLimitTier.get_tier("enterprise")
        assert tier["requests_per_minute"] == 1000
        assert tier["ai_requests_per_day"] == 2000
    
    def test_get_internal_tier(self):
        """Internal tier should have very high limits"""
        tier = RateLimitTier.get_tier("internal")
        assert tier["requests_per_minute"] == 999999
    
    def test_get_unknown_tier(self):
        """Unknown tier should default to anonymous"""
        tier = RateLimitTier.get_tier("unknown_tier")
        assert tier == RateLimitTier.get_tier("anonymous")
    
    def test_tier_hierarchy(self):
        """Higher tiers should have higher limits"""
        tiers = ["anonymous", "free", "pro", "business", "enterprise"]
        prev_limit = 0
        
        for tier_name in tiers:
            tier = RateLimitTier.get_tier(tier_name)
            assert tier["requests_per_minute"] > prev_limit
            prev_limit = tier["requests_per_minute"]
    
    def test_all_tiers_have_required_fields(self):
        """All tiers should have required configuration"""
        required_fields = [
            "requests_per_minute",
            "requests_per_hour",
            "requests_per_day",
            "burst_limit",
            "ai_requests_per_day"
        ]
        
        for tier_name in RateLimitTier.TIERS:
            tier = RateLimitTier.get_tier(tier_name)
            for field in required_fields:
                assert field in tier, f"Missing {field} in {tier_name}"


class TestRateLimiterEngine:
    """Test rate limiter engine"""
    
    @pytest.fixture
    def engine(self, mock_db):
        """Create rate limiter engine"""
        return RateLimiterEngine(mock_db)
    
    def test_identifier_from_user(self, engine):
        """Should generate identifier from user"""
        from unittest.mock import MagicMock
        request = MagicMock()
        user = {"sub": "user-123", "tenant_id": "ws-456"}
        
        identifier = engine._get_identifier(request, user)
        assert identifier == "user:user-123:ws-456"
    
    def test_identifier_from_api_key(self, engine):
        """Should generate identifier from API key"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.headers = {"X-API-Key": "test-api-key-12345"}
        
        identifier = engine._get_identifier(request, None)
        assert identifier.startswith("apikey:")
    
    def test_identifier_from_ip(self, engine):
        """Should fallback to IP identifier"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.headers = {}
        request.client.host = "192.168.1.1"
        
        identifier = engine._get_identifier(request, None)
        assert identifier == "ip:192.168.1.1"
    
    def test_identifier_from_forwarded_ip(self, engine):
        """Should use X-Forwarded-For header"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.headers = {"X-Forwarded-For": "10.0.0.1, 192.168.1.1"}
        request.client.host = "127.0.0.1"
        
        identifier = engine._get_identifier(request, None)
        assert identifier == "ip:10.0.0.1"
    
    def test_tier_from_admin_user(self, engine):
        """Admin should get enterprise tier"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.url.path = "/api/test"
        user = {"role": "admin"}
        
        tier = engine._get_tier(request, user)
        assert tier == "enterprise"
    
    def test_tier_from_manager_user(self, engine):
        """Manager should get business tier"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.url.path = "/api/test"
        user = {"role": "label-admin"}
        
        tier = engine._get_tier(request, user)
        assert tier == "business"
    
    def test_tier_internal_path(self, engine):
        """Internal paths should get internal tier"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.url.path = "/api/internal/status"
        
        tier = engine._get_tier(request, None)
        assert tier == "internal"
    
    def test_tier_anonymous(self, engine):
        """No user/key should get anonymous tier"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.url.path = "/api/public"
        request.headers = {}
        
        tier = engine._get_tier(request, None)
        assert tier == "anonymous"
    
    @pytest.mark.asyncio
    async def test_check_rate_limit_allowed(self, engine):
        """Should allow request within limits"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.url.path = "/api/test"
        request.headers = {}
        request.client.host = "192.168.1.1"
        
        result = await engine.check_rate_limit(request, {"role": "admin"})
        
        assert result["allowed"] == True
        assert result["tier"] == "enterprise"
        assert result["remaining"] > 0
    
    @pytest.mark.asyncio
    async def test_check_rate_limit_headers(self, engine):
        """Should include standard headers info"""
        from unittest.mock import MagicMock
        request = MagicMock()
        request.url.path = "/api/test"
        request.headers = {}
        request.client.host = "192.168.1.1"
        
        result = await engine.check_rate_limit(request, {"role": "admin"})
        
        assert "limit" in result
        assert "remaining" in result
        assert "reset" in result
        assert "tier" in result
    
    def test_add_rate_limit_headers(self, engine):
        """Should add headers to response"""
        from unittest.mock import MagicMock
        response = MagicMock()
        response.headers = {}
        
        limit_info = {
            "limit": 100,
            "remaining": 50,
            "reset": 1234567890,
            "tier": "pro"
        }
        
        engine.add_rate_limit_headers(response, limit_info)
        
        assert response.headers["X-RateLimit-Limit"] == "100"
        assert response.headers["X-RateLimit-Remaining"] == "50"
        assert response.headers["X-RateLimit-Reset"] == "1234567890"
        assert response.headers["X-RateLimit-Tier"] == "pro"
    
    def test_add_retry_after_header(self, engine):
        """Should add Retry-After when rate limited"""
        from unittest.mock import MagicMock
        response = MagicMock()
        response.headers = {}
        
        limit_info = {
            "limit": 100,
            "remaining": 0,
            "reset": 1234567890,
            "tier": "free",
            "retry_after": 30
        }
        
        engine.add_rate_limit_headers(response, limit_info)
        
        assert response.headers["Retry-After"] == "30"
