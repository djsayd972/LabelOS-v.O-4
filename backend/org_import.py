# Organization Matrix Import System for LabelOS
# Imports full org structure: teams, users, external contacts
# ALL OR NOTHING: fails if any record cannot be created

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import re

org_import_router = APIRouter(prefix="/api/admin", tags=["org-import"])
security = HTTPBearer(auto_error=False)

# ============== SYSTEM ROLES ==============

class SystemRole(str, Enum):
    SYSTEM_ADMIN = "SYSTEM_ADMIN"
    LABEL_ADMIN = "LABEL_ADMIN"
    OPS_MANAGER = "OPS_MANAGER"
    CREATIVE_USER = "CREATIVE_USER"
    ARTIST_USER = "ARTIST_USER"
    FINANCE_RESTRICT = "FINANCE_RESTRICT"
    PARTNER_VIEW = "PARTNER_VIEW"

# Module access by role
ROLE_MODULE_ACCESS = {
    SystemRole.SYSTEM_ADMIN: ["PMS_CORE", "DSP_OPS", "LEGAL_VAULT", "TASKS", "PLANNING", "DOCUMENTS", "CONTACTS", "FINANCE_RESTRICTED", "ADMIN"],
    SystemRole.LABEL_ADMIN: ["PMS_CORE", "DSP_OPS", "TASKS", "PLANNING", "LEGAL_VAULT", "CONTACTS"],
    SystemRole.OPS_MANAGER: ["PMS_CORE", "DSP_OPS", "TASKS", "PLANNING"],
    SystemRole.CREATIVE_USER: ["TASKS", "PLANNING", "DOCUMENTS"],
    SystemRole.ARTIST_USER: ["TASKS", "PLANNING", "DSP_OPS_READ"],
    SystemRole.FINANCE_RESTRICT: ["LEGAL_VAULT", "DOCUMENTS_SENSITIVE", "FINANCE_RESTRICTED"],
    SystemRole.PARTNER_VIEW: ["READ_ONLY"]
}

# ============== MODELS ==============

class TeamInput(BaseModel):
    name: str
    category: str

class PersonInput(BaseModel):
    display_name: str
    type: str  # person, artist, org
    team: str
    role: Optional[str] = None
    level: Optional[str] = None
    mission: Optional[str] = None
    domain: Optional[str] = None
    status: Optional[str] = None
    genre: Optional[str] = None
    contacts: Optional[List[str]] = None

class WorkspaceInput(BaseModel):
    name: str
    owner: str
    country: Optional[str] = None

class OrgMatrixInput(BaseModel):
    workspace: WorkspaceInput
    teams: List[TeamInput]
    people: List[PersonInput]

class ReconciliationReport(BaseModel):
    success: bool
    workspace_id: str
    total_expected: int
    total_created: int
    teams_created: int
    users_created: int
    artists_updated: int
    contacts_created: int
    missing_people: List[str]
    errors: List[str]
    audit_id: str

# ============== HELPER FUNCTIONS ==============

def slugify(text: str) -> str:
    """Convert text to slug format"""
    text = text.lower().strip()
    text = re.sub(r'[àáâãäå]', 'a', text)
    text = re.sub(r'[èéêë]', 'e', text)
    text = re.sub(r'[ìíîï]', 'i', text)
    text = re.sub(r'[òóôõöø]', 'o', text)
    text = re.sub(r'[ùúûü]', 'u', text)
    text = re.sub(r'[ýÿ]', 'y', text)
    text = re.sub(r'[ñ]', 'n', text)
    text = re.sub(r'[ç]', 'c', text)
    text = re.sub(r'[œ]', 'oe', text)
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    text = re.sub(r'^-+|-+$', '', text)
    return text[:50]

