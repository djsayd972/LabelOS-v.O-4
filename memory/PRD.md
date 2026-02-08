# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, and billing enforcement.

## Architecture Overview

### Workspace Model
- Each paying customer creates a workspace (tenant)
- Workspace owns: artists, projects, documents
- Users belong to exactly 1 workspace
- Workspace owner = billing owner
- Artists are invite-only
- Artists cannot see billing or admin settings

### User Types
| Type | Role | Permissions |
|------|------|-------------|
| Owner | admin/super_admin | Full access, billing, invite team |
| Team Member | manager/viewer | Based on role, no billing |
| Artist | artist | View projects, upload assets, validate tasks |

### Plan Limits
| Plan | Artists | Projects | Team Members | Features |
|------|---------|----------|--------------|----------|
| Free | 1 | 2 | 1 | Demo mode, watermark, read-only exports |
| Starter ($29) | 5 | 10 | 3 | Basic collaboration |
| Pro ($79) | 25 | Unlimited | 10 | Team invites, priority support |
| Enterprise ($199) | Unlimited | Unlimited | Unlimited | Advanced permissions, audit logs, SLA |

## What's Been Implemented

### Phase 2 - Artist Invitation System ✅ (Dec 9, 2026)

#### Invite Flow
- `/api/invite/artist` - Create invitation with token
- `/api/invite/validate/{token}` - Validate token (public)
- `/api/invite/accept` - Accept invite, create artist account
- `/api/invite/pending` - List pending invites
- `/api/invite/{id}/resend` - Resend invitation with new token

#### Artist Permissions (ARTIST_PERMISSIONS)
```
can_view_projects: true
can_upload_assets: true
can_validate_tasks: true
can_view_own_profile: true
can_access_billing: false
can_access_settings: false
can_invite_others: false
can_delete_data: false
can_manage_team: false
```

#### Artist Dashboard
- Simplified sidebar: Dashboard, My Projects only
- Project list with status badges
- Tasks placeholder (coming soon)
- Upload placeholder (coming soon)

#### Key Files
- `/app/backend/invitations.py` - Invitation API
- `/app/frontend/src/components/InviteAccept.js` - Invite accept page
- `/app/frontend/src/components/ArtistDashboard.js` - Artist dashboard
- `/app/frontend/src/components/ArtistStyles.css` - Artist styles

### Phase 1 - Workspace & Onboarding ✅
- Workspace API with limits and usage tracking
- 5-step onboarding wizard
- Demo data seeding
- Plan limits enforcement (check-limit API)

### Earlier Implementations
- JWT auth with forgot password (email MOCKED)
- Multi-tenant data isolation
- Role-based access control
- Enhanced settings page
- Admin panel (super_admin only)

## Test Credentials

### Admin Account
- **Email**: factorymaker.records@gmail.com
- **Password**: LabelOS2025
- **Role**: admin

### Artist Account
- **Email**: artist.test2@example.com
- **Password**: ArtistPass123
- **Role**: artist

## Access URLs
- **App**: https://labelapp-1.preview.emergentagent.com
- **API**: https://labelapp-1.preview.emergentagent.com/api

## Git Branch
All changes on: `feature/saas-layers`

## Current Status
✅ Phase 1 Complete - Workspace Model & Onboarding
✅ Phase 2 Complete - Artist Invitation System

## Remaining Work

### Phase 3 - Billing Enforcement (Next)
- [ ] Stripe Checkout flow
- [ ] Plan limit enforcement on create
- [ ] Read-only mode for expired subscriptions
- [ ] "Upgrade required" overlay

### Phase 4 - Security & Compliance
- [ ] Real email verification (Resend/SendGrid)
- [ ] Rate limiting
- [ ] Audit logs
- [ ] GDPR export/delete

### Phase 5 - Analytics & AI Hooks
- [ ] Anonymous usage analytics
- [ ] AI module architecture (no implementation)

## Mocked/Placeholder APIs
- Email sending (invites, password reset) - console logging
- Task management - placeholder UI
- Asset upload - placeholder UI
- Stripe billing - test key available, not enforced
