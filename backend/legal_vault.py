# Legal Vault Module for LabelOS v1
# Phase B: Documents / Contracts / IDs / IBAN with encrypted-at-rest ready schema
# Strict workspace isolation, RBAC enforcement, audit logging, secure file handling

from fastapi import APIRouter, HTTPException, Depends, Request, UploadFile, File, Form, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from enum import Enum
import uuid
import os

legal_vault_router = APIRouter(prefix="/api/legal-vault", tags=["legal-vault"])
security = HTTPBearer(auto_error=False)

# ============== ENUMS ==============
class OwnerType(str, Enum):
    ARTIST = "artist"
    PROJECT = "project"
    PARTNER = "partner"
    WORKSPACE = "workspace"
    USER = "user"

class DocumentCategory(str, Enum):
    CONTRACT = "contract"
    ID = "id"
    IBAN = "iban"
    INVOICE = "invoice"
    LEGAL = "legal"
    OTHER = "other"

class AccessLevel(str, Enum):
    ADMIN_ONLY = "admin_only"
    MANAGEMENT = "management"
    ARTIST_SELF = "artist_self"
    TEAM = "team"
    CUSTOM_RESERVED = "custom_reserved"  # Future use

class RetentionPolicy(str, Enum):
    PERMANENT = "permanent"
    SEVEN_YEARS = "7_years"
    FIVE_YEARS = "5_years"
    THREE_YEARS = "3_years"
    ONE_YEAR = "1_year"
    PROJECT_END = "project_end"
    CONTRACT_END = "contract_end"

# ============== MODELS ==============
class DocumentCreate(BaseModel):
    owner_type: OwnerType
    owner_id: Optional[str] = None
    category: DocumentCategory
    retention_policy: RetentionPolicy
    access_level: Optional[AccessLevel] = None  # Will be set based on role if not provided
    description: Optional[str] = None
    tags: Optional[List[str]] = None

class DocumentUpdate(BaseModel):
    category: Optional[DocumentCategory] = None
    retention_policy: Optional[RetentionPolicy] = None
    access_level: Optional[AccessLevel] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None

class DocumentResponse(BaseModel):
    id: str
    workspace_id: str
    owner_type: str
    owner_id: Optional[str]
    category: str
    filename: str
    mime: str
    size: int
    checksum: str
    access_level: str
    retention_policy: str
    description: Optional[str]
    tags: Optional[List[str]]
    created_by: str
    created_at: str
    updated_at: Optional[str]
    download_url: Optional[str] = None

