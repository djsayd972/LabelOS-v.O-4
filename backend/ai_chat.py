# LabelOS - AI Chat Assistant Module
# Conversational AI powered by Claude Sonnet 4.5 via External API
# Context-aware responses based on user role and workspace data
#
# ARCHITECTURE CONSTRAINT:
# - API-only mode: No local model loading
# - No tokenizers, no HuggingFace, no local inference
# - Timeout protection: 30s max per request
# - Graceful degradation: Fallback responses if API fails
# - Memory: 1Gi RAM max (Kubernetes constraint)

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
import uuid
import os
import asyncio
import logging
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logger = logging.getLogger(__name__)

ai_chat_router = APIRouter(prefix="/api/ai", tags=["ai-chat"])
security = HTTPBearer(auto_error=False)

# Get the LLM API Key from environment
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")

# Configuration constants
AI_REQUEST_TIMEOUT = 30  # seconds
AI_MAX_RETRIES = 2
AI_FALLBACK_ENABLED = True


# ============== FALLBACK RESPONSES ==============

class FallbackResponses:
    """Graceful degradation responses when AI API fails"""
    
    GENERIC = """Je suis temporairement indisponible. En attendant, voici ce que vous pouvez faire :

- **Tâches** : Consultez /pms?tab=tasks pour voir vos tâches
- **Releases** : Allez sur /dsp-ops pour gérer vos releases
- **Équipe** : Visitez /team-matrix pour voir l'équipe
- **Documents** : Accédez à /legal-vault pour vos fichiers

L'assistant sera de retour sous peu."""

    TIMEOUT = """La réponse prend trop de temps. Voici quelques raccourcis utiles :

- 📋 Mes tâches : /pms?tab=tasks&filter=mine
- 🎵 Releases : /dsp-ops
- 👥 Équipe : /team-matrix
- 📁 Documents : /legal-vault

Réessayez dans quelques instants."""

    API_ERROR = """Une erreur s'est produite avec le service IA. 

Vos options :
1. Réessayez votre question
2. Consultez le menu latéral pour naviguer
3. Contactez le support si le problème persiste

Code erreur: AI_SERVICE_UNAVAILABLE"""

    @classmethod
    def get_fallback(cls, error_type: str = "generic") -> str:
        responses = {
            "generic": cls.GENERIC,
            "timeout": cls.TIMEOUT,
            "api_error": cls.API_ERROR
        }
        return responses.get(error_type, cls.GENERIC)


# ============== MODELS ==============

class ChatMessage(BaseModel):
    role: str  # "user" or "assistant"
    content: str
    timestamp: str


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    timestamp: str


class ConversationSummary(BaseModel):
    id: str
    title: str
    last_message: str
    updated_at: str
    message_count: int


# ============== CONTEXT BUILDER ==============