def determine_system_role(person: PersonInput) -> SystemRole:
    """Determine system role based on mapping rules"""
    display_name = person.display_name.lower()
    team = person.team.lower() if person.team else ""
    role = (person.role or "").lower()
    person_type = person.type.lower()
    
    # Rule 1: Laurent Cœurvolan → SYSTEM_ADMIN
    if "laurent" in display_name and ("cœurvolan" in display_name or "coeurvolan" in display_name):
        return SystemRole.SYSTEM_ADMIN
    
    # Rule 2: CFO or Legal & Rights → FINANCE_RESTRICT
    if "cfo" in role or "finance" in role or team == "legal & rights":
        return SystemRole.FINANCE_RESTRICT
    
    # Rule 3: Artists → ARTIST_USER
    if person_type == "artist":
        return SystemRole.ARTIST_USER
    
    # Rule 4: Operations & Management → OPS_MANAGER (with exceptions)
    if team == "operations & management":
        # RH, press, project lead could be LABEL_ADMIN
        if any(x in role for x in ["rh", "presse", "chef de projet", "project"]):
            return SystemRole.OPS_MANAGER
        return SystemRole.OPS_MANAGER
    
    # Rule 5: Creative & Production → CREATIVE_USER
    if team == "creative & production":
        if person_type == "org":
            return SystemRole.PARTNER_VIEW
        return SystemRole.CREATIVE_USER
    
    # Rule 6: Core Team persons → LABEL_ADMIN (except owner who is SYSTEM_ADMIN)
    if team == "core team" and person_type == "person":
        return SystemRole.LABEL_ADMIN
    
    # Rule 7: Distribution, Cultural, Sponsors → PARTNER_VIEW
    if team in ["distribution & media", "cultural partners", "sponsors & support"]:
        return SystemRole.PARTNER_VIEW
    
    # Default fallback
    return SystemRole.PARTNER_VIEW

def generate_placeholder_email(display_name: str) -> str:
    """Generate placeholder email for users without one"""
    slug = slugify(display_name)
    return f"{slug}@fms.local"

# ============== ROUTES FACTORY ==============

