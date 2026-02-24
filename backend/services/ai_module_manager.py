# LabelOS Enterprise - AI Module Manager
# Structured AI modules with monitoring, logging, and budget control

import os
import uuid
import logging
import json
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from enum import Enum
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

# Configuration
AI_BUDGET_MONTHLY_LIMIT = int(os.environ.get("AI_BUDGET_MONTHLY_LIMIT", 1000))  # tokens in thousands
AI_ENABLED = os.environ.get("AI_ENABLED", "true").lower() == "true"


class AIModule(str, Enum):
    """AI Module identifiers"""
    EXECUTIVE = "ai_executive"      # Executive dashboard insights
    RISK = "ai_risk"                # Risk analysis and alerts
    CONTRACTS = "ai_contracts"      # Contract analysis
    KPI_DIGEST = "ai_kpi_digest"    # KPI summaries and reports
    CHAT = "ai_chat"                # General chat assistant


class AIModuleConfig:
    """Configuration for an AI module"""
    
    def __init__(
        self,
        module: AIModule,
        max_tokens_per_request: int = 4000,
        daily_request_limit: int = 100,
        monthly_token_budget: int = 100000,
        temperature: float = 0.7,
        model: str = "claude-3-5-sonnet-20241022"
    ):
        self.module = module
        self.max_tokens_per_request = max_tokens_per_request
        self.daily_request_limit = daily_request_limit
        self.monthly_token_budget = monthly_token_budget
        self.temperature = temperature
        self.model = model


# Module configurations
MODULE_CONFIGS = {
    AIModule.EXECUTIVE: AIModuleConfig(
        module=AIModule.EXECUTIVE,
        max_tokens_per_request=2000,
        daily_request_limit=50,
        monthly_token_budget=50000,
        temperature=0.5
    ),
    AIModule.RISK: AIModuleConfig(
        module=AIModule.RISK,
        max_tokens_per_request=3000,
        daily_request_limit=100,
        monthly_token_budget=100000,
        temperature=0.3
    ),
    AIModule.CONTRACTS: AIModuleConfig(
        module=AIModule.CONTRACTS,
        max_tokens_per_request=4000,
        daily_request_limit=30,
        monthly_token_budget=80000,
        temperature=0.2
    ),
    AIModule.KPI_DIGEST: AIModuleConfig(
        module=AIModule.KPI_DIGEST,
        max_tokens_per_request=2000,
        daily_request_limit=50,
        monthly_token_budget=50000,
        temperature=0.4
    ),
    AIModule.CHAT: AIModuleConfig(
        module=AIModule.CHAT,
        max_tokens_per_request=4000,
        daily_request_limit=200,
        monthly_token_budget=200000,
        temperature=0.7
    )
}


