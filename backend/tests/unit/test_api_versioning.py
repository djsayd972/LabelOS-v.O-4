# LabelOS Unit Tests - API Versioning
# Tests for API versioning and deprecation

import pytest
from datetime import datetime

import sys
sys.path.insert(0, '/app/backend')

from core.api_versioning import (
    APIVersion,
    VersionStatus,
    VersionedAPIRouter,
    DeprecationRegistry,
    APIMigrationGuide,
    VERSION_INFO
)


class TestAPIVersion:
    """Test API version enum"""
    
    def test_current_version(self):
        """Current version should be v1"""
        assert APIVersion.current() == APIVersion.V1
    
    def test_version_values(self):
        """Version values should be correct"""
        assert APIVersion.V1.value == "v1"
        assert APIVersion.V2.value == "v2"
    
    def test_supported_versions(self):
        """Should list all supported versions"""
        supported = APIVersion.supported()
        assert "v1" in supported
        assert "v2" in supported
    
    def test_version_is_string(self):
        """Version should be string enum"""
        assert isinstance(APIVersion.V1.value, str)


class TestVersionStatus:
    """Test version status enum"""
    
    def test_status_values(self):
        """Should have all status values"""
        assert VersionStatus.CURRENT.value == "current"
        assert VersionStatus.STABLE.value == "stable"
        assert VersionStatus.DEPRECATED.value == "deprecated"
        assert VersionStatus.SUNSET.value == "sunset"


class TestVersionInfo:
    """Test version metadata"""
    
    def test_v1_info(self):
        """V1 should be current"""
        v1_info = VERSION_INFO["v1"]
        assert v1_info["status"] == VersionStatus.CURRENT
        assert v1_info["sunset_date"] is None
    
    def test_v2_info(self):
        """V2 should be stable (preview)"""
        v2_info = VERSION_INFO["v2"]
        assert v2_info["status"] == VersionStatus.STABLE
    
    def test_all_versions_have_required_fields(self):
        """All versions should have required metadata"""
        required_fields = ["status", "released", "sunset_date", "description"]
        
        for version, info in VERSION_INFO.items():
            for field in required_fields:
                assert field in info, f"Missing {field} in {version}"


class TestDeprecationRegistry:
    """Test deprecation tracking"""
    
    def setup_method(self):
        """Clear registry before each test"""
        DeprecationRegistry._deprecations = {}
    
    def test_register_deprecation(self):
        """Should register deprecation"""
        DeprecationRegistry.register(
            path="/api/v1/old-endpoint",
            version="v1",
            sunset_date="2025-12-31",
            replacement="/api/v2/new-endpoint",
            reason="Replaced with better API"
        )
        
        deprecations = DeprecationRegistry.all_deprecations()
        assert len(deprecations) == 1
        assert deprecations[0]["path"] == "/api/v1/old-endpoint"
    
    def test_get_deprecation(self):
        """Should retrieve specific deprecation"""
        DeprecationRegistry.register(
            path="/api/v1/test",
            version="v1",
            sunset_date="2025-06-30"
        )
        
        dep = DeprecationRegistry.get_deprecation("/api/v1/test", "v1")
        assert dep is not None
        assert dep["sunset_date"] == "2025-06-30"
    
    def test_get_nonexistent_deprecation(self):
        """Should return None for unknown deprecation"""
        dep = DeprecationRegistry.get_deprecation("/unknown", "v1")
        assert dep is None
    
    def test_multiple_deprecations(self):
        """Should track multiple deprecations"""
        DeprecationRegistry.register("/api/v1/a", "v1", "2025-01-01")
        DeprecationRegistry.register("/api/v1/b", "v1", "2025-02-01")
        DeprecationRegistry.register("/api/v1/c", "v1", "2025-03-01")
        
        all_deps = DeprecationRegistry.all_deprecations()
        assert len(all_deps) == 3
    
    def test_deprecation_has_timestamp(self):
        """Deprecation should have registration timestamp"""
        DeprecationRegistry.register("/api/v1/test", "v1", "2025-12-31")
        
        dep = DeprecationRegistry.get_deprecation("/api/v1/test", "v1")
        assert "registered_at" in dep


class TestVersionedAPIRouter:
    """Test versioned router"""
    
    def test_router_prefix(self):
        """Router should have versioned prefix"""
        router = VersionedAPIRouter(
            version=APIVersion.V1,
            prefix="/users"
        )
        assert router.prefix == "/api/v1/users"
    
    def test_router_version(self):
        """Router should track its version"""
        router = VersionedAPIRouter(version=APIVersion.V1)
        assert router.api_version == APIVersion.V1
    
    def test_router_v2_prefix(self):
        """V2 router should have v2 prefix"""
        router = VersionedAPIRouter(
            version=APIVersion.V2,
            prefix="/users"
        )
        assert router.prefix == "/api/v2/users"


class TestAPIMigrationGuide:
    """Test migration guide generation"""
    
    def test_v1_to_v2_guide(self):
        """Should generate migration guide"""
        guide = APIMigrationGuide.v1_to_v2()
        
        assert guide["from_version"] == "v1"
        assert guide["to_version"] == "v2"
        assert "breaking_changes" in guide
        assert "migration_steps" in guide
    
    def test_migration_steps_not_empty(self):
        """Migration steps should be provided"""
        guide = APIMigrationGuide.v1_to_v2()
        assert len(guide["migration_steps"]) > 0
    
    def test_includes_deprecated_endpoints(self):
        """Should include deprecated endpoints"""
        # Register a deprecation
        DeprecationRegistry._deprecations = {}
        DeprecationRegistry.register("/api/v1/old", "v1", "2025-12-31")
        
        guide = APIMigrationGuide.v1_to_v2()
        assert len(guide["deprecated_endpoints"]) == 1


class TestVersionMiddleware:
    """Test version middleware behavior"""
    
    def test_version_pattern_match(self):
        """Should match versioned paths"""
        import re
        pattern = re.compile(r"/api/(v\d+)/")
        
        assert pattern.match("/api/v1/users")
        assert pattern.match("/api/v2/products")
        assert not pattern.match("/api/users")
        assert not pattern.match("/health")
    
    def test_extract_version_from_path(self):
        """Should extract version from path"""
        import re
        pattern = re.compile(r"/api/(v\d+)/")
        
        match = pattern.match("/api/v1/users/123")
        assert match.group(1) == "v1"
        
        match = pattern.match("/api/v2/products")
        assert match.group(1) == "v2"
