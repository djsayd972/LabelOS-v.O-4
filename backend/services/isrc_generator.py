# LabelOS - ISRC Generator Service
# Format: FR-FMS-YY-XXXXX (France, LabelOS registrant, Year, Sequential)

import os
import logging
from datetime import datetime, timezone
from typing import Optional, Tuple
import uuid

logger = logging.getLogger(__name__)

# ISRC Configuration
ISRC_COUNTRY_CODE = os.environ.get("ISRC_COUNTRY_CODE", "FR")  # France
ISRC_REGISTRANT_CODE = os.environ.get("ISRC_REGISTRANT_CODE", "FMS")  # LabelOS registrant
ISRC_YEAR_FORMAT = "%y"  # 2-digit year


class ISRCGenerator:
    """
    Automatic ISRC Generator for LabelOS
    
    ISRC Format: CC-XXX-YY-NNNNN
    - CC: Country code (2 chars) - FR
    - XXX: Registrant code (3 chars) - FMS (LabelOS)
    - YY: Year (2 digits) - Current year
    - NNNNN: Designation code (5 digits) - Sequential per workspace/year
    """
    
    def __init__(self, db):
        self.db = db
        self.collection = db.isrc_sequences
    
    async def generate(
        self,
        workspace_id: str,
        track_id: Optional[str] = None
    ) -> str:
        """
        Generate a new unique ISRC
        
        Args:
            workspace_id: Workspace ID for sequence tracking
            track_id: Optional track ID for logging
        
        Returns:
            ISRC string in format FR-FMS-25-00001
        """
        year = datetime.now(timezone.utc).strftime(ISRC_YEAR_FORMAT)
        sequence_key = f"{workspace_id}_{year}"
        
        # Get and increment sequence atomically
        result = await self.collection.find_one_and_update(
            {"_id": sequence_key},
            {
                "$inc": {"sequence": 1},
                "$setOnInsert": {
                    "workspace_id": workspace_id,
                    "year": year,
                    "created_at": datetime.now(timezone.utc).isoformat()
                },
                "$set": {
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            },
            upsert=True,
            return_document=True
        )
        
        sequence_num = result["sequence"]
        
        # Format: FR-FMS-25-00001
        isrc = f"{ISRC_COUNTRY_CODE}-{ISRC_REGISTRANT_CODE}-{year}-{sequence_num:05d}"
        
        # Log generation
        await self.db.isrc_log.insert_one({
            "id": str(uuid.uuid4()),
            "isrc": isrc,
            "workspace_id": workspace_id,
            "track_id": track_id,
            "sequence": sequence_num,
            "year": year,
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        
        logger.info(f"Generated ISRC: {isrc} for workspace {workspace_id}")
        return isrc
    
    async def validate(self, isrc: str) -> Tuple[bool, str]:
        """
        Validate ISRC format
        
        Args:
            isrc: ISRC string to validate
        
        Returns:
            (is_valid, error_message)
        """
        if not isrc:
            return False, "ISRC cannot be empty"
        
        # Remove hyphens for validation
        clean_isrc = isrc.replace("-", "").upper()
        
        # Must be 12 characters
        if len(clean_isrc) != 12:
            return False, f"ISRC must be 12 characters (got {len(clean_isrc)})"
        
        # Country code (2 letters)
        country = clean_isrc[:2]
        if not country.isalpha():
            return False, f"Invalid country code: {country}"
        
        # Registrant code (3 alphanumeric)
        registrant = clean_isrc[2:5]
        if not registrant.isalnum():
            return False, f"Invalid registrant code: {registrant}"
        
        # Year (2 digits)
        year = clean_isrc[5:7]
        if not year.isdigit():
            return False, f"Invalid year: {year}"
        
        # Designation code (5 digits)
        designation = clean_isrc[7:12]
        if not designation.isdigit():
            return False, f"Invalid designation code: {designation}"
        
        return True, ""
    
    async def is_unique(self, isrc: str, workspace_id: str) -> bool:
        """Check if ISRC is unique within workspace"""
        existing = await self.db.tracks.find_one({
            "workspace_id": workspace_id,
            "isrc": isrc.upper().replace("-", "")
        })
        return existing is None
    
    async def get_stats(self, workspace_id: str) -> dict:
        """Get ISRC generation statistics for workspace"""
        year = datetime.now(timezone.utc).strftime(ISRC_YEAR_FORMAT)
        sequence_key = f"{workspace_id}_{year}"
        
        current = await self.collection.find_one({"_id": sequence_key})
        
        total_generated = await self.db.isrc_log.count_documents({
            "workspace_id": workspace_id
        })
        
        return {
            "workspace_id": workspace_id,
            "current_year": year,
            "year_sequence": current["sequence"] if current else 0,
            "total_generated": total_generated,
            "prefix": f"{ISRC_COUNTRY_CODE}-{ISRC_REGISTRANT_CODE}-{year}"
        }


def create_isrc_generator(db) -> ISRCGenerator:
    """Factory function to create ISRC generator"""
    return ISRCGenerator(db)
