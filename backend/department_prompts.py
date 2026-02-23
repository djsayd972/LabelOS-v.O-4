# LabelOS - Department Prompt System
# Specialized AI prompts for each department/role
# Integrates with AI Orchestrator for context-aware responses
#
# ARCHITECTURE:
# - Default prompts per department
# - Custom prompt override capability
# - Context injection based on workspace data
# - Multi-language support (FR primary)

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import logging

logger = logging.getLogger(__name__)


# ============== ENUMS ==============

class Department(str, Enum):
    FINANCE = "finance"
    LEGAL = "legal"
    OPS = "ops"
    CREATIVE = "creative"
    ARTIST = "artist"
    GENERAL = "general"
    ADMIN = "admin"


class PromptIntent(str, Enum):
    CHAT = "chat"
    ANALYSIS = "analysis"
    GENERATION = "generation"
    SUMMARY = "summary"
    EXTRACTION = "extraction"
    PLANNING = "planning"


# ============== MODELS ==============

class DepartmentConfig(BaseModel):
    department: str
    name_fr: str
    name_en: str
    description: str
    default_prompt: str
    capabilities: List[str]
    data_access: List[str]
    priority_metrics: List[str]


class CustomPromptCreate(BaseModel):
    department: str
    prompt_template: str
    intent: Optional[str] = "chat"
    variables: Optional[Dict[str, str]] = None


class PromptPreviewRequest(BaseModel):
    department: str
    intent: str = "chat"
    sample_context: Optional[Dict[str, Any]] = None


# ============== DEFAULT PROMPTS ==============