class WorkspaceContextBuilder:
    """Builds context about the workspace for the AI assistant"""
    
    def __init__(self, db, workspace_id: str, user_id: str, role: str, department: str):
        self.db = db
        self.workspace_id = workspace_id
        self.user_id = user_id
        self.role = role
        self.department = department
    
    async def build_context(self) -> str:
        """Build a context string with relevant workspace data"""
        context_parts = []
        
        # Basic info
        workspace = await self.db.tenants.find_one({"id": self.workspace_id}, {"_id": 0, "name": 1})
        workspace_name = workspace.get("name", "Workspace") if workspace else "Workspace"
        
        context_parts.append(f"Workspace: {workspace_name}")
        context_parts.append(f"Rôle utilisateur: {self.role}")
        context_parts.append(f"Département: {self.department or 'Non défini'}")
        context_parts.append(f"Date actuelle: {datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')}")
        
        # Role-specific context
        if self.role in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            await self._add_admin_context(context_parts)
        
        if self.role in ["SYSTEM_ADMIN", "LABEL_ADMIN", "OPS_MANAGER"]:
            await self._add_ops_context(context_parts)
        
        if self.role in ["ARTIST_USER"]:
            await self._add_artist_context(context_parts)
        
        if self.role in ["FINANCE_RESTRICT"]:
            await self._add_finance_context(context_parts)
        
        # Common context for all roles
        await self._add_common_context(context_parts)
        
        return "\n".join(context_parts)
    
    async def _add_admin_context(self, parts: list):
        """Add admin-specific context"""
        # Members count
        active_members = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "ACTIVE"
        })
        pending_members = await self.db.workspace_memberships.count_documents({
            "workspace_id": self.workspace_id,
            "status": "PENDING"
        })
        parts.append(f"\n--- Équipe ---")
        parts.append(f"Membres actifs: {active_members}")
        parts.append(f"Demandes en attente: {pending_members}")
    
    async def _add_ops_context(self, parts: list):
        """Add operations context"""
        # Tasks summary
        now = datetime.now(timezone.utc).isoformat()
        
        total_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        overdue_tasks = await self.db.pms_tasks.count_documents({
            "workspace_id": self.workspace_id,
            "deadline": {"$lt": now},
            "status": {"$nin": ["done", "COMPLETED"]}
        })
        
        parts.append(f"\n--- Tâches ---")
        parts.append(f"Tâches actives: {total_tasks}")
        parts.append(f"Tâches en retard: {overdue_tasks}")
        
        # Releases summary
        releases_draft = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": {"$in": ["DRAFT", "QC_FAIL"]}
        })
        releases_ready = await self.db.releases.count_documents({
            "tenant_id": self.workspace_id,
            "status": "READY"
        })
        
        parts.append(f"\n--- Releases ---")
        parts.append(f"Releases en attente QC: {releases_draft}")
        parts.append(f"Releases prêtes: {releases_ready}")
        
        # Recent overdue tasks details
        if overdue_tasks > 0:
            overdue_list = await self.db.pms_tasks.find({
                "workspace_id": self.workspace_id,
                "deadline": {"$lt": now},
                "status": {"$nin": ["done", "COMPLETED"]}
            }, {"_id": 0, "title": 1, "deadline": 1}).limit(5).to_list(5)
            
            parts.append(f"\nTâches en retard (top 5):")
            for t in overdue_list:
                parts.append(f"  - {t['title']} (deadline: {t.get('deadline', 'N/A')[:10]})")
    
    async def _add_artist_context(self, parts: list):
        """Add artist-specific context"""
        # Find artist linked to user
        artist = await self.db.artists.find_one({
            "tenant_id": self.workspace_id,
            "user_id": self.user_id
        }, {"_id": 0, "id": 1, "stage_name": 1})
        
        if artist:
            parts.append(f"\n--- Profil Artiste ---")
            parts.append(f"Nom de scène: {artist.get('stage_name', 'Non défini')}")
            
            # Artist releases
            releases = await self.db.releases.find({
                "tenant_id": self.workspace_id,
                "artist_id": artist["id"]
            }, {"_id": 0, "title": 1, "status": 1, "release_date": 1}).to_list(10)
            
            if releases:
                parts.append(f"Mes releases ({len(releases)}):")
                for r in releases:
                    parts.append(f"  - {r['title']} ({r.get('status', 'N/A')})")
    
    async def _add_finance_context(self, parts: list):
        """Add finance-specific context"""
        # Projects with budget
        projects = await self.db.projects.find({
            "tenant_id": self.workspace_id
        }, {"_id": 0, "title": 1, "budget_estimated": 1, "budget_spent": 1}).to_list(10)
        
        if projects:
            parts.append(f"\n--- Projets ---")
            for p in projects:
                budget = p.get('budget_estimated', 0) or 0
                spent = p.get('budget_spent', 0) or 0
                if budget > 0:
                    percent = round((spent / budget) * 100)
                    parts.append(f"  - {p['title']}: {spent}€/{budget}€ ({percent}%)")
    
    async def _add_common_context(self, parts: list):
        """Add context common to all roles"""
        # Artists count
        artists_count = await self.db.artists.count_documents({"tenant_id": self.workspace_id})
        parts.append(f"\n--- Catalogue ---")
        parts.append(f"Artistes: {artists_count}")
        
        # Total releases
        releases_count = await self.db.releases.count_documents({"tenant_id": self.workspace_id})
        parts.append(f"Releases totales: {releases_count}")


