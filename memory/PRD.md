# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, modular architecture, and enterprise-grade security.

## Architecture Overview

### Core Principles
- Multi-tenant strict isolation: each label = Workspace (tenant)
- Security by roles and scopes (Admin/Manager/Viewer/Artist) + auditability
- Onboarding stays structured (wizard + sample data) - never empty dashboard
- SaaS is proprietary and modular: plug-in style modules, not monolith

### User Roles & Permissions (RBAC Matrix)
| Role | Level | Key Permissions |
|------|-------|-----------------|
| super_admin | 1000 | All permissions including billing |
| admin | 100 | Full workspace access, user management, audit logs |
| manager | 50 | Read/write/delete, invite users, no audit logs |
| viewer | 10 | Read-only, download files |
| artist | 5 | View assigned projects, upload assets, validate tasks |

## Implementation Status

### ✅ Phase A - Security Foundation (Complete)

#### A1) Rate Limiting
- slowapi middleware integrated
- Endpoint-specific limits:
  - Auth: 5/minute
  - Invite: 10/minute
  - Upload: 20/minute
  - Download: 60/minute
  - API: 100/minute

#### A2) Audit Logging
- Immutable `audit_logs` collection
- Fields: workspace_id, user_id, action, resource_type, resource_id, diff_json, ip, user_agent, timestamp
- AuditAction constants for all operations (LOGIN, LOGOUT, CREATE, UPDATE, DELETE, UPLOAD, DOWNLOAD, etc.)
- GET /api/security/audit-logs endpoint (admin only)

#### A3) Centralized RBAC Matrix
- `RBACChecker` class with:
  - `has_permission(role, permission)` - check role has specific permission
  - `has_role_level(role, min_level)` - check role hierarchy
  - `get_scope(role, resource_type)` - get access scope
  - `check_resource_access(user, resource_type, resource, permission)` - full access check
- Scopes: ALL, OWN, TEAM, ASSIGNED, ADMIN_ONLY
- GET /api/security/permissions - current user's permissions
- GET /api/security/permissions/matrix - full matrix (admin only)
- POST /api/security/permissions/check - validate specific permission

#### A4) Secure File Handling
- `SecureFileHandler` class with:
  - MIME type validation (17 allowed types)
  - File size limits (up to 1GB for video)
  - Checksum calculation (SHA256)
  - Virus scan placeholder (ready for ClamAV integration)
  - Signed URLs for downloads
  - Storage at /app/storage/{files,temp,quarantine}
- GET /api/security/files/allowed-types - list allowed file types
- POST /api/security/files/validate - validate file before upload

#### Key Files
- `/app/backend/security.py` - Security module (500+ lines)
- `/app/backend/tests/test_security.py` - 16 passing tests

### ✅ Phase B - Legal Vault (Complete)

#### B1) Documents Schema
- `documents` collection with workspace-scoped access
- Fields: id, workspace_id, owner_type, owner_id, category, filename, storage_key, checksum, mime, size, created_by, created_at, retention_policy, access_level
- Indexes: (workspace_id, created_at), (workspace_id, owner_type, owner_id), (workspace_id, category), (workspace_id, access_level)

#### B2) Backend API (legal_vault.py)
- GET /api/legal-vault/documents - list with filters (category, owner_type, owner_id, search)
- POST /api/legal-vault/documents - upload with multipart form data
- GET /api/legal-vault/documents/{id} - get document metadata
- GET /api/legal-vault/documents/{id}/download - download with signed URL
- PATCH /api/legal-vault/documents/{id} - update metadata
- DELETE /api/legal-vault/documents/{id} - soft delete (admin only)
- GET /api/legal-vault/stats - document statistics

#### B3) Access Rules
- Admin: full access to all docs in workspace
- Manager: read/write all except access_level=admin_only
- Viewer: read-only for permitted docs, no upload
- Artist: can only see/upload docs linked to themselves with access_level=artist_self

#### B4) GDPR Placeholders (gdpr.py)
- POST /api/gdpr/export-account - request data export (creates audit log)
- POST /api/gdpr/delete-account - request account deletion (creates audit log)
- Both are stubs that create audit entries but don't perform destructive actions

