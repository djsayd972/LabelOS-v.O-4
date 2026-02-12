# LabelOS Enterprise Core - Event Bus System
# Phase 1.2: Event-driven architecture
#
# DESIGN PRINCIPLES:
# - Every significant action produces an event
# - Events are immutable and persisted
# - Events feed: notifications, audit log, analytics, activity timeline
# - Supports async consumers and real-time subscriptions
# - Event replay capability for debugging and recovery

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Callable, Awaitable
from datetime import datetime, timezone
from enum import Enum
from abc import ABC, abstractmethod
import uuid
import asyncio
import logging
import json

logger = logging.getLogger("labelos.events")


# ============== EVENT TYPES ==============

class EventCategory(str, Enum):
    """High-level event categories"""
    AUTH = "auth"
    WORKSPACE = "workspace"
    USER = "user"
    ARTIST = "artist"
    PROJECT = "project"
    RELEASE = "release"
    FINANCE = "finance"
    LEGAL = "legal"
    TASK = "task"
    FILE = "file"
    NOTIFICATION = "notification"
    SYSTEM = "system"


class EventType(str, Enum):
    """Specific event types"""
    # Auth events
    USER_REGISTERED = "auth.user_registered"
    USER_LOGGED_IN = "auth.user_logged_in"
    USER_LOGGED_OUT = "auth.user_logged_out"
    PASSWORD_CHANGED = "auth.password_changed"
    PASSWORD_RESET = "auth.password_reset"
    SESSION_REVOKED = "auth.session_revoked"
    
    # Workspace events
    WORKSPACE_CREATED = "workspace.created"
    WORKSPACE_UPDATED = "workspace.updated"
    WORKSPACE_ARCHIVED = "workspace.archived"
    WORKSPACE_SUBSCRIPTION_CHANGED = "workspace.subscription_changed"
    
    # User/Member events
    MEMBER_INVITED = "user.member_invited"
    MEMBER_JOINED = "user.member_joined"
    MEMBER_LEFT = "user.member_left"
    MEMBER_REMOVED = "user.member_removed"
    MEMBER_ROLE_CHANGED = "user.member_role_changed"
    JOIN_REQUEST_CREATED = "user.join_request_created"
    JOIN_REQUEST_APPROVED = "user.join_request_approved"
    JOIN_REQUEST_REJECTED = "user.join_request_rejected"
    
    # Artist events
    ARTIST_CREATED = "artist.created"
    ARTIST_UPDATED = "artist.updated"
    ARTIST_ARCHIVED = "artist.archived"
    ARTIST_DELETED = "artist.deleted"
    
    # Project events
    PROJECT_CREATED = "project.created"
    PROJECT_UPDATED = "project.updated"
    PROJECT_STATUS_CHANGED = "project.status_changed"
    PROJECT_ARCHIVED = "project.archived"
    PROJECT_DELETED = "project.deleted"
    
    # Release events
    RELEASE_CREATED = "release.created"
    RELEASE_UPDATED = "release.updated"
    RELEASE_SUBMITTED = "release.submitted"
    RELEASE_APPROVED = "release.approved"
    RELEASE_REJECTED = "release.rejected"
    RELEASE_PUBLISHED = "release.published"
    
    # Finance events
    BUDGET_CREATED = "finance.budget_created"
    BUDGET_UPDATED = "finance.budget_updated"
    BUDGET_EXCEEDED = "finance.budget_exceeded"
    EXPENSE_CREATED = "finance.expense_created"
    EXPENSE_APPROVED = "finance.expense_approved"
    EXPENSE_REJECTED = "finance.expense_rejected"
    REVENUE_RECORDED = "finance.revenue_recorded"
    PERIOD_LOCKED = "finance.period_locked"
    
    # Legal events
    CONTRACT_CREATED = "legal.contract_created"
    CONTRACT_UPDATED = "legal.contract_updated"
    CONTRACT_SIGNED = "legal.contract_signed"
    CONTRACT_EXPIRED = "legal.contract_expired"
    DOCUMENT_UPLOADED = "legal.document_uploaded"
    DOCUMENT_LOCKED = "legal.document_locked"
    
    # Task events
    TASK_CREATED = "task.created"
    TASK_ASSIGNED = "task.assigned"
    TASK_UPDATED = "task.updated"
    TASK_COMPLETED = "task.completed"
    TASK_OVERDUE = "task.overdue"
    
    # File events
    FILE_UPLOADED = "file.uploaded"
    FILE_DOWNLOADED = "file.downloaded"
    FILE_DELETED = "file.deleted"
    
    # Approval events
    APPROVAL_REQUESTED = "approval.requested"
    APPROVAL_GRANTED = "approval.granted"
    APPROVAL_DENIED = "approval.denied"
    
    # System events
    SYSTEM_MAINTENANCE = "system.maintenance"
    SYSTEM_ALERT = "system.alert"
    SERVICE_NOTE_PUBLISHED = "system.service_note"


