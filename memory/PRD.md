# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, modular architecture, and enterprise-grade security.

**Latest Update (Feb 24, 2026)**: Enterprise Architecture Implementation (Redis, Storage, AI Modules)

---

## Enterprise Architecture Implementation (Feb 24, 2026)

### 1. Redis Service (`/app/backend/services/redis_service.py`)

**Features Implemented:**
- Rate Limiting (sliding window algorithm)
  - Per IP: 100 req/min
  - Per User: 300 req/min
  - Per Endpoint: 30 req/min
  - AI Special: 20 req/min
- Caching with TTL
  - REALTIME: 10s
  - NEAR_REALTIME: 3min
  - HOURLY: 30min
  - DAILY: 12h
- Distributed Locking
  - Payout lock to prevent double processing
  - Context manager for easy usage
- In-memory fallback when Redis unavailable

**Configuration Required:**
```env
UPSTASH_REDIS_REST_URL=https://your-instance.upstash.io
UPSTASH_REDIS_REST_TOKEN=your-token
```

---

### 2. Storage Service (`/app/backend/services/storage_service.py`)

**Buckets Configured:**
| Bucket | Purpose | Max Size |
|--------|---------|----------|
| `audio` | Tracks, masters, stems | 500 MB |
| `images` | Covers, artworks, photos | 50 MB |
| `documents` | Contracts, legal docs | 100 MB |

**Security Features:**
- MIME type validation per bucket
- Max file size enforcement
- SHA-256 hash for integrity
- No public URLs (all through backend)
- Signed URLs via backend endpoint

**API Endpoints:**
- `POST /api/storage/upload/{bucket}` - Upload file
- `GET /api/storage/files/{file_id}/download` - Download file
- `GET /api/storage/files` - List files
- `DELETE /api/storage/files/{file_id}` - Soft-delete file

---

### 3. AI Module Manager (`/app/backend/services/ai_module_manager.py`)

**Modules Configured:**
| Module | Max Tokens | Daily Limit | Monthly Budget |
|--------|------------|-------------|----------------|
| EXECUTIVE | 2,000 | 50 | 50K tokens |
| RISK | 3,000 | 100 | 100K tokens |
| CONTRACTS | 4,000 | 30 | 80K tokens |
| KPI_DIGEST | 2,000 | 50 | 50K tokens |
| CHAT | 4,000 | 200 | 200K tokens |

**Features:**
- Kill switch (global + per module)
- Usage tracking per user/workspace
- Budget monitoring
- Prompt versioning
- Token counting

---

### 4. Enterprise Services Status Endpoint

`GET /api/enterprise/services/status` (Admin only)

Returns:
```json
{
  "redis": {"type": "memory|upstash", "available": true},
  "storage": {"initialized": true, "buckets": ["audio", "images", "documents"]},
  "websocket": {"active": true},
  "database": {"connected": true}
}
```

---

## Real-Time WebSocket (Previous Session)

- Backend broadcasts on CRUD operations
- Frontend hooks for auto-refresh
- "Temps réel" indicator in header

---

## Test Credentials

- **Email**: label.admin@labelos.io
- **Password**: TestLabelOS2025!

---

## Environment Variables Required

### Redis (Upstash)
```env
UPSTASH_REDIS_REST_URL=
UPSTASH_REDIS_REST_TOKEN=
```

### Storage (uses Emergent key)
```env
EMERGENT_LLM_KEY=  # Already configured
```

### AI Module
```env
AI_ENABLED=true
AI_BUDGET_MONTHLY_LIMIT=1000
```

---

## Files Created This Session

```
/app/backend/services/
├── __init__.py
├── redis_service.py      # Rate limiting, caching, locking
├── storage_service.py    # R2-compatible storage
└── ai_module_manager.py  # AI modules with monitoring

/app/backend/server.py    # Updated startup event
```

---

## Remaining Work

### P2 - Observability (Recommended)
- Sentry integration for error tracking
- Structured logging (pino-style)
- Uptime monitoring
- Slack/Telegram alerts

### P3 - Production Hardening
- Cloudflare edge configuration
- MongoDB Atlas dedicated
- Backup automation

---

## Access URLs
- **App**: https://sidebar-fix-19.preview.emergentagent.com
- **API**: https://sidebar-fix-19.preview.emergentagent.com/api
- **WebSocket**: wss://sidebar-fix-19.preview.emergentagent.com/ws
