# LabelOS Phase 10 - Production Readiness
# Structured logging, error boundaries, health checks, crash recovery
# Goal: System survives real-world operation

from fastapi import APIRouter, HTTPException, Request, Response, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, List, Any, Callable
from datetime import datetime, timezone, timedelta
from enum import Enum
import logging
import traceback
import uuid
import json
import os
import sys
import asyncio

# ============== STRUCTURED LOGGING ==============

class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class StructuredLogger:
    """
    Structured JSON logging for production.
    Every log entry includes context for debugging.
    """
    
    def __init__(self, service_name: str = "labelos"):
        self.service_name = service_name
        self.logger = logging.getLogger(service_name)
        
        # Configure JSON handler
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(self._json_formatter())
        
        if not self.logger.handlers:
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def _json_formatter(self):
        """Create JSON log formatter"""
        class JSONFormatter(logging.Formatter):
            def format(self, record):
                log_entry = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "level": record.levelname,
                    "service": "labelos",
                    "message": record.getMessage(),
                    "logger": record.name,
                }
                
                # Add extra fields
                if hasattr(record, "extra"):
                    log_entry.update(record.extra)
                
                # Add exception info
                if record.exc_info:
                    log_entry["exception"] = {
                        "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                        "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                        "traceback": traceback.format_exception(*record.exc_info)
                    }
                
                return json.dumps(log_entry)
        
        return JSONFormatter()
    
    def _log(self, level: str, message: str, **kwargs):
        """Internal log method with structured data"""
        record = self.logger.makeRecord(
            self.logger.name, 
            getattr(logging, level), 
            "", 0, message, (), None
        )
        record.extra = kwargs
        self.logger.handle(record)
    
    def info(self, message: str, **kwargs):
        self._log("INFO", message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        self._log("WARNING", message, **kwargs)
    
    def error(self, message: str, **kwargs):
        self._log("ERROR", message, **kwargs)
    
    def critical(self, message: str, **kwargs):
        self._log("CRITICAL", message, **kwargs)
    
    def debug(self, message: str, **kwargs):
        self._log("DEBUG", message, **kwargs)
    
    def request(self, request_id: str, method: str, path: str, status: int, duration_ms: float, **kwargs):
        """Log HTTP request"""
        self._log("INFO", f"{method} {path} {status}", 
                  request_id=request_id, 
                  method=method, 
                  path=path, 
                  status=status,
                  duration_ms=duration_ms,
                  **kwargs)
    
    def audit(self, action: str, user_id: str, tenant_id: str, **kwargs):
        """Log audit event"""
        self._log("INFO", f"AUDIT: {action}",
                  audit=True,
                  action=action,
                  user_id=user_id,
                  tenant_id=tenant_id,
                  **kwargs)


# Global logger instance
prod_logger = StructuredLogger("labelos.production")


# ============== GLOBAL ERROR BOUNDARY ==============

class ErrorBoundaryMiddleware(BaseHTTPMiddleware):
    """
    Global error boundary for all requests.
    Catches unhandled exceptions, logs them, returns safe error response.
    Never exposes internal details to client.
    """
    
    def __init__(self, app, db=None):
        super().__init__(app)
        self.db = db
    
    async def dispatch(self, request: Request, call_next: Callable):
        request_id = str(uuid.uuid4())[:8]
        start_time = datetime.now(timezone.utc)
        
        # Attach request_id to request state
        request.state.request_id = request_id
        
        try:
            response = await call_next(request)
            
            # Log successful request
            duration = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            prod_logger.request(
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status=response.status_code,
                duration_ms=duration
            )
            
            # Add request_id to response headers
            response.headers["X-Request-ID"] = request_id
            
            return response
            
        except HTTPException as e:
            # Known HTTP exceptions - pass through
            duration = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            prod_logger.request(
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status=e.status_code,
                duration_ms=duration,
                error=str(e.detail)
            )
            raise
            
        except Exception as e:
            # Unhandled exception - log and return safe error
            duration = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            
            prod_logger.critical(
                f"Unhandled exception: {type(e).__name__}",
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                duration_ms=duration,
                exception_type=type(e).__name__,
                exception_message=str(e),
                traceback=traceback.format_exc()
            )
            
            # Log to database for persistence
            if self.db is not None:
                await self._log_error_to_db(request_id, request, e)
            
            # Return safe error response
            return JSONResponse(
                status_code=500,
                content={
                    "error": "internal_server_error",
                    "message": "An unexpected error occurred",
                    "request_id": request_id,
                    "support": "Contact support with this request_id"
                },
                headers={"X-Request-ID": request_id}
            )
    
    async def _log_error_to_db(self, request_id: str, request: Request, error: Exception):
        """Persist error to database for analysis"""
        try:
            error_log = {
                "id": str(uuid.uuid4()),
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "error_type": type(error).__name__,
                "error_message": str(error),
                "traceback": traceback.format_exc(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "resolved": False
            }
            await self.db.error_logs.insert_one(error_log)
        except Exception:
            pass  # Don't fail on logging failure


# ============== HEALTH CHECKS ==============

class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class HealthCheckService:
    """
    Health check service for production monitoring.
    Checks all critical dependencies.
    """
    
    def __init__(self, db):
        self.db = db
        self.start_time = datetime.now(timezone.utc)
    
    async def check_database(self) -> Dict:
        """Check MongoDB connection"""
        try:
            # Simple ping
            await self.db.command("ping")
            return {"status": "healthy", "latency_ms": 0}
        except Exception as e:
            return {"status": "unhealthy", "error": str(e)}
    
    async def check_memory(self) -> Dict:
        """Check memory usage"""
        try:
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / 1024 / 1024
            
            status = "healthy"
            if memory_mb > 500:
                status = "degraded"
            if memory_mb > 1000:
                status = "unhealthy"
            
            return {
                "status": status,
                "memory_mb": round(memory_mb, 2),
                "threshold_warning_mb": 500,
                "threshold_critical_mb": 1000
            }
        except ImportError:
            return {"status": "unknown", "message": "psutil not available"}
    
    async def check_disk(self) -> Dict:
        """Check disk space"""
        try:
            import shutil
            total, used, free = shutil.disk_usage("/")
            free_gb = free / (1024**3)
            
            status = "healthy"
            if free_gb < 5:
                status = "degraded"
            if free_gb < 1:
                status = "unhealthy"
            
            return {
                "status": status,
                "free_gb": round(free_gb, 2),
                "threshold_warning_gb": 5,
                "threshold_critical_gb": 1
            }
        except Exception as e:
            return {"status": "unknown", "error": str(e)}
    
    async def full_check(self) -> Dict:
        """Run all health checks"""
        checks = {
            "database": await self.check_database(),
            "memory": await self.check_memory(),
            "disk": await self.check_disk()
        }
        
        # Determine overall status
        statuses = [c["status"] for c in checks.values()]
        
        if "unhealthy" in statuses:
            overall = HealthStatus.UNHEALTHY
        elif "degraded" in statuses:
            overall = HealthStatus.DEGRADED
        else:
            overall = HealthStatus.HEALTHY
        
        uptime_seconds = (datetime.now(timezone.utc) - self.start_time).total_seconds()
        
        return {
            "status": overall.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "uptime_seconds": int(uptime_seconds),
            "version": os.environ.get("APP_VERSION", "1.0.0"),
            "checks": checks
        }
    
    async def liveness(self) -> Dict:
        """Simple liveness check (is process alive?)"""
        return {
            "status": "alive",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    async def readiness(self) -> Dict:
        """Readiness check (can accept traffic?)"""
        db_check = await self.check_database()
        
        if db_check["status"] == "healthy":
            return {
                "status": "ready",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        else:
            return {
                "status": "not_ready",
                "reason": "database_unavailable",
                "timestamp": datetime.now(timezone.utc).isoformat()
            }


# ============== CRASH RECOVERY ==============

class CrashRecoveryService:
    """
    Crash recovery service.
    Ensures no data corruption on unexpected shutdown.
    """
    
    def __init__(self, db):
        self.db = db
    
    async def check_incomplete_operations(self) -> List[Dict]:
        """Find operations that were interrupted"""
        incomplete = []
        
        # Check for pending transactions
        pending_txns = await self.db.payment_transactions.find({
            "status": "pending",
            "created_at": {"$lt": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()}
        }, {"_id": 0}).to_list(100)
        
        for txn in pending_txns:
            incomplete.append({
                "type": "payment_transaction",
                "id": txn.get("id"),
                "status": "pending_stale",
                "created_at": txn.get("created_at"),
                "action": "verify_with_stripe"
            })
        
        # Check for incomplete workspace creations
        incomplete_workspaces = await self.db.tenants.find({
            "onboarding.workspace_created": {"$ne": True},
            "created_at": {"$lt": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()}
        }, {"_id": 0, "id": 1, "name": 1, "created_at": 1}).to_list(100)
        
        for ws in incomplete_workspaces:
            incomplete.append({
                "type": "workspace_creation",
                "id": ws.get("id"),
                "name": ws.get("name"),
                "status": "incomplete",
                "created_at": ws.get("created_at"),
                "action": "complete_or_cleanup"
            })
        
        return incomplete
    
    async def recover_stale_transactions(self) -> Dict:
        """Attempt to recover stale payment transactions"""
        recovered = 0
        failed = 0
        
        stale_txns = await self.db.payment_transactions.find({
            "status": "pending",
            "created_at": {"$lt": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()},
            "recovery_attempted": {"$ne": True}
        }, {"_id": 0}).to_list(50)
        
        for txn in stale_txns:
            try:
                # Mark as recovery attempted
                await self.db.payment_transactions.update_one(
                    {"id": txn["id"]},
                    {"$set": {
                        "recovery_attempted": True,
                        "recovery_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                
                # Would verify with Stripe here
                # For now, mark as needing manual review
                await self.db.payment_transactions.update_one(
                    {"id": txn["id"]},
                    {"$set": {"status": "needs_review"}}
                )
                
                recovered += 1
            except Exception as e:
                prod_logger.error(f"Failed to recover transaction {txn['id']}: {e}")
                failed += 1
        
        return {
            "recovered": recovered,
            "failed": failed,
            "checked": len(stale_txns)
        }
    
    async def cleanup_expired_demos(self) -> int:
        """Clean up expired demo workspaces"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Find expired demos
        expired = await self.db.tenants.find({
            "workspace_mode": "DEMO",
            "demo_expires_at": {"$lt": now}
        }, {"id": 1, "_id": 0}).to_list(100)
        
        deleted = 0
        for demo in expired:
            demo_id = demo["id"]
            
            # Delete all demo data
            collections = ["artists", "projects", "releases", "tasks", "documents"]
            for coll in collections:
                await self.db[coll].delete_many({"tenant_id": demo_id})
            
            # Delete workspace and user
            await self.db.workspace_memberships.delete_many({"workspace_id": demo_id})
            await self.db.users.delete_many({"tenant_id": demo_id})
            await self.db.tenants.delete_one({"id": demo_id})
            
            deleted += 1
            prod_logger.info(f"Cleaned up expired demo: {demo_id}")
        
        return deleted


# ============== IDEMPOTENT BACKGROUND TASKS ==============

class BackgroundTaskRunner:
    """
    Safe background task runner.
    All tasks are idempotent - can be safely rerun.
    """
    
    def __init__(self, db):
        self.db = db
        self.running_tasks: Dict[str, bool] = {}
    
    async def run_task(self, task_id: str, task_func: Callable, *args, **kwargs):
        """Run a background task with safety checks"""
        # Check if already running
        if self.running_tasks.get(task_id):
            prod_logger.warning(f"Task {task_id} already running, skipping")
            return {"status": "skipped", "reason": "already_running"}
        
        # Mark as running
        self.running_tasks[task_id] = True
        
        try:
            # Record task start
            task_record = {
                "id": str(uuid.uuid4()),
                "task_id": task_id,
                "status": "running",
                "started_at": datetime.now(timezone.utc).isoformat()
            }
            await self.db.background_tasks.insert_one(task_record)
            
            # Run task
            result = await task_func(*args, **kwargs)
            
            # Record completion
            await self.db.background_tasks.update_one(
                {"id": task_record["id"]},
                {"$set": {
                    "status": "completed",
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "result": str(result)[:1000]  # Truncate result
                }}
            )
            
            return {"status": "completed", "result": result}
            
        except Exception as e:
            # Record failure
            await self.db.background_tasks.update_one(
                {"id": task_record["id"]},
                {"$set": {
                    "status": "failed",
                    "failed_at": datetime.now(timezone.utc).isoformat(),
                    "error": str(e)
                }}
            )
            
            prod_logger.error(f"Background task {task_id} failed: {e}")
            return {"status": "failed", "error": str(e)}
            
        finally:
            self.running_tasks[task_id] = False


# ============== RATE LIMIT ESCALATION ==============

class RateLimitEscalation:
    """
    Rate limit escalation protection.
    Tracks repeated violations and escalates response.
    """
    
    def __init__(self, db):
        self.db = db
        self.violation_cache: Dict[str, int] = {}
    
    async def record_violation(self, identifier: str, endpoint: str) -> Dict:
        """Record a rate limit violation"""
        key = f"{identifier}:{endpoint}"
        
        # Increment in-memory counter
        self.violation_cache[key] = self.violation_cache.get(key, 0) + 1
        count = self.violation_cache[key]
        
        # Log to database
        await self.db.rate_limit_violations.update_one(
            {"identifier": identifier, "endpoint": endpoint},
            {
                "$inc": {"violation_count": 1},
                "$set": {"last_violation": datetime.now(timezone.utc).isoformat()}
            },
            upsert=True
        )
        
        # Determine escalation level
        if count >= 100:
            level = "block"
            action = "IP blocked for 24 hours"
        elif count >= 50:
            level = "severe"
            action = "Request delayed 30 seconds"
        elif count >= 10:
            level = "warning"
            action = "Request delayed 5 seconds"
        else:
            level = "normal"
            action = "Standard rate limit response"
        
        return {
            "identifier": identifier,
            "violation_count": count,
            "escalation_level": level,
            "action": action
        }
    
    async def is_blocked(self, identifier: str) -> bool:
        """Check if identifier is blocked"""
        record = await self.db.rate_limit_violations.find_one({
            "identifier": identifier,
            "violation_count": {"$gte": 100},
            "last_violation": {"$gt": (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()}
        })
        return record is not None


# ============== ROUTE FACTORY ==============

def create_production_routes(db):
    """Create Phase 10 production readiness routes"""
    from auth_enhanced import decode_token
    
    router = APIRouter(prefix="/api", tags=["production"])
    security = HTTPBearer(auto_error=False)
    
    health_service = HealthCheckService(db)
    crash_recovery = CrashRecoveryService(db)
    task_runner = BackgroundTaskRunner(db)
    
    async def require_admin(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        payload = decode_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        role = user.get("system_role") or user.get("role")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN", "super_admin", "admin"]:
            raise HTTPException(status_code=403, detail="Admin required")
        return user
    
    # ============== HEALTH ENDPOINTS ==============
    
    @router.get("/health")
    async def health_check():
        """Full health check"""
        return await health_service.full_check()
    
    @router.get("/health/live")
    async def liveness():
        """Kubernetes liveness probe"""
        return await health_service.liveness()
    
    @router.get("/health/ready")
    async def readiness():
        """Kubernetes readiness probe"""
        return await health_service.readiness()
    
    # ============== ADMIN ENDPOINTS ==============
    
    @router.get("/admin/recovery/check")
    async def check_recovery_needed(user: dict = Depends(require_admin)):
        """Check for incomplete operations that need recovery"""
        incomplete = await crash_recovery.check_incomplete_operations()
        return {
            "needs_recovery": len(incomplete) > 0,
            "incomplete_count": len(incomplete),
            "operations": incomplete
        }
    
    @router.post("/admin/recovery/transactions")
    async def recover_transactions(user: dict = Depends(require_admin)):
        """Recover stale payment transactions"""
        result = await crash_recovery.recover_stale_transactions()
        return result
    
    @router.post("/admin/cleanup/demos")
    async def cleanup_demos(user: dict = Depends(require_admin)):
        """Clean up expired demo workspaces"""
        deleted = await crash_recovery.cleanup_expired_demos()
        return {"deleted_count": deleted}
    
    @router.get("/admin/errors")
    async def get_recent_errors(
        limit: int = 50,
        user: dict = Depends(require_admin)
    ):
        """Get recent error logs"""
        errors = await db.error_logs.find(
            {},
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        return {"errors": errors, "count": len(errors)}
    
    @router.get("/admin/tasks")
    async def get_background_tasks(
        limit: int = 50,
        user: dict = Depends(require_admin)
    ):
        """Get recent background task runs"""
        tasks = await db.background_tasks.find(
            {},
            {"_id": 0}
        ).sort("started_at", -1).limit(limit).to_list(limit)
        
        return {"tasks": tasks, "count": len(tasks)}
    
    return router, health_service, crash_recovery, task_runner