# ============== ACCESS CONTROL ==============
class LegalVaultAccessChecker:
    """Centralized access checker for Legal Vault documents"""
    
    def __init__(self, db, rbac_checker):
        self.db = db
        self.rbac = rbac_checker
    
    def get_default_access_level(self, role: str) -> AccessLevel:
        """Get default access level based on user role"""
        if role in ["super_admin", "admin"]:
            return AccessLevel.MANAGEMENT
        elif role == "manager":
            return AccessLevel.MANAGEMENT
        elif role == "artist":
            return AccessLevel.ARTIST_SELF
        else:
            return AccessLevel.TEAM
    
    def can_upload(self, user: dict) -> bool:
        """Check if user can upload documents"""
        role = user.get("role", "viewer")
        # Viewer cannot upload
        if role == "viewer":
            return False
        return True
    
    def can_set_access_level(self, user: dict, access_level: AccessLevel) -> bool:
        """Check if user can set specific access level"""
        role = user.get("role", "viewer")
        
        # Only admin+ can set admin_only
        if access_level == AccessLevel.ADMIN_ONLY:
            return role in ["super_admin", "admin"]
        
        # Artists can only set artist_self for their own docs
        if role == "artist":
            return access_level == AccessLevel.ARTIST_SELF
        
        # Manager can set management, team, artist_self
        if role == "manager":
            return access_level in [AccessLevel.MANAGEMENT, AccessLevel.TEAM, AccessLevel.ARTIST_SELF]
        
        return True  # Admin/super_admin can set any
    
    async def can_access_document(self, user: dict, document: dict) -> bool:
        """Check if user can access a specific document"""
        role = user.get("role", "viewer")
        user_id = user.get("id")
        tenant_id = user.get("tenant_id")
        
        # Tenant isolation check (CRITICAL)
        if document.get("workspace_id") != tenant_id:
            return False
        
        doc_access_level = document.get("access_level", "team")
        doc_owner_type = document.get("owner_type")
        doc_owner_id = document.get("owner_id")
        
        # Super admin / Admin: full access
        if role in ["super_admin", "admin"]:
            return True
        
        # Manager: cannot access admin_only
        if role == "manager":
            return doc_access_level != AccessLevel.ADMIN_ONLY.value
        
        # Viewer: read-only on team docs (not admin_only)
        if role == "viewer":
            return doc_access_level in [AccessLevel.TEAM.value, AccessLevel.MANAGEMENT.value]
        
        # Artist: complex rules
        if role == "artist":
            # Get artist's linked artist_id (if any)
            artist_id = user.get("artist_id")
            
            # Can access docs linked to them
            if doc_owner_type == OwnerType.ARTIST.value and doc_owner_id == artist_id:
                return doc_access_level in [AccessLevel.ARTIST_SELF.value, AccessLevel.TEAM.value]
            
            # Can access docs linked to user directly
            if doc_owner_type == OwnerType.USER.value and doc_owner_id == user_id:
                return doc_access_level in [AccessLevel.ARTIST_SELF.value, AccessLevel.TEAM.value]
            
            # Can access team docs
            if doc_access_level == AccessLevel.TEAM.value:
                return True
            
            return False
        
        return False
    
    async def can_modify_document(self, user: dict, document: dict) -> bool:
        """Check if user can modify a document"""
        role = user.get("role", "viewer")
        
        # Viewer cannot modify
        if role == "viewer":
            return False
        
        # First check basic access
        if not await self.can_access_document(user, document):
            return False
        
        # Artist can only modify their own docs
        if role == "artist":
            doc_owner_type = document.get("owner_type")
            doc_owner_id = document.get("owner_id")
            artist_id = user.get("artist_id")
            return doc_owner_type == OwnerType.ARTIST.value and doc_owner_id == artist_id
        
        return True
    
    async def can_delete_document(self, user: dict, document: dict) -> bool:
        """Check if user can delete a document"""
        role = user.get("role", "viewer")
        
        # Only admin+ can delete
        if role not in ["super_admin", "admin"]:
            return False
        
        # Check access
        return await self.can_access_document(user, document)
    
    def build_query_filter(self, user: dict, base_filter: dict = None) -> dict:
        """Build MongoDB query filter based on user's access level"""
        role = user.get("role", "viewer")
        user_id = user.get("id")
        tenant_id = user.get("tenant_id")
        
        # Start with workspace isolation (CRITICAL)
        query = {"workspace_id": tenant_id}
        
        if base_filter:
            query.update(base_filter)
        
        # Super admin / Admin: all docs
        if role in ["super_admin", "admin"]:
            return query
        
        # Manager: exclude admin_only
        if role == "manager":
            query["access_level"] = {"$ne": AccessLevel.ADMIN_ONLY.value}
            return query
        
        # Viewer: only team and management docs
        if role == "viewer":
            query["access_level"] = {"$in": [AccessLevel.TEAM.value, AccessLevel.MANAGEMENT.value]}
            return query
        
        # Artist: complex filter
        if role == "artist":
            artist_id = user.get("artist_id")
            query["$or"] = [
                # Docs linked to their artist profile
                {"owner_type": OwnerType.ARTIST.value, "owner_id": artist_id, "access_level": {"$in": [AccessLevel.ARTIST_SELF.value, AccessLevel.TEAM.value]}},
                # Docs linked to them as user
                {"owner_type": OwnerType.USER.value, "owner_id": user_id, "access_level": {"$in": [AccessLevel.ARTIST_SELF.value, AccessLevel.TEAM.value]}},
                # Team docs
                {"access_level": AccessLevel.TEAM.value}
            ]
            return query
        
        # Default: only team docs
        query["access_level"] = AccessLevel.TEAM.value
        return query