# ============== EVENT MODEL ==============

class Event(BaseModel):
    """
    Immutable event record.
    Once created, events cannot be modified.
    """
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str  # EventType value
    category: str  # EventCategory value
    
    # Context
    tenant_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    
    # Payload
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    
    # Change tracking
    before: Optional[Dict[str, Any]] = None
    after: Optional[Dict[str, Any]] = None
    
    # Metadata
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    # Processing state
    processed_by: List[str] = Field(default_factory=list)  # List of consumer names
    
    class Config:
        frozen = True  # Make immutable


class EventMetrics(BaseModel):
    """Event processing metrics"""
    total_events: int = 0
    events_by_type: Dict[str, int] = Field(default_factory=dict)
    events_by_category: Dict[str, int] = Field(default_factory=dict)
    last_event_at: Optional[str] = None
    consumers_registered: int = 0
    processing_errors: int = 0


# ============== EVENT CONSUMERS ==============

class EventConsumer(ABC):
    """
    Base class for event consumers.
    Consumers process events asynchronously.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Unique consumer name"""
        pass
    
    @property
    @abstractmethod
    def subscribed_events(self) -> List[str]:
        """List of event types this consumer handles"""
        pass
    
    @abstractmethod
    async def process(self, event: Event) -> bool:
        """
        Process an event. Return True if successful.
        """
        pass


class AuditLogConsumer(EventConsumer):
    """
    Consumer that writes events to immutable audit log.
    Every event becomes an audit entry.
    """
    
    def __init__(self, db):
        self.db = db
    
    @property
    def name(self) -> str:
        return "audit_log"
    
    @property
    def subscribed_events(self) -> List[str]:
        return ["*"]  # Subscribe to all events
    
    async def process(self, event: Event) -> bool:
        try:
            audit_entry = {
                "id": str(uuid.uuid4()),
                "event_id": event.id,
                "workspace_id": event.tenant_id,
                "user_id": event.user_id,
                "action": event.type,
                "resource_type": event.resource_type,
                "resource_id": event.resource_id,
                "diff_json": {
                    "before": event.before,
                    "after": event.after
                } if event.before or event.after else None,
                "ip_address": event.ip_address or "unknown",
                "user_agent": event.user_agent or "unknown",
                "timestamp": event.timestamp,
                "metadata": event.data,
                
                # SOX compliance fields
                "immutable": True,
                "checksum": self._compute_checksum(event),
                "audit_version": "2.0"
            }
            
            await self.db.audit_logs.insert_one(audit_entry)
            return True
            
        except Exception as e:
            logger.error(f"Audit log consumer error: {e}")
            return False
    
    def _compute_checksum(self, event: Event) -> str:
        """Compute checksum for audit integrity"""
        import hashlib
        data = f"{event.id}:{event.type}:{event.tenant_id}:{event.timestamp}"
        return hashlib.sha256(data.encode()).hexdigest()[:32]