def create_org_import_routes(db, audit_logger):
    """Create org import API routes"""
    
    from auth_enhanced import decode_token, hash_password
    
    async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
        if not credentials:
            raise HTTPException(status_code=401, detail="Authentication required")
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0, "password": 0})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    
    def require_admin(user: dict):
        """Check if user has admin privileges for import"""
        role = user.get("role", "")
        system_role = user.get("system_role", "")
        
        # Allow if legacy admin or new SYSTEM_ADMIN/LABEL_ADMIN
        if role in ["admin", "super_admin"] or system_role in ["SYSTEM_ADMIN", "LABEL_ADMIN"]:
            return True
        return False
    
    # ============== TEAMS ENDPOINTS ==============
    
    @org_import_router.get("/teams")
    async def list_teams(user: dict = Depends(get_current_user)):
        """List all teams in workspace"""
        workspace_id = user.get("tenant_id")
        
        teams = await db.teams.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).sort("name", 1).to_list(100)
        
        return {"teams": teams, "count": len(teams)}
    
    @org_import_router.get("/teams/{team_id}")
    async def get_team(team_id: str, user: dict = Depends(get_current_user)):
        """Get team details with members"""
        workspace_id = user.get("tenant_id")
        
        team = await db.teams.find_one(
            {"id": team_id, "workspace_id": workspace_id},
            {"_id": 0}
        )
        
        if not team:
            raise HTTPException(status_code=404, detail="Team not found")
        
        # Get team members (users)
        members = await db.user_profiles.find(
            {"workspace_id": workspace_id, "team_id": team_id},
            {"_id": 0}
        ).to_list(100)
        
        # Get external contacts
        contacts = await db.external_contacts.find(
            {"workspace_id": workspace_id, "team_id": team_id},
            {"_id": 0}
        ).to_list(100)
        
        return {
            "team": team,
            "members": members,
            "external_contacts": contacts
        }
    
    # ============== USER PROFILES ENDPOINTS ==============
    
    @org_import_router.get("/user-profiles")
    async def list_user_profiles(
        team_id: Optional[str] = None,
        system_role: Optional[str] = None,
        status: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """List all user profiles in workspace"""
        workspace_id = user.get("tenant_id")
        
        query = {"workspace_id": workspace_id}
        if team_id:
            query["team_id"] = team_id
        if system_role:
            query["system_role"] = system_role
        if status:
            query["status"] = status
        
        profiles = await db.user_profiles.find(query, {"_id": 0}).to_list(500)
        
        return {"profiles": profiles, "count": len(profiles)}
    
    # ============== EXTERNAL CONTACTS ENDPOINTS ==============
    
    @org_import_router.get("/external-contacts")
    async def list_external_contacts(
        team_id: Optional[str] = None,
        user: dict = Depends(get_current_user)
    ):
        """List all external contacts/orgs in workspace"""
        workspace_id = user.get("tenant_id")
        
        query = {"workspace_id": workspace_id}
        if team_id:
            query["team_id"] = team_id
        
        contacts = await db.external_contacts.find(query, {"_id": 0}).to_list(500)
        
        return {"contacts": contacts, "count": len(contacts)}
    
    # ============== IMPORT ENDPOINT ==============
    
    @org_import_router.post("/workspaces/{workspace_id}/import-org-matrix", response_model=ReconciliationReport)
    async def import_org_matrix(
        workspace_id: str,
        request: Request,
        data: OrgMatrixInput,
        user: dict = Depends(get_current_user)
    ):
        """
        Import full organization matrix into workspace.
        ALL OR NOTHING: If any record fails, entire import fails.
        Only SYSTEM_ADMIN or LABEL_ADMIN can run this.
        """
        # Verify workspace access
        if user.get("tenant_id") != workspace_id:
            raise HTTPException(status_code=403, detail="Cannot import to another workspace")
        
        # Check admin permission
        if not require_admin(user):
            raise HTTPException(status_code=403, detail="Only SYSTEM_ADMIN or LABEL_ADMIN can import org matrix")
        
        # Verify workspace exists
        workspace = await db.tenants.find_one({"id": workspace_id}, {"_id": 0})
        if not workspace:
            raise HTTPException(status_code=404, detail="Workspace not found")
        
        # Generate audit ID for this import
        audit_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        # Log import start
        await audit_logger.log(
            workspace_id=workspace_id,
            action="ORG_IMPORT_STARTED",
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="org_matrix",
            resource_id=audit_id,
            metadata={
                "total_teams": len(data.teams),
                "total_people": len(data.people),
                "workspace_name": data.workspace.name
            }
        )
        
        # Track results
        teams_created = 0
        users_created = 0
        artists_updated = 0
        contacts_created = 0
        profiles_created = 0
        missing_people = []
        errors = []
        
        # Map team name to ID
        team_map = {}
        
        try:
            # ============== PHASE 1: CREATE TEAMS ==============
            for team_input in data.teams:
                team_id = str(uuid.uuid4())
                team_doc = {
                    "id": team_id,
                    "workspace_id": workspace_id,
                    "name": team_input.name,
                    "category": team_input.category,
                    "created_at": now,
                    "created_by": user["id"]
                }
                
                # Check if team already exists
                existing = await db.teams.find_one({
                    "workspace_id": workspace_id,
                    "name": team_input.name
                })
                
                if existing:
                    team_map[team_input.name] = existing["id"]
                else:
                    await db.teams.insert_one(team_doc)
                    team_map[team_input.name] = team_id
                    teams_created += 1
            
            # ============== PHASE 2: PROCESS PEOPLE ==============
            for person in data.people:
                try:
                    team_id = team_map.get(person.team)
                    if not team_id:
                        errors.append(f"Team not found for {person.display_name}: {person.team}")
                        missing_people.append(person.display_name)
                        continue
                    
                    system_role = determine_system_role(person)
                    entity_id = str(uuid.uuid4())
                    
                    if person.type == "org":
                        # ============== CREATE EXTERNAL CONTACT ==============
                        contact_doc = {
                            "id": entity_id,
                            "workspace_id": workspace_id,
                            "team_id": team_id,
                            "display_name": person.display_name,
                            "type": "organization",
                            "role": person.role,
                            "domain": person.domain,
                            "contacts": person.contacts or [],
                            "system_role": system_role.value,
                            "metadata": {
                                "mission": person.mission,
                                "level": person.level
                            },
                            "created_at": now,
                            "created_by": user["id"]
                        }
                        
                        # Check if already exists
                        existing = await db.external_contacts.find_one({
                            "workspace_id": workspace_id,
                            "display_name": person.display_name
                        })
                        
                        if not existing:
                            await db.external_contacts.insert_one(contact_doc)
                            contacts_created += 1
                        
                    elif person.type == "artist":
                        # ============== HANDLE ARTIST ==============
                        # Check if artist already exists in artists collection
                        existing_artist = await db.artists.find_one({
                            "tenant_id": workspace_id,
                            "stage_name": person.display_name
                        })
                        
                        if existing_artist:
                            # Update existing artist with new metadata
                            await db.artists.update_one(
                                {"id": existing_artist["id"]},
                                {"$set": {
                                    "team_id": team_id,
                                    "system_role": system_role.value,
                                    "contract_status": person.status,
                                    "main_genre": person.genre,
                                    "artist_role": person.role,
                                    "updated_at": now
                                }}
                            )
                            entity_id = existing_artist["id"]
                            artists_updated += 1
                        else:
                            # Create new artist
                            artist_doc = {
                                "id": entity_id,
                                "tenant_id": workspace_id,
                                "workspace_id": workspace_id,
                                "team_id": team_id,
                                "stage_name": person.display_name,
                                "legal_name": None,
                                "status": "active" if person.status in ["signed/lead", "catalog"] else "inactive",
                                "contract_status": person.status,
                                "main_genre": person.genre,
                                "artist_role": person.role,
                                "system_role": system_role.value,
                                "country": "Martinique",
                                "created_at": now,
                                "created_by": user["id"]
                            }
                            await db.artists.insert_one(artist_doc)
                            artists_updated += 1
                        
                        # Create user profile for artist
                        profile_doc = {
                            "id": str(uuid.uuid4()),
                            "workspace_id": workspace_id,
                            "user_id": None,  # No user account yet
                            "entity_id": entity_id,
                            "entity_type": "artist",
                            "team_id": team_id,
                            "display_name": person.display_name,
                            "system_role": system_role.value,
                            "status": "INVITED",
                            "requires_activation": True,
                            "email": generate_placeholder_email(person.display_name),
                            "metadata": {
                                "genre": person.genre,
                                "contract_status": person.status,
                                "role": person.role
                            },
                            "created_at": now,
                            "created_by": user["id"]
                        }
                        
                        # Check if profile exists
                        existing_profile = await db.user_profiles.find_one({
                            "workspace_id": workspace_id,
                            "display_name": person.display_name
                        })
                        
                        if not existing_profile:
                            await db.user_profiles.insert_one(profile_doc)
                            profiles_created += 1
                        
                    else:
                        # ============== HANDLE PERSON (team member) ==============
                        # Check if this is the owner (Laurent)
                        is_owner = "laurent" in person.display_name.lower() and "cœurvolan" in person.display_name.lower()
                        
                        if is_owner:
                            # Update existing owner user
                            await db.users.update_one(
                                {"id": user["id"]},
                                {"$set": {
                                    "system_role": SystemRole.SYSTEM_ADMIN.value,
                                    "display_name": person.display_name,
                                    "team_id": team_id,
                                    "level": person.level,
                                    "mission": person.mission,
                                    "updated_at": now
                                }}
                            )
                            entity_id = user["id"]
                        
                        # Create user profile
                        profile_doc = {
                            "id": str(uuid.uuid4()),
                            "workspace_id": workspace_id,
                            "user_id": user["id"] if is_owner else None,
                            "entity_id": entity_id,
                            "entity_type": "person",
                            "team_id": team_id,
                            "display_name": person.display_name,
                            "system_role": system_role.value,
                            "role_title": person.role,
                            "level": person.level,
                            "mission": person.mission,
                            "domain": person.domain,
                            "status": "ACTIVE" if is_owner else "INVITED",
                            "requires_activation": not is_owner,
                            "email": user["email"] if is_owner else generate_placeholder_email(person.display_name),
                            "metadata": {},
                            "created_at": now,
                            "created_by": user["id"]
                        }
                        
                        # Check if profile exists
                        existing_profile = await db.user_profiles.find_one({
                            "workspace_id": workspace_id,
                            "display_name": person.display_name
                        })
                        
                        if not existing_profile:
                            await db.user_profiles.insert_one(profile_doc)
                            profiles_created += 1
                            users_created += 1
                    
                except Exception as e:
                    errors.append(f"Failed to create {person.display_name}: {str(e)}")
                    missing_people.append(person.display_name)
            
            # ============== PHASE 3: RECONCILIATION ==============
            total_expected = len(data.people)
            total_created = profiles_created + contacts_created
            
            # Check if ALL records were created
            if missing_people:
                # FAIL the import
                await audit_logger.log(
                    workspace_id=workspace_id,
                    action="ORG_IMPORT_FAILED",
                    request=request,
                    user_id=user["id"],
                    user_email=user.get("email"),
                    resource_type="org_matrix",
                    resource_id=audit_id,
                    metadata={
                        "missing_count": len(missing_people),
                        "missing_people": missing_people,
                        "errors": errors
                    }
                )
                
                return ReconciliationReport(
                    success=False,
                    workspace_id=workspace_id,
                    total_expected=total_expected,
                    total_created=total_created,
                    teams_created=teams_created,
                    users_created=users_created,
                    artists_updated=artists_updated,
                    contacts_created=contacts_created,
                    missing_people=missing_people,
                    errors=errors,
                    audit_id=audit_id
                )
            
            # Update workspace with org matrix info
            await db.tenants.update_one(
                {"id": workspace_id},
                {"$set": {
                    "name": data.workspace.name,
                    "org_matrix_imported": True,
                    "org_matrix_import_date": now,
                    "updated_at": now
                }}
            )
            
            # Log success
            await audit_logger.log(
                workspace_id=workspace_id,
                action="ORG_IMPORT_COMPLETED",
                request=request,
                user_id=user["id"],
                user_email=user.get("email"),
                resource_type="org_matrix",
                resource_id=audit_id,
                metadata={
                    "teams_created": teams_created,
                    "users_created": users_created,
                    "artists_updated": artists_updated,
                    "contacts_created": contacts_created,
                    "total_created": total_created
                }
            )
            
            return ReconciliationReport(
                success=True,
                workspace_id=workspace_id,
                total_expected=total_expected,
                total_created=total_created,
                teams_created=teams_created,
                users_created=users_created,
                artists_updated=artists_updated,
                contacts_created=contacts_created,
                missing_people=[],
                errors=[],
                audit_id=audit_id
            )
            
        except Exception as e:
            # Log failure
            await audit_logger.log(
                workspace_id=workspace_id,
                action="ORG_IMPORT_FAILED",
                request=request,
                user_id=user["id"],
                user_email=user.get("email"),
                resource_type="org_matrix",
                resource_id=audit_id,
                metadata={"error": str(e)}
            )
            raise HTTPException(status_code=500, detail=f"Import failed: {str(e)}")
    
    # ============== ROLE MATRIX ENDPOINT ==============
    
    @org_import_router.get("/role-matrix")
    async def get_role_matrix(user: dict = Depends(get_current_user)):
        """Get the system role matrix with module access"""
        return {
            "roles": [role.value for role in SystemRole],
            "module_access": {role.value: modules for role, modules in ROLE_MODULE_ACCESS.items()}
        }
    
    # ============== TEAM MATRIX SUMMARY ==============
    
    @org_import_router.get("/team-matrix-summary")
    async def get_team_matrix_summary(user: dict = Depends(get_current_user)):
        """Get full team matrix summary for dashboard"""
        workspace_id = user.get("tenant_id")
        
        # Get all teams
        teams = await db.teams.find(
            {"workspace_id": workspace_id},
            {"_id": 0}
        ).to_list(100)
        
        # Get counts by team
        team_stats = []
        for team in teams:
            member_count = await db.user_profiles.count_documents({
                "workspace_id": workspace_id,
                "team_id": team["id"]
            })
            contact_count = await db.external_contacts.count_documents({
                "workspace_id": workspace_id,
                "team_id": team["id"]
            })
            team_stats.append({
                "id": team["id"],
                "name": team["name"],
                "category": team["category"],
                "members": member_count,
                "contacts": contact_count,
                "total": member_count + contact_count
            })
        
        # Get counts by role
        role_pipeline = [
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": "$system_role", "count": {"$sum": 1}}}
        ]
        role_counts = await db.user_profiles.aggregate(role_pipeline).to_list(20)
        role_stats = {r["_id"]: r["count"] for r in role_counts}
        
        # Get status counts
        status_pipeline = [
            {"$match": {"workspace_id": workspace_id}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        status_counts = await db.user_profiles.aggregate(status_pipeline).to_list(10)
        status_stats = {s["_id"]: s["count"] for s in status_counts}
        
        # Total counts
        total_profiles = await db.user_profiles.count_documents({"workspace_id": workspace_id})
        total_contacts = await db.external_contacts.count_documents({"workspace_id": workspace_id})
        
        return {
            "teams": team_stats,
            "by_role": role_stats,
            "by_status": status_stats,
            "totals": {
                "teams": len(teams),
                "profiles": total_profiles,
                "external_contacts": total_contacts,
                "total": total_profiles + total_contacts
            }
        }
    
    return org_import_router