# ============== ROUTES FACTORY ==============
def create_legal_vault_routes(db, audit_logger, rbac_checker, file_handler):
    """Create Legal Vault API routes"""
    
    from auth_enhanced import decode_token
    from security import AuditAction, Permission
    
    access_checker = LegalVaultAccessChecker(db, rbac_checker)
    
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
    
    # ============== LIST DOCUMENTS ==============
    @legal_vault_router.get("/documents", response_model=List[DocumentResponse])
    async def list_documents(
        request: Request,
        category: Optional[str] = None,
        owner_type: Optional[str] = None,
        owner_id: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = Query(50, le=200),
        user: dict = Depends(get_current_user)
    ):
        """List documents user has access to"""
        # Build base filter
        base_filter = {}
        if category:
            base_filter["category"] = category
        if owner_type:
            base_filter["owner_type"] = owner_type
        if owner_id:
            base_filter["owner_id"] = owner_id
        if search:
            base_filter["filename"] = {"$regex": search, "$options": "i"}
        
        # Apply access control filter
        query = access_checker.build_query_filter(user, base_filter)
        
        # Fetch documents
        docs = await db.legal_vault_documents.find(
            query, {"_id": 0}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        # Add download URLs for permitted docs
        result = []
        for doc in docs:
            doc_response = DocumentResponse(
                id=doc["id"],
                workspace_id=doc["workspace_id"],
                owner_type=doc["owner_type"],
                owner_id=doc.get("owner_id"),
                category=doc["category"],
                filename=doc["filename"],
                mime=doc["mime"],
                size=doc["size"],
                checksum=doc["checksum"],
                access_level=doc["access_level"],
                retention_policy=doc["retention_policy"],
                description=doc.get("description"),
                tags=doc.get("tags"),
                created_by=doc["created_by"],
                created_at=doc["created_at"],
                updated_at=doc.get("updated_at")
            )
            result.append(doc_response)
        
        return result
    
    # ============== UPLOAD DOCUMENT ==============
    @legal_vault_router.post("/documents", response_model=DocumentResponse)
    async def upload_document(
        request: Request,
        file: UploadFile = File(...),
        owner_type: str = Form(...),
        owner_id: Optional[str] = Form(None),
        category: str = Form(...),
        retention_policy: str = Form(...),
        access_level: Optional[str] = Form(None),
        description: Optional[str] = Form(None),
        user: dict = Depends(get_current_user)
    ):
        """Upload a new document to Legal Vault"""
        # Check upload permission
        if not access_checker.can_upload(user):
            await audit_logger.log(
                workspace_id=user["tenant_id"],
                action=AuditAction.ACCESS_DENIED,
                request=request,
                user_id=user["id"],
                user_email=user.get("email"),
                resource_type="legal_vault",
                metadata={"reason": "upload_denied", "role": user.get("role")}
            )
            raise HTTPException(status_code=403, detail="You don't have permission to upload documents")
        
        # Validate owner_type
        try:
            owner_type_enum = OwnerType(owner_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid owner_type: {owner_type}")
        
        # Validate category
        try:
            category_enum = DocumentCategory(category)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
        
        # Validate retention_policy
        try:
            retention_enum = RetentionPolicy(retention_policy)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid retention_policy: {retention_policy}")
        
        # Determine access level
        if access_level:
            try:
                access_level_enum = AccessLevel(access_level)
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid access_level: {access_level}")
            
            # Check if user can set this access level
            if not access_checker.can_set_access_level(user, access_level_enum):
                raise HTTPException(status_code=403, detail=f"You cannot set access_level to {access_level}")
        else:
            access_level_enum = access_checker.get_default_access_level(user["role"])
        
        # Artist restrictions
        if user["role"] == "artist":
            # Artists can only upload docs linked to themselves
            artist_id = user.get("artist_id")
            if owner_type_enum != OwnerType.ARTIST or owner_id != artist_id:
                raise HTTPException(status_code=403, detail="Artists can only upload documents linked to themselves")
            access_level_enum = AccessLevel.ARTIST_SELF
        
        # Validate owner_id when required
        if owner_type_enum in [OwnerType.ARTIST, OwnerType.PROJECT, OwnerType.PARTNER, OwnerType.USER]:
            if not owner_id:
                raise HTTPException(status_code=400, detail=f"owner_id is required for owner_type={owner_type}")
        
        # Save file using SecureFileHandler
        try:
            file_result = await file_handler.save_file(
                file=file,
                workspace_id=user["tenant_id"],
                category=f"legal_vault/{category}"
            )
        except HTTPException as e:
            raise e
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")
        
        # Create document record
        doc_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        document = {
            "id": doc_id,
            "workspace_id": user["tenant_id"],
            "owner_type": owner_type_enum.value,
            "owner_id": owner_id,
            "category": category_enum.value,
            "filename": file_result["filename"],
            "storage_key": file_result["storage_key"],
            "checksum": file_result["checksum"],
            "mime": file_result["mime_type"],
            "size": file_result["size"],
            "access_level": access_level_enum.value,
            "retention_policy": retention_enum.value,
            "description": description,
            "tags": [],
            "created_by": user["id"],
            "created_at": now,
            "updated_at": now,
            "deleted": False
        }
        
        await db.legal_vault_documents.insert_one(document)
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.UPLOAD,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="legal_vault",
            resource_id=doc_id,
            metadata={
                "filename": file_result["filename"],
                "category": category,
                "access_level": access_level_enum.value,
                "size": file_result["size"]
            }
        )
        
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.CREATE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="legal_vault",
            resource_id=doc_id,
            diff=document
        )
        
        return DocumentResponse(
            id=doc_id,
            workspace_id=user["tenant_id"],
            owner_type=owner_type_enum.value,
            owner_id=owner_id,
            category=category_enum.value,
            filename=file_result["filename"],
            mime=file_result["mime_type"],
            size=file_result["size"],
            checksum=file_result["checksum"],
            access_level=access_level_enum.value,
            retention_policy=retention_enum.value,
            description=description,
            tags=[],
            created_by=user["id"],
            created_at=now,
            updated_at=now
        )
    
    # ============== GET DOCUMENT ==============
    @legal_vault_router.get("/documents/{doc_id}", response_model=DocumentResponse)
    async def get_document(
        request: Request,
        doc_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Get document metadata"""
        # Fetch document with workspace isolation
        document = await db.legal_vault_documents.find_one(
            {"id": doc_id, "workspace_id": user["tenant_id"], "deleted": {"$ne": True}},
            {"_id": 0}
        )
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Check access
        if not await access_checker.can_access_document(user, document):
            await audit_logger.log(
                workspace_id=user["tenant_id"],
                action=AuditAction.ACCESS_DENIED,
                request=request,
                user_id=user["id"],
                user_email=user.get("email"),
                resource_type="legal_vault",
                resource_id=doc_id,
                metadata={"reason": "access_denied"}
            )
            raise HTTPException(status_code=403, detail="Access denied")
        
        return DocumentResponse(
            id=document["id"],
            workspace_id=document["workspace_id"],
            owner_type=document["owner_type"],
            owner_id=document.get("owner_id"),
            category=document["category"],
            filename=document["filename"],
            mime=document["mime"],
            size=document["size"],
            checksum=document["checksum"],
            access_level=document["access_level"],
            retention_policy=document["retention_policy"],
            description=document.get("description"),
            tags=document.get("tags"),
            created_by=document["created_by"],
            created_at=document["created_at"],
            updated_at=document.get("updated_at")
        )
    
    # ============== DOWNLOAD DOCUMENT ==============
    @legal_vault_router.get("/documents/{doc_id}/download")
    async def download_document(
        request: Request,
        doc_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Download document file"""
        # Fetch document with workspace isolation
        document = await db.legal_vault_documents.find_one(
            {"id": doc_id, "workspace_id": user["tenant_id"], "deleted": {"$ne": True}},
            {"_id": 0}
        )
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Check access
        if not await access_checker.can_access_document(user, document):
            await audit_logger.log(
                workspace_id=user["tenant_id"],
                action=AuditAction.ACCESS_DENIED,
                request=request,
                user_id=user["id"],
                user_email=user.get("email"),
                resource_type="legal_vault",
                resource_id=doc_id,
                metadata={"reason": "download_denied"}
            )
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Audit log download
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.DOWNLOAD,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="legal_vault",
            resource_id=doc_id,
            metadata={"filename": document["filename"]}
        )
        
        # Get file stream
        try:
            file_stream = await file_handler.get_file_stream(document["storage_key"])
            
            return StreamingResponse(
                file_stream(),
                media_type=document["mime"],
                headers={
                    "Content-Disposition": f'attachment; filename="{document["filename"]}"',
                    "Content-Length": str(document["size"])
                }
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Download failed: {str(e)}")
    
    # ============== UPDATE DOCUMENT ==============
    @legal_vault_router.patch("/documents/{doc_id}", response_model=DocumentResponse)
    async def update_document(
        request: Request,
        doc_id: str,
        update_data: DocumentUpdate,
        user: dict = Depends(get_current_user)
    ):
        """Update document metadata"""
        # Fetch document with workspace isolation
        document = await db.legal_vault_documents.find_one(
            {"id": doc_id, "workspace_id": user["tenant_id"], "deleted": {"$ne": True}},
            {"_id": 0}
        )
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Check modify permission
        if not await access_checker.can_modify_document(user, document):
            await audit_logger.log(
                workspace_id=user["tenant_id"],
                action=AuditAction.ACCESS_DENIED,
                request=request,
                user_id=user["id"],
                user_email=user.get("email"),
                resource_type="legal_vault",
                resource_id=doc_id,
                metadata={"reason": "modify_denied"}
            )
            raise HTTPException(status_code=403, detail="You don't have permission to modify this document")
        
        # Build update
        updates = {}
        diff = {"before": {}, "after": {}}
        
        if update_data.category is not None:
            diff["before"]["category"] = document["category"]
            diff["after"]["category"] = update_data.category.value
            updates["category"] = update_data.category.value
        
        if update_data.retention_policy is not None:
            diff["before"]["retention_policy"] = document["retention_policy"]
            diff["after"]["retention_policy"] = update_data.retention_policy.value
            updates["retention_policy"] = update_data.retention_policy.value
        
        if update_data.access_level is not None:
            # Check if user can set this access level
            if not access_checker.can_set_access_level(user, update_data.access_level):
                raise HTTPException(status_code=403, detail=f"You cannot set access_level to {update_data.access_level.value}")
            diff["before"]["access_level"] = document["access_level"]
            diff["after"]["access_level"] = update_data.access_level.value
            updates["access_level"] = update_data.access_level.value
        
        if update_data.description is not None:
            diff["before"]["description"] = document.get("description")
            diff["after"]["description"] = update_data.description
            updates["description"] = update_data.description
        
        if update_data.tags is not None:
            diff["before"]["tags"] = document.get("tags")
            diff["after"]["tags"] = update_data.tags
            updates["tags"] = update_data.tags
        
        if not updates:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        
        # Apply update
        await db.legal_vault_documents.update_one(
            {"id": doc_id},
            {"$set": updates}
        )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.UPDATE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="legal_vault",
            resource_id=doc_id,
            diff=diff
        )
        
        # Fetch updated document
        updated_doc = await db.legal_vault_documents.find_one({"id": doc_id}, {"_id": 0})
        
        return DocumentResponse(
            id=updated_doc["id"],
            workspace_id=updated_doc["workspace_id"],
            owner_type=updated_doc["owner_type"],
            owner_id=updated_doc.get("owner_id"),
            category=updated_doc["category"],
            filename=updated_doc["filename"],
            mime=updated_doc["mime"],
            size=updated_doc["size"],
            checksum=updated_doc["checksum"],
            access_level=updated_doc["access_level"],
            retention_policy=updated_doc["retention_policy"],
            description=updated_doc.get("description"),
            tags=updated_doc.get("tags"),
            created_by=updated_doc["created_by"],
            created_at=updated_doc["created_at"],
            updated_at=updated_doc.get("updated_at")
        )
    
    # ============== DELETE DOCUMENT ==============
    @legal_vault_router.delete("/documents/{doc_id}")
    async def delete_document(
        request: Request,
        doc_id: str,
        user: dict = Depends(get_current_user)
    ):
        """Delete document (soft delete)"""
        # Fetch document with workspace isolation
        document = await db.legal_vault_documents.find_one(
            {"id": doc_id, "workspace_id": user["tenant_id"], "deleted": {"$ne": True}},
            {"_id": 0}
        )
        
        if not document:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Check delete permission
        if not await access_checker.can_delete_document(user, document):
            await audit_logger.log(
                workspace_id=user["tenant_id"],
                action=AuditAction.ACCESS_DENIED,
                request=request,
                user_id=user["id"],
                user_email=user.get("email"),
                resource_type="legal_vault",
                resource_id=doc_id,
                metadata={"reason": "delete_denied"}
            )
            raise HTTPException(status_code=403, detail="Only admins can delete documents")
        
        # Soft delete
        await db.legal_vault_documents.update_one(
            {"id": doc_id},
            {"$set": {
                "deleted": True,
                "deleted_at": datetime.now(timezone.utc).isoformat(),
                "deleted_by": user["id"]
            }}
        )
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=AuditAction.DELETE,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="legal_vault",
            resource_id=doc_id,
            metadata={"filename": document["filename"]}
        )
        
        return {"message": "Document deleted", "id": doc_id}
    
    # ============== DOCUMENT STATS ==============
    @legal_vault_router.get("/stats")
    async def get_vault_stats(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get Legal Vault statistics for workspace"""
        tenant_id = user["tenant_id"]
        
        # Total documents (that user can see)
        query = access_checker.build_query_filter(user, {"deleted": {"$ne": True}})
        total_docs = await db.legal_vault_documents.count_documents(query)
        
        # By category
        pipeline = [
            {"$match": query},
            {"$group": {"_id": "$category", "count": {"$sum": 1}}}
        ]
        category_stats = await db.legal_vault_documents.aggregate(pipeline).to_list(100)
        
        # Total size
        size_pipeline = [
            {"$match": query},
            {"$group": {"_id": None, "total_size": {"$sum": "$size"}}}
        ]
        size_result = await db.legal_vault_documents.aggregate(size_pipeline).to_list(1)
        total_size = size_result[0]["total_size"] if size_result else 0
        
        return {
            "total_documents": total_docs,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "by_category": {item["_id"]: item["count"] for item in category_stats}
        }
    
    return legal_vault_router