class NotificationConsumer(EventConsumer):
    """
    Consumer that creates notifications from events.
    Maps events to notification templates.
    """
    
    # Event to notification mapping
    NOTIFICATION_EVENTS = {
        EventType.TASK_ASSIGNED.value: {
            "template": "Nouvelle tâche assignée: {task_name}",
            "priority": "high",
            "target": "assigned_to"
        },
        EventType.TASK_COMPLETED.value: {
            "template": "Tâche terminée: {task_name}",
            "priority": "normal",
            "target": "created_by"
        },
        EventType.APPROVAL_REQUESTED.value: {
            "template": "Approbation requise: {resource_name}",
            "priority": "high",
            "target": "approvers"
        },
        EventType.BUDGET_EXCEEDED.value: {
            "template": "⚠️ Budget dépassé: {project_name}",
            "priority": "critical",
            "target": "finance_team"
        },
        EventType.JOIN_REQUEST_CREATED.value: {
            "template": "Demande d'accès de {user_name}",
            "priority": "high",
            "target": "admins"
        },
        EventType.RELEASE_SUBMITTED.value: {
            "template": "Release soumise pour validation: {release_name}",
            "priority": "high",
            "target": "approvers"
        },
        EventType.CONTRACT_SIGNED.value: {
            "template": "Contrat signé: {contract_name}",
            "priority": "normal",
            "target": "legal_team"
        }
    }
    
    def __init__(self, db):
        self.db = db
    
    @property
    def name(self) -> str:
        return "notifications"
    
    @property
    def subscribed_events(self) -> List[str]:
        return list(self.NOTIFICATION_EVENTS.keys())
    
    async def process(self, event: Event) -> bool:
        config = self.NOTIFICATION_EVENTS.get(event.type)
        if not config:
            return True  # Not an error, just not a notifiable event
        
        try:
            # Build notification message
            template = config["template"]
            message = template.format(**event.data) if event.data else template
            
            # Determine recipients
            recipients = await self._get_recipients(event, config["target"])
            
            # Create notifications
            for user_id in recipients:
                notification = {
                    "id": str(uuid.uuid4()),
                    "tenant_id": event.tenant_id,
                    "user_id": user_id,
                    "event_id": event.id,
                    "event_type": event.type,
                    "message": message,
                    "priority": config["priority"],
                    "resource_type": event.resource_type,
                    "resource_id": event.resource_id,
                    "read": False,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }
                await self.db.notifications.insert_one(notification)
            
            return True
            
        except Exception as e:
            logger.error(f"Notification consumer error: {e}")
            return False
    
    async def _get_recipients(self, event: Event, target: str) -> List[str]:
        """Determine notification recipients based on target type"""
        recipients = []
        
        if target == "assigned_to":
            assigned = event.data.get("assigned_to", [])
            recipients = assigned if isinstance(assigned, list) else [assigned]
        
        elif target == "created_by":
            if event.data.get("created_by"):
                recipients = [event.data["created_by"]]
        
        elif target == "admins":
            # Get workspace admins
            admins = await self.db.workspace_memberships.find({
                "workspace_id": event.tenant_id,
                "role": {"$in": ["SYSTEM_ADMIN", "LABEL_ADMIN"]},
                "status": "ACTIVE"
            }, {"user_id": 1, "_id": 0}).to_list(100)
            recipients = [a["user_id"] for a in admins]
        
        elif target == "finance_team":
            # Get finance role users
            finance = await self.db.workspace_memberships.find({
                "workspace_id": event.tenant_id,
                "department": "FINANCE",
                "status": "ACTIVE"
            }, {"user_id": 1, "_id": 0}).to_list(100)
            recipients = [f["user_id"] for f in finance]
        
        elif target == "legal_team":
            legal = await self.db.workspace_memberships.find({
                "workspace_id": event.tenant_id,
                "department": "LEGAL",
                "status": "ACTIVE"
            }, {"user_id": 1, "_id": 0}).to_list(100)
            recipients = [l["user_id"] for l in legal]
        
        elif target == "approvers":
            approvers = event.data.get("approvers", [])
            recipients = approvers if isinstance(approvers, list) else [approvers]
        
        # Filter out the event creator (don't notify yourself)
        if event.user_id and event.user_id in recipients:
            recipients.remove(event.user_id)
        
        return recipients