class AIUsageTracker:
    """Track AI usage per module, user, and workspace"""
    
    def __init__(self, db):
        self.db = db
        self.collection = db.ai_usage
    
    async def log_usage(
        self,
        module: AIModule,
        user_id: str,
        workspace_id: str,
        prompt_tokens: int,
        completion_tokens: int,
        model: str,
        request_id: str,
        success: bool,
        latency_ms: int,
        error: Optional[str] = None
    ):
        """Log AI usage for monitoring and billing"""
        record = {
            "id": str(uuid.uuid4()),
            "module": module.value,
            "user_id": user_id,
            "workspace_id": workspace_id,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
            "model": model,
            "request_id": request_id,
            "success": success,
            "latency_ms": latency_ms,
            "error": error,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "month": datetime.now(timezone.utc).strftime("%Y-%m")
        }
        await self.collection.insert_one(record)
        return record
    
    async def get_usage_stats(
        self,
        workspace_id: str,
        month: Optional[str] = None
    ) -> Dict:
        """Get usage statistics for a workspace"""
        month = month or datetime.now(timezone.utc).strftime("%Y-%m")
        
        pipeline = [
            {"$match": {"workspace_id": workspace_id, "month": month}},
            {"$group": {
                "_id": "$module",
                "total_requests": {"$sum": 1},
                "total_tokens": {"$sum": "$total_tokens"},
                "successful_requests": {"$sum": {"$cond": ["$success", 1, 0]}},
                "avg_latency_ms": {"$avg": "$latency_ms"}
            }}
        ]
        
        results = await self.collection.aggregate(pipeline).to_list(None)
        
        stats = {
            "month": month,
            "workspace_id": workspace_id,
            "modules": {},
            "total_tokens": 0,
            "total_requests": 0
        }
        
        for r in results:
            module = r["_id"]
            stats["modules"][module] = {
                "requests": r["total_requests"],
                "tokens": r["total_tokens"],
                "success_rate": r["successful_requests"] / r["total_requests"] if r["total_requests"] > 0 else 0,
                "avg_latency_ms": r["avg_latency_ms"]
            }
            stats["total_tokens"] += r["total_tokens"]
            stats["total_requests"] += r["total_requests"]
        
        return stats
    
    async def check_budget(
        self,
        module: AIModule,
        workspace_id: str
    ) -> tuple[bool, Dict]:
        """Check if workspace has budget for AI request"""
        month = datetime.now(timezone.utc).strftime("%Y-%m")
        
        # Get current usage
        pipeline = [
            {"$match": {"workspace_id": workspace_id, "month": month, "module": module.value}},
            {"$group": {
                "_id": None,
                "total_tokens": {"$sum": "$total_tokens"},
                "request_count": {"$sum": 1}
            }}
        ]
        
        result = await self.collection.aggregate(pipeline).to_list(1)
        
        config = MODULE_CONFIGS[module]
        current_usage = result[0] if result else {"total_tokens": 0, "request_count": 0}
        
        tokens_remaining = config.monthly_token_budget - current_usage.get("total_tokens", 0)
        requests_today = current_usage.get("request_count", 0)
        
        budget_info = {
            "module": module.value,
            "tokens_used": current_usage.get("total_tokens", 0),
            "tokens_limit": config.monthly_token_budget,
            "tokens_remaining": max(0, tokens_remaining),
            "requests_today": requests_today,
            "daily_limit": config.daily_request_limit
        }
        
        # Check limits
        if tokens_remaining <= 0:
            return False, {**budget_info, "reason": "Monthly token budget exceeded"}
        
        if requests_today >= config.daily_request_limit:
            return False, {**budget_info, "reason": "Daily request limit exceeded"}
        
        return True, budget_info


class AIKillSwitch:
    """Emergency kill switch for AI services"""
    
    def __init__(self, db):
        self.db = db
        self.collection = db.ai_config
    
    async def is_enabled(self, module: Optional[AIModule] = None) -> bool:
        """Check if AI (or specific module) is enabled"""
        if not AI_ENABLED:
            return False
        
        # Check global kill switch
        global_config = await self.collection.find_one({"type": "global"}, {"_id": 0})
        if global_config and not global_config.get("enabled", True):
            return False
        
        # Check module-specific kill switch
        if module:
            module_config = await self.collection.find_one(
                {"type": "module", "module": module.value},
                {"_id": 0}
            )
            if module_config and not module_config.get("enabled", True):
                return False
        
        return True
    
    async def disable(self, module: Optional[AIModule] = None, reason: str = ""):
        """Disable AI globally or for specific module"""
        if module:
            await self.collection.update_one(
                {"type": "module", "module": module.value},
                {"$set": {
                    "enabled": False,
                    "disabled_at": datetime.now(timezone.utc).isoformat(),
                    "reason": reason
                }},
                upsert=True
            )
            logger.warning(f"AI Module {module.value} DISABLED: {reason}")
        else:
            await self.collection.update_one(
                {"type": "global"},
                {"$set": {
                    "enabled": False,
                    "disabled_at": datetime.now(timezone.utc).isoformat(),
                    "reason": reason
                }},
                upsert=True
            )
            logger.warning(f"AI GLOBALLY DISABLED: {reason}")
    
    async def enable(self, module: Optional[AIModule] = None):
        """Re-enable AI globally or for specific module"""
        if module:
            await self.collection.update_one(
                {"type": "module", "module": module.value},
                {"$set": {"enabled": True, "enabled_at": datetime.now(timezone.utc).isoformat()}},
                upsert=True
            )
            logger.info(f"AI Module {module.value} ENABLED")
        else:
            await self.collection.update_one(
                {"type": "global"},
                {"$set": {"enabled": True, "enabled_at": datetime.now(timezone.utc).isoformat()}},
                upsert=True
            )
            logger.info("AI GLOBALLY ENABLED")