#### B5) Frontend UI (LegalVault.js)
- Full-featured Legal Vault page accessible from sidebar
- Stats cards showing document count and total size
- Search and category filter
- Documents table with access level badges
- Upload modal with all required fields (file, category, owner_type, access_level, retention_policy)
- Role-based UI restrictions (hide upload for viewers, restrict fields for artists)

#### B6) Tests
- `/app/backend/tests/test_legal_vault.py` - 22 passing tests
- Covers: tenant isolation, RBAC access rules, modify/delete permissions, query filters by role

#### Key Files
- `/app/backend/legal_vault.py` - Legal Vault API
- `/app/backend/gdpr.py` - GDPR placeholder endpoints
- `/app/frontend/src/components/LegalVault.js` - Legal Vault UI component
- `/app/frontend/src/components/LegalVault.css` - Legal Vault styles

### ✅ Phase C - DSP Advanced (Complete)

#### C1) Database Schema
- `releases` collection: id, workspace_id, artist_id, title, type(single|ep|album), release_date, status(DRAFT|QC_FAIL|READY|SENT|LIVE), upc, label_copy, genre, subgenre, copyright_line, production_line, created_by, created_at, updated_at
- `tracks` collection: id, workspace_id, release_id, title, version(main|clean|instrumental|acapella|remix|other), isrc, bpm, key, duration, explicit, track_number, disc_number, composer, lyricist, producer, audio_asset_id, created_by, created_at, updated_at
- `metadata_qc` collection: id, workspace_id, entity_type(release|track), entity_id, score, missing_fields, warnings, passed, last_checked_at, created_at
- `release_assets` collection: id, workspace_id, release_id, track_id, asset_type(AUDIO|COVER|DOC), filename, storage_key, checksum, mime, size, created_by, created_at
- `release_exports` collection: id, release_id, workspace_id, package_type, filename, document_id, storage_key, checksum, size, created_by, created_at, contents

#### C2) Backend API (dsp_ops.py)
**Releases:**
- GET /api/dsp-ops/releases - list with filters (status, artist_id, search)
- POST /api/dsp-ops/releases - create release
- GET /api/dsp-ops/releases/{id} - get release details
- PATCH /api/dsp-ops/releases/{id} - update release
- DELETE /api/dsp-ops/releases/{id} - delete release (admin only, not after SENT)
- PATCH /api/dsp-ops/releases/{id}/status - update status with guardrails

**Tracks:**
- GET /api/dsp-ops/releases/{id}/tracks - list tracks
- POST /api/dsp-ops/releases/{id}/tracks - add track
- PATCH /api/dsp-ops/releases/{id}/tracks/{track_id} - update track
- DELETE /api/dsp-ops/releases/{id}/tracks/{track_id} - delete track

**QC:**
- POST /api/dsp-ops/releases/{id}/qc - run QC check (>=85 passes)
- GET /api/dsp-ops/releases/{id}/qc - get QC result
- POST /api/dsp-ops/releases/{id}/tracks/{track_id}/qc - run track QC

**Export (JTV Connector v1):**
- POST /api/dsp-ops/releases/{id}/export/jtv - generate export package (release.json, ern.xml, manifest.json, assets ZIP)
- GET /api/dsp-ops/releases/{id}/exports - list export history

**Assets:**
- POST /api/dsp-ops/releases/{id}/assets - upload asset (AUDIO, COVER, DOC)
- GET /api/dsp-ops/releases/{id}/assets - list assets

**Stats:**
- GET /api/dsp-ops/stats - get DSP Ops statistics

#### C3) Access Rules
- Admin: full access, can edit after SENT, can delete (except after SENT)
- Manager: create/edit releases, cannot edit after SENT, cannot delete
- Viewer: read-only, can export READY releases
- Artist: read-only their own releases, cannot export

#### C4) QC Engine
- Release required: artist_id, title, type, release_date
- Track required: title, version, explicit
- Warnings: missing isrc/bpm/key/duration, no audio file
- Pass threshold: 85%

#### C5) JTV Connector v1 Export
- Generates release.json (metadata)
- Generates ern.xml (DDEX stub)
- Generates manifest.json (file listing)
- Bundles assets into ZIP
- Stores ZIP in Legal Vault
- Returns signed download URL
- Updates status to SENT
- Creates audit logs: EXPORT_PACKAGE, DSP_SUBMIT_JTV

