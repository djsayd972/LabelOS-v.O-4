# LabelOS Enterprise - Rate Limiting System
# Phase: Enterprise Hardening
#
# DESIGN PRINCIPLES:
# - Tiered limits by subscription plan
# - API Key based (not IP based)
# - Standard headers (X-RateLimit-*)
# - Usage tracking for billing
# - Graceful degradation

from fastapi import Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Optional, Dict, Callable
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import asyncio
import logging
import time
import hashlib

logger = logging.getLogger("labelos.ratelimit")


# ============== RATE LIMIT TIERS ==============

class RateLimitTier:
    """Rate limit configuration by subscription tier"""
    
    TIERS = {
        # Public/Anonymous - very restricted
        "anonymous": {
            "requests_per_minute": 10,
            "requests_per_hour": 60,
            "requests_per_day": 200,
            "burst_limit": 5,
            "ai_requests_per_day": 0,
        },
        # Free tier - basic access
        "free": {
            "requests_per_minute": 30,
            "requests_per_hour": 300,
            "requests_per_day": 1000,
            "burst_limit": 10,
            "ai_requests_per_day": 10,
        },
        # Pro tier - standard business
        "pro": {
            "requests_per_minute": 100,
            "requests_per_hour": 2000,
            "requests_per_day": 10000,
            "burst_limit": 30,
            "ai_requests_per_day": 100,
        },
        # Business tier - advanced
        "business": {
            "requests_per_minute": 300,
            "requests_per_hour": 10000,
            "requests_per_day": 50000,
            "burst_limit": 50,
            "ai_requests_per_day": 500,
        },
        # Enterprise tier - unlimited (soft limits)
        "enterprise": {
            "requests_per_minute": 1000,
            "requests_per_hour": 50000,
            "requests_per_day": 200000,
            "burst_limit": 100,
            "ai_requests_per_day": 2000,
        },
        # Internal/System - no limits
        "internal": {
            "requests_per_minute": 999999,
            "requests_per_hour": 999999,
            "requests_per_day": 999999,
            "burst_limit": 999999,
            "ai_requests_per_day": 999999,
        }
    }
    
    @classmethod
    def get_tier(cls, tier_name: str) -> Dict:
        return cls.TIERS.get(tier_name, cls.TIERS["anonymous"])


# ============== TOKEN BUCKET ALGORITHM ==============

