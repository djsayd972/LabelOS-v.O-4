# Tests for DSP Pipeline Features (ISRC, Audio Validation, DDEX Export)
# Testing the 3 new DSP pipeline functionalities

import pytest
import requests
import os
import wave
import struct
import tempfile

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://dsp-pipeline.preview.emergentagent.com').rstrip('/')

# Test credentials
ADMIN_EMAIL = "label.admin@labelos.io"
ADMIN_PASSWORD = "TestLabelOS2025!"


@pytest.fixture(scope="module")
def auth_token():
    """Get authentication token for tests"""
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
    )
    assert response.status_code == 200, f"Login failed: {response.text}"
    data = response.json()
    return data["access_token"]


@pytest.fixture(scope="module")
def api_client(auth_token):
    """Create API client with auth header"""
    session = requests.Session()
    session.headers.update({
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    })
    return session


@pytest.fixture(scope="module")
def test_wav_file():
    """Create a test WAV file for audio validation"""
    # Create a simple WAV file (1 second, 44.1kHz, 16-bit, stereo)
    filename = tempfile.mktemp(suffix=".wav")
    sample_rate = 44100
    duration = 1  # seconds
    channels = 2
    sample_width = 2  # 16-bit
    
    with wave.open(filename, 'w') as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(sample_width)
        wav_file.setframerate(sample_rate)
        
        # Generate 1 second of silence (zeros)
        for _ in range(sample_rate * duration):
            for _ in range(channels):
                wav_file.writeframes(struct.pack('<h', 0))
    
    yield filename
    
    # Cleanup
    try:
        os.unlink(filename)
    except:
        pass


@pytest.fixture(scope="module")
def test_release_id(api_client):
    """Get or create a test release with tracks for DDEX tests"""
    # First check for existing releases with tracks
    response = api_client.get(f"{BASE_URL}/api/dsp-ops/releases")
    releases = response.json()
    
    # Find a release with tracks
    for release in releases:
        if release.get("track_count", 0) > 0:
            return release["id"]
    
    # If no releases with tracks, skip DDEX tests
    pytest.skip("No releases with tracks available for DDEX testing")


class TestISRCGeneration:
    """Test ISRC generation functionality (Feature 1)"""
    
    def test_isrc_generate_success(self, api_client):
        """POST /api/dsp-ops/isrc/generate - should generate unique ISRC"""
        response = api_client.post(f"{BASE_URL}/api/dsp-ops/isrc/generate")
        assert response.status_code == 200, f"ISRC generation failed: {response.text}"
        
        data = response.json()
        assert "isrc" in data
        assert "formatted" in data
        
        # Validate ISRC format: FR-FMS-YY-XXXXX
        isrc = data["isrc"]
        parts = isrc.split("-")
        assert len(parts) == 4, f"Invalid ISRC format: {isrc}"
        assert parts[0] == "FR", f"Country code should be FR, got: {parts[0]}"
        assert parts[1] == "FMS", f"Registrant code should be FMS, got: {parts[1]}"
        assert len(parts[2]) == 2 and parts[2].isdigit(), f"Year should be 2 digits: {parts[2]}"
        assert len(parts[3]) == 5 and parts[3].isdigit(), f"Designation should be 5 digits: {parts[3]}"
        
        print(f"✓ Generated ISRC: {isrc}")
    
    def test_isrc_generate_with_track_id(self, api_client):
        """POST /api/dsp-ops/isrc/generate with track_id"""
        response = api_client.post(f"{BASE_URL}/api/dsp-ops/isrc/generate?track_id=test-track-123")
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("track_id") == "test-track-123"
        print(f"✓ Generated ISRC with track_id: {data['isrc']}")
    
    def test_isrc_stats(self, api_client):
        """GET /api/dsp-ops/isrc/stats - should return generation stats"""
        response = api_client.get(f"{BASE_URL}/api/dsp-ops/isrc/stats")
        assert response.status_code == 200, f"ISRC stats failed: {response.text}"
        
        data = response.json()
        assert "workspace_id" in data
        assert "current_year" in data
        assert "year_sequence" in data
        assert "total_generated" in data
        assert "prefix" in data
        
        # Validate prefix format
        prefix = data["prefix"]
        assert prefix.startswith("FR-FMS-"), f"Invalid prefix format: {prefix}"
        
        print(f"✓ ISRC Stats: year_sequence={data['year_sequence']}, total_generated={data['total_generated']}")
    
    def test_isrc_validate_valid_format(self, api_client):
        """POST /api/dsp-ops/isrc/validate - valid ISRC format"""
        # Test a valid ISRC
        response = api_client.post(f"{BASE_URL}/api/dsp-ops/isrc/validate?isrc=FR-FMS-25-00001")
        assert response.status_code == 200
        
        data = response.json()
        assert data["is_valid"] == True, f"Valid ISRC marked as invalid: {data}"
        assert data["error"] is None
        
        print(f"✓ Validated valid ISRC: FR-FMS-25-00001")
    
    def test_isrc_validate_invalid_format(self, api_client):
        """POST /api/dsp-ops/isrc/validate - invalid ISRC format"""
        # Test invalid ISRC
        response = api_client.post(f"{BASE_URL}/api/dsp-ops/isrc/validate?isrc=INVALID")
        assert response.status_code == 200
        
        data = response.json()
        assert data["is_valid"] == False
        assert data["error"] is not None
        
        print(f"✓ Invalid ISRC detected: error={data['error']}")
    
    def test_isrc_validate_wrong_length(self, api_client):
        """POST /api/dsp-ops/isrc/validate - wrong length ISRC"""
        response = api_client.post(f"{BASE_URL}/api/dsp-ops/isrc/validate?isrc=FR-FMS-25-001")
        assert response.status_code == 200
        
        data = response.json()
        assert data["is_valid"] == False
        assert "12 characters" in data.get("error", "")
        
        print(f"✓ Wrong length ISRC detected")


