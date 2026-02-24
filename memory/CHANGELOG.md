# LabelOS Changelog

## [2026-02-24] DSP Pipeline Features Complete

### Added
- **ISRC Generator Service** (`/app/backend/services/isrc_generator.py`)
  - Automatic ISRC generation in FR-FMS-YY-XXXXX format
  - Sequential counter per workspace/year
  - Format validation and uniqueness check
  - Generation audit logging

- **Audio Validator Service** (`/app/backend/services/audio_validator.py`)
  - WAV/FLAC/AIFF format validation
  - Sample rate check (minimum 44.1kHz)
  - Bit depth check (minimum 16-bit)
  - Channel count validation
  - Duration and file size limits
  - Returns detailed audio specs

- **DDEX ERN 4.3 Generator** (`/app/backend/services/ddex_generator.py`)
  - Complete ERN XML generation
  - Spotify/Apple Music compatible
  - Full contributor metadata
  - Multi-territory support
  - Pre-export validation

### Changed
- Updated `DSPOpsAccessChecker` to support `system_role` in addition to `role`
- Added `label-admin` and `LABEL_ADMIN` to allowed roles for DSP operations

### API Endpoints Added
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dsp-ops/isrc/generate` | POST | Generate new ISRC |
| `/api/dsp-ops/isrc/stats` | GET | Get ISRC statistics |
| `/api/dsp-ops/isrc/validate` | POST | Validate ISRC format |
| `/api/dsp-ops/audio/validate` | POST | Validate audio file |
| `/api/dsp-ops/releases/{id}/ddex/validate` | GET | Validate for DDEX export |
| `/api/dsp-ops/releases/{id}/export/ddex` | POST | Export DDEX ERN 4.3 XML |

### Tests
- 19/19 tests passed (100%)
- Test file: `/app/backend/tests/test_dsp_pipeline_features.py`

---

## [2026-02-24] Enterprise Architecture Foundation

### Added
- Redis Service with Upstash integration
- Storage Service placeholder for Cloudflare R2
- AI Module Manager for cost monitoring
- Enterprise services status endpoint

### Changed
- Updated server.py startup to initialize new services

---

## [2026-02-23] Real-Time WebSocket System

### Added
- WebSocket manager for real-time updates
- Frontend hooks for auto-refresh
- "Temps réel" indicator in UI

---

## [Previous] Core Platform Features

- Multi-tenant workspace architecture
- Artist management (CRUD)
- Project management
- Legal vault
- GDPR compliance
- DSP operations (releases, tracks, QC)
- Billing system (Stripe)
- Authentication (JWT)