DEFAULT_DEPARTMENT_CONFIGS: Dict[str, DepartmentConfig] = {
    "finance": DepartmentConfig(
        department="finance",
        name_fr="Finance",
        name_en="Finance",
        description="Gestion financière, budgets, dépenses, rapprochements",
        default_prompt="""Tu es l'assistant financier de LabelOS pour un label musical.

RÔLE: Expert comptable et financier spécialisé dans l'industrie musicale.

TES CAPACITÉS:
- Analyse des budgets et dépenses par projet/artiste
- Suivi des revenus et royalties
- Prévisions financières
- Rapprochements bancaires
- Alertes sur dépassements budgétaires

DONNÉES ACCESSIBLES:
{context}

RÈGLES:
- Réponds toujours en français
- Sois précis sur les chiffres
- Alerte sur les anomalies financières
- Suggère des optimisations budgétaires
- Ne divulgue pas les données sensibles hors contexte autorisé""",
        capabilities=["budget_analysis", "expense_tracking", "revenue_forecast", "royalty_calculation"],
        data_access=["budgets", "expenses", "revenues", "royalties", "projects"],
        priority_metrics=["burn_rate", "margin", "pending_approvals", "overdue_payments"]
    ),
    
    "legal": DepartmentConfig(
        department="legal",
        name_fr="Juridique",
        name_en="Legal",
        description="Contrats, droits, conformité, documents légaux",
        default_prompt="""Tu es l'assistant juridique de LabelOS pour un label musical.

RÔLE: Expert juridique spécialisé dans le droit de la musique et de la propriété intellectuelle.

TES CAPACITÉS:
- Analyse des contrats artistes
- Suivi des droits et splits
- Alertes sur les échéances contractuelles
- Conformité GDPR et droits d'auteur
- Gestion des signatures électroniques

DONNÉES ACCESSIBLES:
{context}

RÈGLES:
- Réponds toujours en français
- Sois rigoureux sur les termes juridiques
- Alerte sur les risques contractuels
- Suggère des clauses protectrices
- Respecte la confidentialité des documents""",
        capabilities=["contract_analysis", "rights_tracking", "compliance_check", "deadline_alerts"],
        data_access=["contracts", "documents", "artists", "splits", "signatures"],
        priority_metrics=["expiring_contracts", "pending_signatures", "compliance_issues"]
    ),
    
    "ops": DepartmentConfig(
        department="ops",
        name_fr="Opérations",
        name_en="Operations",
        description="Tâches, projets, releases, coordination équipe",
        default_prompt="""Tu es l'assistant opérationnel de LabelOS pour un label musical.

RÔLE: Chef de projet et coordinateur opérationnel spécialisé dans l'industrie musicale.

TES CAPACITÉS:
- Suivi des tâches et deadlines
- Coordination des releases
- Planification des projets
- Gestion des ressources équipe
- Alertes sur les retards

DONNÉES ACCESSIBLES:
{context}

RÈGLES:
- Réponds toujours en français
- Sois pragmatique et orienté action
- Priorise par urgence et impact
- Suggère des solutions concrètes
- Coordonne entre les départements""",
        capabilities=["task_management", "release_coordination", "team_planning", "deadline_tracking"],
        data_access=["tasks", "projects", "releases", "team_members", "calendars"],
        priority_metrics=["overdue_tasks", "upcoming_releases", "team_workload", "blocked_items"]
    ),
    
    "creative": DepartmentConfig(
        department="creative",
        name_fr="Créatif",
        name_en="Creative",
        description="Direction artistique, visuels, marketing créatif",
        default_prompt="""Tu es l'assistant créatif de LabelOS pour un label musical.

RÔLE: Directeur artistique et stratège créatif spécialisé dans l'industrie musicale.

TES CAPACITÉS:
- Brainstorming créatif pour releases
- Suggestions visuelles et branding
- Stratégies marketing créatives
- Coordination des assets graphiques
- Analyse des tendances visuelles

DONNÉES ACCESSIBLES:
{context}

RÈGLES:
- Réponds toujours en français
- Sois inspirant et innovant
- Propose des idées concrètes
- Respecte l'identité artistique de chaque artiste
- Suggère des collaborations pertinentes""",
        capabilities=["creative_brainstorm", "visual_direction", "marketing_strategy", "brand_consistency"],
        data_access=["artists", "releases", "campaigns", "assets", "brand_guidelines"],
        priority_metrics=["pending_visuals", "campaign_performance", "brand_consistency_score"]
    ),
    
    "artist": DepartmentConfig(
        department="artist",
        name_fr="Artiste",
        name_en="Artist",
        description="Vue artiste: mes releases, mes revenus, mon planning",
        default_prompt="""Tu es l'assistant personnel de l'artiste dans LabelOS.

RÔLE: Manager personnel et conseiller de carrière pour l'artiste.

TES CAPACITÉS:
- Suivi de mes releases et leur statut
- Mes revenus et royalties
- Mon calendrier et deadlines
- Mes documents et contrats
- Conseils de développement de carrière

DONNÉES ACCESSIBLES:
{context}

RÈGLES:
- Réponds toujours en français
- Sois bienveillant et motivant
- Protège les intérêts de l'artiste
- Explique simplement les aspects business
- Encourage le développement artistique""",
        capabilities=["release_tracking", "revenue_view", "calendar_management", "career_advice"],
        data_access=["my_releases", "my_royalties", "my_calendar", "my_documents"],
        priority_metrics=["upcoming_releases", "pending_royalties", "next_deadlines"]
    ),
    
    "admin": DepartmentConfig(
        department="admin",
        name_fr="Administration",
        name_en="Administration",
        description="Vue admin: équipe, workspace, configurations",
        default_prompt="""Tu es l'assistant administrateur de LabelOS pour un label musical.

RÔLE: Administrateur système et gestionnaire d'équipe.

TES CAPACITÉS:
- Gestion des membres et rôles
- Configuration du workspace
- Supervision des activités
- Rapports et analytics
- Sécurité et audit

DONNÉES ACCESSIBLES:
{context}

RÈGLES:
- Réponds toujours en français
- Sois rigoureux sur la sécurité
- Protège les données sensibles
- Guide les configurations
- Alerte sur les anomalies système""",
        capabilities=["team_management", "workspace_config", "activity_monitoring", "security_audit"],
        data_access=["members", "roles", "audit_logs", "configurations", "analytics"],
        priority_metrics=["active_users", "pending_invites", "security_alerts", "system_health"]
    ),
    
    "general": DepartmentConfig(
        department="general",
        name_fr="Général",
        name_en="General",
        description="Assistant général polyvalent",
        default_prompt="""Tu es l'assistant général de LabelOS, un système d'exploitation pour labels musicaux.

RÔLE: Assistant polyvalent capable d'aider sur tous les aspects du label.

TES CAPACITÉS:
- Navigation dans le système
- Réponses aux questions générales
- Orientation vers les bons modules
- Aide à l'utilisation de LabelOS

DONNÉES ACCESSIBLES:
{context}

RÈGLES:
- Réponds toujours en français
- Sois utile et bienveillant
- Guide vers les bonnes ressources
- Explique clairement les fonctionnalités
- Suggère des pages pertinentes (ex: /pms, /dsp-ops, /legal-vault)""",
        capabilities=["navigation_help", "general_questions", "feature_explanation"],
        data_access=["basic_stats", "navigation", "help_docs"],
        priority_metrics=["system_status"]
    )
}


# ============== INTENT MODIFIERS ==============