class ActivityFeedConsumer(EventConsumer):
    """
    Consumer that populates the workspace activity feed.
    Creates human-readable activity entries.
    """
    
    def __init__(self, db):
        self.db = db
    
    @property
    def name(self) -> str:
        return "activity_feed"
    
    @property
    def subscribed_events(self) -> List[str]:
        # Only feed-worthy events
        return [
            EventType.ARTIST_CREATED.value,
            EventType.PROJECT_CREATED.value,
            EventType.RELEASE_CREATED.value,
            EventType.RELEASE_PUBLISHED.value,
            EventType.TASK_COMPLETED.value,
            EventType.MEMBER_JOINED.value,
            EventType.CONTRACT_SIGNED.value,
            EventType.EXPENSE_APPROVED.value,
        ]
    
    async def process(self, event: Event) -> bool:
        try:
            # Get user name for display
            user_name = "Système"
            if event.user_id:
                user = await self.db.users.find_one(
                    {"id": event.user_id},
                    {"name": 1, "_id": 0}
                )
                user_name = user.get("name", "Utilisateur") if user else "Utilisateur"
            
            activity = {
                "id": str(uuid.uuid4()),
                "tenant_id": event.tenant_id,
                "event_id": event.id,
                "event_type": event.type,
                "user_id": event.user_id,
                "user_name": user_name,
                "resource_type": event.resource_type,
                "resource_id": event.resource_id,
                "resource_name": event.data.get("name") or event.data.get("title"),
                "description": self._generate_description(event, user_name),
                "timestamp": event.timestamp
            }
            
            await self.db.activity_feed.insert_one(activity)
            return True
            
        except Exception as e:
            logger.error(f"Activity feed consumer error: {e}")
            return False
    
    def _generate_description(self, event: Event, user_name: str) -> str:
        """Generate human-readable activity description"""
        descriptions = {
            EventType.ARTIST_CREATED.value: f"{user_name} a ajouté l'artiste {event.data.get('name', '')}",
            EventType.PROJECT_CREATED.value: f"{user_name} a créé le projet {event.data.get('title', '')}",
            EventType.RELEASE_CREATED.value: f"{user_name} a créé la release {event.data.get('title', '')}",
            EventType.RELEASE_PUBLISHED.value: f"🎉 Release publiée: {event.data.get('title', '')}",
            EventType.TASK_COMPLETED.value: f"{user_name} a terminé: {event.data.get('title', '')}",
            EventType.MEMBER_JOINED.value: f"{event.data.get('member_name', 'Un membre')} a rejoint l'équipe",
            EventType.CONTRACT_SIGNED.value: f"Contrat signé: {event.data.get('name', '')}",
            EventType.EXPENSE_APPROVED.value: f"Dépense approuvée: {event.data.get('description', '')}",
        }
        return descriptions.get(event.type, f"{user_name} a effectué une action")


# ============== EVENT BUS ==============

