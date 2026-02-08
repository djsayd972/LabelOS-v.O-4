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

### Earlier Phases (Complete)
- ✅ Phase 1: Workspace Model & Onboarding
- ✅ Phase 2: Artist Invitation System

## Remaining Work

### 🔴 Phase B - Legal Vault (Next)
- [ ] Documents table with encrypted-at-rest ready fields
- [ ] Access levels: admin_only, management, artist_self, team, custom
- [ ] Legal Vault UI page
- [ ] GDPR placeholders (export/delete account)

### 🟠 Phase C - DSP Advanced
- [ ] Releases + Tracks + Metadata tables
- [ ] QC scoring and validation
- [ ] Export package (JSON + DDEX XML stub)

### 🟡 Phase D - Royalties Engine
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
- **App**: https://modular-media.preview.emergentagent.com
- **API**: https://modular-media.preview.emergentagent.com/api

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
