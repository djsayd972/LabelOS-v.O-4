# LabelOS - AI Orchestrator
# Central hub for all AI operations with routing, caching, and fallback
# Integrates with Department Prompts and provides unified AI access
#
# ARCHITECTURE:
# - Single entry point for all AI requests
# - Smart routing to appropriate providers
# - Response caching for efficiency
# - Automatic fallback on failures
# - Department-aware context injection

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import hashlib
import uuid
import asyncio
import logging
import os

from dotenv import load_dotenv
load_dotenv()

logger = logging.getLogger(__name__)


# ============== CONFIGURATION ==============

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")

# Timeouts and retries
ORCHESTRATOR_TIMEOUT = 45  # seconds
ORCHESTRATOR_MAX_RETRIES = 2


# ============== ENUMS ==============

class AIIntent(str, Enum):
    CHAT = "chat"
    ANALYSIS = "analysis"
    GENERATION = "generation"
    SUMMARY = "summary"
    EXTRACTION = "extraction"
    TRANSLATION = "translation"
    PLANNING = "planning"


class AIPriority(int, Enum):
    HIGH = 1
    MEDIUM = 2
    LOW = 3


class AIProvider(str, Enum):
    CLAUDE = "claude"
    OPENAI = "openai"
    GEMINI = "gemini"


class Department(str, Enum):
    FINANCE = "finance"
    LEGAL = "legal"
    OPS = "ops"
    CREATIVE = "creative"
    ARTIST = "artist"
    ADMIN = "admin"
    GENERAL = "general"


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CACHED = "cached"


# ============== MODELS ==============

class AIRequest(BaseModel):
    message: str
    department: Department = Department.GENERAL
    intent: AIIntent = AIIntent.CHAT
    priority: AIPriority = AIPriority.MEDIUM
    context: Optional[Dict[str, Any]] = None
    options: Optional[Dict[str, Any]] = None
    use_cache: bool = True
    conversation_id: Optional[str] = None


class AIResponse(BaseModel):
    task_id: str
    status: str
    content: Optional[str] = None
    provider: Optional[str] = None
    cached: bool = False
    tokens_used: Optional[int] = None
    duration_ms: Optional[int] = None
    department: str
    intent: str


class TaskDetails(BaseModel):
    id: str
    workspace_id: str
    user_id: str
    department: str
    intent: str
    priority: int
    status: str
    request_message: str
    response_content: Optional[str] = None
    provider: Optional[str] = None
    cached: bool = False
    created_at: str
    completed_at: Optional[str] = None
    duration_ms: Optional[int] = None
    error: Optional[str] = None


class CacheStats(BaseModel):
    total_entries: int
    total_hits: int
    avg_hits: float
    oldest_entry: Optional[str] = None
    newest_entry: Optional[str] = None


# ============== FALLBACK RESPONSES ==============

class OrchestratorFallback:
    """Fallback responses for orchestrator failures"""
    
    TIMEOUT = """Désolé, le traitement prend plus de temps que prévu.

Suggestions:
- Reformulez votre question plus simplement
- Divisez votre demande en plusieurs parties
- Réessayez dans quelques instants

Si le problème persiste, contactez le support."""

    API_ERROR = """Une erreur s'est produite avec le service IA.

Nous travaillons à résoudre ce problème. En attendant:
- Consultez les pages du système directement
- Utilisez les filtres et recherches disponibles
- Réessayez plus tard

Code: ORCHESTRATOR_ERROR"""

    NO_PROVIDER = """Aucun service IA n'est actuellement disponible.

Veuillez contacter l'administrateur pour vérifier la configuration."""

    @classmethod
    def get(cls, error_type: str = "api_error") -> str:
        responses = {
            "timeout": cls.TIMEOUT,
            "api_error": cls.API_ERROR,
            "no_provider": cls.NO_PROVIDER
        }
        return responses.get(error_type, cls.API_ERROR)


# ============== AI ORCHESTRATOR ==============