class TokenBucket:
    """
    Token bucket rate limiter.
    Allows bursts while maintaining average rate.
    """
    
    def __init__(self, rate: float, capacity: int):
        self.rate = rate  # tokens per second
        self.capacity = capacity
        self.tokens = capacity
        self.last_update = time.time()
        self._lock = asyncio.Lock()
    
    async def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens. Returns True if allowed.
        """
        async with self._lock:
            now = time.time()
            elapsed = now - self.last_update
            self.last_update = now
            
            # Add tokens based on elapsed time
            self.tokens = min(
                self.capacity,
                self.tokens + elapsed * self.rate
            )
            
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False
    
    @property
    def available(self) -> int:
        """Current available tokens"""
        now = time.time()
        elapsed = now - self.last_update
        return min(self.capacity, int(self.tokens + elapsed * self.rate))


# ============== RATE LIMITER ENGINE ==============

class RateLimiterEngine:
    """
    Central rate limiting engine.
    Tracks usage per API key/user.
    """
    
    def __init__(self, db):
        self.db = db
        self._buckets: Dict[str, Dict[str, TokenBucket]] = defaultdict(dict)
        self._usage_cache: Dict[str, Dict] = {}
        self._cleanup_task = None
    
    def _get_identifier(self, request: Request, user: Optional[Dict] = None) -> str:
        """Get unique identifier for rate limiting"""
        if user:
            # Authenticated: use user_id + workspace
            return f"user:{user.get('sub')}:{user.get('tenant_id', 'global')}"
        
        # Check for API key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"apikey:{hashlib.sha256(api_key.encode()).hexdigest()[:16]}"
        
        # Fallback to IP (least preferred)
        forwarded = request.headers.get("X-Forwarded-For")
        ip = forwarded.split(",")[0].strip() if forwarded else request.client.host
        return f"ip:{ip}"
    
    def _get_tier(self, request: Request, user: Optional[Dict] = None) -> str:
        """Determine rate limit tier"""
        # Internal endpoints bypass
        if request.url.path.startswith("/api/internal/"):
            return "internal"
        
        # Authenticated user - check subscription
        if user:
            # Could fetch from DB, for now use role-based
            role = user.get("role", "")
            if role in ["super_admin", "admin"]:
                return "enterprise"
            elif role in ["manager", "label-admin"]:
                return "business"
            else:
                return "pro"
        
        # API key - check key tier (would fetch from DB)
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return "pro"  # Default for API keys
        
        # Anonymous
        return "anonymous"
    
    def _get_bucket(self, identifier: str, tier: str, bucket_type: str) -> TokenBucket:
        """Get or create token bucket"""
        if bucket_type not in self._buckets[identifier]:
            tier_config = RateLimitTier.get_tier(tier)
            
            if bucket_type == "minute":
                rate = tier_config["requests_per_minute"] / 60
                capacity = tier_config["burst_limit"]
            elif bucket_type == "hour":
                rate = tier_config["requests_per_hour"] / 3600
                capacity = tier_config["requests_per_minute"]
            elif bucket_type == "day":
                rate = tier_config["requests_per_day"] / 86400
                capacity = tier_config["requests_per_hour"] // 10
            else:
                rate = 10
                capacity = 10
            
            self._buckets[identifier][bucket_type] = TokenBucket(rate, capacity)
        
        return self._buckets[identifier][bucket_type]
    
    async def check_rate_limit(
        self, 
        request: Request, 
        user: Optional[Dict] = None
    ) -> Dict:
        """
        Check if request is within rate limits.
        Returns dict with limit info.
        """
        identifier = self._get_identifier(request, user)
        tier = self._get_tier(request, user)
        tier_config = RateLimitTier.get_tier(tier)
        
        # Check minute bucket (primary)
        minute_bucket = self._get_bucket(identifier, tier, "minute")
        
        result = {
            "allowed": True,
            "tier": tier,
            "identifier": identifier,
            "limit": tier_config["requests_per_minute"],
            "remaining": minute_bucket.available,
            "reset": int(time.time()) + 60,
            "retry_after": None
        }
        
        if not await minute_bucket.consume():
            result["allowed"] = False
            result["remaining"] = 0
            result["retry_after"] = 60 - (int(time.time()) % 60)
            
            # Log rate limit hit
            logger.warning(f"Rate limit exceeded: {identifier} (tier: {tier})")
            
            # Track for analytics
            await self._track_rate_limit_hit(identifier, tier, request.url.path)
        
        return result
    
    async def _track_rate_limit_hit(self, identifier: str, tier: str, path: str):
        """Track rate limit hits for analytics"""
        try:
            await self.db.rate_limit_events.insert_one({
                "identifier": identifier,
                "tier": tier,
                "path": path,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "type": "limit_exceeded"
            })
        except Exception as e:
            logger.error(f"Failed to track rate limit: {e}")
    
    async def get_usage(self, identifier: str) -> Dict:
        """Get current usage stats for identifier"""
        # Get from buckets
        buckets = self._buckets.get(identifier, {})
        
        return {
            "identifier": identifier,
            "minute": {
                "remaining": buckets.get("minute", TokenBucket(10, 10)).available,
            },
            "hour": {
                "remaining": buckets.get("hour", TokenBucket(100, 100)).available,
            },
            "day": {
                "remaining": buckets.get("day", TokenBucket(1000, 1000)).available,
            }
        }
    
    def add_rate_limit_headers(self, response, limit_info: Dict):
        """Add standard rate limit headers to response"""
        response.headers["X-RateLimit-Limit"] = str(limit_info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(max(0, limit_info["remaining"]))
        response.headers["X-RateLimit-Reset"] = str(limit_info["reset"])
        response.headers["X-RateLimit-Tier"] = limit_info["tier"]
        
        if limit_info.get("retry_after"):
            response.headers["Retry-After"] = str(limit_info["retry_after"])
        
        return response
    
    async def cleanup_old_buckets(self):
        """Periodic cleanup of stale buckets"""
        while True:
            await asyncio.sleep(3600)  # Every hour
            cutoff = time.time() - 7200  # 2 hours old
            
            to_remove = []
            for identifier, buckets in self._buckets.items():
                all_stale = all(
                    b.last_update < cutoff for b in buckets.values()
                )
                if all_stale:
                    to_remove.append(identifier)
            
            for identifier in to_remove:
                del self._buckets[identifier]
            
            if to_remove:
                logger.info(f"Cleaned up {len(to_remove)} stale rate limit buckets")


# ============== MIDDLEWARE ==============

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware that applies rate limiting to all requests.
    """
    
    # Paths exempt from rate limiting
    EXEMPT_PATHS = {
        "/api/health",
        "/docs",
        "/openapi.json",
        "/redoc",
    }
    
    def __init__(self, app, rate_limiter: RateLimiterEngine, get_user_func: Callable):
        super().__init__(app)
        self.rate_limiter = rate_limiter
        self.get_user_func = get_user_func
    
    async def dispatch(self, request: Request, call_next):
        # Skip exempt paths
        if request.url.path in self.EXEMPT_PATHS:
            return await call_next(request)
        
        # Skip non-API paths
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        
        # Get user if authenticated
        user = None
        try:
            user = await self.get_user_func(request)
        except:
            pass
        
        # Check rate limit
        limit_info = await self.rate_limiter.check_rate_limit(request, user)
        
        if not limit_info["allowed"]:
            response = JSONResponse(
                status_code=429,
                content={
                    "error": "rate_limit_exceeded",
                    "message": "Too many requests. Please slow down.",
                    "tier": limit_info["tier"],
                    "retry_after": limit_info["retry_after"]
                }
            )
            return self.rate_limiter.add_rate_limit_headers(response, limit_info)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers to response
        self.rate_limiter.add_rate_limit_headers(response, limit_info)
        
        return response


# ============== DEPENDENCY FOR ROUTES ==============

def create_rate_limit_dependency(rate_limiter: RateLimiterEngine):
    """Create a dependency for per-route rate limiting"""
    
    async def check_rate_limit(request: Request):
        limit_info = await rate_limiter.check_rate_limit(request)
        if not limit_info["allowed"]:
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "rate_limit_exceeded",
                    "retry_after": limit_info["retry_after"]
                },
                headers={
                    "Retry-After": str(limit_info["retry_after"]),
                    "X-RateLimit-Remaining": "0"
                }
            )
        return limit_info
    
    return check_rate_limit


# ============== FACTORY ==============

def create_rate_limiter(db) -> RateLimiterEngine:
    """Create and configure rate limiter"""
    engine = RateLimiterEngine(db)
    logger.info("Rate limiter initialized")
    return engine
