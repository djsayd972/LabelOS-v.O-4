# LabelOS Test Configuration
# Shared fixtures and configuration for all tests

import pytest
import asyncio
from typing import AsyncGenerator, Dict, Any
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock
import uuid
import os

# Set test environment
os.environ["TESTING"] = "true"
os.environ["MONGO_URL"] = "mongodb://localhost:27017/labelos_test"


# ============== ASYNC EVENT LOOP ==============

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============== MOCK DATABASE ==============

class MockCollection:
    """Mock MongoDB collection for testing"""
    
    def __init__(self, name: str):
        self.name = name
        self._data: Dict[str, Dict] = {}
        self._indexes = []
    
    async def find_one(self, query: Dict, projection: Dict = None, sort=None) -> Dict:
        results = []
        for doc in self._data.values():
            if self._matches(doc, query):
                if projection:
                    doc = {k: v for k, v in doc.items() if k in projection or projection.get(k)}
                results.append(doc)
        
        if not results:
            return None
        
        if sort:
            key, direction = sort[0] if isinstance(sort, list) else (sort, 1)
            results.sort(key=lambda x: x.get(key, ""), reverse=(direction == -1))
        
        return results[0]
    
    def find(self, query: Dict = None, projection: Dict = None):
        """Return a mock cursor"""
        return MockCursor(self._data.values(), query, projection)
    
    async def insert_one(self, doc: Dict):
        doc_id = doc.get("id") or doc.get("_id") or str(uuid.uuid4())
        self._data[doc_id] = doc
        return MagicMock(inserted_id=doc_id)
    
    async def update_one(self, query: Dict, update: Dict, upsert: bool = False):
        for doc_id, doc in self._data.items():
            if self._matches(doc, query):
                if "$set" in update:
                    doc.update(update["$set"])
                return MagicMock(modified_count=1)
        if upsert:
            await self.insert_one(update.get("$set", {}))
        return MagicMock(modified_count=0)
    
    async def delete_one(self, query: Dict):
        for doc_id, doc in list(self._data.items()):
            if self._matches(doc, query):
                del self._data[doc_id]
                return MagicMock(deleted_count=1)
        return MagicMock(deleted_count=0)
    
    async def delete_many(self, query: Dict):
        count = 0
        for doc_id, doc in list(self._data.items()):
            if self._matches(doc, query):
                del self._data[doc_id]
                count += 1
        return MagicMock(deleted_count=count)
    
    async def count_documents(self, query: Dict = None) -> int:
        if not query:
            return len(self._data)
        return sum(1 for doc in self._data.values() if self._matches(doc, query))
    
    async def create_index(self, *args, **kwargs):
        self._indexes.append(args)
    
    def _matches(self, doc: Dict, query: Dict) -> bool:
        if not query:
            return True
        for key, value in query.items():
            if key.startswith("$"):
                continue
            if key not in doc:
                return False
            if isinstance(value, dict):
                # Handle operators
                for op, op_val in value.items():
                    if op == "$in" and doc[key] not in op_val:
                        return False
                    elif op == "$gt" and not doc[key] > op_val:
                        return False
                    elif op == "$gte" and not doc[key] >= op_val:
                        return False
                    elif op == "$lt" and not doc[key] < op_val:
                        return False
                    elif op == "$lte" and not doc[key] <= op_val:
                        return False
            elif doc[key] != value:
                return False
        return True


class MockCursor:
    """Mock MongoDB cursor"""
    
    def __init__(self, data, query=None, projection=None):
        self._data = list(data)
        self._query = query
        self._projection = projection
        self._sort_key = None
        self._limit = None
    
    def sort(self, key, direction=1):
        if isinstance(key, str):
            self._sort_key = (key, direction)
        elif isinstance(key, list):
            self._sort_key = key[0] if key else None
        return self
    
    def limit(self, n):
        self._limit = n
        return self
    
    async def to_list(self, length=None):
        results = []
        for doc in self._data:
            if self._matches(doc, self._query):
                if self._projection:
                    doc = {k: v for k, v in doc.items() if k in self._projection or self._projection.get(k)}
                results.append(doc)
        
        if self._sort_key:
            key, direction = self._sort_key if isinstance(self._sort_key, tuple) else (self._sort_key, 1)
            results.sort(key=lambda x: x.get(key, ""), reverse=(direction == -1))
        
        if self._limit:
            results = results[:self._limit]
        
        return results
    
    def _matches(self, doc, query):
        if not query:
            return True
        for key, value in query.items():
            if key.startswith("$"):
                continue
            if key not in doc:
                return False
            if isinstance(value, dict):
                for op, op_val in value.items():
                    if op == "$in" and doc[key] not in op_val:
                        return False
            elif doc[key] != value:
                return False
        return True


class MockDatabase:
    """Mock MongoDB database"""
    
    def __init__(self):
        self._collections: Dict[str, MockCollection] = {}
    
    def __getattr__(self, name: str) -> MockCollection:
        if name.startswith("_"):
            raise AttributeError(name)
        if name not in self._collections:
            self._collections[name] = MockCollection(name)
        return self._collections[name]


@pytest.fixture
def mock_db():
    """Provide a mock database for testing"""
    return MockDatabase()


# ============== TEST DATA FACTORIES ==============

@pytest.fixture
def test_workspace_id():
    """Standard test workspace ID"""
    return "test-workspace-001"


@pytest.fixture
def test_user():
    """Standard test user"""
    return {
        "id": "test-user-001",
        "sub": "test-user-001",
        "email": "test@labelos.io",
        "role": "admin",
        "system_role": "LABEL_ADMIN",
        "tenant_id": "test-workspace-001"
    }


@pytest.fixture
def test_artist():
    """Sample artist data"""
    return {
        "id": str(uuid.uuid4()),
        "tenant_id": "test-workspace-001",
        "stage_name": "Test Artist",
        "legal_name": "John Doe",
        "status": "active",
        "created_at": datetime.now(timezone.utc).isoformat()
    }


@pytest.fixture
def test_contract():
    """Sample contract data"""
    return {
        "id": str(uuid.uuid4()),
        "workspace_id": "test-workspace-001",
        "artist_id": "artist-001",
        "type": "recording",
        "status": "active",
        "start_date": "2024-01-01",
        "end_date": "2026-12-31",
        "created_at": datetime.now(timezone.utc).isoformat()
    }


# ============== HTTP CLIENT ==============

@pytest.fixture
async def test_client():
    """Create test HTTP client"""
    from httpx import AsyncClient
    from server import app
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


# ============== AUTH HELPERS ==============

@pytest.fixture
def auth_headers(test_user):
    """Generate auth headers with test token"""
    import jwt
    token = jwt.encode(
        {
            "sub": test_user["id"],
            "email": test_user["email"],
            "role": test_user["role"],
            "tenant_id": test_user["tenant_id"],
            "exp": datetime.now(timezone.utc).timestamp() + 3600
        },
        "test-secret",
        algorithm="HS256"
    )
    return {"Authorization": f"Bearer {token}"}