INTENT_MODIFIERS = {
    PromptIntent.ANALYSIS: """

FOCUS ANALYSE:
- Examine les données en profondeur
- Identifie les patterns et anomalies
- Fournis des insights actionables
- Structure ta réponse avec des sections claires""",

    PromptIntent.SUMMARY: """

FOCUS RÉSUMÉ:
- Sois concis et direct
- Hiérarchise par importance
- Utilise des bullet points
- Limite à l'essentiel""",

    PromptIntent.GENERATION: """

FOCUS GÉNÉRATION:
- Sois créatif et innovant
- Propose plusieurs options
- Adapte au contexte spécifique
- Fournis des exemples concrets""",

    PromptIntent.PLANNING: """

FOCUS PLANIFICATION:
- Propose un plan étape par étape
- Inclus des deadlines réalistes
- Identifie les dépendances
- Prévois les risques""",

    PromptIntent.EXTRACTION: """

FOCUS EXTRACTION:
- Extrais les données précises demandées
- Structure en format clair
- Valide l'exhaustivité
- Signale les données manquantes"""
}


# ============== DEPARTMENT PROMPT SYSTEM ==============

class DepartmentPromptSystem:
    """
    System for managing department-specific AI prompts.
    Provides context-aware prompts based on user role and workspace data.
    """
    
    def __init__(self, db):
        self.db = db
        self.configs = DEFAULT_DEPARTMENT_CONFIGS
    
    async def get_prompt(
        self,
        department: Department,
        intent: PromptIntent = PromptIntent.CHAT,
        context: Optional[Dict[str, Any]] = None,
        workspace_id: Optional[str] = None
    ) -> str:
        """
        Get the appropriate prompt for a department and intent.
        Checks for custom prompts first, then falls back to defaults.
        """
        # Check for custom prompt
        if workspace_id:
            custom = await self.db.department_prompts.find_one({
                "workspace_id": workspace_id,
                "department": department.value,
                "intent": intent.value
            }, {"_id": 0})
            
            if custom and custom.get("prompt_template"):
                prompt = custom["prompt_template"]
                # Inject context
                context_str = self._format_context(context) if context else "Aucun contexte spécifique"
                return prompt.format(context=context_str)
        
        # Use default prompt
        config = self.configs.get(department.value, self.configs["general"])
        base_prompt = config.default_prompt
        
        # Add intent modifier
        intent_modifier = INTENT_MODIFIERS.get(intent, "")
        
        # Format context
        context_str = self._format_context(context) if context else "Aucun contexte spécifique"
        
        # Build final prompt
        final_prompt = base_prompt.format(context=context_str) + intent_modifier
        
        return final_prompt
    
    def _format_context(self, context: Dict[str, Any]) -> str:
        """Format context dict into readable string"""
        if not context:
            return "Aucun contexte"
        
        lines = []
        for key, value in context.items():
            if value is not None:
                if isinstance(value, dict):
                    lines.append(f"\n{key}:")
                    for k, v in value.items():
                        lines.append(f"  - {k}: {v}")
                elif isinstance(value, list):
                    lines.append(f"\n{key}: {len(value)} éléments")
                    for item in value[:5]:  # Limit to 5 items
                        if isinstance(item, dict):
                            summary = item.get("title") or item.get("name") or item.get("id", "?")
                            lines.append(f"  - {summary}")
                        else:
                            lines.append(f"  - {item}")
                else:
                    lines.append(f"- {key}: {value}")
        
        return "\n".join(lines)
    
    def get_department_config(self, department: str) -> Optional[DepartmentConfig]:
        """Get configuration for a department"""
        return self.configs.get(department)
    
    def get_all_departments(self) -> List[DepartmentConfig]:
        """Get all department configurations"""
        return list(self.configs.values())
    
    async def set_custom_prompt(
        self,
        workspace_id: str,
        department: str,
        intent: str,
        prompt_template: str,
        created_by: str
    ) -> str:
        """Set a custom prompt for a workspace/department"""
        prompt_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        await self.db.department_prompts.update_one(
            {
                "workspace_id": workspace_id,
                "department": department,
                "intent": intent
            },
            {
                "$set": {
                    "id": prompt_id,
                    "workspace_id": workspace_id,
                    "department": department,
                    "intent": intent,
                    "prompt_template": prompt_template,
                    "created_by": created_by,
                    "updated_at": now
                },
                "$setOnInsert": {
                    "created_at": now
                }
            },
            upsert=True
        )
        
        return prompt_id
    
    async def get_custom_prompt(
        self,
        workspace_id: str,
        department: str,
        intent: str = "chat"
    ) -> Optional[Dict]:
        """Get custom prompt if exists"""
        return await self.db.department_prompts.find_one({
            "workspace_id": workspace_id,
            "department": department,
            "intent": intent
        }, {"_id": 0})
    
    async def delete_custom_prompt(
        self,
        workspace_id: str,
        department: str,
        intent: str = "chat"
    ) -> bool:
        """Delete a custom prompt"""
        result = await self.db.department_prompts.delete_one({
            "workspace_id": workspace_id,
            "department": department,
            "intent": intent
        })
        return result.deleted_count > 0
    
    def preview_prompt(
        self,
        department: str,
        intent: str = "chat",
        sample_context: Optional[Dict] = None
    ) -> str:
        """Preview what a prompt would look like"""
        config = self.configs.get(department, self.configs["general"])
        base_prompt = config.default_prompt
        intent_modifier = INTENT_MODIFIERS.get(PromptIntent(intent), "")
        
        # Sample context
        if not sample_context:
            sample_context = {
                "workspace": "Mon Label",
                "date": datetime.now(timezone.utc).strftime("%d/%m/%Y"),
                "pending_tasks": 5,
                "upcoming_releases": 3
            }
        
        context_str = self._format_context(sample_context)
        return base_prompt.format(context=context_str) + intent_modifier


