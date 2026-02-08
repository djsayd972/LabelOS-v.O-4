# GDPR Module for LabelOS v1
# Phase B: Export/Delete account placeholders with audit logging
# These are stubs that log the request but don't perform destructive actions yet

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from datetime import datetime, timezone
import uuid

gdpr_router = APIRouter(prefix="/api/gdpr", tags=["gdpr"])
security = HTTPBearer(auto_error=False)

# ============== MODELS ==============
class GDPRRequest(BaseModel):
    confirmation: str  # Must be "CONFIRM" to proceed
    reason: str = None

class GDPRResponse(BaseModel):
    request_id: str
    status: str
    message: str
    estimated_completion: str = None

# ============== AUDIT ACTIONS FOR GDPR ==============
class GDPRAuditAction:
    EXPORT_REQUEST = "gdpr.export_request"
    DELETE_REQUEST = "gdpr.delete_request"
    EXPORT_COMPLETED = "gdpr.export_completed"
    DELETE_COMPLETED = "gdpr.delete_completed"

# ============== ROUTES FACTORY ==============
def create_gdpr_routes(db, audit_logger):
    """Create GDPR API routes"""
    
    from auth_enhanced import decode_token
    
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
    
    @gdpr_router.post("/export-account", response_model=GDPRResponse)
    async def request_data_export(
        request: Request,
        data: GDPRRequest,
        user: dict = Depends(get_current_user)
    ):
        """
        Request export of all user data (GDPR Article 20 - Data Portability)
        
        STUB: This creates a request record and audit log but does not yet
        generate the actual export. Full implementation in Phase 4.
        """
        if data.confirmation != "CONFIRM":
            raise HTTPException(
                status_code=400,
                detail="You must send confirmation='CONFIRM' to proceed"
            )
        
        request_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        # Create GDPR request record
        gdpr_request = {
            "id": request_id,
            "workspace_id": user["tenant_id"],
            "user_id": user["id"],
            "user_email": user.get("email"),
            "type": "export",
            "status": "pending",
            "reason": data.reason,
            "created_at": now,
            "completed_at": None,
            "export_url": None
        }
        
        await db.gdpr_requests.insert_one(gdpr_request)
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=GDPRAuditAction.EXPORT_REQUEST,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="gdpr",
            resource_id=request_id,
            metadata={
                "type": "export",
                "reason": data.reason
            }
        )
        
        return GDPRResponse(
            request_id=request_id,
            status="pending",
            message="Your data export request has been received. You will be notified when the export is ready.",
            estimated_completion="Within 30 days as per GDPR requirements"
        )
    
    @gdpr_router.post("/delete-account", response_model=GDPRResponse)
    async def request_account_deletion(
        request: Request,
        data: GDPRRequest,
        user: dict = Depends(get_current_user)
    ):
        """
        Request deletion of account and all associated data (GDPR Article 17 - Right to Erasure)
        
        STUB: This creates a request record and audit log but does not yet
        perform the actual deletion. Full implementation in Phase 4.
        
        Note: Some data may be retained for legal/compliance reasons (e.g., financial records).
        """
        if data.confirmation != "CONFIRM":
            raise HTTPException(
                status_code=400,
                detail="You must send confirmation='CONFIRM' to proceed"
            )
        
        request_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        
        # Create GDPR request record
        gdpr_request = {
            "id": request_id,
            "workspace_id": user["tenant_id"],
            "user_id": user["id"],
            "user_email": user.get("email"),
            "type": "delete",
            "status": "pending",
            "reason": data.reason,
            "created_at": now,
            "completed_at": None,
            "retention_exceptions": [
                "Financial records (7 years legal requirement)",
                "Audit logs (compliance)",
                "Contract data (until contract end + retention period)"
            ]
        }
        
        await db.gdpr_requests.insert_one(gdpr_request)
        
        # Audit log
        await audit_logger.log(
            workspace_id=user["tenant_id"],
            action=GDPRAuditAction.DELETE_REQUEST,
            request=request,
            user_id=user["id"],
            user_email=user.get("email"),
            resource_type="gdpr",
            resource_id=request_id,
            metadata={
                "type": "delete",
                "reason": data.reason
            }
        )
        
        return GDPRResponse(
            request_id=request_id,
            status="pending",
            message="Your account deletion request has been received. Please note that some data may be retained for legal compliance. You will be notified when the process is complete.",
            estimated_completion="Within 30 days as per GDPR requirements"
        )
    
    @gdpr_router.get("/requests")
    async def get_my_gdpr_requests(
        request: Request,
        user: dict = Depends(get_current_user)
    ):
        """Get user's GDPR requests"""
        requests = await db.gdpr_requests.find(
            {"user_id": user["id"], "workspace_id": user["tenant_id"]},
            {"_id": 0}
        ).sort("created_at", -1).to_list(50)
        
        return {"requests": requests}
    
    @gdpr_router.get("/policy")
    async def get_data_retention_policy():
        """Get data retention policy information"""
        return {
            "retention_policies": {
                "permanent": {
                    "name": "Permanent",
                    "description": "Data kept indefinitely until manual deletion",
                    "use_case": "Core business records"
                },
                "7_years": {
                    "name": "7 Years",
                    "description": "Financial and tax records retention",
                    "use_case": "Invoices, contracts, financial documents"
                },
                "5_years": {
                    "name": "5 Years",
                    "description": "Standard business records",
                    "use_case": "General contracts, agreements"
                },
                "3_years": {
                    "name": "3 Years",
                    "description": "Operational records",
                    "use_case": "Project documents, communications"
                },
                "1_year": {
                    "name": "1 Year",
                    "description": "Short-term records",
                    "use_case": "Temporary documents, drafts"
                },
                "project_end": {
                    "name": "Project End + Retention",
                    "description": "Kept until project completion plus retention period",
                    "use_case": "Project-specific documents"
                },
                "contract_end": {
                    "name": "Contract End + Retention",
                    "description": "Kept until contract termination plus legal retention",
                    "use_case": "Contract-related documents"
                }
            },
            "gdpr_rights": {
                "access": "Right to access your personal data",
                "rectification": "Right to correct inaccurate data",
                "erasure": "Right to be forgotten (with exceptions)",
                "portability": "Right to receive your data in portable format",
                "restriction": "Right to restrict processing",
                "objection": "Right to object to processing"
            },
            "legal_basis": {
                "contract": "Processing necessary for contract performance",
                "consent": "Processing based on explicit consent",
                "legal_obligation": "Processing required by law",
                "legitimate_interest": "Processing for legitimate business purposes"
            }
        }
    
    return gdpr_router
