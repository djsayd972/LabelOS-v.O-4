# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, modular architecture, and enterprise-grade security.

**Latest Priority (Dec 2025)**: Transform LabelOS into a controlled multi-workspace operating system with professional access-controlled membership architecture. Users belong to workspaces via memberships, trial is workspace-level only, admin controls all access with no uncontrolled self-deletion.

## Architecture Overview

### Core Principles
- Multi-tenant strict isolation: each label = Workspace (tenant)
- **Dual Workspace Modes**: INTERNAL (full OS, no SaaS) vs COMMERCIAL (billing + limits)
- **Workspace owns subscription** (trial is workspace-level only)
- **Users belong to workspaces via memberships**
- **Admin controls all access** - no self-deletion allowed
- Security by roles and scopes (SYSTEM_ADMIN/LABEL_ADMIN/OPS_MANAGER/etc.) + auditability
- Onboarding stays structured (wizard + sample data) - never empty dashboard
- SaaS is proprietary and modular: plug-in style modules, not monolith

### Workspace Modes
| Mode | Description | Billing | Limits | Trial UI |
|------|-------------|---------|--------|----------|
| **INTERNAL** | Full OS for Factory Maker Studio | ❌ Disabled | ❌ Disabled | ❌ Hidden |
| **COMMERCIAL** | SaaS for external labels | ✅ Enabled | ✅ Enabled | ✅ Shown |

### User Roles & Permissions (RBAC Matrix V2)
| Role | Description | Key Permissions |
|------|-------------|-----------------|
| SYSTEM_ADMIN | Full control | All permissions including workspace management, billing, audit |
| LABEL_ADMIN | Workspace admin | Full workspace access, user management, no billing |
| OPS_MANAGER | Operations | PMS, DSP Ops, Tasks, Planning, Contacts |
| CREATIVE_USER | Creative team | Tasks, Planning, Documents |
| ARTIST_USER | Artists | Tasks, Planning only |
| FINANCE_RESTRICT | Finance only | Legal Vault, Documents, Finance |
| PARTNER_VIEW | External read-only | Limited read access |

## Implementation Status

### ✅ Dual Workspace Mode System (Complete - Dec 2025)

#### Database Extension (Non-breaking)
New fields added to `tenants` collection:
- `workspace_mode`: "internal" | "commercial"
- `billing_enabled`: boolean
- `limits_enabled`: boolean
- `marketing_ui`: boolean
- `mode_set_at`: timestamp

#### Migration Applied
- Factory Maker Studio (Laurent) → `internal` mode
- All other workspaces → `commercial` mode
- New workspaces default to `commercial`

#### Mode Configurations

**INTERNAL Mode:**
```json
{
  "billing_enabled": false,
  "limits_enabled": false,
  "marketing_ui": false,
  "trial_enforced": false,
  "subscription_required": false,
  "has_unlimited_access": true
}
```

**COMMERCIAL Mode:**
```json
{
  "billing_enabled": true,
  "limits_enabled": true,
  "marketing_ui": true,
  "trial_enforced": true,
  "subscription_required": true,
  "feature_limits": { "max_users": 5, "max_artists": 25, ... }
}
```

#### New API Endpoints
- `GET /api/workspaces/{id}/mode` - Get workspace mode config
- `GET /api/workspaces/{id}/mode/ui-config` - Get UI visibility flags
- `GET /api/workspaces/{id}/mode/limits` - Get limits & usage

#### WorkspaceModeResolver
Central middleware for all billing/limits checks:
- `resolve(workspace_id)` → WorkspaceModeConfig
- `is_internal(workspace_id)` → bool
- `should_enforce_billing(workspace_id)` → bool
- `should_enforce_limits(workspace_id)` → bool
- `is_subscription_active(workspace_id)` → bool

#### Frontend Integration
- `WorkspaceModeProvider` context
- `useWorkspaceMode()` hook
- `<HideIfInternal>` component
- `<ShowIfCommercial>` component
- PaywallCheck bypassed for internal workspaces

#### Key Files
- `/app/backend/workspace_mode.py` - Mode resolver & API
- `/app/frontend/src/components/WorkspaceMode.js` - React hook & components
- `/app/backend/tests/test_workspace_mode.py` - Tests

---

### ✅ Workspace Membership System V1 (Complete - Dec 2025)

#### Data Model
- **workspace_memberships** collection:
  - id, workspace_id, user_id, display_name, email, role, status
  - status: INVITED | PENDING | ACTIVE | SUSPENDED | REMOVED
  - invited_by, approved_by, created_at, updated_at, invite_token

#### Trial Logic
- Trial state is at **workspace level only**
- Users NEVER have trial status
- Workspace subscription_status: trial | trialing | active | expired

#### Account Entry Flows

**FLOW A — Create Workspace Owner**
- User registers → creates workspace → becomes SYSTEM_ADMIN
- Automatic ACTIVE membership created