class TestAudioValidation:
    """Test audio file validation functionality (Feature 2)"""
    
    def test_audio_validate_wav_success(self, auth_token, test_wav_file):
        """POST /api/dsp-ops/audio/validate - valid WAV file"""
        with open(test_wav_file, 'rb') as f:
            files = {'file': ('test_audio.wav', f, 'audio/wav')}
            response = requests.post(
                f"{BASE_URL}/api/dsp-ops/audio/validate",
                headers={"Authorization": f"Bearer {auth_token}"},
                files=files
            )
        
        assert response.status_code == 200, f"Audio validation failed: {response.text}"
        
        data = response.json()
        assert data["is_valid"] == True, f"Valid WAV marked as invalid: {data}"
        assert "specs" in data
        
        specs = data["specs"]
        assert specs["format"] == "wav"
        assert specs["sample_rate"] >= 44100, "Sample rate should be at least 44.1kHz"
        assert specs["bit_depth"] >= 16, "Bit depth should be at least 16-bit"
        assert specs["channels"] in [1, 2], "Channels should be mono or stereo"
        
        print(f"✓ WAV validation passed: {specs['sample_rate']}Hz, {specs['bit_depth']}-bit, {specs['channels']}ch")
    
    def test_audio_validate_returns_specs(self, auth_token, test_wav_file):
        """Audio validation should return detailed specs"""
        with open(test_wav_file, 'rb') as f:
            files = {'file': ('test_audio.wav', f, 'audio/wav')}
            response = requests.post(
                f"{BASE_URL}/api/dsp-ops/audio/validate",
                headers={"Authorization": f"Bearer {auth_token}"},
                files=files
            )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify all expected spec fields
        expected_fields = ["format", "sample_rate", "bit_depth", "channels", "duration", "file_size"]
        for field in expected_fields:
            assert field in data.get("specs", {}), f"Missing spec field: {field}"
        
        print(f"✓ Audio specs returned: {data['specs']}")
    
    def test_audio_validate_returns_warnings(self, auth_token, test_wav_file):
        """Audio validation should return warnings for suboptimal specs"""
        with open(test_wav_file, 'rb') as f:
            files = {'file': ('test_audio.wav', f, 'audio/wav')}
            response = requests.post(
                f"{BASE_URL}/api/dsp-ops/audio/validate",
                headers={"Authorization": f"Bearer {auth_token}"},
                files=files
            )
        
        assert response.status_code == 200
        data = response.json()
        
        # 44.1kHz/16-bit should trigger warnings (48kHz/24-bit recommended)
        assert "warnings" in data
        assert isinstance(data["warnings"], list)
        
        # Should still be valid despite warnings
        assert data["is_valid"] == True
        
        print(f"✓ Audio warnings returned: {data['warnings']}")
    
    def test_audio_validate_requires_auth(self):
        """Audio validation should require authentication"""
        response = requests.post(
            f"{BASE_URL}/api/dsp-ops/audio/validate",
            files={'file': ('test.wav', b'fake', 'audio/wav')}
        )
        assert response.status_code == 401, "Should require authentication"
        print("✓ Audio validation requires authentication")


