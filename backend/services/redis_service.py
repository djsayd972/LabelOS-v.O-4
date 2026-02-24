# LabelOS Enterprise - Redis Service
# Upstash Serverless Redis Integration
# Rate limiting, caching, distributed locking

import os
import time
import json
import uuid
import hashlib
import logging
from typing import Any, Optional, Dict, Tuple
from datetime import datetime, timezone
from enum import Enum

# Try Upstash Redis first, fallback to regular redis
try:
    from upstash_redis import Redis
    REDIS_TYPE = "upstash"
except ImportError:
    try:
        import redis
        REDIS_TYPE = "standard"
    except ImportError:
        REDIS_TYPE = None

logger = logging.getLogger(__name__)

# Configuration
UPSTASH_REDIS_REST_URL = os.environ.get("UPSTASH_REDIS_REST_URL")
UPSTASH_REDIS_REST_TOKEN = os.environ.get("UPSTASH_REDIS_REST_TOKEN")

# Rate limit configurations
class RateLimitTier(str, Enum):
    IP = "ip"              # Per IP address
    USER = "user"          # Per authenticated user
    ENDPOINT = "endpoint"  # Per endpoint
    AI = "ai"              # Special AI endpoints


# Default rate limits per tier
RATE_LIMITS = {
    RateLimitTier.IP: {"requests": 100, "window": 60},       # 100/min per IP
    RateLimitTier.USER: {"requests": 300, "window": 60},     # 300/min per user
    RateLimitTier.ENDPOINT: {"requests": 30, "window": 60},  # 30/min per endpoint
    RateLimitTier.AI: {"requests": 20, "window": 60},        # 20/min for AI
}

# Cache TTL configurations
class CacheTTL(str, Enum):
    REALTIME = "realtime"          # 10 seconds
    NEAR_REALTIME = "near_realtime"  # 3 minutes
    HOURLY = "hourly"              # 30 minutes
    DAILY = "daily"                # 12 hours

TTL_VALUES = {
    CacheTTL.REALTIME: 10,
    CacheTTL.NEAR_REALTIME: 180,
    CacheTTL.HOURLY: 1800,
    CacheTTL.DAILY: 43200,
}