# ============== AI CHAT SERVICE ==============

class AIChatService:
    """
    Service for AI-powered chat using Claude Sonnet 4.5 via External API.
    
    ARCHITECTURE:
    - API-only: Uses emergentintegrations for external API calls
    - No local model loading
    - Timeout protection: 30s max
    - Graceful degradation on failure
    """
    
    SYSTEM_PROMPT_TEMPLATE = """Tu es l'assistant IA de LabelOS, un système d'exploitation pour labels musicaux.

Tu aides les utilisateurs à :
- Comprendre leurs tâches et priorités
- Naviguer dans le système
- Répondre aux questions sur leur workspace
- Donner des conseils opérationnels

Contexte de l'utilisateur:
{context}

Instructions:
- Réponds toujours en français
- Sois concis et actionnable
- Utilise les données du contexte pour personnaliser tes réponses
- Si l'utilisateur demande quelque chose hors de ton contexte, explique gentiment tes limites
- Tu peux suggérer d'aller vers des pages spécifiques (ex: "/pms?tab=tasks", "/dsp-ops", "/team-matrix")
- N'invente pas de données - utilise uniquement les informations du contexte"""
    
    def __init__(self, db, api_key: str):
        self.db = db
        self.api_key = api_key
    
    async def chat(
        self,
        user_id: str,
        workspace_id: str,
        role: str,
        department: str,
        message: str,
        conversation_id: Optional[str] = None
    ) -> tuple[str, str]:
        """
        Send a message to the AI and get a response.
        Returns (response_text, conversation_id)
        
        Features:
        - Timeout protection (30s)
        - Retry logic (2 attempts)
        - Graceful degradation on failure
        """
        # Create or get conversation ID
        if not conversation_id:
            conversation_id = str(uuid.uuid4())
        
        # Build context
        context_builder = WorkspaceContextBuilder(
            self.db, workspace_id, user_id, role, department
        )
        context = await context_builder.build_context()
        
        # Build system prompt with context
        system_prompt = self.SYSTEM_PROMPT_TEMPLATE.format(context=context)
        
        # Get conversation history from database
        history = await self._get_conversation_history(conversation_id, limit=10)
        
        # Try to get AI response with timeout and retry
        response = await self._call_ai_with_protection(
            system_prompt=system_prompt,
            message=message,
            conversation_id=conversation_id,
            history=history
        )
        
        # Save messages to database
        now = datetime.now(timezone.utc).isoformat()
        await self._save_message(conversation_id, workspace_id, user_id, "user", message, now)
        await self._save_message(conversation_id, workspace_id, user_id, "assistant", response, now)
        
        # Update conversation metadata
        await self._update_conversation(conversation_id, workspace_id, user_id, message)
        
        return response, conversation_id
    
    async def _call_ai_with_protection(
        self,
        system_prompt: str,
        message: str,
        conversation_id: str,
        history: List[Dict]
    ) -> str:
        """
        Call AI API with timeout protection and retry logic.
        Returns fallback response on failure.
        """
        for attempt in range(AI_MAX_RETRIES):
            try:
                response = await asyncio.wait_for(
                    self._call_ai_api(system_prompt, message, conversation_id, history),
                    timeout=AI_REQUEST_TIMEOUT
                )
                return response
                
            except asyncio.TimeoutError:
                logger.warning(f"AI API timeout (attempt {attempt + 1}/{AI_MAX_RETRIES})")
                if attempt == AI_MAX_RETRIES - 1:
                    if AI_FALLBACK_ENABLED:
                        return FallbackResponses.get_fallback("timeout")
                    raise
                await asyncio.sleep(1)  # Brief pause before retry
                
            except Exception as e:
                logger.error(f"AI API error (attempt {attempt + 1}/{AI_MAX_RETRIES}): {str(e)}")
                if attempt == AI_MAX_RETRIES - 1:
                    if AI_FALLBACK_ENABLED:
                        return FallbackResponses.get_fallback("api_error")
                    raise
                await asyncio.sleep(1)
        
        # Should not reach here, but fallback just in case
        return FallbackResponses.get_fallback("generic")
    
    async def _call_ai_api(
        self,
        system_prompt: str,
        message: str,
        conversation_id: str,
        history: List[Dict]
    ) -> str:
        """
        Make the actual API call to Claude via emergentintegrations.
        No local model loading - pure API call.
        """
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        # If there's history, append it to context
        if history:
            history_text = "\n\nHistorique de conversation récent:\n"
            for msg in history[-6:]:  # Last 6 messages
                role_label = "Utilisateur" if msg["role"] == "user" else "Assistant"
                content = msg['content'][:200] + "..." if len(msg['content']) > 200 else msg['content']
                history_text += f"{role_label}: {content}\n"
            system_prompt = system_prompt + history_text
        
        # Initialize chat with Claude Sonnet 4.5 via external API
        chat = LlmChat(
            api_key=self.api_key,
            session_id=conversation_id,
            system_message=system_prompt
        ).with_model("anthropic", "claude-sonnet-4-5-20250929")
        
        # Send message via API (no local processing)
        user_message = UserMessage(text=message)
        response = await chat.send_message(user_message)
        
        return response
    
    async def _get_conversation_history(self, conversation_id: str, limit: int = 10) -> List[Dict]:
        """Get recent messages from a conversation"""
        messages = await self.db.ai_chat_messages.find(
            {"conversation_id": conversation_id},
            {"_id": 0, "role": 1, "content": 1, "timestamp": 1}
        ).sort("timestamp", 1).limit(limit).to_list(limit)
        return messages
    
    async def _save_message(
        self,
        conversation_id: str,
        workspace_id: str,
        user_id: str,
        role: str,
        content: str,
        timestamp: str
    ):
        """Save a message to the database"""
        await self.db.ai_chat_messages.insert_one({
            "id": str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "workspace_id": workspace_id,
            "user_id": user_id,
            "role": role,
            "content": content,
            "timestamp": timestamp
        })
    
    async def _update_conversation(
        self,
        conversation_id: str,
        workspace_id: str,
        user_id: str,
        last_message: str
    ):
        """Update or create conversation metadata"""
        now = datetime.now(timezone.utc).isoformat()
        
        existing = await self.db.ai_conversations.find_one({"id": conversation_id})
        
        if existing:
            await self.db.ai_conversations.update_one(
                {"id": conversation_id},
                {
                    "$set": {
                        "last_message": last_message[:100],
                        "updated_at": now
                    },
                    "$inc": {"message_count": 2}
                }
            )
        else:
            # Create new conversation
            title = last_message[:50] + "..." if len(last_message) > 50 else last_message
            await self.db.ai_conversations.insert_one({
                "id": conversation_id,
                "workspace_id": workspace_id,
                "user_id": user_id,
                "title": title,
                "last_message": last_message[:100],
                "created_at": now,
                "updated_at": now,
                "message_count": 2
            })