#### C6) Frontend UI (DSPOps.js)
- DSP Ops page with sidebar link
- Stats cards (Releases, Tracks, Ready, Sent)
- Search and status filter
- Releases table with status badges
- Release detail panel with info, QC results, tracks list
- Create/Edit release modal
- Create/Edit track modal
- Run QC button
- Export JTV Package button

#### C7) Tests
- `/app/backend/tests/test_dsp_ops.py` - 25 passing tests
- Covers: access control, tenant isolation, QC engine, JTV connector

#### Key Files
- `/app/backend/dsp_ops.py` - DSP Ops API (1200+ lines)
- `/app/frontend/src/components/DSPOps.js` - DSP Ops UI
- `/app/frontend/src/components/DSPOps.css` - DSP Ops styles

### Earlier Phases (Complete)
- ✅ Phase 1: Workspace Model & Onboarding
- ✅ Phase 2: Artist Invitation System

## Remaining Work

### 🔴 Phase D - Royalties Engine (Next)
- [ ] Royalty reports, lines, splits, payouts models
- [ ] CSV report upload
- [ ] Artist-facing statement view
- [ ] Report ingestion (CSV upload)
- [ ] Splits calculation
- [ ] Statement generation

### 🟢 Phase E - Sync Engine
- [ ] Catalog tagging
- [ ] Opportunity tracking
- [ ] Tag-based matching

### 🔵 Phase F - AI Agents
- [ ] Release Planner Agent
- [ ] Opt-in with scope controls

### 🟣 Phase G - Strategic Dashboards
- [ ] CEO/COO/CFO views

### ⚪ Phase H - International Relations
- [ ] Partner CRM-lite

## Test Credentials
- **Admin**: factorymaker.records@gmail.com / LabelOS2025
- **Artist**: artist.test2@example.com / ArtistPass123

## Access URLs
- **App**: https://artists-hub-2.preview.emergentagent.com
- **API**: https://artists-hub-2.preview.emergentagent.com/api

## Git Branch
All changes on: `feature/saas-layers`

## Manual QA Checklist - Phase A

1. **Rate Limiting**
   - [ ] Login multiple times rapidly - should see rate limit after 5 attempts
   - [ ] Check response includes rate limit headers

2. **Permissions**
   - [ ] GET /api/security/permissions returns role config
   - [ ] Admin can access /api/security/permissions/matrix
   - [ ] Artist cannot access /api/security/permissions/matrix (403)

3. **File Types**
   - [ ] GET /api/security/files/allowed-types returns 17 types
   - [ ] PDF, audio, video formats included

4. **Tests**
   - [ ] Run: `cd /app/backend && python -m pytest tests/test_security.py -v`
   - [ ] All 16 tests pass

## Manual QA Checklist - Phase B

1. **Legal Vault UI**
   - [ ] Login as admin, click "Legal Vault" in sidebar
   - [ ] Page shows header, stats cards, search/filter, empty state
   - [ ] "Upload Document" button visible for admin/manager
   - [ ] Upload modal opens with all fields (file, category, owner_type, access_level, retention_policy)

2. **Role-Based Access**
   - **Admin:**
     - [ ] Can upload documents with any access_level
     - [ ] Can see all documents in workspace
     - [ ] Can delete documents
   - **Manager:**
     - [ ] Can upload (access_level defaults to "management")
     - [ ] Cannot see admin_only documents
     - [ ] Cannot delete documents
   - **Viewer:**
     - [ ] No upload button visible
     - [ ] Can only view/download permitted documents
   - **Artist:**
     - [ ] Upload button present but locked to owner_type=artist, access_level=artist_self
     - [ ] Can only see documents linked to themselves

3. **API Tests**
   ```bash
   # Get documents
   curl -X GET "$API_URL/api/legal-vault/documents" -H "Authorization: Bearer $TOKEN"
   
   # Get stats  
   curl -X GET "$API_URL/api/legal-vault/stats" -H "Authorization: Bearer $TOKEN"
   ```

4. **Tests**
   - [ ] Run: `cd /app/backend && python -m pytest tests/test_legal_vault.py -v`
   - [ ] All 22 tests pass