class AIPromptVersioning:
    """Version control for AI prompts"""
    
    def __init__(self, db):
        self.db = db
        self.collection = db.ai_prompts
    
    async def save_prompt(
        self,
        module: AIModule,
        prompt_name: str,
        prompt_template: str,
        version: str,
        author_id: str
    ):
        """Save a new prompt version"""
        record = {
            "id": str(uuid.uuid4()),
            "module": module.value,
            "name": prompt_name,
            "template": prompt_template,
            "version": version,
            "author_id": author_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "is_active": False
        }
        await self.collection.insert_one(record)
        return record
    
    async def get_active_prompt(
        self,
        module: AIModule,
        prompt_name: str
    ) -> Optional[Dict]:
        """Get the active version of a prompt"""
        return await self.collection.find_one(
            {"module": module.value, "name": prompt_name, "is_active": True},
            {"_id": 0}
        )
    
    async def activate_prompt(self, prompt_id: str):
        """Activate a specific prompt version"""
        prompt = await self.collection.find_one({"id": prompt_id}, {"_id": 0})
        if not prompt:
            raise ValueError("Prompt not found")
        
        # Deactivate other versions of same prompt
        await self.collection.update_many(
            {"module": prompt["module"], "name": prompt["name"]},
            {"$set": {"is_active": False}}
        )
        
        # Activate this version
        await self.collection.update_one(
            {"id": prompt_id},
            {"$set": {"is_active": True, "activated_at": datetime.now(timezone.utc).isoformat()}}
        )


# ================== AI MODULE MANAGER ==================

class AIModuleManager:
    """Central manager for all AI modules"""
    
    def __init__(self, db):
        self.db = db
        self.usage_tracker = AIUsageTracker(db)
        self.kill_switch = AIKillSwitch(db)
        self.prompt_versioning = AIPromptVersioning(db)
    
    async def can_execute(
        self,
        module: AIModule,
        workspace_id: str
    ) -> tuple[bool, Dict]:
        """Check if AI request can be executed"""
        # Check kill switch
        if not await self.kill_switch.is_enabled(module):
            return False, {"reason": "AI module is disabled", "module": module.value}
        
        # Check budget
        has_budget, budget_info = await self.usage_tracker.check_budget(module, workspace_id)
        if not has_budget:
            return False, budget_info
        
        return True, budget_info
    
    def get_config(self, module: AIModule) -> AIModuleConfig:
        """Get configuration for a module"""
        return MODULE_CONFIGS.get(module, MODULE_CONFIGS[AIModule.CHAT])
    
    async def get_status(self) -> Dict:
        """Get status of all AI modules"""
        status = {
            "global_enabled": await self.kill_switch.is_enabled(),
            "modules": {}
        }
        
        for module in AIModule:
            config = self.get_config(module)
            enabled = await self.kill_switch.is_enabled(module)
            status["modules"][module.value] = {
                "enabled": enabled,
                "model": config.model,
                "max_tokens": config.max_tokens_per_request,
                "daily_limit": config.daily_request_limit
            }
        
        return status


def create_ai_manager(db) -> AIModuleManager:
    """Factory function to create AI module manager"""
    return AIModuleManager(db)