# ============== ROUTES ==============

def create_ai_chat_routes(db):
    """Create AI chat routes"""
    from auth_enhanced import decode_token
    
    async def get_current_user_with_context(credentials: HTTPAuthorizationCredentials = Depends(security)):
        """Get current user with workspace context"""
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        
        user_id = payload.get("sub")
        user = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        workspace_id = user.get("tenant_id")
        if not workspace_id:
            raise HTTPException(status_code=400, detail="No workspace assigned")
        
        membership = await db.workspace_memberships.find_one({
            "user_id": user_id,
            "workspace_id": workspace_id,
            "status": "ACTIVE"
        }, {"_id": 0})
        
        if not membership:
            raise HTTPException(status_code=403, detail="No active membership")
        
        return {
            "user": user,
            "membership": membership,
            "workspace_id": workspace_id,
            "role": membership.get("role", user.get("system_role", "PARTNER_VIEW")),
            "department": membership.get("department", "")
        }
    
    @ai_chat_router.post("/chat", response_model=ChatResponse)
    async def send_chat_message(
        request: ChatRequest,
        auth_data: dict = Depends(get_current_user_with_context)
    ):
        """
        Send a message to the AI assistant and get a response.
        
        Features:
        - Timeout protection: 30s max
        - Graceful degradation: Returns helpful fallback if API fails
        - No local model loading: Pure API calls
        """
        user = auth_data["user"]
        
        # Check if AI is configured
        if not EMERGENT_LLM_KEY:
            # Graceful degradation - return helpful response even without AI
            logger.warning("AI service not configured - returning fallback")
            return ChatResponse(
                conversation_id=request.conversation_id or str(uuid.uuid4()),
                response=FallbackResponses.get_fallback("generic"),
                timestamp=datetime.now(timezone.utc).isoformat()
            )
        
        service = AIChatService(db, EMERGENT_LLM_KEY)
        
        try:
            response, conversation_id = await service.chat(
                user_id=user["id"],
                workspace_id=auth_data["workspace_id"],
                role=auth_data["role"],
                department=auth_data["department"],
                message=request.message,
                conversation_id=request.conversation_id
            )
            
            return ChatResponse(
                conversation_id=conversation_id,
                response=response,
                timestamp=datetime.now(timezone.utc).isoformat()
            )
        except Exception as e:
            logger.error(f"AI chat error: {str(e)}")
            # Graceful degradation
            return ChatResponse(
                conversation_id=request.conversation_id or str(uuid.uuid4()),
                response=FallbackResponses.get_fallback("api_error"),
                timestamp=datetime.now(timezone.utc).isoformat()
            )
    
    @ai_chat_router.get("/conversations", response_model=List[ConversationSummary])
    async def get_conversations(
        limit: int = 20,
        auth_data: dict = Depends(get_current_user_with_context)
    ):
        """Get user's recent conversations"""
        user = auth_data["user"]
        
        conversations = await db.ai_conversations.find(
            {"user_id": user["id"], "workspace_id": auth_data["workspace_id"]},
            {"_id": 0}
        ).sort("updated_at", -1).limit(limit).to_list(limit)
        
        return [ConversationSummary(
            id=c["id"],
            title=c.get("title", "Conversation"),
            last_message=c.get("last_message", ""),
            updated_at=c.get("updated_at", ""),
            message_count=c.get("message_count", 0)
        ) for c in conversations]
    
    @ai_chat_router.get("/conversations/{conversation_id}/messages")
    async def get_conversation_messages(
        conversation_id: str,
        limit: int = 50,
        auth_data: dict = Depends(get_current_user_with_context)
    ):
        """Get messages from a specific conversation"""
        user = auth_data["user"]
        
        # Verify conversation belongs to user
        conversation = await db.ai_conversations.find_one({
            "id": conversation_id,
            "user_id": user["id"]
        })
        
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        messages = await db.ai_chat_messages.find(
            {"conversation_id": conversation_id},
            {"_id": 0, "role": 1, "content": 1, "timestamp": 1}
        ).sort("timestamp", 1).limit(limit).to_list(limit)
        
        return {"conversation_id": conversation_id, "messages": messages}
    
    @ai_chat_router.delete("/conversations/{conversation_id}")
    async def delete_conversation(
        conversation_id: str,
        auth_data: dict = Depends(get_current_user_with_context)
    ):
        """Delete a conversation and its messages"""
        user = auth_data["user"]
        
        # Verify and delete
        result = await db.ai_conversations.delete_one({
            "id": conversation_id,
            "user_id": user["id"]
        })
        
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Conversation not found")
        
        # Delete messages
        await db.ai_chat_messages.delete_many({"conversation_id": conversation_id})
        
        return {"success": True, "deleted": conversation_id}
    
    @ai_chat_router.get("/health")
    async def ai_health_check():
        """
        Health check for AI service.
        Returns status and configuration info.
        """
        return {
            "status": "ok" if EMERGENT_LLM_KEY else "degraded",
            "configured": bool(EMERGENT_LLM_KEY),
            "fallback_enabled": AI_FALLBACK_ENABLED,
            "timeout_seconds": AI_REQUEST_TIMEOUT,
            "max_retries": AI_MAX_RETRIES,
            "mode": "api_only",  # No local models
            "memory_constraint": "1Gi",
            "cpu_constraint": "250m"
        }
    
    return ai_chat_router