**FLOW B — Invite Member (NO EMAIL DEPENDENCY)**
- POST /api/workspaces/{id}/invite
- Admin sends: display_name, optional email, role
- Returns: invite_token, activation_url
- Token can be shared manually - no email required!

**FLOW C — Request Access**
- POST /api/workspaces/{id}/request-access
- Creates PENDING membership for admin approval

**FLOW D — Activate Account**
- POST /api/workspaces/activate
- Uses invite_token to create user and activate membership

#### Admin Control Panel
- GET /api/admin/memberships - list all memberships
- GET /api/admin/memberships/pending - list pending requests
- POST /api/admin/memberships/{id}/approve - approve request
- POST /api/admin/memberships/{id}/reject - reject request
- POST /api/admin/memberships/{id}/suspend - suspend member
- POST /api/admin/memberships/{id}/unsuspend - unsuspend
- POST /api/admin/memberships/{id}/remove - remove from workspace
- POST /api/admin/memberships/{id}/change-role - change role
- POST /api/admin/memberships/{id}/reset-password - force password reset
- POST /api/admin/memberships/{id}/archive - archive user (soft delete)

#### Account Safety Rules
- Users CANNOT delete themselves
- Soft delete preserves audit history
- user.is_active, user.archived fields
- Only SYSTEM_ADMIN can archive users

#### Key Files
- `/app/backend/workspace_membership.py` - Membership API (750+ lines)
- `/app/frontend/src/components/WorkspaceMembers.js` - Members UI
- `/app/frontend/src/components/WorkspaceMembers.css` - Styles
- `/app/frontend/src/components/ActivateAccount.js` - Activation page
- `/app/frontend/src/components/ActivateAccount.css` - Styles
- `/app/backend/tests/test_workspace_membership.py` - Tests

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

### ✅ Phase PMS - Core V1 (Complete)

#### PMS1) Database Schema
- `pms_tasks` collection: id, workspace_id, title, description, priority(low|medium|high|critical), status(todo|in_progress|blocked|done), deadline, assigned_to, linked_entity_type, linked_entity_id, owner_user_id, tags, created_by, created_at, updated_at
- `pms_alerts` collection: id, workspace_id, type(TASK_OVERDUE|DEADLINE_RISK|QC_FAILURE|RELEASE_DEADLINE|STATUS_CHANGE|ASSIGNMENT), severity(info|warning|critical), message, linked_entity_type, linked_entity_id, read_status, read_by, read_at, created_at
- `pms_planning` collection: id, workspace_id, title, event_type(milestone|promo|external|personal), start_date, end_date, color_code, linked_entity_type, linked_entity_id, created_by, created_at, updated_at

#### PMS2) Backend API (pms_core.py)
**Tasks:**
- GET /api/pms/tasks - list with filters (status, priority, assigned_to, linked_entity_type, overdue_only)
- POST /api/pms/tasks - create task
- GET /api/pms/tasks/{id} - get task details
- PATCH /api/pms/tasks/{id} - update task
- DELETE /api/pms/tasks/{id} - delete task (admin only)

**Alerts:**
- GET /api/pms/alerts - list with filters (severity, alert_type, unread_only)
- PATCH /api/pms/alerts/{id}/read - mark alert as read
- POST /api/pms/alerts/mark-all-read - mark all alerts as read
- POST /api/pms/alerts/refresh - trigger alert engine to check for new alerts (admin/manager only)

**Planning/Calendar:**
- GET /api/pms/planning - list planning events
- POST /api/pms/planning - create planning event (admin/manager only)
- PATCH /api/pms/planning/{id} - update planning event
- DELETE /api/pms/planning/{id} - delete planning event (admin only)
- GET /api/pms/calendar - get calendar view with tasks, releases, and events

**Dashboard:**
- GET /api/pms/summary - dashboard summary with pipeline, critical tasks, recent alerts, upcoming events
- GET /api/pms/stats - statistics for tasks, alerts, releases
- GET /api/pms/members - workspace members for task assignment

#### PMS3) Access Rules (RBAC)
- Admin: full access to all tasks, alerts, planning events
- Manager: create/edit/delete tasks and planning events, trigger alert refresh
- Viewer: read-only access to all tasks and alerts
- Artist: can only see tasks assigned to them, can update status of assigned tasks, cannot create/delete tasks

#### PMS4) Alert Engine
- System-generated alerts for:
  - TASK_OVERDUE: tasks past their deadline
  - DEADLINE_RISK: tasks due within 48 hours
  - QC_FAILURE: releases that fail QC check
  - RELEASE_DEADLINE: releases scheduled within 7 days
  - STATUS_CHANGE: task status transitions (blocked, done)
  - ASSIGNMENT: new task assignments
