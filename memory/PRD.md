# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, and billing enforcement.

## Architecture Overview

### Workspace Model
- Each paying customer creates a workspace (tenant)
- Workspace owns: artists, projects, documents
- Users belong to exactly 1 workspace
- Workspace owner = billing owner
- Artists are invite-only (Phase 2)
- Artists cannot see billing or admin settings

### Plan Limits
| Plan | Artists | Projects | Team Members | Features |
|------|---------|----------|--------------|----------|
| Free | 1 | 2 | 1 | Demo mode, watermark, read-only exports |
| Starter ($29) | 5 | 10 | 3 | Basic collaboration |
| Pro ($79) | 25 | Unlimited | 10 | Team invites, priority support |
| Enterprise ($199) | Unlimited | Unlimited | Unlimited | Advanced permissions, audit logs, SLA |

## What's Been Implemented

### Phase 1 - Workspace & Onboarding ✅ (Dec 9, 2026)

#### Workspace Model
- `/api/workspace/current` - Get workspace details with limits
- `/api/workspace/limits` - Get usage and plan limits
- `/api/workspace/check-limit/{resource}` - Check if user can create resource

#### Onboarding Wizard
- 5-step guided onboarding flow
- Step 1: Welcome (workspace created)
- Step 2: Add first artist (or use demo data)
- Step 3: Create first project
- Step 4: Invite team (placeholder)
- Step 5: Completion summary

#### Demo Data Seeding
- `/api/workspace/onboarding/seed-demo` creates:
  - Demo Artist (Pop, French)
  - Demo Album 2026 (planning stage)

#### Key Files
- `/app/backend/workspace.py` - Workspace API
- `/app/frontend/src/components/Onboarding.js` - Onboarding wizard UI
- `/app/frontend/src/components/Onboarding.css` - Onboarding styles

### Earlier Implementations

#### P0 - Core Auth & Multi-tenancy
- JWT authentication with login/register
- Forgot password flow (email MOCKED)
- Multi-tenant data isolation on all CRUD
- Role-based access control

#### P1 - Settings & Admin
- Enhanced settings page with tabs
- Admin panel for super_admin only
- Security bug fix in require_roles()

## Test Credentials
- **Email**: factorymaker.records@gmail.com
- **Password**: LabelOS2025
- **Role**: admin
- **Workspace**: Laurent COEURVOLAN's Workspace

## Access URLs
- **App**: https://labelapp-1.preview.emergentagent.com
- **API**: https://labelapp-1.preview.emergentagent.com/api

## Git Branch
All changes on: `feature/saas-layers`

## Current Status
✅ Phase 1 Complete - Workspace Model & Onboarding

## Remaining Work

### Phase 2 - Artist Invitation System (Next)
- [ ] Invite Artist flow (email-based)
- [ ] Artist sign-up via invite link
- [ ] Artist role with limited permissions
- [ ] Artist-focused dashboard view

### Phase 3 - Billing Enforcement
- [ ] Stripe Checkout flow
- [ ] Plan limit enforcement on create
- [ ] Read-only mode for expired subscriptions
- [ ] "Upgrade required" overlay

### Future Phases
- Phase 4: Security & Compliance
- Phase 5: Analytics & AI Hooks (architecture only)

## Mocked/Placeholder APIs
- Email sending (password reset, invites) - console logging
- Team invitations - placeholder message in onboarding
- Stripe billing - test key available, not fully integrated