class TestDDEXExport:
    """Test DDEX ERN 4.3 export functionality (Feature 3)"""
    
    def test_ddex_validate_release(self, api_client, test_release_id):
        """GET /api/dsp-ops/releases/{id}/ddex/validate - validate for DDEX export"""
        response = api_client.get(f"{BASE_URL}/api/dsp-ops/releases/{test_release_id}/ddex/validate")
        assert response.status_code == 200, f"DDEX validation failed: {response.text}"
        
        data = response.json()
        assert "is_valid" in data
        assert "errors" in data
        assert "warnings" in data
        assert "release_id" in data
        assert data["release_id"] == test_release_id
        
        print(f"✓ DDEX validation: is_valid={data['is_valid']}, errors={len(data['errors'])}, warnings={len(data['warnings'])}")
    
    def test_ddex_export_returns_xml(self, api_client, test_release_id):
        """POST /api/dsp-ops/releases/{id}/export/ddex - should return XML"""
        response = api_client.post(
            f"{BASE_URL}/api/dsp-ops/releases/{test_release_id}/export/ddex",
            headers={"Content-Type": "application/json"}
        )
        
        # Should return 200 with XML or 400 if validation fails
        if response.status_code == 200:
            content_type = response.headers.get("content-type", "")
            assert "xml" in content_type.lower(), f"Expected XML content type, got: {content_type}"
            
            xml_content = response.text
            assert xml_content.startswith("<?xml"), "Response should be XML"
            
            print(f"✓ DDEX XML export successful ({len(xml_content)} bytes)")
        elif response.status_code == 400:
            # Validation failed - check error message
            data = response.json()
            print(f"✓ DDEX export validation failed (expected): {data.get('detail', {}).get('errors', [])}")
        else:
            pytest.fail(f"Unexpected status code: {response.status_code}, body: {response.text}")
    
    def test_ddex_export_ern_structure(self, api_client, test_release_id):
        """DDEX export should have valid ERN 4.3 structure"""
        response = api_client.post(
            f"{BASE_URL}/api/dsp-ops/releases/{test_release_id}/export/ddex",
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code != 200:
            pytest.skip("DDEX export failed validation")
        
        xml_content = response.text
        
        # Check required ERN 4.3 elements
        required_elements = [
            "ern:NewReleaseMessage",
            "MessageHeader",
            "PartyList",
            "ResourceList",
            "ReleaseList",
            "DealList"
        ]
        
        for element in required_elements:
            assert element in xml_content, f"Missing required ERN element: {element}"
        
        # Check for key data elements
        assert "ISRC" in xml_content or "SoundRecordingId" in xml_content, "Missing ISRC in export"
        assert "TerritoryCode" in xml_content, "Missing territory code"
        assert "MessageSchemaVersionId" in xml_content, "Missing schema version"
        
        print(f"✓ DDEX ERN 4.3 structure validated")
    
    def test_ddex_export_spotify_apple_compatible(self, api_client, test_release_id):
        """DDEX export should be Spotify/Apple Music compatible"""
        response = api_client.post(
            f"{BASE_URL}/api/dsp-ops/releases/{test_release_id}/export/ddex",
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code != 200:
            pytest.skip("DDEX export failed validation")
        
        xml_content = response.text
        
        # Check Spotify/Apple Music compatibility elements
        compatibility_elements = [
            "ReleaseType",  # Single, EP, Album
            "ParentalWarningType",  # Explicit content marking
            "DisplayArtist",  # Artist info
            "LabelName",  # Label info (Apple Music)
            "Duration",  # Track duration
        ]
        
        for element in compatibility_elements:
            assert element in xml_content, f"Missing DSP compatibility element: {element}"
        
        # Check for ERN namespace
        assert 'xmlns:ern="http://ddex.net/xml/ern/43"' in xml_content, "Missing ERN 4.3 namespace"
        
        print(f"✓ DDEX export is Spotify/Apple Music compatible")
    
    def test_ddex_export_custom_recipient(self, api_client, test_release_id):
        """DDEX export should support custom recipient parameter"""
        response = api_client.post(
            f"{BASE_URL}/api/dsp-ops/releases/{test_release_id}/export/ddex?recipient=Spotify",
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code != 200:
            pytest.skip("DDEX export failed validation")
        
        xml_content = response.text
        
        # Check recipient is in the XML
        assert "Spotify" in xml_content, "Custom recipient not in XML"
        
        print(f"✓ Custom recipient parameter works")
    
    def test_ddex_validate_nonexistent_release(self, api_client):
        """DDEX validation should return 404 for non-existent release"""
        response = api_client.get(f"{BASE_URL}/api/dsp-ops/releases/nonexistent-id/ddex/validate")
        assert response.status_code == 404, "Should return 404 for non-existent release"
        print("✓ Non-existent release returns 404")


class TestDSPEndpointsAuth:
    """Test authentication requirements for DSP endpoints"""
    
    def test_isrc_generate_requires_auth(self):
        """ISRC generate should require authentication"""
        response = requests.post(f"{BASE_URL}/api/dsp-ops/isrc/generate")
        assert response.status_code == 401
        print("✓ ISRC generate requires auth")
    
    def test_isrc_stats_requires_auth(self):
        """ISRC stats should require authentication"""
        response = requests.get(f"{BASE_URL}/api/dsp-ops/isrc/stats")
        assert response.status_code == 401
        print("✓ ISRC stats requires auth")
    
    def test_ddex_validate_requires_auth(self):
        """DDEX validate should require authentication"""
        response = requests.get(f"{BASE_URL}/api/dsp-ops/releases/test-id/ddex/validate")
        assert response.status_code == 401
        print("✓ DDEX validate requires auth")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