- Polling-based refresh (frontend polls every 60 seconds)
- Badge counts for unread alerts

#### PMS5) Frontend UI (PMSDashboard.js)
- Tabbed interface: Dashboard, Tasks, Alerts, Planning
- **Dashboard Tab**: Stats cards (tasks, alerts, releases), release pipeline, critical tasks, recent alerts, upcoming events
- **Tasks Tab**: Task list with filters (status, priority), search, task cards with status badges, create/edit task modal
- **Alerts Tab**: Alert list with severity badges, acknowledge button, mark all read
- **Planning Tab**: Month grid calendar with tasks and releases, list view, month navigation (prev/next/today)

#### PMS6) Tests
- `/app/backend/tests/test_pms_core.py` - 19 tests
- `/app/backend/tests/test_pms_api.py` - 21 tests
- Covers: CRUD operations, RBAC access rules, tenant isolation, alert engine

#### Key Files
- `/app/backend/pms_core.py` - PMS API (1150+ lines)
- `/app/frontend/src/components/PMSDashboard.js` - PMS UI component
- `/app/frontend/src/components/PMSDashboard.css` - PMS styles

### ✅ Enterprise Security V2 (Complete - Dec 2025)

#### Security Features Implemented
- **Password Policy**: Min 10 chars, uppercase, lowercase, digit, special char
- **Session Management**: 24h duration, 2h idle timeout, max 5 sessions per user
- **Login Attempt Tracking**: 5 max attempts, 30min lockout
- **Soft Delete & Recovery**: For users, tasks, documents, releases, projects, tracks, contacts
- **Enterprise Audit Logging V2**: Comprehensive action logging with IP, user-agent
- **Workspace Backup/Export**: Full JSON export with all collections
- **Permission Checker**: Server-side RBAC enforcement by module

#### New API Endpoints (security_enterprise.py)
**Security V2:**
- POST /api/security/activate - Account activation with password
- POST /api/security/password/reset-request - Request password reset
- POST /api/security/password/reset-confirm - Confirm password reset
- POST /api/security/password/change - Change password (logged-in user)
- GET /api/security/sessions - Get user's active sessions
- POST /api/security/sessions/logout-all - Logout from all sessions
- GET /api/security/permissions - Get user permissions
- GET /api/security/permissions/check/{module} - Check module access
- GET /api/security/password-policy - Get password requirements

**Admin V2:**
- POST /api/admin/users/{id}/disable - Disable user account
- POST /api/admin/users/{id}/enable - Enable user account
- POST /api/admin/users/{id}/change-role - Change user role
- POST /api/admin/users/{id}/force-password-reset - Force password reset
- POST /api/admin/users/{id}/revoke-sessions - Revoke all sessions
- GET /api/admin/audit-logs - Query audit logs
- GET /api/admin/audit-logs/actions - List available audit actions
- GET /api/admin/deleted/{entity_type} - List soft-deleted entities
- POST /api/admin/restore - Restore soft-deleted entity
- GET /api/admin/workspace-export - Export workspace as JSON
- POST /api/admin/workspace-import - Import workspace from JSON

#### Key Files
- `/app/backend/security_enterprise.py` - Enterprise security module (1600+ lines)

### ✅ Internationalization (i18n) (Complete - Dec 2025)

#### Languages Supported
- 🇬🇧 English (en) - Default
- 🇫🇷 Français (fr) - French
- 🇸🇦 العربية (ar) - Arabic with RTL support
- 🇪🇸 Español (es) - Spanish

#### i18n Features
- Context-based translation system with useI18n hook
- Automatic language detection from browser
- Language preference saved to localStorage
- Full RTL (Right-to-Left) support for Arabic
- Nested translation keys with interpolation support
- Language switcher in header with flags

#### Key Files
- `/app/frontend/src/i18n/translations.js` - Translation strings for all 4 languages
- `/app/frontend/src/i18n/I18nContext.js` - React context provider
- `/app/frontend/src/i18n/index.js` - Exports
- `/app/frontend/src/components/LanguageSwitcher.js` - Language selector component
- `/app/frontend/src/components/LanguageSwitcher.css` - Styles
- `/app/frontend/src/App.css` - RTL support styles

## Remaining Work

### 🔴 Enterprise Hardening (In Progress)
Blocked items requiring user action:
- [ ] Secure Account Activation Flow (requires domain verification on Resend)
- [ ] Real email sending via Resend

Non-blocked items completed:
- [x] Password & Session Security
- [x] Server-Side Role Enforcement  
- [x] Audit Log System V2
- [x] Soft Delete & Recovery Layer
- [x] Workspace Backup & Export
- [x] Permission Checker

### 🟡 Phase D - Royalties Engine (Next)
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
- **App**: https://labelos-enterprise.preview.emergentagent.com
- **API**: https://labelos-enterprise.preview.emergentagent.com/api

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
