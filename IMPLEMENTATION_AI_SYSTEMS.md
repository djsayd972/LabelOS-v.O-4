# 🧠 Implémentation Technique — Systèmes IA LabelOS

```
Version: 1.0
Date: 2026-02-22
Status: SPECIFICATION TECHNIQUE
Auteur: Architecture Team
```

---

## TABLE DES MATIÈRES

1. [Vue d'ensemble](#1-vue-densemble)
2. [AI Orchestrator](#2-ai-orchestrator)
3. [KPI Engine](#3-kpi-engine)
4. [Report Scheduler](#4-report-scheduler)
5. [Department Prompt System](#5-department-prompt-system)
6. [Intégration avec l'existant](#6-intégration-avec-lexistant)
7. [Plan d'implémentation](#7-plan-dimplémentation)

---

## 1. VUE D'ENSEMBLE

### 1.1 Architecture Globale

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│                         LABELOS AI SYSTEMS                                       │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                      AI ORCHESTRATOR                                     │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │   │
│  │  │   Router    │  │   Queue     │  │  Provider   │  │   Cache     │    │   │
│  │  │  (Intent)   │  │  Manager    │  │  Manager    │  │  (Redis)    │    │   │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘    │   │
│  │         │                │                │                │           │   │
│  │         └────────────────┴────────────────┴────────────────┘           │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                       │                                         │
│         ┌─────────────────────────────┼─────────────────────────────┐          │
│         ▼                             ▼                             ▼          │
│  ┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐      │
│  │  DEPARTMENT     │       │   KPI ENGINE    │       │    REPORT       │      │
│  │  PROMPT SYSTEM  │       │                 │       │   SCHEDULER     │      │
│  │                 │       │  ┌───────────┐  │       │                 │      │
│  │  • Finance      │       │  │Collectors │  │       │  • Templates    │      │
│  │  • Legal        │       │  │Calculators│  │       │  • Scheduler    │      │
│  │  • Ops          │       │  │Aggregators│  │       │  • Generator    │      │
│  │  • Creative     │       │  └───────────┘  │       │  • Distributor  │      │
│  │  • Artist       │       │                 │       │                 │      │
│  └────────┬────────┘       └────────┬────────┘       └────────┬────────┘      │
│           │                         │                         │                │
│           └─────────────────────────┴─────────────────────────┘                │
│                                     │                                          │
│                                     ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │                         EVENT BUS (Existing)                             │   │
│  │                    + MongoDB + Redis (New)                               │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 Nouveaux fichiers à créer

```
/app/backend/
├── ai_orchestrator.py           # AI Orchestrator (NEW)
├── kpi_engine.py                # KPI Engine (NEW)
├── report_scheduler.py          # Report Scheduler (NEW)
├── department_prompts.py        # Department Prompt System (NEW)
└── core/
    └── scheduler.py             # APScheduler integration (NEW)
```

### 1.3 Nouvelles collections MongoDB

```
ai_tasks                    # Tâches IA en queue
ai_responses_cache          # Cache des réponses
kpi_definitions             # Définitions des KPIs
kpi_snapshots               # Historique des KPIs
report_templates            # Templates de rapports
report_jobs                 # Jobs de génération
generated_reports           # Rapports générés
department_prompts          # Prompts par département
```

---

## 2. AI ORCHESTRATOR

### 2.1 Concept

L'AI Orchestrator est le **point d'entrée unique** pour toutes les requêtes IA. Il :
- Route les requêtes vers le bon provider (Claude, GPT, Gemini)
- Gère la queue et la priorité
- Cache les réponses similaires
- Fournit fallback et retry automatique
- Applique les prompts par département

### 2.2 Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AI ORCHESTRATOR                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   REQUEST                                                                   │
│      │                                                                      │
│      ▼                                                                      │
│   ┌──────────────────┐                                                      │
│   │  Intent Router   │  ← Analyse le type de requête                        │
│   │  (classifier)    │    • chat, analysis, generation, summary             │
│   └────────┬─────────┘                                                      │
│            │                                                                │
│            ▼                                                                │
│   ┌──────────────────┐     ┌──────────────────┐                            │
│   │  Department      │────►│  Prompt Builder  │                            │
│   │  Prompt Loader   │     │  (context + sys) │                            │
│   └──────────────────┘     └────────┬─────────┘                            │
│                                     │                                       │
│            ┌────────────────────────┤                                       │
│            ▼                        ▼                                       │
│   ┌──────────────────┐     ┌──────────────────┐                            │
│   │  Cache Check     │     │  Queue Manager   │                            │
│   │  (Redis)         │     │  (Priority)      │                            │
│   └────────┬─────────┘     └────────┬─────────┘                            │
│            │                        │                                       │
│     HIT    │    MISS               │                                       │
│      │     └────────────────────────┤                                       │
│      │                              ▼                                       │
│      │              ┌──────────────────────────┐                            │
│      │              │    Provider Manager      │                            │
│      │              │  ┌────────┬────────┐    │                            │
│      │              │  │Claude  │ GPT-4o │    │                            │
│      │              │  │Gemini  │Fallback│    │                            │
│      │              │  └────────┴────────┘    │                            │
│      │              └───────────┬──────────────┘                            │
│      │                          │                                           │
│      │              ┌───────────┴───────────┐                              │
│      │              ▼                       ▼                              │
│      │         SUCCESS                   FAILURE                           │
│      │              │                       │                              │
│      │              ▼                       ▼                              │
│      │         Cache Store              Retry/Fallback                     │
│      │              │                       │                              │
│      └──────────────┴───────────────────────┘                              │
│                          │                                                  │
│                          ▼                                                  │
│                      RESPONSE                                               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.3 Modèle de données

```python
# Collection: ai_tasks
{
    "id": "uuid",
    "workspace_id": "tenant_uuid",
    "user_id": "user_uuid",
    "department": "finance",           # finance, legal, ops, creative, artist
    "intent": "analysis",              # chat, analysis, generation, summary
    "priority": 1,                     # 1=high, 2=medium, 3=low
    "status": "pending",               # pending, processing, completed, failed
    "request": {
        "message": "Analyse les dépenses Q1",
        "context": {...},
        "options": {
            "max_tokens": 2000,
            "temperature": 0.7
        }
    },
    "response": {
        "content": "...",
        "provider": "claude",
        "model": "claude-sonnet-4-5",
        "tokens_used": 1500,
        "cached": false
    },
    "metadata": {
        "created_at": "2026-02-22T10:00:00Z",
        "started_at": "2026-02-22T10:00:01Z",
        "completed_at": "2026-02-22T10:00:05Z",
        "duration_ms": 4000
    }
}

# Collection: ai_responses_cache
{
    "id": "uuid",
    "cache_key": "sha256_hash",        # Hash de (department + intent + message)
    "workspace_id": "tenant_uuid",
    "response": "...",
    "provider": "claude",
    "created_at": "2026-02-22T10:00:00Z",
    "expires_at": "2026-02-23T10:00:00Z",  # TTL 24h
    "hit_count": 5
}
```

### 2.4 Code d'implémentation

```python
# /app/backend/ai_orchestrator.py

"""
LabelOS - AI Orchestrator
Central hub for all AI operations with routing, caching, and fallback
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import hashlib
import uuid
import asyncio
import logging

from dotenv import load_dotenv
import os

load_dotenv()

logger = logging.getLogger(__name__)

# ============== ENUMS & MODELS ==============

class AIIntent(str, Enum):
    CHAT = "chat"
    ANALYSIS = "analysis"
    GENERATION = "generation"
    SUMMARY = "summary"
    EXTRACTION = "extraction"
    TRANSLATION = "translation"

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
    GENERAL = "general"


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


# ============== AI ORCHESTRATOR ==============

class AIOrchestrator:
    """
    Central AI orchestration system.
    Routes requests, manages cache, handles fallback.
    """
    
    # Provider priority by intent
    PROVIDER_ROUTING = {
        AIIntent.CHAT: [AIProvider.CLAUDE, AIProvider.OPENAI],
        AIIntent.ANALYSIS: [AIProvider.CLAUDE, AIProvider.OPENAI],
        AIIntent.GENERATION: [AIProvider.OPENAI, AIProvider.CLAUDE],
        AIIntent.SUMMARY: [AIProvider.CLAUDE, AIProvider.GEMINI],
        AIIntent.EXTRACTION: [AIProvider.CLAUDE, AIProvider.OPENAI],
        AIIntent.TRANSLATION: [AIProvider.GEMINI, AIProvider.OPENAI],
    }
    
    # Cache TTL by intent (seconds)
    CACHE_TTL = {
        AIIntent.CHAT: 0,           # No cache for chat
        AIIntent.ANALYSIS: 3600,    # 1 hour
        AIIntent.GENERATION: 0,     # No cache
        AIIntent.SUMMARY: 7200,     # 2 hours
        AIIntent.EXTRACTION: 86400, # 24 hours
        AIIntent.TRANSLATION: 86400,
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
        self.department_prompts = DepartmentPromptSystem(db)
    
    async def process(self, request: AIRequest, user_id: str, workspace_id: str) -> AIResponse:
        """
        Main entry point for AI requests.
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
            "status": "pending",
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
            if request.use_cache and self.CACHE_TTL.get(request.intent, 0) > 0:
                cached = await self._check_cache(request, workspace_id)
                if cached:
                    await self._update_task(task_id, "completed", cached, True)
                    return AIResponse(
                        task_id=task_id,
                        status="completed",
                        content=cached["response"],
                        provider=cached["provider"],
                        cached=True,
                        duration_ms=int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
                    )
            
            # 3. Get department prompt
            system_prompt = await self.department_prompts.get_prompt(
                department=request.department,
                intent=request.intent,
                context=request.context
            )
            
            # 4. Build full context
            full_context = await self._build_context(request, workspace_id, user_id)
            
            # 5. Route to provider with fallback
            await self._update_task_status(task_id, "processing")
            
            response = await self._call_with_fallback(
                request=request,
                system_prompt=system_prompt,
                context=full_context,
                workspace_id=workspace_id
            )
            
            # 6. Cache response if applicable
            if request.use_cache and self.CACHE_TTL.get(request.intent, 0) > 0:
                await self._store_cache(request, workspace_id, response)
            
            # 7. Update task
            duration_ms = int((datetime.now(timezone.utc) - start_time).total_seconds() * 1000)
            await self._update_task(task_id, "completed", response, False, duration_ms)
            
            return AIResponse(
                task_id=task_id,
                status="completed",
                content=response["content"],
                provider=response["provider"],
                cached=False,
                tokens_used=response.get("tokens_used"),
                duration_ms=duration_ms
            )
            
        except Exception as e:
            logger.error(f"AI Orchestrator error: {e}")
            await self._update_task_status(task_id, "failed", str(e))
            raise HTTPException(status_code=500, detail=f"AI processing failed: {str(e)}")
    
    async def _check_cache(self, request: AIRequest, workspace_id: str) -> Optional[Dict]:
        """Check if response is cached."""
        cache_key = self._generate_cache_key(request, workspace_id)
        
        cached = await self.db.ai_responses_cache.find_one({
            "cache_key": cache_key,
            "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}
        })
        
        if cached:
            # Increment hit count
            await self.db.ai_responses_cache.update_one(
                {"_id": cached["_id"]},
                {"$inc": {"hit_count": 1}}
            )
            return cached
        
        return None
    
    async def _store_cache(self, request: AIRequest, workspace_id: str, response: Dict):
        """Store response in cache."""
        cache_key = self._generate_cache_key(request, workspace_id)
        ttl = self.CACHE_TTL.get(request.intent, 3600)
        
        await self.db.ai_responses_cache.update_one(
            {"cache_key": cache_key},
            {
                "$set": {
                    "cache_key": cache_key,
                    "workspace_id": workspace_id,
                    "response": response["content"],
                    "provider": response["provider"],
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "expires_at": (datetime.now(timezone.utc) + timedelta(seconds=ttl)).isoformat(),
                    "hit_count": 0
                }
            },
            upsert=True
        )
    
    def _generate_cache_key(self, request: AIRequest, workspace_id: str) -> str:
        """Generate cache key from request."""
        key_data = f"{workspace_id}:{request.department}:{request.intent}:{request.message}"
        return hashlib.sha256(key_data.encode()).hexdigest()
    
    async def _build_context(self, request: AIRequest, workspace_id: str, user_id: str) -> Dict:
        """Build context from workspace data."""
        context = request.context or {}
        
        # Add workspace stats if relevant
        if request.intent in [AIIntent.ANALYSIS, AIIntent.SUMMARY]:
            # Get recent activity
            recent_tasks = await self.db.pms_tasks.find(
                {"workspace_id": workspace_id, "status": {"$ne": "completed"}}
            ).to_list(10)
            
            context["pending_tasks"] = len(recent_tasks)
            context["workspace_id"] = workspace_id
        
        return context
    
    async def _call_with_fallback(
        self,
        request: AIRequest,
        system_prompt: str,
        context: Dict,
        workspace_id: str
    ) -> Dict:
        """Call AI provider with automatic fallback."""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        providers = self.PROVIDER_ROUTING.get(request.intent, [AIProvider.CLAUDE])
        timeout = self.TIMEOUT.get(request.priority, 45)
        
        last_error = None
        
        for provider in providers:
            try:
                # Build model config
                if provider == AIProvider.CLAUDE:
                    model_config = ("anthropic", "claude-sonnet-4-5-20250929")
                elif provider == AIProvider.OPENAI:
                    model_config = ("openai", "gpt-4o")
                elif provider == AIProvider.GEMINI:
                    model_config = ("google", "gemini-pro")
                else:
                    continue
                
                # Create chat instance
                chat = LlmChat(
                    api_key=self.api_key,
                    session_id=str(uuid.uuid4()),
                    system_message=system_prompt
                ).with_model(*model_config)
                
                # Build message with context
                message_with_context = request.message
                if context:
                    context_str = "\n".join([f"- {k}: {v}" for k, v in context.items() if v])
                    message_with_context = f"Contexte:\n{context_str}\n\nQuestion: {request.message}"
                
                # Call with timeout
                user_message = UserMessage(text=message_with_context)
                response = await asyncio.wait_for(
                    chat.send_message(user_message),
                    timeout=timeout
                )
                
                return {
                    "content": response,
                    "provider": provider.value,
                    "tokens_used": None  # Would need to track this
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
        raise Exception(f"All AI providers failed. Last error: {last_error}")
    
    async def _update_task_status(self, task_id: str, status: str, error: str = None):
        """Update task status."""
        update = {"status": status}
        if status == "processing":
            update["metadata.started_at"] = datetime.now(timezone.utc).isoformat()
        if error:
            update["error"] = error
        
        await self.db.ai_tasks.update_one(
            {"id": task_id},
            {"$set": update}
        )
    
    async def _update_task(self, task_id: str, status: str, response: Dict, cached: bool, duration_ms: int = None):
        """Update task with response."""
        await self.db.ai_tasks.update_one(
            {"id": task_id},
            {"$set": {
                "status": status,
                "response": {
                    "content": response.get("content") or response.get("response"),
                    "provider": response.get("provider"),
                    "cached": cached
                },
                "metadata.completed_at": datetime.now(timezone.utc).isoformat(),
                "metadata.duration_ms": duration_ms
            }}
        )


# ============== ROUTES ==============

def create_ai_orchestrator_routes(db):
    router = APIRouter(prefix="/api/ai/orchestrator", tags=["ai-orchestrator"])
    
    EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")
    orchestrator = AIOrchestrator(db, EMERGENT_LLM_KEY)
    
    # Import auth dependency
    from auth_enhanced import get_current_user
    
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
            raise HTTPException(status_code=400, detail="No workspace")
        
        return await orchestrator.process(request, user["id"], workspace_id)
    
    @router.get("/tasks")
    async def list_ai_tasks(
        status: Optional[str] = None,
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """List AI tasks for the workspace."""
        workspace_id = user.get("tenant_id")
        
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status
        
        tasks = await db.ai_tasks.find(
            query,
            {"_id": 0}
        ).sort("metadata.created_at", -1).limit(limit).to_list(limit)
        
        return {"tasks": tasks}
    
    @router.get("/tasks/{task_id}")
    async def get_ai_task(
        task_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a specific AI task."""
        workspace_id = user.get("tenant_id")
        
        task = await db.ai_tasks.find_one(
            {"id": task_id, "workspace_id": workspace_id},
            {"_id": 0}
        )
        
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return task
    
    @router.get("/cache/stats")
    async def get_cache_stats(
        user: dict = Depends(get_current_user)
    ):
        """Get cache statistics."""
        workspace_id = user.get("tenant_id")
        
        pipeline = [
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {
                "_id": None,
                "total_entries": {"$sum": 1},
                "total_hits": {"$sum": "$hit_count"},
                "avg_hits": {"$avg": "$hit_count"}
            }}
        ]
        
        result = await db.ai_responses_cache.aggregate(pipeline).to_list(1)
        
        return result[0] if result else {"total_entries": 0, "total_hits": 0, "avg_hits": 0}
    
    @router.delete("/cache")
    async def clear_cache(
        user: dict = Depends(get_current_user)
    ):
        """Clear AI response cache for workspace."""
        workspace_id = user.get("tenant_id")
        
        result = await db.ai_responses_cache.delete_many({"workspace_id": workspace_id})
        
        return {"deleted": result.deleted_count}
    
    return router
```

---

## 3. KPI ENGINE

### 3.1 Concept

Le KPI Engine collecte, calcule et agrège les indicateurs clés de performance de chaque workspace. Il :
- Définit des KPIs personnalisables
- Collecte les données automatiquement
- Calcule les valeurs en temps réel ou batch
- Stocke l'historique pour trends
- Alimente les dashboards et rapports

### 3.2 Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              KPI ENGINE                                      │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                      KPI DEFINITIONS                                 │   │
│   │                                                                      │   │
│   │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │   │
│   │  │  Finance     │  │    Ops       │  │   Releases   │              │   │
│   │  │  • Revenue   │  │  • Tasks     │  │  • Pipeline  │              │   │
│   │  │  • Expenses  │  │  • Overdue   │  │  • Delivered │              │   │
│   │  │  • Margin    │  │  • Velocity  │  │  • QC Rate   │              │   │
│   │  └──────────────┘  └──────────────┘  └──────────────┘              │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                       │                                     │
│                                       ▼                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                       COLLECTORS                                     │   │
│   │                                                                      │   │
│   │  Event-based              Scheduled               On-demand          │   │
│   │  (real-time)              (cron)                  (API call)         │   │
│   │      │                        │                       │              │   │
│   └──────┴────────────────────────┴───────────────────────┴──────────────┘   │
│                                       │                                     │
│                                       ▼                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                      CALCULATORS                                     │   │
│   │                                                                      │   │
│   │  • Count      • Sum       • Average    • Percentage                 │   │
│   │  • Ratio      • Growth    • Trend      • Custom Formula             │   │
│   │                                                                      │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                       │                                     │
│                                       ▼                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                      SNAPSHOTS                                       │   │
│   │                                                                      │   │
│   │  Hourly → Daily → Weekly → Monthly → Yearly                         │   │
│   │                                                                      │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 3.3 Modèle de données

```python
# Collection: kpi_definitions
{
    "id": "uuid",
    "workspace_id": "tenant_uuid",       # null = system-wide
    "code": "finance_revenue_mtd",
    "name": "Revenue MTD",
    "description": "Total revenue month to date",
    "category": "finance",                # finance, ops, releases, artists, legal
    "type": "currency",                   # number, currency, percentage, ratio
    "calculation": {
        "method": "sum",                  # count, sum, avg, ratio, custom
        "collection": "finance_revenues",
        "field": "amount",
        "filters": {
            "status": "received"
        },
        "period": "mtd"                   # mtd, qtd, ytd, last_30d, custom
    },
    "thresholds": {
        "warning": 10000,
        "critical": 5000,
        "target": 50000
    },
    "refresh_interval": 3600,             # seconds
    "enabled": true,
    "created_at": "2026-02-22T10:00:00Z"
}

# Collection: kpi_snapshots
{
    "id": "uuid",
    "workspace_id": "tenant_uuid",
    "kpi_code": "finance_revenue_mtd",
    "value": 45000.00,
    "previous_value": 42000.00,
    "change": 7.14,                       # percentage
    "trend": "up",                        # up, down, stable
    "period": "2026-02",
    "granularity": "daily",               # hourly, daily, weekly, monthly
    "timestamp": "2026-02-22T00:00:00Z",
    "metadata": {
        "records_processed": 150,
        "calculation_time_ms": 45
    }
}
```

### 3.4 KPIs par défaut

```python
DEFAULT_KPIS = [
    # Finance
    {"code": "finance_revenue_mtd", "name": "Revenue MTD", "category": "finance", "method": "sum", "collection": "finance_revenues", "field": "amount"},
    {"code": "finance_expenses_mtd", "name": "Expenses MTD", "category": "finance", "method": "sum", "collection": "finance_expenses", "field": "amount"},
    {"code": "finance_margin", "name": "Profit Margin", "category": "finance", "method": "ratio", "formula": "(revenue - expenses) / revenue * 100"},
    {"code": "finance_pending_approvals", "name": "Pending Approvals", "category": "finance", "method": "count", "collection": "finance_expenses", "filters": {"status": "pending"}},
    
    # Operations
    {"code": "ops_tasks_open", "name": "Open Tasks", "category": "ops", "method": "count", "collection": "pms_tasks", "filters": {"status": {"$ne": "completed"}}},
    {"code": "ops_tasks_overdue", "name": "Overdue Tasks", "category": "ops", "method": "count", "collection": "pms_tasks", "filters": {"status": {"$ne": "completed"}, "deadline": {"$lt": "now"}}},
    {"code": "ops_completion_rate", "name": "Completion Rate", "category": "ops", "method": "percentage", "formula": "completed / total * 100"},
    {"code": "ops_avg_completion_time", "name": "Avg Completion Time", "category": "ops", "method": "avg", "collection": "pms_tasks", "field": "completion_time_days"},
    
    # Releases
    {"code": "releases_pipeline", "name": "Releases in Pipeline", "category": "releases", "method": "count", "collection": "releases", "filters": {"status": {"$nin": ["delivered", "cancelled"]}}},
    {"code": "releases_delivered_mtd", "name": "Delivered MTD", "category": "releases", "method": "count", "collection": "releases", "filters": {"status": "delivered"}, "period": "mtd"},
    {"code": "releases_qc_pass_rate", "name": "QC Pass Rate", "category": "releases", "method": "percentage", "formula": "qc_passed / qc_total * 100"},
    
    # Artists
    {"code": "artists_active", "name": "Active Artists", "category": "artists", "method": "count", "collection": "artists", "filters": {"status": "active"}},
    {"code": "artists_releases_avg", "name": "Avg Releases/Artist", "category": "artists", "method": "avg"},
    
    # Legal
    {"code": "legal_contracts_expiring", "name": "Contracts Expiring (90d)", "category": "legal", "method": "count", "collection": "contracts", "filters": {"expires_at": {"$lt": "now+90d"}}},
    {"code": "legal_pending_signatures", "name": "Pending Signatures", "category": "legal", "method": "count", "collection": "contracts", "filters": {"status": "pending_signature"}},
]
```

### 3.5 Code d'implémentation

```python
# /app/backend/kpi_engine.py

"""
LabelOS - KPI Engine
Collects, calculates, and aggregates key performance indicators
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import asyncio
import logging

logger = logging.getLogger(__name__)


# ============== ENUMS & MODELS ==============

class KPICategory(str, Enum):
    FINANCE = "finance"
    OPS = "ops"
    RELEASES = "releases"
    ARTISTS = "artists"
    LEGAL = "legal"
    CUSTOM = "custom"

class KPIType(str, Enum):
    NUMBER = "number"
    CURRENCY = "currency"
    PERCENTAGE = "percentage"
    RATIO = "ratio"
    DURATION = "duration"

class CalculationMethod(str, Enum):
    COUNT = "count"
    SUM = "sum"
    AVG = "avg"
    MIN = "min"
    MAX = "max"
    RATIO = "ratio"
    PERCENTAGE = "percentage"
    CUSTOM = "custom"

class Granularity(str, Enum):
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class KPIDefinition(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    category: KPICategory
    type: KPIType = KPIType.NUMBER
    calculation: Dict[str, Any]
    thresholds: Optional[Dict[str, float]] = None
    refresh_interval: int = 3600
    enabled: bool = True


class KPIValue(BaseModel):
    kpi_code: str
    name: str
    value: float
    previous_value: Optional[float] = None
    change: Optional[float] = None
    trend: Optional[str] = None
    status: str = "normal"  # normal, warning, critical
    timestamp: str


# ============== KPI ENGINE ==============

class KPIEngine:
    """
    Engine for KPI collection, calculation, and aggregation.
    """
    
    DEFAULT_KPIS = [
        # Finance
        {
            "code": "finance_revenue_mtd",
            "name": "Revenue MTD",
            "category": "finance",
            "type": "currency",
            "calculation": {"method": "sum", "collection": "finance_revenues", "field": "amount", "period": "mtd"}
        },
        {
            "code": "finance_expenses_mtd",
            "name": "Expenses MTD",
            "category": "finance",
            "type": "currency",
            "calculation": {"method": "sum", "collection": "finance_expenses", "field": "amount", "period": "mtd"}
        },
        {
            "code": "finance_pending_approvals",
            "name": "Pending Approvals",
            "category": "finance",
            "type": "number",
            "calculation": {"method": "count", "collection": "finance_expenses", "filters": {"status": "pending"}}
        },
        # Ops
        {
            "code": "ops_tasks_open",
            "name": "Open Tasks",
            "category": "ops",
            "type": "number",
            "calculation": {"method": "count", "collection": "pms_tasks", "filters": {"status": {"$nin": ["completed", "cancelled"]}}}
        },
        {
            "code": "ops_tasks_overdue",
            "name": "Overdue Tasks",
            "category": "ops",
            "type": "number",
            "calculation": {"method": "count", "collection": "pms_tasks", "filters": {"status": {"$nin": ["completed", "cancelled"]}, "deadline": {"$lt": "$$NOW"}}}
        },
        # Releases
        {
            "code": "releases_pipeline",
            "name": "Releases in Pipeline",
            "category": "releases",
            "type": "number",
            "calculation": {"method": "count", "collection": "releases", "filters": {"status": {"$nin": ["delivered", "cancelled"]}}}
        },
        {
            "code": "releases_delivered_mtd",
            "name": "Delivered MTD",
            "category": "releases",
            "type": "number",
            "calculation": {"method": "count", "collection": "releases", "filters": {"status": "delivered"}, "period": "mtd"}
        },
        # Artists
        {
            "code": "artists_active",
            "name": "Active Artists",
            "category": "artists",
            "type": "number",
            "calculation": {"method": "count", "collection": "artists", "filters": {"status": "active"}}
        },
        # Legal
        {
            "code": "legal_contracts_expiring",
            "name": "Contracts Expiring (90d)",
            "category": "legal",
            "type": "number",
            "calculation": {"method": "count", "collection": "contracts", "filters": {"status": "active"}, "period": "next_90d"}
        },
    ]
    
    def __init__(self, db):
        self.db = db
    
    async def initialize_workspace_kpis(self, workspace_id: str):
        """Initialize default KPIs for a new workspace."""
        for kpi in self.DEFAULT_KPIS:
            existing = await self.db.kpi_definitions.find_one({
                "workspace_id": workspace_id,
                "code": kpi["code"]
            })
            
            if not existing:
                await self.db.kpi_definitions.insert_one({
                    "id": str(uuid.uuid4()),
                    "workspace_id": workspace_id,
                    **kpi,
                    "thresholds": None,
                    "refresh_interval": 3600,
                    "enabled": True,
                    "created_at": datetime.now(timezone.utc).isoformat()
                })
    
    async def get_kpi(self, workspace_id: str, kpi_code: str) -> Optional[KPIValue]:
        """Get current value of a single KPI."""
        definition = await self.db.kpi_definitions.find_one({
            "workspace_id": workspace_id,
            "code": kpi_code,
            "enabled": True
        }, {"_id": 0})
        
        if not definition:
            return None
        
        value = await self._calculate_kpi(workspace_id, definition)
        
        # Get previous value for trend
        previous = await self._get_previous_value(workspace_id, kpi_code)
        
        change = None
        trend = None
        if previous is not None and previous != 0:
            change = ((value - previous) / previous) * 100
            trend = "up" if change > 0 else "down" if change < 0 else "stable"
        
        # Determine status based on thresholds
        status = "normal"
        if definition.get("thresholds"):
            if definition["thresholds"].get("critical") and value <= definition["thresholds"]["critical"]:
                status = "critical"
            elif definition["thresholds"].get("warning") and value <= definition["thresholds"]["warning"]:
                status = "warning"
        
        return KPIValue(
            kpi_code=kpi_code,
            name=definition["name"],
            value=value,
            previous_value=previous,
            change=round(change, 2) if change else None,
            trend=trend,
            status=status,
            timestamp=datetime.now(timezone.utc).isoformat()
        )
    
    async def get_all_kpis(self, workspace_id: str, category: str = None) -> List[KPIValue]:
        """Get all KPIs for a workspace."""
        query = {"workspace_id": workspace_id, "enabled": True}
        if category:
            query["category"] = category
        
        definitions = await self.db.kpi_definitions.find(query, {"_id": 0}).to_list(100)
        
        kpis = []
        for definition in definitions:
            try:
                kpi = await self.get_kpi(workspace_id, definition["code"])
                if kpi:
                    kpis.append(kpi)
            except Exception as e:
                logger.error(f"Error calculating KPI {definition['code']}: {e}")
        
        return kpis
    
    async def get_kpis_by_category(self, workspace_id: str) -> Dict[str, List[KPIValue]]:
        """Get KPIs grouped by category."""
        all_kpis = await self.get_all_kpis(workspace_id)
        
        by_category = {}
        for kpi in all_kpis:
            # Get category from definition
            definition = await self.db.kpi_definitions.find_one(
                {"workspace_id": workspace_id, "code": kpi.kpi_code},
                {"category": 1}
            )
            category = definition.get("category", "other") if definition else "other"
            
            if category not in by_category:
                by_category[category] = []
            by_category[category].append(kpi)
        
        return by_category
    
    async def create_snapshot(self, workspace_id: str, granularity: str = "daily"):
        """Create a snapshot of all KPIs."""
        kpis = await self.get_all_kpis(workspace_id)
        
        now = datetime.now(timezone.utc)
        period = self._get_period_string(now, granularity)
        
        for kpi in kpis:
            await self.db.kpi_snapshots.insert_one({
                "id": str(uuid.uuid4()),
                "workspace_id": workspace_id,
                "kpi_code": kpi.kpi_code,
                "value": kpi.value,
                "previous_value": kpi.previous_value,
                "change": kpi.change,
                "trend": kpi.trend,
                "period": period,
                "granularity": granularity,
                "timestamp": now.isoformat()
            })
    
    async def get_kpi_history(
        self,
        workspace_id: str,
        kpi_code: str,
        granularity: str = "daily",
        limit: int = 30
    ) -> List[Dict]:
        """Get historical values for a KPI."""
        history = await self.db.kpi_snapshots.find(
            {
                "workspace_id": workspace_id,
                "kpi_code": kpi_code,
                "granularity": granularity
            },
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        return list(reversed(history))
    
    async def _calculate_kpi(self, workspace_id: str, definition: Dict) -> float:
        """Calculate KPI value based on definition."""
        calc = definition.get("calculation", {})
        method = calc.get("method", "count")
        collection_name = calc.get("collection")
        field = calc.get("field")
        filters = calc.get("filters", {})
        period = calc.get("period")
        
        if not collection_name:
            return 0
        
        collection = self.db[collection_name]
        
        # Build query with tenant isolation
        query = {"workspace_id": workspace_id, **self._resolve_filters(filters)}
        
        # Add period filter
        if period:
            period_filter = self._get_period_filter(period)
            if period_filter:
                query.update(period_filter)
        
        if method == "count":
            return await collection.count_documents(query)
        
        elif method == "sum":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "total": {"$sum": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["total"] if result else 0
        
        elif method == "avg":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "average": {"$avg": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["average"] if result else 0
        
        elif method == "min":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "minimum": {"$min": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["minimum"] if result else 0
        
        elif method == "max":
            pipeline = [
                {"$match": query},
                {"$group": {"_id": None, "maximum": {"$max": f"${field}"}}}
            ]
            result = await collection.aggregate(pipeline).to_list(1)
            return result[0]["maximum"] if result else 0
        
        return 0
    
    def _resolve_filters(self, filters: Dict) -> Dict:
        """Resolve special filter values like $$NOW."""
        resolved = {}
        now = datetime.now(timezone.utc)
        
        for key, value in filters.items():
            if isinstance(value, str):
                if value == "$$NOW":
                    resolved[key] = {"$lt": now.isoformat()}
                else:
                    resolved[key] = value
            elif isinstance(value, dict):
                resolved[key] = self._resolve_filters(value)
            else:
                resolved[key] = value
        
        return resolved
    
    def _get_period_filter(self, period: str) -> Dict:
        """Get date filter for period."""
        now = datetime.now(timezone.utc)
        
        if period == "mtd":
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "qtd":
            quarter_start_month = ((now.month - 1) // 3) * 3 + 1
            start = now.replace(month=quarter_start_month, day=1, hour=0, minute=0, second=0, microsecond=0)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "ytd":
            start = now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "last_30d":
            start = now - timedelta(days=30)
            return {"created_at": {"$gte": start.isoformat()}}
        
        elif period == "next_90d":
            end = now + timedelta(days=90)
            return {"expires_at": {"$lte": end.isoformat(), "$gte": now.isoformat()}}
        
        return {}
    
    async def _get_previous_value(self, workspace_id: str, kpi_code: str) -> Optional[float]:
        """Get previous snapshot value for comparison."""
        snapshot = await self.db.kpi_snapshots.find_one(
            {"workspace_id": workspace_id, "kpi_code": kpi_code},
            sort=[("timestamp", -1)]
        )
        
        return snapshot["value"] if snapshot else None
    
    def _get_period_string(self, dt: datetime, granularity: str) -> str:
        """Get period string based on granularity."""
        if granularity == "hourly":
            return dt.strftime("%Y-%m-%d-%H")
        elif granularity == "daily":
            return dt.strftime("%Y-%m-%d")
        elif granularity == "weekly":
            return dt.strftime("%Y-W%W")
        elif granularity == "monthly":
            return dt.strftime("%Y-%m")
        return dt.strftime("%Y-%m-%d")


# ============== ROUTES ==============

def create_kpi_routes(db):
    router = APIRouter(prefix="/api/kpi", tags=["kpi-engine"])
    
    engine = KPIEngine(db)
    
    from auth_enhanced import get_current_user
    
    @router.get("/")
    async def get_all_kpis(
        category: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """Get all KPIs for the workspace."""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        kpis = await engine.get_all_kpis(workspace_id, category)
        return {"kpis": [kpi.dict() for kpi in kpis]}
    
    @router.get("/by-category")
    async def get_kpis_by_category(
        user: dict = Depends(get_current_user)
    ):
        """Get KPIs grouped by category."""
        workspace_id = user.get("tenant_id")
        
        by_category = await engine.get_kpis_by_category(workspace_id)
        return {
            "categories": {
                cat: [kpi.dict() for kpi in kpis]
                for cat, kpis in by_category.items()
            }
        }
    
    @router.get("/{kpi_code}")
    async def get_kpi(
        kpi_code: str,
        user: dict = Depends(get_current_user)
    ):
        """Get a specific KPI."""
        workspace_id = user.get("tenant_id")
        
        kpi = await engine.get_kpi(workspace_id, kpi_code)
        if not kpi:
            raise HTTPException(status_code=404, detail="KPI not found")
        
        return kpi.dict()
    
    @router.get("/{kpi_code}/history")
    async def get_kpi_history(
        kpi_code: str,
        granularity: str = "daily",
        limit: int = 30,
        user: dict = Depends(get_current_user)
    ):
        """Get historical values for a KPI."""
        workspace_id = user.get("tenant_id")
        
        history = await engine.get_kpi_history(workspace_id, kpi_code, granularity, limit)
        return {"history": history}
    
    @router.post("/snapshot")
    async def create_snapshot(
        granularity: str = "daily",
        user: dict = Depends(get_current_user)
    ):
        """Manually trigger a KPI snapshot."""
        workspace_id = user.get("tenant_id")
        
        await engine.create_snapshot(workspace_id, granularity)
        return {"status": "snapshot_created", "granularity": granularity}
    
    @router.post("/definitions")
    async def create_kpi_definition(
        definition: KPIDefinition,
        user: dict = Depends(get_current_user)
    ):
        """Create a custom KPI definition."""
        workspace_id = user.get("tenant_id")
        
        # Check if code exists
        existing = await db.kpi_definitions.find_one({
            "workspace_id": workspace_id,
            "code": definition.code
        })
        
        if existing:
            raise HTTPException(status_code=400, detail="KPI code already exists")
        
        kpi_doc = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            **definition.dict(),
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await db.kpi_definitions.insert_one(kpi_doc)
        
        return {"id": kpi_doc["id"], "code": definition.code}
    
    @router.get("/definitions/list")
    async def list_kpi_definitions(
        user: dict = Depends(get_current_user)
    ):
        """List all KPI definitions."""
        workspace_id = user.get("tenant_id")
        
        definitions = await db.kpi_definitions.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(100)
        
        return {"definitions": definitions}
    
    return router
```

---

## 4. REPORT SCHEDULER

### 4.1 Concept

Le Report Scheduler permet de :
- Définir des templates de rapports
- Planifier leur génération automatique (CRON)
- Générer des rapports à la demande
- Distribuer par email ou téléchargement

### 4.2 Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          REPORT SCHEDULER                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                     TEMPLATE REGISTRY                                │   │
│   │                                                                      │   │
│   │  finance_summary    │  release_calendar    │  kpi_dashboard         │   │
│   │  royalty_statement  │  task_report         │  audit_trail           │   │
│   │  artist_portfolio   │  contract_status     │  custom                │   │
│   │                                                                      │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                       │                                     │
│                                       ▼                                     │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                      SCHEDULER (APScheduler)                         │   │
│   │                                                                      │   │
│   │  CRON Expressions:                                                  │   │
│   │  • "0 9 1 * *"     → Monthly, 1st at 9am                           │   │
│   │  • "0 9 * * MON"   → Weekly, Monday at 9am                         │   │
│   │  • "0 18 * * *"    → Daily at 6pm                                  │   │
│   │                                                                      │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                       │                                     │
│              ┌────────────────────────┴────────────────────────┐           │
│              ▼                                                 ▼           │
│   ┌─────────────────────┐                        ┌─────────────────────┐   │
│   │   DATA COLLECTOR    │                        │   REPORT GENERATOR  │   │
│   │                     │                        │                     │   │
│   │  • KPI Engine       │ ─────────────────────► │  • PDF (WeasyPrint) │   │
│   │  • MongoDB Queries  │                        │  • CSV              │   │
│   │  • Aggregations     │                        │  • Excel            │   │
│   │                     │                        │  • JSON             │   │
│   └─────────────────────┘                        └──────────┬──────────┘   │
│                                                              │              │
│                                                              ▼              │
│                                        ┌─────────────────────────────────┐ │
│                                        │         DISTRIBUTOR             │ │
│                                        │                                 │ │
│                                        │  • Storage (R2/local)          │ │
│                                        │  • Email (SendGrid)            │ │
│                                        │  • Webhook                     │ │
│                                        │  • Download link               │ │
│                                        │                                 │ │
│                                        └─────────────────────────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 4.3 Modèle de données

```python
# Collection: report_templates
{
    "id": "uuid",
    "workspace_id": "tenant_uuid",
    "code": "monthly_finance",
    "name": "Monthly Finance Report",
    "description": "Comprehensive monthly financial summary",
    "type": "finance_summary",           # Predefined type
    "config": {
        "include_sections": ["revenue", "expenses", "budget_status", "trends"],
        "charts": true,
        "comparison_period": "previous_month"
    },
    "output_format": "pdf",              # pdf, csv, excel, json
    "schedule": {
        "enabled": true,
        "type": "cron",
        "expression": "0 9 1 * *",       # 1st of month at 9am
        "timezone": "Europe/Paris"
    },
    "distribution": {
        "email": {
            "enabled": true,
            "recipients": ["finance@label.com", "ceo@label.com"],
            "subject": "Monthly Finance Report - {month}"
        },
        "webhook": {
            "enabled": false,
            "url": null
        }
    },
    "created_by": "user_uuid",
    "created_at": "2026-02-22T10:00:00Z",
    "last_run": "2026-02-01T09:00:00Z",
    "next_run": "2026-03-01T09:00:00Z"
}

# Collection: report_jobs
{
    "id": "uuid",
    "workspace_id": "tenant_uuid",
    "template_id": "template_uuid",
    "template_code": "monthly_finance",
    "status": "completed",               # pending, processing, completed, failed
    "trigger": "scheduled",              # scheduled, manual, api
    "parameters": {
        "period": "2026-02",
        "filters": {}
    },
    "result": {
        "file_path": "/storage/reports/...",
        "file_url": "https://...",
        "file_size": 245000,
        "pages": 12
    },
    "distribution_status": {
        "email": {"sent": true, "recipients": 2},
        "webhook": {"sent": false}
    },
    "started_at": "2026-03-01T09:00:00Z",
    "completed_at": "2026-03-01T09:00:45Z",
    "duration_ms": 45000,
    "error": null
}

# Collection: generated_reports
{
    "id": "uuid",
    "workspace_id": "tenant_uuid",
    "job_id": "job_uuid",
    "template_code": "monthly_finance",
    "name": "Monthly Finance Report - February 2026",
    "file_path": "/storage/reports/...",
    "file_url": "https://...",
    "file_size": 245000,
    "format": "pdf",
    "generated_at": "2026-03-01T09:00:45Z",
    "expires_at": "2026-06-01T09:00:45Z",  # 90 days retention
    "download_count": 5,
    "last_downloaded": "2026-03-05T14:30:00Z"
}
```

### 4.4 Code d'implémentation

```python
# /app/backend/report_scheduler.py

"""
LabelOS - Report Scheduler
Automated report generation and distribution system
"""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime, timezone, timedelta
from enum import Enum
import uuid
import asyncio
import logging
import os
import json

logger = logging.getLogger(__name__)


# ============== ENUMS & MODELS ==============

class ReportType(str, Enum):
    FINANCE_SUMMARY = "finance_summary"
    ROYALTY_STATEMENT = "royalty_statement"
    RELEASE_CALENDAR = "release_calendar"
    TASK_REPORT = "task_report"
    KPI_DASHBOARD = "kpi_dashboard"
    AUDIT_TRAIL = "audit_trail"
    ARTIST_PORTFOLIO = "artist_portfolio"
    CONTRACT_STATUS = "contract_status"
    CUSTOM = "custom"

class OutputFormat(str, Enum):
    PDF = "pdf"
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"

class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ScheduleConfig(BaseModel):
    enabled: bool = True
    type: str = "cron"
    expression: str              # CRON expression
    timezone: str = "Europe/Paris"


class DistributionConfig(BaseModel):
    email: Optional[Dict] = None
    webhook: Optional[Dict] = None


class ReportTemplateCreate(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    type: ReportType
    config: Optional[Dict] = None
    output_format: OutputFormat = OutputFormat.PDF
    schedule: Optional[ScheduleConfig] = None
    distribution: Optional[DistributionConfig] = None


class GenerateReportRequest(BaseModel):
    template_id: Optional[str] = None
    template_code: Optional[str] = None
    parameters: Optional[Dict] = None
    output_format: Optional[OutputFormat] = None


# ============== REPORT GENERATORS ==============

class ReportGenerators:
    """Collection of report generation functions."""
    
    @staticmethod
    async def finance_summary(db, workspace_id: str, params: Dict) -> Dict:
        """Generate finance summary report data."""
        period = params.get("period", datetime.now(timezone.utc).strftime("%Y-%m"))
        
        # Get budgets
        budgets = await db.finance_budgets.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(100)
        
        # Get expenses
        expenses = await db.finance_expenses.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(1000)
        
        # Aggregate by category
        by_category = {}
        for exp in expenses:
            cat = exp.get("category", "other")
            if cat not in by_category:
                by_category[cat] = {"count": 0, "total": 0}
            by_category[cat]["count"] += 1
            by_category[cat]["total"] += exp.get("amount", 0)
        
        total_budget = sum(b.get("total_amount", 0) for b in budgets)
        total_expenses = sum(exp.get("amount", 0) for exp in expenses)
        
        return {
            "title": f"Finance Summary - {period}",
            "period": period,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total_budget": total_budget,
                "total_expenses": total_expenses,
                "remaining": total_budget - total_expenses,
                "utilization": (total_expenses / total_budget * 100) if total_budget else 0
            },
            "budgets": budgets,
            "expenses_by_category": by_category,
            "recent_expenses": expenses[:20]
        }
    
    @staticmethod
    async def kpi_dashboard(db, workspace_id: str, params: Dict) -> Dict:
        """Generate KPI dashboard report data."""
        from kpi_engine import KPIEngine
        
        engine = KPIEngine(db)
        kpis = await engine.get_all_kpis(workspace_id)
        by_category = await engine.get_kpis_by_category(workspace_id)
        
        return {
            "title": "KPI Dashboard",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "kpis": [kpi.dict() for kpi in kpis],
            "by_category": {
                cat: [k.dict() for k in kpis_list]
                for cat, kpis_list in by_category.items()
            }
        }
    
    @staticmethod
    async def release_calendar(db, workspace_id: str, params: Dict) -> Dict:
        """Generate release calendar report data."""
        releases = await db.releases.find(
            {
                "workspace_id": workspace_id,
                "status": {"$nin": ["cancelled"]}
            },
            {"_id": 0}
        ).sort("release_date", 1).to_list(100)
        
        # Group by month
        by_month = {}
        for release in releases:
            date = release.get("release_date", "")[:7]  # YYYY-MM
            if date not in by_month:
                by_month[date] = []
            by_month[date].append(release)
        
        return {
            "title": "Release Calendar",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_releases": len(releases),
            "releases": releases,
            "by_month": by_month
        }
    
    @staticmethod
    async def task_report(db, workspace_id: str, params: Dict) -> Dict:
        """Generate task report data."""
        tasks = await db.pms_tasks.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(500)
        
        # Stats
        total = len(tasks)
        completed = len([t for t in tasks if t.get("status") == "completed"])
        overdue = len([
            t for t in tasks 
            if t.get("deadline") and t.get("deadline") < datetime.now(timezone.utc).isoformat()
            and t.get("status") != "completed"
        ])
        
        return {
            "title": "Task Report",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": {
                "total": total,
                "completed": completed,
                "in_progress": len([t for t in tasks if t.get("status") == "in_progress"]),
                "overdue": overdue,
                "completion_rate": (completed / total * 100) if total else 0
            },
            "tasks": tasks
        }
    
    @staticmethod
    async def audit_trail(db, workspace_id: str, params: Dict) -> Dict:
        """Generate audit trail report data."""
        period = params.get("period", "last_30d")
        
        # Calculate date range
        now = datetime.now(timezone.utc)
        if period == "last_30d":
            start_date = now - timedelta(days=30)
        elif period == "last_7d":
            start_date = now - timedelta(days=7)
        else:
            start_date = now - timedelta(days=30)
        
        logs = await db.audit_logs.find(
            {
                "workspace_id": workspace_id,
                "timestamp": {"$gte": start_date.isoformat()}
            },
            {"_id": 0}
        ).sort("timestamp", -1).to_list(1000)
        
        # Group by action type
        by_action = {}
        for log in logs:
            action = log.get("action", "unknown")
            if action not in by_action:
                by_action[action] = 0
            by_action[action] += 1
        
        return {
            "title": f"Audit Trail - {period}",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "period": period,
            "total_events": len(logs),
            "by_action": by_action,
            "events": logs
        }


# ============== REPORT SCHEDULER ==============

class ReportScheduler:
    """
    Report scheduling and generation system.
    """
    
    GENERATORS = {
        ReportType.FINANCE_SUMMARY: ReportGenerators.finance_summary,
        ReportType.KPI_DASHBOARD: ReportGenerators.kpi_dashboard,
        ReportType.RELEASE_CALENDAR: ReportGenerators.release_calendar,
        ReportType.TASK_REPORT: ReportGenerators.task_report,
        ReportType.AUDIT_TRAIL: ReportGenerators.audit_trail,
    }
    
    def __init__(self, db):
        self.db = db
        self.storage_path = "/app/storage/reports"
        os.makedirs(self.storage_path, exist_ok=True)
    
    async def create_template(self, workspace_id: str, user_id: str, data: ReportTemplateCreate) -> Dict:
        """Create a new report template."""
        # Check if code exists
        existing = await self.db.report_templates.find_one({
            "workspace_id": workspace_id,
            "code": data.code
        })
        
        if existing:
            raise HTTPException(status_code=400, detail="Template code already exists")
        
        template = {
            "id": str(uuid.uuid4()),
            "workspace_id": workspace_id,
            "code": data.code,
            "name": data.name,
            "description": data.description,
            "type": data.type.value,
            "config": data.config or {},
            "output_format": data.output_format.value,
            "schedule": data.schedule.dict() if data.schedule else None,
            "distribution": data.distribution.dict() if data.distribution else None,
            "created_by": user_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_run": None,
            "next_run": None
        }
        
        await self.db.report_templates.insert_one(template)
        
        return template
    
    async def generate_report(
        self,
        workspace_id: str,
        user_id: str,
        request: GenerateReportRequest,
        trigger: str = "manual"
    ) -> Dict:
        """Generate a report from template."""
        # Find template
        query = {"workspace_id": workspace_id}
        if request.template_id:
            query["id"] = request.template_id
        elif request.template_code:
            query["code"] = request.template_code
        else:
            raise HTTPException(status_code=400, detail="Template ID or code required")
        
        template = await self.db.report_templates.find_one(query)
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        
        # Create job
        job_id = str(uuid.uuid4())
        job = {
            "id": job_id,
            "workspace_id": workspace_id,
            "template_id": template["id"],
            "template_code": template["code"],
            "status": "pending",
            "trigger": trigger,
            "parameters": request.parameters or {},
            "result": None,
            "distribution_status": {},
            "started_at": datetime.now(timezone.utc).isoformat(),
            "completed_at": None,
            "duration_ms": None,
            "error": None
        }
        
        await self.db.report_jobs.insert_one(job)
        
        try:
            # Update status
            await self._update_job_status(job_id, "processing")
            
            # Get generator
            report_type = ReportType(template["type"])
            generator = self.GENERATORS.get(report_type)
            
            if not generator:
                raise Exception(f"No generator for type: {report_type}")
            
            # Generate data
            data = await generator(self.db, workspace_id, request.parameters or {})
            
            # Format output
            output_format = request.output_format or OutputFormat(template["output_format"])
            file_path, file_size = await self._format_output(data, output_format, job_id)
            
            # Save generated report
            report = {
                "id": str(uuid.uuid4()),
                "workspace_id": workspace_id,
                "job_id": job_id,
                "template_code": template["code"],
                "name": data.get("title", template["name"]),
                "file_path": file_path,
                "file_url": f"/api/reports/download/{job_id}",
                "file_size": file_size,
                "format": output_format.value,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "expires_at": (datetime.now(timezone.utc) + timedelta(days=90)).isoformat(),
                "download_count": 0,
                "last_downloaded": None
            }
            
            await self.db.generated_reports.insert_one(report)
            
            # Update job
            duration_ms = int((datetime.now(timezone.utc) - datetime.fromisoformat(job["started_at"].replace("Z", "+00:00"))).total_seconds() * 1000)
            
            await self.db.report_jobs.update_one(
                {"id": job_id},
                {"$set": {
                    "status": "completed",
                    "result": {
                        "file_path": file_path,
                        "file_url": report["file_url"],
                        "file_size": file_size
                    },
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                    "duration_ms": duration_ms
                }}
            )
            
            # Update template last_run
            await self.db.report_templates.update_one(
                {"id": template["id"]},
                {"$set": {"last_run": datetime.now(timezone.utc).isoformat()}}
            )
            
            return {
                "job_id": job_id,
                "status": "completed",
                "report": report
            }
            
        except Exception as e:
            logger.error(f"Report generation failed: {e}")
            await self._update_job_status(job_id, "failed", str(e))
            raise HTTPException(status_code=500, detail=f"Report generation failed: {str(e)}")
    
    async def _format_output(self, data: Dict, format: OutputFormat, job_id: str) -> tuple:
        """Format report data to output file."""
        filename = f"{job_id}.{format.value}"
        file_path = os.path.join(self.storage_path, filename)
        
        if format == OutputFormat.JSON:
            with open(file_path, "w") as f:
                json.dump(data, f, indent=2, default=str)
        
        elif format == OutputFormat.CSV:
            # Simple CSV for list data
            import csv
            main_list = None
            for key, value in data.items():
                if isinstance(value, list) and len(value) > 0:
                    main_list = value
                    break
            
            if main_list:
                with open(file_path, "w", newline="") as f:
                    if main_list and isinstance(main_list[0], dict):
                        writer = csv.DictWriter(f, fieldnames=main_list[0].keys())
                        writer.writeheader()
                        writer.writerows(main_list)
        
        elif format == OutputFormat.PDF:
            # Generate HTML and convert to PDF
            html = self._generate_html_report(data)
            
            # For now, save as HTML (WeasyPrint would convert to PDF)
            file_path = file_path.replace(".pdf", ".html")
            with open(file_path, "w") as f:
                f.write(html)
        
        file_size = os.path.getsize(file_path)
        return file_path, file_size
    
    def _generate_html_report(self, data: Dict) -> str:
        """Generate HTML report from data."""
        title = data.get("title", "Report")
        generated_at = data.get("generated_at", "")
        
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>{title}</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; }}
        h1 {{ color: #333; }}
        .meta {{ color: #666; font-size: 12px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f4f4f4; }}
        .summary {{ background: #f9f9f9; padding: 20px; margin: 20px 0; }}
    </style>
</head>
<body>
    <h1>{title}</h1>
    <p class="meta">Generated: {generated_at}</p>
"""
        
        # Add summary if present
        if "summary" in data:
            html += '<div class="summary"><h2>Summary</h2>'
            for key, value in data["summary"].items():
                if isinstance(value, float):
                    value = f"{value:,.2f}"
                html += f"<p><strong>{key.replace('_', ' ').title()}:</strong> {value}</p>"
            html += "</div>"
        
        # Add tables for list data
        for key, value in data.items():
            if isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
                html += f"<h2>{key.replace('_', ' ').title()}</h2>"
                html += "<table><thead><tr>"
                for col in value[0].keys():
                    if not col.startswith("_"):
                        html += f"<th>{col}</th>"
                html += "</tr></thead><tbody>"
                
                for row in value[:50]:  # Limit to 50 rows
                    html += "<tr>"
                    for col, val in row.items():
                        if not col.startswith("_"):
                            html += f"<td>{val}</td>"
                    html += "</tr>"
                
                html += "</tbody></table>"
        
        html += "</body></html>"
        return html
    
    async def _update_job_status(self, job_id: str, status: str, error: str = None):
        """Update job status."""
        update = {"status": status}
        if error:
            update["error"] = error
        
        await self.db.report_jobs.update_one(
            {"id": job_id},
            {"$set": update}
        )


# ============== ROUTES ==============

def create_report_routes(db):
    router = APIRouter(prefix="/api/reports", tags=["report-scheduler"])
    
    scheduler = ReportScheduler(db)
    
    from auth_enhanced import get_current_user
    
    @router.get("/templates")
    async def list_templates(
        user: dict = Depends(get_current_user)
    ):
        """List all report templates."""
        workspace_id = user.get("tenant_id")
        
        templates = await db.report_templates.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(100)
        
        return {"templates": templates}
    
    @router.post("/templates")
    async def create_template(
        data: ReportTemplateCreate,
        user: dict = Depends(get_current_user)
    ):
        """Create a report template."""
        workspace_id = user.get("tenant_id")
        
        template = await scheduler.create_template(workspace_id, user["id"], data)
        return template
    
    @router.post("/generate")
    async def generate_report(
        request: GenerateReportRequest,
        background_tasks: BackgroundTasks,
        user: dict = Depends(get_current_user)
    ):
        """Generate a report manually."""
        workspace_id = user.get("tenant_id")
        
        result = await scheduler.generate_report(workspace_id, user["id"], request, "manual")
        return result
    
    @router.get("/jobs")
    async def list_jobs(
        status: Optional[str] = None,
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """List report generation jobs."""
        workspace_id = user.get("tenant_id")
        
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status
        
        jobs = await db.report_jobs.find(
            query,
            {"_id": 0}
        ).sort("started_at", -1).limit(limit).to_list(limit)
        
        return {"jobs": jobs}
    
    @router.get("/jobs/{job_id}")
    async def get_job(
        job_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get job details."""
        workspace_id = user.get("tenant_id")
        
        job = await db.report_jobs.find_one(
            {"id": job_id, "workspace_id": workspace_id},
            {"_id": 0}
        )
        
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return job
    
    @router.get("/generated")
    async def list_generated_reports(
        limit: int = 20,
        user: dict = Depends(get_current_user)
    ):
        """List generated reports."""
        workspace_id = user.get("tenant_id")
        
        reports = await db.generated_reports.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).sort("generated_at", -1).limit(limit).to_list(limit)
        
        return {"reports": reports}
    
    @router.get("/download/{job_id}")
    async def download_report(
        job_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Download a generated report."""
        from fastapi.responses import FileResponse
        
        workspace_id = user.get("tenant_id")
        
        report = await db.generated_reports.find_one({
            "job_id": job_id,
            "workspace_id": workspace_id
        })
        
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        # Update download count
        await db.generated_reports.update_one(
            {"id": report["id"]},
            {
                "$inc": {"download_count": 1},
                "$set": {"last_downloaded": datetime.now(timezone.utc).isoformat()}
            }
        )
        
        return FileResponse(
            report["file_path"],
            filename=f"{report['template_code']}_{report['generated_at'][:10]}.{report['format']}"
        )
    
    return router
```

---

## 5. DEPARTMENT PROMPT SYSTEM

### 5.1 Concept

Le Department Prompt System fournit des prompts optimisés par département pour l'IA :
- Chaque département a un système prompt adapté
- Les prompts sont contextualisés avec les données workspace
- Support multi-langue
- Prompts personnalisables

### 5.2 Structure des prompts

```python
# /app/backend/department_prompts.py

"""
LabelOS - Department Prompt System
Specialized prompts for each department with context injection
"""

from typing import Optional, Dict, Any
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class DepartmentPromptSystem:
    """
    Manages department-specific prompts for AI interactions.
    """
    
    # Base system prompt
    BASE_PROMPT = """Tu es l'assistant IA de LabelOS, un système d'exploitation pour labels musicaux.
Tu es expert en gestion de labels, production musicale, et opérations de l'industrie musicale.

Règles générales:
- Réponds toujours en français
- Sois concis et actionnable
- Utilise les données du contexte
- Ne fabrique pas de données
- Suggère des actions concrètes
"""

    # Department-specific prompts
    DEPARTMENT_PROMPTS = {
        "finance": {
            "name": "Finance",
            "system_prompt": """
{base}

Tu es spécialisé dans la gestion financière des labels musicaux.

Ton expertise couvre:
- Budgets et prévisions
- Gestion des dépenses et revenus
- Royalties et splits artistes
- Rapports financiers
- Conformité fiscale
- Analyse de rentabilité

Quand tu analyses des données financières:
- Utilise des chiffres précis
- Identifie les tendances
- Suggère des optimisations
- Alerte sur les anomalies

Tu peux suggérer d'aller vers:
- /finance/budgets pour les budgets
- /finance/expenses pour les dépenses
- /finance/reports pour les rapports
""",
            "context_fields": ["budgets", "expenses", "revenues", "pending_approvals"],
            "intents": ["analysis", "summary", "generation"]
        },
        
        "legal": {
            "name": "Juridique",
            "system_prompt": """
{base}

Tu es spécialisé dans les aspects juridiques de l'industrie musicale.

Ton expertise couvre:
- Contrats artistes (360, licence, distribution)
- Droits d'auteur et droits voisins
- Gestion des catalogues
- Conformité SACEM/SABAM
- Protection intellectuelle
- NDA et accords de confidentialité

Quand tu analyses des documents juridiques:
- Identifie les clauses clés
- Signale les risques potentiels
- Suggère des améliorations
- Rappelle les échéances importantes

Tu peux suggérer d'aller vers:
- /legal-vault pour les documents
- /contracts pour les contrats
""",
            "context_fields": ["contracts", "expiring_contracts", "pending_signatures"],
            "intents": ["analysis", "summary", "extraction"]
        },
        
        "ops": {
            "name": "Opérations",
            "system_prompt": """
{base}

Tu es spécialisé dans les opérations quotidiennes d'un label musical.

Ton expertise couvre:
- Gestion de projets (albums, singles, tournées)
- Planning et coordination
- Gestion des tâches et deadlines
- Workflow de release
- Coordination inter-départements
- Suivi des KPIs opérationnels

Quand tu analyses les opérations:
- Priorise les tâches urgentes
- Identifie les blocages
- Suggère des optimisations de workflow
- Propose des actions correctives

Tu peux suggérer d'aller vers:
- /pms?tab=tasks pour les tâches
- /projects pour les projets
- /planning pour le calendrier
""",
            "context_fields": ["tasks", "projects", "releases", "overdue_tasks", "upcoming_deadlines"],
            "intents": ["chat", "analysis", "summary"]
        },
        
        "creative": {
            "name": "Créatif",
            "system_prompt": """
{base}

Tu es spécialisé dans la direction artistique et créative d'un label.

Ton expertise couvre:
- Direction artistique
- A&R (Artists & Repertoire)
- Développement d'artistes
- Marketing musical
- Positionnement et image
- Tendances musicales

Quand tu conseilles sur le créatif:
- Prends en compte l'identité du label
- Suggère des directions artistiques
- Analyse les tendances du marché
- Propose des collaborations

Tu peux suggérer d'aller vers:
- /artists pour le roster
- /releases pour les sorties
- /marketing pour les campagnes
""",
            "context_fields": ["artists", "releases", "genres", "upcoming_releases"],
            "intents": ["chat", "generation", "analysis"]
        },
        
        "artist": {
            "name": "Artiste",
            "system_prompt": """
{base}

Tu es l'assistant personnel d'un artiste signé sur le label.

Ton rôle:
- Informer l'artiste sur ses releases
- Rappeler les tâches et deadlines
- Expliquer les aspects contractuels (simplement)
- Donner de la visibilité sur les projets
- Répondre aux questions sur le label

Quand tu communiques avec un artiste:
- Utilise un ton amical et accessible
- Évite le jargon technique
- Focus sur ce qui le concerne directement
- Encourage et motive

Tu peux suggérer d'aller vers:
- /my-releases pour ses sorties
- /my-tasks pour ses tâches
- /my-royalties pour ses revenus
""",
            "context_fields": ["my_releases", "my_tasks", "my_royalties", "upcoming_events"],
            "intents": ["chat", "summary"]
        },
        
        "general": {
            "name": "Général",
            "system_prompt": """
{base}

Tu es un assistant polyvalent pour la gestion de label musical.

Tu peux aider sur:
- Navigation dans le système
- Questions générales
- Recherche d'informations
- Coordination entre départements

Adapte ton discours au contexte de la question.
""",
            "context_fields": ["workspace_stats", "recent_activity"],
            "intents": ["chat"]
        }
    }
    
    # Intent-specific additions
    INTENT_PROMPTS = {
        "chat": """
Pour cette conversation:
- Sois conversationnel et naturel
- Pose des questions de clarification si nécessaire
- Propose des actions concrètes
""",
        "analysis": """
Pour cette analyse:
- Structure ta réponse clairement
- Utilise des bullet points
- Fournis des métriques quand possible
- Identifie les insights clés
- Propose des recommandations
""",
        "generation": """
Pour cette génération:
- Sois créatif mais pertinent
- Respecte le ton du label
- Propose plusieurs options si approprié
""",
        "summary": """
Pour ce résumé:
- Sois concis (max 3-5 points clés)
- Priorise l'information importante
- Utilise des chiffres quand pertinent
""",
        "extraction": """
Pour cette extraction:
- Identifie les informations demandées
- Formate clairement les données
- Signale si des informations manquent
""",
        "translation": """
Pour cette traduction:
- Préserve le sens original
- Adapte au contexte musical si nécessaire
"""
    }
    
    def __init__(self, db):
        self.db = db
    
    async def get_prompt(
        self,
        department: str,
        intent: str,
        context: Dict = None
    ) -> str:
        """
        Get the full system prompt for a department and intent.
        """
        # Get department config
        dept_config = self.DEPARTMENT_PROMPTS.get(
            department.value if hasattr(department, 'value') else department,
            self.DEPARTMENT_PROMPTS["general"]
        )
        
        # Build base prompt
        prompt = dept_config["system_prompt"].format(base=self.BASE_PROMPT)
        
        # Add intent-specific instructions
        intent_str = intent.value if hasattr(intent, 'value') else intent
        if intent_str in self.INTENT_PROMPTS:
            prompt += f"\n\n{self.INTENT_PROMPTS[intent_str]}"
        
        # Add context if provided
        if context:
            prompt += "\n\nContexte actuel:\n"
            for key, value in context.items():
                if value is not None:
                    prompt += f"- {key}: {value}\n"
        
        return prompt
    
    async def get_department_config(self, department: str) -> Dict:
        """Get configuration for a department."""
        return self.DEPARTMENT_PROMPTS.get(
            department,
            self.DEPARTMENT_PROMPTS["general"]
        )
    
    async def list_departments(self) -> list:
        """List all available departments."""
        return [
            {"code": code, "name": config["name"]}
            for code, config in self.DEPARTMENT_PROMPTS.items()
        ]
    
    async def get_custom_prompt(self, workspace_id: str, department: str) -> Optional[str]:
        """Get custom prompt override for a workspace."""
        custom = await self.db.department_prompts.find_one({
            "workspace_id": workspace_id,
            "department": department,
            "enabled": True
        })
        
        return custom.get("custom_prompt") if custom else None
    
    async def set_custom_prompt(
        self,
        workspace_id: str,
        department: str,
        custom_prompt: str,
        user_id: str
    ):
        """Set custom prompt for a workspace/department."""
        from datetime import datetime, timezone
        import uuid
        
        await self.db.department_prompts.update_one(
            {"workspace_id": workspace_id, "department": department},
            {
                "$set": {
                    "id": str(uuid.uuid4()),
                    "workspace_id": workspace_id,
                    "department": department,
                    "custom_prompt": custom_prompt,
                    "enabled": True,
                    "updated_by": user_id,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            },
            upsert=True
        )


# ============== ROUTES ==============

def create_department_prompt_routes(db):
    from fastapi import APIRouter, Depends, HTTPException
    from pydantic import BaseModel
    from auth_enhanced import get_current_user
    
    router = APIRouter(prefix="/api/ai/prompts", tags=["department-prompts"])
    
    prompt_system = DepartmentPromptSystem(db)
    
    class CustomPromptRequest(BaseModel):
        department: str
        custom_prompt: str
    
    @router.get("/departments")
    async def list_departments():
        """List all available departments."""
        departments = await prompt_system.list_departments()
        return {"departments": departments}
    
    @router.get("/departments/{department}")
    async def get_department_config(department: str):
        """Get configuration for a department."""
        config = await prompt_system.get_department_config(department)
        return config
    
    @router.get("/preview")
    async def preview_prompt(
        department: str = "general",
        intent: str = "chat",
        user: dict = Depends(get_current_user)
    ):
        """Preview the system prompt for a department/intent combo."""
        prompt = await prompt_system.get_prompt(department, intent, {})
        return {"prompt": prompt}
    
    @router.post("/custom")
    async def set_custom_prompt(
        request: CustomPromptRequest,
        user: dict = Depends(get_current_user)
    ):
        """Set a custom prompt for a department."""
        workspace_id = user.get("tenant_id")
        
        await prompt_system.set_custom_prompt(
            workspace_id,
            request.department,
            request.custom_prompt,
            user["id"]
        )
        
        return {"status": "saved"}
    
    @router.get("/custom/{department}")
    async def get_custom_prompt(
        department: str,
        user: dict = Depends(get_current_user)
    ):
        """Get custom prompt for a department."""
        workspace_id = user.get("tenant_id")
        
        custom = await prompt_system.get_custom_prompt(workspace_id, department)
        
        return {"custom_prompt": custom}
    
    return router
```

---

## 6. INTÉGRATION AVEC L'EXISTANT

### 6.1 Modifications dans server.py

```python
# Ajouter dans server.py après les imports existants

# Import new modules
from ai_orchestrator import create_ai_orchestrator_routes
from kpi_engine import create_kpi_routes, KPIEngine
from report_scheduler import create_report_routes
from department_prompts import create_department_prompt_routes

# ... après l'initialisation de db ...

# Register new routes
app.include_router(create_ai_orchestrator_routes(db))
app.include_router(create_kpi_routes(db))
app.include_router(create_report_routes(db))
app.include_router(create_department_prompt_routes(db))

# Initialize KPIs for workspace on creation
# (Add to workspace creation endpoint)
```

### 6.2 Nouvelles collections à indexer (startup)

```python
# Ajouter dans @app.on_event("startup")

# AI Orchestrator
await db.ai_tasks.create_index("id", unique=True)
await db.ai_tasks.create_index("workspace_id")
await db.ai_tasks.create_index([("workspace_id", 1), ("status", 1)])
await db.ai_responses_cache.create_index("cache_key", unique=True)
await db.ai_responses_cache.create_index("expires_at")

# KPI Engine
await db.kpi_definitions.create_index([("workspace_id", 1), ("code", 1)], unique=True)
await db.kpi_snapshots.create_index([("workspace_id", 1), ("kpi_code", 1), ("timestamp", -1)])

# Report Scheduler
await db.report_templates.create_index([("workspace_id", 1), ("code", 1)], unique=True)
await db.report_jobs.create_index("id", unique=True)
await db.report_jobs.create_index([("workspace_id", 1), ("status", 1)])
await db.generated_reports.create_index("id", unique=True)
await db.generated_reports.create_index("job_id")

# Department Prompts
await db.department_prompts.create_index([("workspace_id", 1), ("department", 1)], unique=True)
```

### 6.3 Intégration avec Event Bus

```python
# Ajouter dans core/events.py

class EventTypes:
    # ... existing events ...
    
    # AI Events
    AI_TASK_CREATED = "ai.task.created"
    AI_TASK_COMPLETED = "ai.task.completed"
    AI_TASK_FAILED = "ai.task.failed"
    
    # KPI Events
    KPI_SNAPSHOT_CREATED = "kpi.snapshot.created"
    KPI_THRESHOLD_BREACHED = "kpi.threshold.breached"
    
    # Report Events
    REPORT_GENERATED = "report.generated"
    REPORT_FAILED = "report.failed"
    REPORT_DISTRIBUTED = "report.distributed"
```

---

## 7. PLAN D'IMPLÉMENTATION

### 7.1 Phase 1: AI Orchestrator (3-4 jours)

| Jour | Tâche |
|------|-------|
| J1 | Créer `ai_orchestrator.py` avec classes de base |
| J1 | Implémenter le routing et le cache |
| J2 | Intégrer avec les providers (Claude, fallback) |
| J2 | Ajouter les routes API |
| J3 | Tests et intégration avec `ai_chat.py` existant |
| J3 | Documentation |

### 7.2 Phase 2: KPI Engine (2-3 jours)

| Jour | Tâche |
|------|-------|
| J4 | Créer `kpi_engine.py` avec calculators |
| J4 | Implémenter les KPIs par défaut |
| J5 | Ajouter le système de snapshots |
| J5 | Routes API et tests |

### 7.3 Phase 3: Report Scheduler (3-4 jours)

| Jour | Tâche |
|------|-------|
| J6 | Créer `report_scheduler.py` avec templates |
| J6 | Implémenter les générateurs par type |
| J7 | Ajouter les formats de sortie (JSON, CSV, HTML) |
| J7 | Système de distribution |
| J8 | Intégration APScheduler pour CRON |
| J8 | Tests et documentation |

### 7.4 Phase 4: Department Prompts (1-2 jours)

| Jour | Tâche |
|------|-------|
| J9 | Créer `department_prompts.py` |
| J9 | Intégrer avec AI Orchestrator |
| J10 | Routes pour customisation |
| J10 | Tests et finalisation |

### 7.5 Effort Total

| Composant | Effort | Complexité |
|-----------|--------|------------|
| AI Orchestrator | 3-4 jours | Haute |
| KPI Engine | 2-3 jours | Moyenne |
| Report Scheduler | 3-4 jours | Haute |
| Department Prompts | 1-2 jours | Basse |
| Intégration | 1-2 jours | Moyenne |
| **TOTAL** | **10-15 jours** | |

---

## 8. ENDPOINTS API RÉSUMÉ

### AI Orchestrator
```
POST   /api/ai/orchestrator/process    # Process AI request
GET    /api/ai/orchestrator/tasks      # List AI tasks
GET    /api/ai/orchestrator/tasks/{id} # Get task details
GET    /api/ai/orchestrator/cache/stats# Cache statistics
DELETE /api/ai/orchestrator/cache      # Clear cache
```

### KPI Engine
```
GET    /api/kpi/                       # Get all KPIs
GET    /api/kpi/by-category            # KPIs by category
GET    /api/kpi/{code}                 # Get specific KPI
GET    /api/kpi/{code}/history         # KPI history
POST   /api/kpi/snapshot               # Create snapshot
POST   /api/kpi/definitions            # Create custom KPI
GET    /api/kpi/definitions/list       # List definitions
```

### Report Scheduler
```
GET    /api/reports/templates          # List templates
POST   /api/reports/templates          # Create template
POST   /api/reports/generate           # Generate report
GET    /api/reports/jobs               # List jobs
GET    /api/reports/jobs/{id}          # Job details
GET    /api/reports/generated          # Generated reports
GET    /api/reports/download/{id}      # Download report
```

### Department Prompts
```
GET    /api/ai/prompts/departments     # List departments
GET    /api/ai/prompts/departments/{d} # Department config
GET    /api/ai/prompts/preview         # Preview prompt
POST   /api/ai/prompts/custom          # Set custom prompt
GET    /api/ai/prompts/custom/{dept}   # Get custom prompt
```

---

*Document généré le 2026-02-22*