class RedisService:
    """Enterprise Redis Service for LabelOS"""
    
    _instance = None
    _client = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._client is None:
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Redis client based on available configuration"""
        if REDIS_TYPE == "upstash" and UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN:
            try:
                self._client = Redis(
                    url=UPSTASH_REDIS_REST_URL,
                    token=UPSTASH_REDIS_REST_TOKEN
                )
                logger.info("Redis client initialized (Upstash)")
            except Exception as e:
                logger.error(f"Failed to initialize Upstash Redis: {e}")
                self._client = None
        else:
            logger.warning("Redis not configured - using in-memory fallback")
            self._client = InMemoryCache()
    
    @property
    def client(self):
        return self._client
    
    def is_available(self) -> bool:
        """Check if Redis is available"""
        try:
            if isinstance(self._client, InMemoryCache):
                return True
            self._client.ping()
            return True
        except Exception:
            return False


class InMemoryCache:
    """In-memory fallback when Redis is not available"""
    
    def __init__(self):
        self._data: Dict[str, Tuple[Any, float]] = {}
        self._sorted_sets: Dict[str, Dict[str, float]] = {}
    
    def ping(self) -> bool:
        return True
    
    def get(self, key: str) -> Optional[str]:
        if key in self._data:
            value, expiry = self._data[key]
            if expiry == 0 or time.time() < expiry:
                return value
            del self._data[key]
        return None
    
    def set(self, key: str, value: str, ex: int = None, nx: bool = False) -> Optional[bool]:
        if nx and key in self._data:
            return None
        expiry = time.time() + ex if ex else 0
        self._data[key] = (value, expiry)
        return True
    
    def setex(self, key: str, seconds: int, value: str) -> bool:
        expiry = time.time() + seconds
        self._data[key] = (value, expiry)
        return True
    
    def delete(self, key: str) -> int:
        if key in self._data:
            del self._data[key]
            return 1
        return 0
    
    def expire(self, key: str, seconds: int) -> bool:
        if key in self._data:
            value, _ = self._data[key]
            self._data[key] = (value, time.time() + seconds)
            return True
        return False
    
    def incr(self, key: str) -> int:
        current = int(self.get(key) or 0)
        self.set(key, str(current + 1))
        return current + 1
    
    def zadd(self, key: str, mapping: Dict[str, float]) -> int:
        if key not in self._sorted_sets:
            self._sorted_sets[key] = {}
        self._sorted_sets[key].update(mapping)
        return len(mapping)
    
    def zcard(self, key: str) -> int:
        return len(self._sorted_sets.get(key, {}))
    
    def zremrangebyscore(self, key: str, min: float, max: float) -> int:
        if key not in self._sorted_sets:
            return 0
        to_remove = [k for k, v in self._sorted_sets[key].items() if min <= v <= max]
        for k in to_remove:
            del self._sorted_sets[key][k]
        return len(to_remove)
    
    def eval(self, script: str, keys: list, args: list) -> Any:
        # Simplified Lua script handling for lock release
        if "GET" in script and "DEL" in script:
            key = keys[0]
            expected_value = args[0]
            current = self.get(key)
            if current == expected_value:
                self.delete(key)
                return 1
            return 0
        return 0


# Singleton instance
redis_service = RedisService()


# ================== RATE LIMITING ==================

class RateLimiter:
    """Sliding window rate limiter"""
    
    def __init__(self, limit: int, window_seconds: int):
        self.redis = redis_service.client
        self.limit = limit
        self.window_seconds = window_seconds
    
    def is_allowed(self, key: str) -> Tuple[bool, Dict]:
        """Check if request is allowed"""
        now = time.time()
        window_start = now - self.window_seconds
        full_key = f"rate_limit:{key}"
        
        try:
            # Remove old entries
            self.redis.zremrangebyscore(full_key, min=0, max=window_start)
            
            # Count current requests
            current_count = self.redis.zcard(full_key)
            
            metadata = {
                "limit": self.limit,
                "remaining": max(0, self.limit - current_count),
                "reset_after": self.window_seconds,
            }
            
            if current_count >= self.limit:
                return False, metadata
            
            # Add current request
            self.redis.zadd(full_key, {str(now): now})
            self.redis.expire(full_key, self.window_seconds + 1)
            
            return True, metadata
            
        except Exception as e:
            logger.error(f"Rate limit check failed: {e}")
            # Allow on error to prevent blocking
            return True, {"limit": self.limit, "remaining": 0, "error": str(e)}


def check_rate_limit(
    identifier: str,
    tier: RateLimitTier = RateLimitTier.IP
) -> Tuple[bool, Dict]:
    """
    Check rate limit for an identifier
    
    Args:
        identifier: IP address, user ID, or endpoint name
        tier: Rate limit tier to apply
    
    Returns:
        (is_allowed, metadata)
    """
    config = RATE_LIMITS[tier]
    limiter = RateLimiter(config["requests"], config["window"])
    key = f"{tier.value}:{identifier}"
    return limiter.is_allowed(key)


def check_ai_rate_limit(user_id: str) -> Tuple[bool, Dict]:
    """Special rate limit check for AI endpoints"""
    return check_rate_limit(user_id, RateLimitTier.AI)


# ================== CACHING ==================

class CacheService:
    """Enterprise caching service"""
    
    def __init__(self):
        self.redis = redis_service.client
    
    def _make_key(self, prefix: str, *args, **kwargs) -> str:
        """Generate consistent cache key"""
        key_data = json.dumps(
            {"args": args, "kwargs": sorted(kwargs.items())},
            sort_keys=True
        )
        key_hash = hashlib.md5(key_data.encode()).hexdigest()[:12]
        return f"cache:{prefix}:{key_hash}"
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            value = self.redis.get(key)
            if value:
                return json.loads(value)
            return None
        except Exception as e:
            logger.warning(f"Cache get error: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: CacheTTL = CacheTTL.NEAR_REALTIME) -> bool:
        """Set value in cache with TTL"""
        try:
            ttl_seconds = TTL_VALUES[ttl]
            self.redis.setex(key, ttl_seconds, json.dumps(value))
            return True
        except Exception as e:
            logger.warning(f"Cache set error: {e}")
            return False
    
    def set_with_ttl(self, key: str, value: Any, ttl_seconds: int) -> bool:
        """Set value with custom TTL"""
        try:
            self.redis.setex(key, ttl_seconds, json.dumps(value))
            return True
        except Exception as e:
            logger.warning(f"Cache set error: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete cache entry"""
        try:
            self.redis.delete(key)
            return True
        except Exception as e:
            logger.warning(f"Cache delete error: {e}")
            return False
    
    def get_or_set(self, key: str, fetch_func, ttl: CacheTTL = CacheTTL.NEAR_REALTIME) -> Any:
        """Get from cache or fetch and cache"""
        cached = self.get(key)
        if cached is not None:
            return cached
        
        value = fetch_func() if callable(fetch_func) else fetch_func
        self.set(key, value, ttl)
        return value