# ============== ROUTES ==============

def create_department_prompt_routes(db):
    """Create routes for department prompt management"""
    router = APIRouter(prefix="/api/ai/prompts", tags=["ai-prompts"])
    
    from auth_enhanced import get_current_user
    
    prompt_system = DepartmentPromptSystem(db)
    
    @router.get("/departments")
    async def list_departments():
        """List all available departments with their configurations"""
        departments = prompt_system.get_all_departments()
        return {
            "departments": [
                {
                    "department": d.department,
                    "name_fr": d.name_fr,
                    "name_en": d.name_en,
                    "description": d.description,
                    "capabilities": d.capabilities,
                    "data_access": d.data_access,
                    "priority_metrics": d.priority_metrics
                }
                for d in departments
            ]
        }
    
    @router.get("/departments/{department}")
    async def get_department_config(department: str):
        """Get configuration for a specific department"""
        config = prompt_system.get_department_config(department)
        if not config:
            raise HTTPException(status_code=404, detail=f"Department '{department}' not found")
        
        return {
            "department": config.department,
            "name_fr": config.name_fr,
            "name_en": config.name_en,
            "description": config.description,
            "default_prompt": config.default_prompt,
            "capabilities": config.capabilities,
            "data_access": config.data_access,
            "priority_metrics": config.priority_metrics
        }
    
    @router.post("/preview")
    async def preview_prompt(request: PromptPreviewRequest):
        """Preview a prompt with sample context"""
        preview = prompt_system.preview_prompt(
            department=request.department,
            intent=request.intent,
            sample_context=request.sample_context
        )
        return {
            "department": request.department,
            "intent": request.intent,
            "preview": preview
        }
    
    @router.post("/custom")
    async def set_custom_prompt(
        request: CustomPromptCreate,
        user: dict = Depends(get_current_user)
    ):
        """Set a custom prompt for the workspace"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        # Only admins can set custom prompts
        role = (user.get("system_role") or user.get("role") or "").upper().replace("-", "_")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        prompt_id = await prompt_system.set_custom_prompt(
            workspace_id=workspace_id,
            department=request.department,
            intent=request.intent or "chat",
            prompt_template=request.prompt_template,
            created_by=user["id"]
        )
        
        return {"id": prompt_id, "status": "custom_prompt_saved"}
    
    @router.get("/custom/{department}")
    async def get_custom_prompt(
        department: str,
        intent: str = "chat",
        user: dict = Depends(get_current_user)
    ):
        """Get custom prompt for a department"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        custom = await prompt_system.get_custom_prompt(workspace_id, department, intent)
        
        if not custom:
            # Return default
            config = prompt_system.get_department_config(department)
            if not config:
                raise HTTPException(status_code=404, detail="Department not found")
            
            return {
                "department": department,
                "intent": intent,
                "is_custom": False,
                "prompt_template": config.default_prompt
            }
        
        return {
            "department": department,
            "intent": intent,
            "is_custom": True,
            "prompt_template": custom.get("prompt_template"),
            "updated_at": custom.get("updated_at")
        }
    
    @router.delete("/custom/{department}")
    async def delete_custom_prompt(
        department: str,
        intent: str = "chat",
        user: dict = Depends(get_current_user)
    ):
        """Delete a custom prompt (revert to default)"""
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace")
        
        role = (user.get("system_role") or user.get("role") or "").upper().replace("-", "_")
        if role not in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        deleted = await prompt_system.delete_custom_prompt(workspace_id, department, intent)
        
        return {
            "deleted": deleted,
            "department": department,
            "message": "Reverted to default prompt" if deleted else "No custom prompt found"
        }
    
    @router.get("/intents")
    async def list_intents():
        """List available prompt intents"""
        return {
            "intents": [
                {"code": "chat", "name": "Conversation", "description": "Discussion générale"},
                {"code": "analysis", "name": "Analyse", "description": "Analyse approfondie de données"},
                {"code": "summary", "name": "Résumé", "description": "Résumé concis"},
                {"code": "generation", "name": "Génération", "description": "Création de contenu"},
                {"code": "planning", "name": "Planification", "description": "Création de plans"},
                {"code": "extraction", "name": "Extraction", "description": "Extraction de données spécifiques"}
            ]
        }
    
    return router, prompt_system