class AIOrchestrator:
    """
    Central AI orchestration system.
    Routes requests, manages cache, handles fallback.
    """
    
    # Provider routing by intent
    PROVIDER_ROUTING = {
        AIIntent.CHAT: [AIProvider.CLAUDE, AIProvider.OPENAI],
        AIIntent.ANALYSIS: [AIProvider.CLAUDE, AIProvider.OPENAI],
        AIIntent.GENERATION: [AIProvider.OPENAI, AIProvider.CLAUDE],
        AIIntent.SUMMARY: [AIProvider.CLAUDE, AIProvider.GEMINI],
        AIIntent.EXTRACTION: [AIProvider.CLAUDE, AIProvider.OPENAI],
        AIIntent.TRANSLATION: [AIProvider.GEMINI, AIProvider.OPENAI],
        AIIntent.PLANNING: [AIProvider.CLAUDE, AIProvider.OPENAI],
    }
    
    # Cache TTL by intent (seconds)
    CACHE_TTL = {
        AIIntent.CHAT: 0,           # No cache for chat
        AIIntent.ANALYSIS: 3600,    # 1 hour
        AIIntent.GENERATION: 0,     # No cache
        AIIntent.SUMMARY: 7200,     # 2 hours
        AIIntent.EXTRACTION: 86400, # 24 hours
        AIIntent.TRANSLATION: 86400,
        AIIntent.PLANNING: 1800,    # 30 minutes
    }
    
    # Timeout by priority (seconds)
    TIMEOUT = {
        AIPriority.HIGH: 60,
        AIPriority.MEDIUM: 45,
        AIPriority.LOW: 30,
    }
    
    def __init__(self, db, api_key: str):
        self.db = db
        self.api_key = api_key
        self._department_prompts = None
    
    @property
    def department_prompts(self):
        """Lazy load department prompts"""
        if self._department_prompts is None:
            from department_prompts import DepartmentPromptSystem
            self._department_prompts = DepartmentPromptSystem(self.db)
        return self._department_prompts
    
    async def process(
        self,
        request: AIRequest,
        user_id: str,
        workspace_id: str
    ) -> AIResponse:
        """
        Main entry point for AI requests.
        Routes to appropriate provider with caching and fallback.
        """
        task_id = str(uuid.uuid4())
        start_time = datetime.now(timezone.utc)
        
        # 1. Create task record
        task = {
            "id": task_id,
            "workspace_id": workspace_id,
            "user_id": user_id,
            "department": request.department.value,
            "intent": request.intent.value,
            "priority": request.priority.value,
            "status": TaskStatus.PENDING.value,
            "request": {
                "message": request.message,
                "context": request.context,
                "options": request.options
            },
            "metadata": {
                "created_at": start_time.isoformat()
            }
        }
        await self.db.ai_tasks.insert_one(task)
        
        try:
            # 2. Check cache
            cache_ttl = self.CACHE_TTL.get(request.intent, 0)
            if request.use_cache and cache_ttl > 0:
                cached = await self._check_cache(request, workspace_id)
                if cached:
                    duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
                    await self._update_task(
                        task_id, TaskStatus.CACHED.value,
                        {"content": cached["response"], "provider": cached["provider"]},
                        True, duration_ms
                    )
                    return AIResponse(
                        task_id=task_id,
                        status=TaskStatus.CACHED.value,
                        content=cached["response"],
                        provider=cached["provider"],
                        cached=True,
                        duration_ms=duration_ms,
                        department=request.department.value,
                        intent=request.intent.value
                    )
            
            # 3. Get department prompt
            from department_prompts import PromptIntent
            prompt_intent = PromptIntent(request.intent.value) if request.intent.value in [e.value for e in PromptIntent] else PromptIntent.CHAT
            
            system_prompt = await self.department_prompts.get_prompt(
                department=request.department,
                intent=prompt_intent,
                context=request.context,
                workspace_id=workspace_id
            )
            
            # 4. Build full context
            full_context = await self._build_context(request, workspace_id, user_id)
            
            # 5. Update status to processing
            await self._update_task_status(task_id, TaskStatus.PROCESSING.value)
            
            # 6. Route to provider with fallback
            response = await self._call_with_fallback(
                request=request,
                system_prompt=system_prompt,
                context=full_context,
                workspace_id=workspace_id
            )
            
            # 7. Cache response if applicable
            if request.use_cache and cache_ttl > 0:
                await self._store_cache(request, workspace_id, response, cache_ttl)
            
            # 8. Update task
            duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            await self._update_task(
                task_id, TaskStatus.COMPLETED.value,
                response, False, duration_ms
            )
            
            return AIResponse(
                task_id=task_id,
                status=TaskStatus.COMPLETED.value,
                content=response["content"],
                provider=response["provider"],
                cached=False,
                tokens_used=response.get("tokens_used"),
                duration_ms=duration_ms,
                department=request.department.value,
                intent=request.intent.value
            )
            
        except Exception as e:
            logger.error(f"AI Orchestrator error: {e}")
            duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            await self._update_task_status(task_id, TaskStatus.FAILED.value, str(e))
            
            # Return fallback response instead of raising
            fallback_content = OrchestratorFallback.get("api_error")
            return AIResponse(
                task_id=task_id,
                status=TaskStatus.FAILED.value,
                content=fallback_content,
                provider=None,
                cached=False,
                duration_ms=duration_ms,
                department=request.department.value,
                intent=request.intent.value
            )
    
    async def _check_cache(self, request: AIRequest, workspace_id: str) -> Optional[Dict]:
        """Check if response is cached"""
        cache_key = self._generate_cache_key(request, workspace_id)
        
        cached = await self.db.ai_responses_cache.find_one({
            "cache_key": cache_key,
            "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}
        }, {"_id": 0})
        
        if cached:
            # Increment hit count
            await self.db.ai_responses_cache.update_one(
                {"cache_key": cache_key},
                {"$inc": {"hit_count": 1}}
            )
            logger.info(f"Cache hit for key {cache_key[:16]}...")
            return cached
        
        return None
    
    async def _store_cache(self, request: AIRequest, workspace_id: str, response: Dict, ttl: int):
        """Store response in cache"""
        cache_key = self._generate_cache_key(request, workspace_id)
        
        await self.db.ai_responses_cache.update_one(
            {"cache_key": cache_key},
            {
                "$set": {
                    "cache_key": cache_key,
                    "workspace_id": workspace_id,
                    "department": request.department.value,
                    "intent": request.intent.value,
                    "response": response["content"],
                    "provider": response["provider"],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=ttl)).isoformat(),
                    "hit_count": 0
                }
            },
            upsert=True
        )
        logger.info(f"Cached response for key {cache_key[:16]}... TTL={ttl}s")
    
    def _generate_cache_key(self, request: AIRequest, workspace_id: str) -> str:
        """Generate cache key from request"""
        key_data = f"{workspace_id}:{request.department}:{request.intent}:{request.message}"
        return hashlib.sha256(key_data.encode()).hexdigest()
    
    async def _build_context(self, request: AIRequest, workspace_id: str, user_id: str) -> Dict:
        """Build context from workspace data"""
        context = request.context.copy() if request.context else {}
        
        # Add workspace info
        workspace = await self.db.tenants.find_one({"id": workspace_id}, {"_id": 0, "name": 1})
        context["workspace_name"] = workspace.get("name", "Workspace") if workspace else "Workspace"
        context["timestamp"] = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M")
        
        # Add role-specific context based on intent
        if request.intent in [AIIntent.ANALYSIS, AIIntent.SUMMARY]:
            # Get some stats
            tasks_open = await self.db.pms_tasks.count_documents({
                "workspace_id": workspace_id,
                "status": {"$nin": ["done", "COMPLETED"]}
            })
            context["tasks_open"] = tasks_open
            
            releases_pending = await self.db.releases.count_documents({
                "tenant_id": workspace_id,
                "status": {"$nin": ["DELIVERED", "delivered", "cancelled"]}
            })
            context["releases_pending"] = releases_pending
        
        return context
    
    async def _call_with_fallback(
        self,
        request: AIRequest,
        system_prompt: str,
        context: Dict,
        workspace_id: str
    ) -> Dict:
        """Call AI provider with automatic fallback"""
        
        if not self.api_key:
            logger.error("No API key configured")
            return {
                "content": OrchestratorFallback.get("no_provider"),
                "provider": None
            }
        
        providers = self.PROVIDER_ROUTING.get(request.intent, [AIProvider.CLAUDE])
        timeout = self.TIMEOUT.get(request.priority, 45)
        
        last_error = None
        
        for provider in providers:
            try:
                logger.info(f"Calling provider {provider.value} with timeout={timeout}s")
                
                response = await asyncio.wait_for(
                    self._call_provider(provider, system_prompt, request.message, context),
                    timeout=timeout
                )
                
                return {
                    "content": response,
                    "provider": provider.value,
                    "tokens_used": None
                }
                
            except asyncio.TimeoutError:
                last_error = f"Timeout with {provider.value}"
                logger.warning(f"AI timeout with {provider.value}, trying fallback")
                continue
            except Exception as e:
                last_error = str(e)
                logger.warning(f"AI error with {provider.value}: {e}, trying fallback")
                continue
        
        # All providers failed
        logger.error(f"All AI providers failed. Last error: {last_error}")
        return {
            "content": OrchestratorFallback.get("timeout"),
            "provider": None
        }
    
    async def _call_provider(
        self,
        provider: AIProvider,
        system_prompt: str,
        message: str,
        context: Dict
    ) -> str:
        """Make the actual API call to a provider"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        # Build model config
        if provider == AIProvider.CLAUDE:
            model_config = ("anthropic", "claude-sonnet-4-5-20250929")
        elif provider == AIProvider.OPENAI:
            model_config = ("openai", "gpt-4o")
        elif provider == AIProvider.GEMINI:
            model_config = ("google", "gemini-pro")
        else:
            model_config = ("anthropic", "claude-sonnet-4-5-20250929")
        
        # Create chat instance
        chat = LlmChat(
            api_key=self.api_key,
            session_id=str(uuid.uuid4()),
            system_message=system_prompt
        ).with_model(*model_config)
        
        # Build message with context
        message_with_context = message
        if context:
            context_str = "\n".join([f"- {k}: {v}" for k, v in context.items() if v is not None])
            if context_str:
                message_with_context = f"Contexte actuel:\n{context_str}\n\nQuestion: {message}"
        
        # Call API
        user_message = UserMessage(text=message_with_context)
        response = await chat.send_message(user_message)
        
        return response
    
    async def _update_task_status(self, task_id: str, status: str, error: str = None):
        """Update task status"""
        update = {"status": status}
        if status == TaskStatus.PROCESSING.value:
            update["metadata.started_at"] = datetime.now(timezone.utc).isoformat()
        if error:
            update["error"] = error
        
        await self.db.ai_tasks.update_one(
            {"id": task_id},
            {"$set": update}
        )
    
    async def _update_task(
        self,
        task_id: str,
        status: str,
        response: Dict,
        cached: bool,
        duration_ms: int = None
    ):
        """Update task with response"""
        await self.db.ai_tasks.update_one(
            {"id": task_id},
            {"$set": {
                "status": status,
                "response": {
                    "content": response.get("content"),
                    "provider": response.get("provider"),
                    "cached": cached
                },
                "metadata.completed_at": datetime.now(timezone.utc).isoformat(),
                "metadata.duration_ms": duration_ms
            }}
        )
    
    async def get_task(self, task_id: str, workspace_id: str) -> Optional[TaskDetails]:
        """Get task details"""
        task = await self.db.ai_tasks.find_one(
            {"id": task_id, "workspace_id": workspace_id},
            {"_id": 0}
        )
        
        if not task:
            return None
        
        return TaskDetails(
            id=task["id"],
            workspace_id=task["workspace_id"],
            user_id=task["user_id"],
            department=task["department"],
            intent=task["intent"],
            priority=task["priority"],
            status=task["status"],
            request_message=task.get("request", {}).get("message", ""),
            response_content=task.get("response", {}).get("content"),
            provider=task.get("response", {}).get("provider"),
            cached=task.get("response", {}).get("cached", False),
            created_at=task.get("metadata", {}).get("created_at", ""),
            completed_at=task.get("metadata", {}).get("completed_at"),
            duration_ms=task.get("metadata", {}).get("duration_ms"),
            error=task.get("error")
        )
    
    async def list_tasks(
        self,
        workspace_id: str,
        status: str = None,
        limit: int = 20
    ) -> List[TaskDetails]:
        """List AI tasks for workspace"""
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status
        
        tasks = await self.db.ai_tasks.find(
            query,
            {"_id": 0}
        ).sort("metadata.created_at", -1).limit(limit).to_list(limit)
        
        return [
            TaskDetails(
                id=t["id"],
                workspace_id=t["workspace_id"],
                user_id=t["user_id"],
                department=t["department"],
                intent=t["intent"],
                priority=t["priority"],
                status=t["status"],
                request_message=t.get("request", {}).get("message", "")[:100],
                response_content=None,  # Don't return full content in list
                provider=t.get("response", {}).get("provider"),
                cached=t.get("response", {}).get("cached", False),
                created_at=t.get("metadata", {}).get("created_at", ""),
                completed_at=t.get("metadata", {}).get("completed_at"),
                duration_ms=t.get("metadata", {}).get("duration_ms"),
                error=t.get("error")
            )
            for t in tasks
        ]
    
    async def get_cache_stats(self, workspace_id: str) -> CacheStats:
        """Get cache statistics for workspace"""
        pipeline = [
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {
                "_id": None,
                "total_entries": {"$sum": 1},
                "total_hits": {"$sum": "$hit_count"},
                "avg_hits": {"$avg": "$hit_count"},
                "oldest": {"$min": "$created_at"},
                "newest": {"$max": "$created_at"}
            }}
        ]
        
        result = await self.db.ai_responses_cache.aggregate(pipeline).to_list(1)
        
        if not result:
            return CacheStats(
                total_entries=0,
                total_hits=0,
                avg_hits=0
            )
        
        r = result[0]
        return CacheStats(
            total_entries=r.get("total_entries", 0),
            total_hits=r.get("total_hits", 0),
            avg_hits=round(r.get("avg_hits", 0), 2),
            oldest_entry=r.get("oldest"),
            newest_entry=r.get("newest")
        )
    
    async def clear_cache(self, workspace_id: str) -> int:
        """Clear AI response cache for workspace"""
        result = await self.db.ai_responses_cache.delete_many({"workspace_id": workspace_id})
        logger.info(f"Cleared {result.deleted_count} cache entries for workspace {workspace_id}")
        return result.deleted_count


# ============== ROUTES ==============

def create_ai_orchestrator_routes(db):
    """Create AI Orchestrator API routes"""
    router = APIRouter(prefix="/api/ai/orchestrator", tags=["ai-orchestrator"])
    
    from auth_enhanced import get_current_user
    
    orchestrator = AIOrchestrator(db, EMERGENT_LLM_KEY)
    
    @router.post("/process", response_model=AIResponse)
    async def process_ai_request(
        request: AIRequest,
        user: dict = Depends(get_current_user)
    ):
        """
        Process an AI request through the orchestrator.
        Routes to appropriate provider with caching and fallback.
        """
        workspace_id = user.get("tenant_id")
        if not workspace_id or workspace_id == "pending":
            raise HTTPException(status_code=400, detail="No workspace assigned")
        
        return await orchestrator.process(request, user["id"], workspace_id)
    
    @router.get("/tasks")
    async def list_ai_tasks(
        status: Optional[str] = None,
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """List AI tasks for the workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        tasks = await orchestrator.list_tasks(workspace_id, status, limit)
        return {"tasks": [t.model_dump() for t in tasks], "count": len(tasks)}
    
    @router.get("/tasks/{task_id}")
    async def get_ai_task(
        task_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a specific AI task"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        task = await orchestrator.get_task(task_id, workspace_id)
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return task.model_dump()
    
    @router.get("/cache/stats")
    async def get_cache_stats(user: dict = Depends(get_current_user)):
        """Get cache statistics"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        stats = await orchestrator.get_cache_stats(workspace_id)
        return stats.model_dump()
    
    @router.delete("/cache")
    async def clear_cache(user: dict = Depends(get_current_user)):
        """Clear AI response cache for workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        # Check permission
        role = (user.get("system_role") or user.get("role") or "").upper().replace("-", "_")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        deleted = await orchestrator.clear_cache(workspace_id)
        return {"deleted": deleted, "status": "cache_cleared"}
    
    @router.get("/health")
    async def orchestrator_health():
        """Health check for AI Orchestrator"""
        return {
            "status": "ok" if EMERGENT_LLM_KEY else "degraded",
            "configured": bool(EMERGENT_LLM_KEY),
            "providers": ["claude", "openai", "gemini"],
            "intents": [i.value for i in AIIntent],
            "departments": [d.value for d in Department],
            "features": ["caching", "fallback", "department_prompts"]
        }
    
    @router.get("/config")
    async def get_orchestrator_config():
        """Get orchestrator configuration"""
        return {
            "provider_routing": {
                k.value: [p.value for p in v]
                for k, v in AIOrchestrator.PROVIDER_ROUTING.items()
            },
            "cache_ttl": {
                k.value: v for k, v in AIOrchestrator.CACHE_TTL.items()
            },
            "timeouts": {
                f"priority_{k.value}": v
                for k, v in AIOrchestrator.TIMEOUT.items()
            }
        }
    
    return router, orchestrator