# Singleton cache service
cache_service = CacheService()


# Cache decorators for common patterns

def cache_kpi(ttl: CacheTTL = CacheTTL.NEAR_REALTIME):
    """Decorator to cache KPI functions"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            key = f"kpi:{func.__name__}:{hash(str(args) + str(kwargs))}"
            return cache_service.get_or_set(key, lambda: func(*args, **kwargs), ttl)
        return wrapper
    return decorator


def cache_dashboard(workspace_id: str):
    """Cache key generator for dashboard data"""
    return f"dashboard:{workspace_id}"


def invalidate_dashboard_cache(workspace_id: str):
    """Invalidate dashboard cache for a workspace"""
    cache_service.delete(cache_dashboard(workspace_id))


# ================== DISTRIBUTED LOCKING ==================

class DistributedLock:
    """Distributed lock for preventing race conditions"""
    
    def __init__(self, resource_name: str, ttl_seconds: int = 30):
        self.redis = redis_service.client
        self.resource_name = f"lock:{resource_name}"
        self.owner_id = str(uuid.uuid4())
        self.ttl_seconds = ttl_seconds
    
    def acquire(self) -> bool:
        """Try to acquire the lock"""
        try:
            result = self.redis.set(
                self.resource_name,
                self.owner_id,
                ex=self.ttl_seconds,
                nx=True
            )
            return result is not None
        except Exception as e:
            logger.error(f"Lock acquisition error: {e}")
            return False
    
    def release(self) -> bool:
        """Release the lock"""
        lua_script = """
        if redis.call("GET", KEYS[1]) == ARGV[1] then
            return redis.call("DEL", KEYS[1])
        else
            return 0
        end
        """
        try:
            result = self.redis.eval(
                lua_script,
                keys=[self.resource_name],
                args=[self.owner_id]
            )
            return result == 1
        except Exception as e:
            logger.error(f"Lock release error: {e}")
            return False
    
    def extend(self, additional_seconds: int) -> bool:
        """Extend the lock TTL"""
        try:
            current = self.redis.get(self.resource_name)
            if current == self.owner_id:
                return self.redis.expire(
                    self.resource_name,
                    self.ttl_seconds + additional_seconds
                )
            return False
        except Exception as e:
            logger.error(f"Lock extension error: {e}")
            return False


class LockContext:
    """Context manager for distributed locks"""
    
    def __init__(self, resource_name: str, ttl_seconds: int = 30, max_retries: int = 3):
        self.lock = DistributedLock(resource_name, ttl_seconds)
        self.max_retries = max_retries
        self.acquired = False
    
    def __enter__(self):
        for attempt in range(self.max_retries):
            if self.lock.acquire():
                self.acquired = True
                return self.lock
            time.sleep(0.1 * (attempt + 1))
        raise Exception(f"Could not acquire lock after {self.max_retries} attempts")
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.acquired:
            self.lock.release()


def with_lock(resource_name: str, ttl_seconds: int = 30):
    """Decorator for functions requiring distributed lock"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            with LockContext(resource_name, ttl_seconds):
                return func(*args, **kwargs)
        return wrapper
    return decorator


# ================== PAYOUT LOCKING ==================

def acquire_payout_lock(payout_id: str) -> Tuple[bool, Optional[DistributedLock]]:
    """Acquire lock for payout processing"""
    lock = DistributedLock(f"payout:{payout_id}", ttl_seconds=60)
    if lock.acquire():
        return True, lock
    return False, None


def release_payout_lock(lock: DistributedLock) -> bool:
    """Release payout lock"""
    return lock.release()


# ================== MONITORING ==================

def get_redis_stats() -> Dict:
    """Get Redis connection stats"""
    return {
        "type": REDIS_TYPE or "memory",
        "available": redis_service.is_available(),
        "url": UPSTASH_REDIS_REST_URL[:30] + "..." if UPSTASH_REDIS_REST_URL else None
    }
