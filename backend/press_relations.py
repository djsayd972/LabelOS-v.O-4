# LabelOS - Press Relations Module
# Handles press contacts, campaigns, coverage tracking
# For PRESS_ATTACHE role

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone
import uuid

press_router = APIRouter(prefix="/api/press", tags=["press"])

# ============== MODELS ==============

class PressContact(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    outlet: str  # Media outlet name
    type: str  # print, radio, tv, web, podcast
    phone: Optional[str] = None
    notes: Optional[str] = None
    region: Optional[str] = None  # FR, ANTILLES, etc.
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PressCampaign(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    artist_id: Optional[str] = None
    artist_name: Optional[str] = None
    release_id: Optional[str] = None
    status: str = "planned"  # planned, active, completed
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    emails_sent: int = 0
    coverage_count: int = 0
    progress: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PressCoverage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    outlet: str
    type: str  # print, radio, tv, web
    url: Optional[str] = None
    date: datetime
    campaign_id: Optional[str] = None
    artist_id: Optional[str] = None
    sentiment: Optional[str] = None  # positive, neutral, negative
    reach: Optional[int] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PressEvent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str
    type: str  # interview, conference, release_party, showcase
    date: datetime
    location: Optional[str] = None
    artist_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ============== ROUTES ==============

def create_press_routes(db, get_current_user):
    """Factory function to create press routes with dependencies"""
    
    @press_router.get("/stats")
    async def get_press_stats(user: dict = Depends(get_current_user)):
        """Get press dashboard statistics"""
        workspace_id = user.get('workspace_id')
        
        total_coverage = await db.press_coverage.count_documents({"workspace_id": workspace_id})
        active_campaigns = await db.press_campaigns.count_documents({
            "workspace_id": workspace_id,
            "status": "active"
        })
        pending_pitches = await db.press_pitches.count_documents({
            "workspace_id": workspace_id,
            "status": "pending"
        })
        contacts_count = await db.press_contacts.count_documents({"workspace_id": workspace_id})
        
        return {
            "total_coverage": total_coverage,
            "active_campaigns": active_campaigns,
            "pending_pitches": pending_pitches,
            "contacts_count": contacts_count
        }
    
    @press_router.get("/campaigns")
    async def get_campaigns(
        status: Optional[str] = Query(None),
        limit: int = Query(20, le=100),
        user: dict = Depends(get_current_user)
    ):
        """Get press campaigns"""
        workspace_id = user.get('workspace_id')
        
        query = {"workspace_id": workspace_id}
        if status:
            query["status"] = status
        
        cursor = db.press_campaigns.find(query, {"_id": 0}).sort("created_at", -1).limit(limit)
        campaigns = await cursor.to_list(length=limit)
        
        return {"campaigns": campaigns}
    
    @press_router.post("/campaigns")
    async def create_campaign(
        campaign: PressCampaign,
        user: dict = Depends(get_current_user)
    ):
        """Create a new press campaign"""
        workspace_id = user.get('workspace_id')
        
        campaign_dict = campaign.dict()
        campaign_dict["workspace_id"] = workspace_id
        campaign_dict["created_by"] = user.get('id')
        
        await db.press_campaigns.insert_one(campaign_dict)
        if "_id" in campaign_dict:
            del campaign_dict["_id"]
        
        return campaign_dict
    
    @press_router.get("/coverage")
    async def get_coverage(
        limit: int = Query(20, le=100),
        campaign_id: Optional[str] = Query(None),
        user: dict = Depends(get_current_user)
    ):
        """Get press coverage"""
        workspace_id = user.get('workspace_id')
        
        query = {"workspace_id": workspace_id}
        if campaign_id:
            query["campaign_id"] = campaign_id
        
        cursor = db.press_coverage.find(query, {"_id": 0}).sort("date", -1).limit(limit)
        coverage = await cursor.to_list(length=limit)
        
        return {"coverage": coverage}
    
    @press_router.post("/coverage")
    async def add_coverage(
        coverage: PressCoverage,
        user: dict = Depends(get_current_user)
    ):
        """Add press coverage"""
        workspace_id = user.get('workspace_id')
        
        coverage_dict = coverage.dict()
        coverage_dict["workspace_id"] = workspace_id
        coverage_dict["created_by"] = user.get('id')
        
        await db.press_coverage.insert_one(coverage_dict)
        
        # Update campaign coverage count if linked
        if coverage.campaign_id:
            await db.press_campaigns.update_one(
                {"id": coverage.campaign_id},
                {"$inc": {"coverage_count": 1}}
            )
        
        return {"message": "Coverage added", "id": coverage.id}
    
    @press_router.get("/contacts")
    async def get_contacts(
        limit: int = Query(20, le=100),
        region: Optional[str] = Query(None),
        type: Optional[str] = Query(None),
        user: dict = Depends(get_current_user)
    ):
        """Get press contacts"""
        workspace_id = user.get('workspace_id')
        
        query = {"workspace_id": workspace_id}
        if region:
            query["region"] = region
        if type:
            query["type"] = type
        
        cursor = db.press_contacts.find(query, {"_id": 0}).sort("name", 1).limit(limit)
        contacts = await cursor.to_list(length=limit)
        
        return {"contacts": contacts}
    
    @press_router.post("/contacts")
    async def add_contact(
        contact: PressContact,
        user: dict = Depends(get_current_user)
    ):
        """Add press contact"""
        workspace_id = user.get('workspace_id')
        
        contact_dict = contact.dict()
        contact_dict["workspace_id"] = workspace_id
        
        await db.press_contacts.insert_one(contact_dict)
        
        return {"message": "Contact added", "id": contact.id}
    
    @press_router.get("/events")
    async def get_events(
        upcoming: bool = Query(False),
        limit: int = Query(10, le=50),
        user: dict = Depends(get_current_user)
    ):
        """Get press events"""
        workspace_id = user.get('workspace_id')
        
        query = {"workspace_id": workspace_id}
        if upcoming:
            query["date"] = {"$gte": datetime.now(timezone.utc)}
        
        cursor = db.press_events.find(query, {"_id": 0}).sort("date", 1).limit(limit)
        events = await cursor.to_list(length=limit)
        
        return {"events": events}
    
    @press_router.post("/events")
    async def create_event(
        event: PressEvent,
        user: dict = Depends(get_current_user)
    ):
        """Create press event"""
        workspace_id = user.get('workspace_id')
        
        event_dict = event.dict()
        event_dict["workspace_id"] = workspace_id
        
        await db.press_events.insert_one(event_dict)
        
        return {"message": "Event created", "id": event.id}
    
    # Regional support - Antilles/Caribbean
    @press_router.get("/regions")
    async def get_regions(user: dict = Depends(get_current_user)):
        """Get supported press regions"""
        return {
            "regions": [
                {"code": "FR", "name": "France Métropolitaine"},
                {"code": "ANTILLES", "name": "Antilles Françaises"},
                {"code": "GUYANE", "name": "Guyane"},
                {"code": "REUNION", "name": "La Réunion"},
                {"code": "BELGIQUE", "name": "Belgique"},
                {"code": "SUISSE", "name": "Suisse"},
                {"code": "CANADA", "name": "Canada Francophone"},
                {"code": "AFRIQUE", "name": "Afrique Francophone"},
                {"code": "INTERNATIONAL", "name": "International"}
            ]
        }
    
    @press_router.get("/contacts/region/{region_code}")
    async def get_contacts_by_region(
        region_code: str,
        limit: int = Query(50, le=100),
        user: dict = Depends(get_current_user)
    ):
        """Get press contacts for a specific region"""
        workspace_id = user.get('workspace_id')
        
        cursor = db.press_contacts.find(
            {"workspace_id": workspace_id, "region": region_code},
            {"_id": 0}
        ).sort("name", 1).limit(limit)
        
        contacts = await cursor.to_list(length=limit)
        
        return {"region": region_code, "contacts": contacts}
    
    return press_router