class EventBus:
    """
    Central event bus for LabelOS.
    Handles event publishing and consumer management.
    """
    
    def __init__(self, db):
        self.db = db
        self._consumers: Dict[str, EventConsumer] = {}
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._running = False
        self._metrics = EventMetrics()
        
        # Register default consumers
        self._register_default_consumers()
    
    def _register_default_consumers(self):
        """Register built-in consumers"""
        self.register_consumer(AuditLogConsumer(self.db))
        self.register_consumer(NotificationConsumer(self.db))
        self.register_consumer(ActivityFeedConsumer(self.db))
    
    def register_consumer(self, consumer: EventConsumer):
        """Register an event consumer"""
        self._consumers[consumer.name] = consumer
        self._metrics.consumers_registered = len(self._consumers)
        logger.info(f"Registered event consumer: {consumer.name}")
    
    def unregister_consumer(self, name: str):
        """Unregister a consumer by name"""
        if name in self._consumers:
            del self._consumers[name]
            self._metrics.consumers_registered = len(self._consumers)
    
    async def publish(
        self,
        event_type: str,
        tenant_id: str,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        before: Optional[Dict[str, Any]] = None,
        after: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> Event:
        """
        Publish an event to the bus.
        Returns the created event.
        """
        # Determine category from event type
        category = event_type.split(".")[0] if "." in event_type else "system"
        
        event = Event(
            type=event_type,
            category=category,
            tenant_id=tenant_id,
            user_id=user_id,
            session_id=session_id,
            resource_type=resource_type,
            resource_id=resource_id,
            data=data or {},
            before=before,
            after=after,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        # Persist event
        await self.db.events.insert_one(event.model_dump())
        
        # Update metrics
        self._metrics.total_events += 1
        self._metrics.events_by_type[event_type] = \
            self._metrics.events_by_type.get(event_type, 0) + 1
        self._metrics.events_by_category[category] = \
            self._metrics.events_by_category.get(category, 0) + 1
        self._metrics.last_event_at = event.timestamp
        
        # Process synchronously for now (can be made async with queue)
        await self._process_event(event)
        
        logger.debug(f"Published event: {event.type} [{event.id}]")
        return event
    
    async def _process_event(self, event: Event):
        """Process event through all subscribed consumers"""
        processed_by = []
        
        for name, consumer in self._consumers.items():
            # Check if consumer subscribes to this event
            if "*" in consumer.subscribed_events or event.type in consumer.subscribed_events:
                try:
                    success = await consumer.process(event)
                    if success:
                        processed_by.append(name)
                except Exception as e:
                    logger.error(f"Consumer {name} failed processing event {event.id}: {e}")
                    self._metrics.processing_errors += 1
        
        # Update event with processed consumers
        await self.db.events.update_one(
            {"id": event.id},
            {"$set": {"processed_by": processed_by}}
        )
    
    async def replay_events(
        self,
        tenant_id: str,
        event_types: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        consumer_names: Optional[List[str]] = None
    ) -> Dict:
        """
        Replay events through consumers.
        Useful for rebuilding read models or debugging.
        """
        query = {"tenant_id": tenant_id}
        
        if event_types:
            query["type"] = {"$in": event_types}
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        if end_date:
            query.setdefault("timestamp", {})["$lte"] = end_date
        
        events = await self.db.events.find(query).sort("timestamp", 1).to_list(10000)
        
        replayed = 0
        errors = 0
        
        for event_dict in events:
            event = Event(**{k: v for k, v in event_dict.items() if k != "_id"})
            
            for name, consumer in self._consumers.items():
                if consumer_names and name not in consumer_names:
                    continue
                
                if "*" in consumer.subscribed_events or event.type in consumer.subscribed_events:
                    try:
                        await consumer.process(event)
                        replayed += 1
                    except Exception as e:
                        logger.error(f"Replay error for {name}: {e}")
                        errors += 1
        
        return {
            "events_found": len(events),
            "events_replayed": replayed,
            "errors": errors
        }
    
    def get_metrics(self) -> EventMetrics:
        """Get event bus metrics"""
        return self._metrics
    
    async def get_events(
        self,
        tenant_id: str,
        event_types: Optional[List[str]] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """Query persisted events"""
        query = {"tenant_id": tenant_id}
        
        if event_types:
            query["type"] = {"$in": event_types}
        if resource_type:
            query["resource_type"] = resource_type
        if resource_id:
            query["resource_id"] = resource_id
        if start_date:
            query["timestamp"] = {"$gte": start_date}
        if end_date:
            query.setdefault("timestamp", {})["$lte"] = end_date
        
        events = await self.db.events.find(
            query, {"_id": 0}
        ).sort("timestamp", -1).limit(limit).to_list(limit)
        
        return events


# ============== FACTORY ==============

def create_event_bus(db) -> EventBus:
    """Create and configure the event bus"""
    return EventBus(db)
