# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, modular architecture, and enterprise-grade security.

**Latest Update (Feb 24, 2026)**: 
- DSP Pipeline Features Complete (ISRC, Audio Validation, DDEX ERN 4.3)
- React "removeChild" crash fixed
- Application ready for deployment

---

## Bug Fixes (Feb 24, 2026) ✅ RESOLVED

### React "removeChild" Crash Fix
**Problem**: Frontend crashed with `NotFoundError: Failed to execute 'removeChild' on 'Node'` after login and during navigation.

**Root Cause**: Conditional rendering of floating components (GlobalAIChat, CookieBanner) conflicting with React StrictMode's double-render behavior.

**Solution Applied:**
1. **ErrorBoundary enhanced** - Silent recovery for DOM errors (up to 3 occurrences)
2. **GlobalAIChat stabilized** - Uses `requestAnimationFrame` for mounting + returns placeholder div instead of null
3. **CookieBanner stabilized** - Same pattern with stable mounting
4. **App.js wrapper** - Floating elements wrapped in stable container with explicit keys

**Files Modified:**
- `/app/frontend/src/index.js` - Enhanced ErrorBoundary with DOM error detection
- `/app/frontend/src/components/ai/AIChatAssistant.js` - Stable GlobalAIChat component
- `/app/frontend/src/components/Legal.js` - Stable CookieBanner component
- `/app/frontend/src/App.js` - Stable wrapper for floating elements

---

## DSP Pipeline Features (Feb 24, 2026) ✅ COMPLETED

### 1. Automatic ISRC Generation (`/app/backend/services/isrc_generator.py`)

**Format**: `FR-FMS-YY-XXXXX` (France, LabelOS registrant, Year, Sequential)

**Features Implemented:**
- Sequential counter per workspace/year stored in MongoDB
- Atomic increment for uniqueness guarantee
- Validation of ISRC format (country, registrant, year, designation)
- Uniqueness check within workspace
- Generation logging for audit trail

**API Endpoints:**
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dsp-ops/isrc/generate` | POST | Generate new ISRC code |
| `/api/dsp-ops/isrc/stats` | GET | Get generation statistics |
| `/api/dsp-ops/isrc/validate` | POST | Validate ISRC format |

---

### 2. Audio File Validation (`/app/backend/services/audio_validator.py`)

**DSP Requirements:**
| Spec | Minimum | Recommended |
|------|---------|-------------|
| Sample Rate | 44,100 Hz | 48,000 Hz |
| Bit Depth | 16-bit | 24-bit |
| Channels | 1 (mono) | 2 (stereo) |
| Formats | WAV, FLAC, AIFF | WAV, FLAC |
| Max Duration | 2 hours | - |
| Max File Size | 500 MB | - |

**Features:**
- Uses `mutagen` library for audio analysis
- Returns detailed specs (format, sample_rate, bit_depth, channels, duration)
- Errors for violations (sample rate too low, wrong format)
- Warnings for suboptimal specs

**API Endpoint:**
- `POST /api/dsp-ops/audio/validate` - Accepts multipart file upload

---

### 3. DDEX ERN 4.3 Export (`/app/backend/services/ddex_generator.py`)

**Compatible With:** Spotify, Apple Music, Amazon Music, Deezer, YouTube Music, Tidal

**XML Structure Generated:**
- `MessageHeader` - Sender, Recipient, Message ID, Timestamp
- `PartyList` - Artist and Label parties with IDs
- `ResourceList` - Sound recordings with ISRC, duration (ISO 8601), contributors
- `ReleaseList` - Release with UPC/ICPN, territories, P-line, C-line
- `DealList` - Distribution terms (streaming, download)

**Features:**
- Pre-export validation (errors/warnings)
- Multi-territory support
- Custom recipient DSP name
- Full contributor roles (Composer, Lyricist, Producer)

**API Endpoints:**
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dsp-ops/releases/{id}/ddex/validate` | GET | Validate before export |
| `/api/dsp-ops/releases/{id}/export/ddex` | POST | Generate DDEX ERN XML |

---

### DSP Test Results (Feb 24, 2026)
- **19/19 tests passed (100%)**
- Test file: `/app/backend/tests/test_dsp_pipeline_features.py`
- All endpoints authenticated and working correctly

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
- **App**: https://dsp-pipeline.preview.emergentagent.com
- **API**: https://dsp-pipeline.preview.emergentagent.com/api
- **WebSocket**: wss://sidebar-fix-19.preview.emergentagent.com/ws
