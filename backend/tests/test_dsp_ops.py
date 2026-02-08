# Tests for DSP Ops Module (Phase C)
# Tests tenant isolation, RBAC, QC, and export functionality

import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, AsyncMock, patch
import json
import uuid
from datetime import datetime, timezone

# Mock data
MOCK_WORKSPACE_ID = "workspace-test-123"
MOCK_USER_ID = "user-test-456"
MOCK_ARTIST_ID = "artist-test-789"

def create_mock_user(role="admin", tenant_id=MOCK_WORKSPACE_ID, user_id=MOCK_USER_ID):
    return {
        "id": user_id,
        "email": f"{role}@test.com",
        "role": role,
        "tenant_id": tenant_id,
        "artist_id": MOCK_ARTIST_ID if role == "artist" else None
    }

def create_mock_release(workspace_id=MOCK_WORKSPACE_ID, status="DRAFT"):
    return {
        "id": str(uuid.uuid4()),
        "workspace_id": workspace_id,
        "artist_id": MOCK_ARTIST_ID,
        "title": "Test Release",
        "type": "single",
        "release_date": "2025-01-15",
        "status": status,
        "upc": "123456789012",
        "label_copy": "Test Label",
        "genre": "Pop",
        "subgenre": "Indie Pop",
        "copyright_line": "© 2025 Test Label",
        "production_line": "℗ 2025 Test Label",
        "created_by": MOCK_USER_ID,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

def create_mock_track(release_id, workspace_id=MOCK_WORKSPACE_ID):
    return {
        "id": str(uuid.uuid4()),
        "workspace_id": workspace_id,
        "release_id": release_id,
        "title": "Test Track",
        "version": "main",
        "isrc": "USRC12345678",
        "bpm": 120,
        "key": "C Major",
        "duration": 180,
        "explicit": False,
        "track_number": 1,
        "disc_number": 1,
        "composer": "Test Composer",
        "lyricist": "Test Lyricist",
        "producer": "Test Producer",
        "created_by": MOCK_USER_ID,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "audio_asset_id": None
    }


class TestDSPOpsAccessControl:
    """Test access control for DSP Ops"""
    
    def test_admin_can_create_release(self):
        """Admin can create releases"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="admin")
        assert checker.can_create_release(user) == True
    
    def test_manager_can_create_release(self):
        """Manager can create releases"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="manager")
        assert checker.can_create_release(user) == True
    
    def test_viewer_cannot_create_release(self):
        """Viewer cannot create releases"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="viewer")
        assert checker.can_create_release(user) == False
    
    def test_artist_cannot_create_release(self):
        """Artist cannot create releases"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="artist")
        assert checker.can_create_release(user) == False
    
    def test_manager_cannot_edit_after_sent(self):
        """Manager cannot edit release after SENT"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="manager")
        release = create_mock_release(status="SENT")
        assert checker.can_edit_release(user, release) == False
    
    def test_admin_can_edit_after_sent(self):
        """Admin can edit release after SENT"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="admin")
        release = create_mock_release(status="SENT")
        assert checker.can_edit_release(user, release) == True
    
    def test_viewer_cannot_edit_release(self):
        """Viewer cannot edit any release"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="viewer")
        release = create_mock_release(status="DRAFT")
        assert checker.can_edit_release(user, release) == False
    
    def test_only_admin_can_delete(self):
        """Only admin can delete releases"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        
        release = create_mock_release(status="DRAFT")
        
        admin = create_mock_user(role="admin")
        manager = create_mock_user(role="manager")
        viewer = create_mock_user(role="viewer")
        
        assert checker.can_delete_release(admin, release) == True
        assert checker.can_delete_release(manager, release) == False
        assert checker.can_delete_release(viewer, release) == False
    
    def test_cannot_delete_sent_release(self):
        """Cannot delete release after SENT"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="admin")
        release = create_mock_release(status="SENT")
        assert checker.can_delete_release(user, release) == False
    
    def test_can_export_ready_release(self):
        """Can export READY release"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="manager")
        release = create_mock_release(status="READY")
        assert checker.can_export_release(user, release) == True
    
    def test_cannot_export_draft_release(self):
        """Cannot export DRAFT release"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="manager")
        release = create_mock_release(status="DRAFT")
        assert checker.can_export_release(user, release) == False
    
    def test_artist_cannot_export(self):
        """Artist cannot export even READY releases"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="artist")
        release = create_mock_release(status="READY")
        assert checker.can_export_release(user, release) == False


class TestTenantIsolation:
    """Test tenant isolation in query filters"""
    
    def test_admin_query_filter_includes_workspace(self):
        """Admin query includes workspace_id"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="admin")
        query = checker.build_query_filter(user)
        assert query["workspace_id"] == MOCK_WORKSPACE_ID
    
    def test_artist_query_includes_artist_id(self):
        """Artist query includes their artist_id"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="artist")
        query = checker.build_query_filter(user)
        assert query["workspace_id"] == MOCK_WORKSPACE_ID
        assert query["artist_id"] == MOCK_ARTIST_ID
    
    def test_artist_without_link_sees_nothing(self):
        """Artist without artist_id sees no releases"""
        from dsp_ops import DSPOpsAccessChecker
        checker = DSPOpsAccessChecker(None, None)
        user = create_mock_user(role="artist")
        user["artist_id"] = None
        query = checker.build_query_filter(user)
        assert "_impossible" in query  # Forces empty result


class TestQCEngine:
    """Test QC Engine logic"""
    
    @pytest.mark.asyncio
    async def test_complete_release_passes_qc(self):
        """Complete release should pass QC"""
        from dsp_ops import QCEngine
        
        mock_db = MagicMock()
        mock_db.metadata_qc = MagicMock()
        mock_db.metadata_qc.update_one = AsyncMock()
        
        qc = QCEngine(mock_db)
        release = create_mock_release()
        tracks = [create_mock_track(release["id"])]
        tracks[0]["audio_asset_id"] = "audio-123"  # Has audio
        
        result = await qc.check_release(release, tracks)
        
        assert result["score"] >= 85
        assert result["passed"] == True
        assert len(result["missing_fields"]) == 0
    
    @pytest.mark.asyncio
    async def test_release_missing_required_fails(self):
        """Release missing required fields fails QC"""
        from dsp_ops import QCEngine
        
        mock_db = MagicMock()
        mock_db.metadata_qc = MagicMock()
        mock_db.metadata_qc.update_one = AsyncMock()
        
        qc = QCEngine(mock_db)
        release = create_mock_release()
        release["artist_id"] = None  # Missing required
        release["title"] = None
        
        result = await qc.check_release(release, [])
        
        assert result["score"] < 85
        assert result["passed"] == False
        assert "artist_id" in result["missing_fields"]
        assert "title" in result["missing_fields"]
    
    @pytest.mark.asyncio
    async def test_release_no_tracks_warns(self):
        """Release with no tracks generates warning"""
        from dsp_ops import QCEngine
        
        mock_db = MagicMock()
        mock_db.metadata_qc = MagicMock()
        mock_db.metadata_qc.update_one = AsyncMock()
        
        qc = QCEngine(mock_db)
        release = create_mock_release()
        
        result = await qc.check_release(release, [])
        
        assert any("No tracks" in w for w in result["warnings"])
    
    @pytest.mark.asyncio
    async def test_track_missing_fields_warns(self):
        """Track missing optional fields generates warnings"""
        from dsp_ops import QCEngine
        
        mock_db = MagicMock()
        mock_db.metadata_qc = MagicMock()
        mock_db.metadata_qc.update_one = AsyncMock()
        
        qc = QCEngine(mock_db)
        track = create_mock_track("release-123")
        track["isrc"] = None
        track["bpm"] = None
        track["audio_asset_id"] = None
        
        result = await qc.check_track(track)
        
        assert any("isrc" in w.lower() for w in result["warnings"])
        assert any("bpm" in w.lower() for w in result["warnings"])
        assert any("audio" in w.lower() for w in result["warnings"])


class TestJTVConnector:
    """Test JTV export functionality"""
    
    def test_release_json_generation(self):
        """Test release.json structure"""
        from dsp_ops import JTVConnector
        
        connector = JTVConnector(None, None, None)
        
        release = create_mock_release()
        tracks = [create_mock_track(release["id"])]
        artist = {
            "id": MOCK_ARTIST_ID,
            "stage_name": "Test Artist",
            "legal_name": "John Doe",
            "country": "US"
        }
        
        result = connector._generate_release_json(release, tracks, artist)
        
        assert result["format_version"] == "1.0"
        assert result["release"]["id"] == release["id"]
        assert result["release"]["title"] == release["title"]
        assert result["artist"]["name"] == artist["stage_name"]
        assert len(result["tracks"]) == 1
        assert result["track_count"] == 1
    
    def test_ern_xml_generation(self):
        """Test DDEX ERN XML structure"""
        from dsp_ops import JTVConnector
        
        connector = JTVConnector(None, None, None)
        
        release = create_mock_release()
        tracks = [create_mock_track(release["id"])]
        artist = {
            "id": MOCK_ARTIST_ID,
            "stage_name": "Test Artist"
        }
        
        xml = connector._generate_ern_xml(release, tracks, artist)
        
        assert "ern:NewReleaseMessage" in xml
        assert "MessageHeader" in xml
        assert release["title"] in xml
        assert artist["stage_name"] in xml
        assert "SoundRecording" in xml
    
    def test_manifest_generation(self):
        """Test manifest.json structure"""
        from dsp_ops import JTVConnector
        
        connector = JTVConnector(None, None, None)
        
        release = create_mock_release()
        files = [
            {"name": "release.json", "type": "metadata", "size": 1000},
            {"name": "ern.xml", "type": "ddex", "size": 2000}
        ]
        
        manifest = connector._generate_manifest(release, files)
        
        assert manifest["format_version"] == "1.0"
        assert manifest["release_id"] == release["id"]
        assert len(manifest["files"]) == 2
        assert manifest["checksum_algorithm"] == "sha256"


class TestReleaseStatus:
    """Test release status transitions"""
    
    def test_valid_status_values(self):
        """Test all status enum values exist"""
        from dsp_ops import ReleaseStatus
        
        assert ReleaseStatus.DRAFT.value == "DRAFT"
        assert ReleaseStatus.QC_FAIL.value == "QC_FAIL"
        assert ReleaseStatus.READY.value == "READY"
        assert ReleaseStatus.SENT.value == "SENT"
        assert ReleaseStatus.LIVE.value == "LIVE"
    
    def test_track_version_values(self):
        """Test track version enum values"""
        from dsp_ops import TrackVersion
        
        assert TrackVersion.MAIN.value == "main"
        assert TrackVersion.CLEAN.value == "clean"
        assert TrackVersion.INSTRUMENTAL.value == "instrumental"
        assert TrackVersion.REMIX.value == "remix"
    
    def test_asset_type_values(self):
        """Test asset type enum values"""
        from dsp_ops import AssetType
        
        assert AssetType.AUDIO.value == "AUDIO"
        assert AssetType.COVER.value == "COVER"
        assert AssetType.DOC.value == "DOC"


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
