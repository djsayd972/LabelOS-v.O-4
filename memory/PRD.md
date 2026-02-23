# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, modular architecture, and enterprise-grade security.

**Latest Priority (Feb 2026)**: Enterprise Architecture Transformation - Building internal operating system for music companies with SOX-grade compliance.

---

## 🏗️ ENTERPRISE ARCHITECTURE (Phase 1-10)

### ✅ Phase 1: Infrastructure & Security Foundation (COMPLETE - Feb 12, 2026)

**1.1 Multi-tenant Middleware (`/app/backend/core/tenant.py`)**
- `TenantMiddleware` - Validates tenant context on EVERY request
- `TenantContext` - Immutable tenant context object
- `TenantQueryBuilder` - Safe query builder with automatic tenant isolation
- `PUBLIC_ROUTES` / `PENDING_TENANT_ROUTES` - Route classification
- Zero cross-tenant data leakage possible

**1.2 Event-driven Architecture (`/app/backend/core/events.py`)**
- `EventBus` - Central event publishing and consumer management
- 61 event types across 12 categories
- Built-in consumers:
  - `AuditLogConsumer` - Writes to immutable audit log
  - `NotificationConsumer` - Creates user notifications
  - `ActivityFeedConsumer` - Populates workspace activity feed
- Event replay capability for debugging/recovery

**1.3 Enterprise RBAC (`/app/backend/core/rbac.py`)**
- 9 default roles with granular permissions
- Module-level, Action-level, Field-level permissions
- `RESTRICTED_FIELDS` - Finance/Legal field protection
- Role inheritance support
- Custom role creation per workspace
- Permissions matrix export for documentation

**1.4 Immutable Audit System (`/app/backend/core/audit.py`)**
- SOX-compliant append-only audit log
- Cryptographic hash chain (blockchain-like)
- Full before/after state capture
- Integrity verification API
- Compliance export capability
- 7-year retention (2555 days default)

### ✅ Phase 5: Finance Engine (COMPLETE - Feb 12, 2026)

**Backend: `/app/backend/finance_engine.py`**

**Budgets:**
- `POST /api/finance/budgets` - Create project budget with category allocations
- `GET /api/finance/budgets` - List with spent/remaining calculations
- `GET /api/finance/budgets/{id}` - Details with expense breakdown
- `PUT /api/finance/budgets/{id}` - Update (if not locked)
- Alert thresholds for overspending

**Expenses:**
- `POST /api/finance/expenses` - Create expense (auto-PENDING status)
- `GET /api/finance/expenses` - List with filters
- `PUT /api/finance/expenses/{id}` - Update (if not approved)
- `POST /api/finance/expenses/{id}/approve` - Approve/Reject workflow
- `POST /api/finance/expenses/{id}/receipt` - Upload receipt

**Revenues:**
- `POST /api/finance/revenues` - Record revenue by source
- `GET /api/finance/revenues` - List with filters
- Status: PROJECTED → CONFIRMED → RECEIVED

**Reports:**
- `GET /api/finance/reports/cashflow` - Cash in/out analysis
- `GET /api/finance/reports/monthly` - Monthly summary
- `GET /api/finance/export/expenses` - CSV/JSON export
- `GET /api/finance/export/revenues` - CSV/JSON export

**Period Management:**
- `GET /api/finance/periods` - List periods with status
- `POST /api/finance/periods/lock` - Lock period (no modifications)

**Categories:** production, marketing, distribution, legal, travel, equipment, software, talent, royalties, administrative, other

**Revenue Sources:** streaming, downloads, sync, merchandise, touring, licensing, advances, grants, other

---

## Architecture Overview

### Core Principles
- Multi-tenant strict isolation: each label = Workspace (tenant)
- **Dual Workspace Modes**: INTERNAL (full OS, no SaaS) vs COMMERCIAL (billing + limits)
- **Paywall Obligatoire**: Utilisateurs doivent s'abonner via Stripe AVANT de créer un workspace
- **Users belong to workspaces via memberships**
- **Admin controls all access** - Approbation obligatoire avec choix rôle + département
- Security by roles and scopes (SYSTEM_ADMIN/LABEL_ADMIN/OPS_MANAGER/etc.) + auditability
- Onboarding stays structured (wizard + sample data) - never empty dashboard

### Entry Flow
```
/welcome → 3 Tunnels:
  1. "Découvrir la démo" → /demo → Workspace demo 3 jours
  2. "Créer mon label" → /pricing → Stripe checkout → /create-workspace
  3. "Rejoindre un label" → /join → Demande PENDING → Admin approuve avec rôle + département
```

### User Roles & Permissions (RBAC Matrix V2)
| Role | Level | Description |
|------|-------|-------------|
| SYSTEM_ADMIN | 1000 | Full control |
| LABEL_ADMIN | 500 | Workspace admin |
| FINANCE_ADMIN | 400 | Finance director |
| LEGAL_ADMIN | 400 | Legal director |
| OPS_MANAGER | 300 | Operations |
| CREATIVE_USER | 200 | Creative team |
| FINANCE_RESTRICT | 150 | Finance read-only |
| ARTIST_USER | 100 | Artists |
| PARTNER_VIEW | 50 | External read-only |

### Departments
DIRECTION, A&R, MARKETING, FINANCE, LEGAL, PRODUCTION, DISTRIBUTION, CREATIVE, SUPPORT

---

## Remaining Phases

### ✅ Phase 6: Internal Communication Core (COMPLETE - Feb 12, 2026)
**Backend: `/app/backend/communication_core.py`**

**Unified Feed (`GET /api/comm/feed`):**
- Combines notifications + activity + service_notes
- Type filtering (notification, activity, service_note)
- Priority filtering (critical, high, normal, low)
- Unread count tracking

**Notifications:**
- `GET /api/comm/notifications` - List user notifications
- `POST /api/comm/notifications` - Create notifications (target by users/roles/departments)
- `POST /api/comm/notifications/mark-read` - Mark as read (single or all)
- `GET /api/comm/notifications/count` - Unread badge count

**Service Notes (Admin only):**
- `GET /api/comm/service-notes` - List visible notes
- `POST /api/comm/service-notes` - Create note (visibility: all/admins/department)
- `PUT /api/comm/service-notes/{id}` - Update note
- `DELETE /api/comm/service-notes/{id}` - Delete note
- `POST /api/comm/service-notes/{id}/acknowledge` - Acknowledge reading
- Pinned notes support
- Priority tagging
- Expiration dates

**@Mentions:**
- `POST /api/comm/mentions` - Create mention notification
- `GET /api/comm/users/search` - Autocomplete for @mentions
- Parses @username, @email, @[Full Name]

**Real-time WebSocket:**
- `WS /api/comm/ws?token=JWT` - WebSocket endpoint
- `ConnectionManager` - Per-user, per-tenant connections
- Broadcasts notifications and service notes in real-time
- Presence tracking (online users)
- Typing indicators

**Frontend:**
- `CommunicationFeed.js` - Unified feed component with filters
- `NotificationsCenter.js` - Updated to use new /api/comm/* endpoints
- Integrated into LabelAdminCockpit dashboard

### ✅ Phase 7: Demo/Trial/Subscription Separation (COMPLETE - Feb 12, 2026)
**Backend: `/app/backend/subscription_state.py`**

**Workspace States:**
- `DEMO`: Isolated sandbox. Cannot convert. Auto-deletes after 24h.
- `TRIAL`: Time-limited (3-14 days). Can convert to ACTIVE.
- `ACTIVE`: Paid subscription. Full access.
- `PAST_DUE`: Payment failed. Grace period (7 days).
- `SUSPENDED`: Grace period expired. Read-only.
- `CANCELLED`: User cancelled. Data retained 30 days.

**Key Endpoints:**
- `GET /api/subscription/state` - Get workspace subscription state
- `GET /api/subscription/permissions` - Get permissions based on state
- `GET /api/subscription/valid-transitions` - Get valid state transitions
- `GET /api/subscription/demo/is-demo` - Check if workspace is demo
- `POST /api/subscription/transition` - Manual state transition (admin)

**State Machine Rules:**
- DEMO → nothing (completely isolated, no conversion)
- TRIAL → ACTIVE | SUSPENDED | CANCELLED
- ACTIVE → PAST_DUE | CANCELLED
- PAST_DUE → ACTIVE | SUSPENDED
- SUSPENDED → ACTIVE | CANCELLED
- CANCELLED → ACTIVE (within 30 days)

**Services:**
- `SubscriptionStateMachine` - State transitions with validation
- `SubscriptionEnforcerMiddleware` - Blocks write operations for suspended workspaces
- `BillingLockService` - Grace period, payment failure handling
- `DemoIsolationService` - Cleanup expired demos

**Tested:** 19/19 tests passed (iteration_13.json)

### ✅ Phase 8: Billing Layer Refinement (COMPLETE - Feb 12, 2026)
**Backend: `/app/backend/billing_system.py`**

**Stripe Integration:**
- Single source of truth for subscription state
- Webhook idempotency handling
- Payment failed/succeeded state transitions
- Grace period enforcement (7 days)
- Plan limits and feature access enforcement

**Internal Workspace Bypass:**
- INTERNAL mode workspaces bypass billing entirely
- Demo workspaces operate without billing restrictions
- Commercial workspaces enforce subscription limits

**State Management:**
- ACTIVE → PAST_DUE → SUSPENDED flow
- Grace period with read-only enforcement
- Automatic state recovery on payment success

**Tested:** 37/37 tests passed - All billing flows verified

### ✅ Phase 9: Onboarding System (COMPLETE - Feb 12, 2026)
**Backend: `/app/backend/onboarding_system.py`**

**Onboarding Checklist Engine:**
- 5 phases: workspace_setup → team_structure → first_artist → first_project → operational
- Auto-detection of milestone completion (checks DB collections)
- Manual milestone marking (complete/skip)
- Progress tracking API

**Endpoints:**
- `GET /api/onboarding/status` - Full onboarding status with progress %
- `GET /api/onboarding/checklist` - Complete checklist definition
- `GET /api/onboarding/first-day-guide` - Role-based operational guidance
- `POST /api/onboarding/complete` - Mark onboarding finished
- `POST /api/onboarding/skip` - Skip for experienced users
- `GET /api/onboarding/department-missions/{dept}` - Department-specific tasks

**Department Missions:**
- DIRECTION, ARTISTIQUE, ADMIN_FINANCE, MARKETING, PRODUCTION
- Role-based first day guidance

### ✅ Phase 10: Production Readiness (COMPLETE - Feb 12, 2026)
**Backend: `/app/backend/production_readiness.py`**

**Health Endpoints:**
- `GET /api/health` - Full health check (database, memory, disk)
- `GET /api/health/live` - Kubernetes liveness probe
- `GET /api/health/ready` - Kubernetes readiness probe

**Error Boundary:**
- `ErrorBoundaryMiddleware` - Global exception handler
- Structured JSON logging
- Request ID tracking
- Error persistence to `error_logs` collection

**Crash Recovery:**
- `GET /api/admin/recovery/check` - List incomplete operations
- `POST /api/admin/recovery/transactions` - Recover stale payments
- `POST /api/admin/cleanup/demos` - Clean expired demos

**Background Task Safety:**
- Idempotent task runner
- Task status tracking
- Safe restart behavior

**Documentation:**
- `/app/DISASTER_RECOVERY.md` - Full DR procedures

### ✅ Branding (COMPLETE - Feb 12, 2026)
- ✅ Removed all "Made with Emergent" references
- ✅ LabelOS sovereign product identity established

---

## Bug Fixes Verified - Feb 12, 2026

### ✅ Critical: Auto-Admin on Join Bug (FIXED & VERIFIED)
**Original Bug**: Users were automatically assigned admin role when joining a workspace
**Root Cause**: Registration endpoint created workspace and membership automatically
**Fix Applied**: 
1. `/api/auth/register` now creates user with `tenant_id=None` (no workspace)
2. Users must submit join request via `/api/entry/workspaces/{id}/join-request`
3. Request stays `PENDING` until admin approves
4. Admin approves with specific role (e.g., CREATIVE_USER)
5. User gets exactly the role admin assigned (NOT auto-admin)

**Verification**: 13/13 backend tests passed, all frontend flows verified (iteration_12.json)

---

## Implementation Status - LabelOS Feb 2026

### ✅ Paywall Stripe & Entry Refonte (Complete - Feb 12, 2026)
- **Register ne crée plus de workspace automatique**
- `/pricing` page avec 4 plans + 3 credit packages
- Stripe Checkout integration (`billing_system.py`)
- `/create-workspace` page après paiement réussi
- Admin approvals avec sélecteur rôle + département
- Demo tunnel avec workspace isolé 3 jours

**Backend Files:**
- `/app/backend/billing_system.py` - Nouveau système Stripe
- `/app/backend/auth_enhanced.py` - Register modifié (pas de workspace auto)
- `/app/backend/entry_system.py` - Approve avec département

**Frontend Files:**
- `/app/frontend/src/pages/PricingPage.js` - Page pricing
- `/app/frontend/src/pages/CreateWorkspacePage.js` - Création workspace
- `/app/frontend/src/components/entry/AdminApprovalsPage.js` - Sélecteur département

### ✅ Phase 1: Entry System Rebuild (Complete - Feb 2026)
- Professional onboarding flow with "Join a label," "Create a label," and "Explore demo" options
- Admin dashboard for pending join requests at `/admin/approvals`
- Token-based activation flow (email-optional)

### ✅ Phase 2: Role Cockpits (Complete - Feb 2026)
- `CockpitRouter` component directs users to role-specific cockpits
- 7 dedicated cockpit components created:
  - `SystemAdminCockpit.js`
  - `LabelAdminCockpit.js`
  - `OpsManagerCockpit.js`
  - `CreativeCockpit.js`
  - `ArtistCockpit.js`
  - `FinanceCockpit.js`
  - `PartnerCockpit.js`

### ✅ Phase 3: Empty State Design (Complete - Feb 2026)
- Demo data generation system (backend API + frontend control)
- `/api/demo/generate` endpoint creates sample artists, releases, and tasks
- `DemoDataControl.js` component for admin interface

### ✅ Phase 4: Internal Communication Layer (Complete - Feb 2026)
- Backend APIs for comments, activity feed, notifications
- `/api/communication/comments` - contextual comments on entities
- `/api/communication/activity/workspace` - activity feed
- Frontend components: `ActivityFeed.js`, `CommentsThread.js`, `NotificationsCenter.js`

### ✅ Phase 5: Workflow Intelligence Scaffold (Complete - Feb 2026)
- Backend workflow engine at `/app/backend/workflow_engine.py`
- Risk detection API: `/api/workflow/risks/deadlines`
- Workflow templates system
- Frontend `RiskAlerts.js` component integrated into `OpsManagerCockpit.js`

### ✅ AI Chat Assistant - Claude Sonnet 4.5 (Complete - Feb 2026)
**Conversational AI Assistant for all users**

Implemented a full conversational AI assistant powered by Claude Sonnet 4.5:

**Backend**: `/app/backend/ai_chat.py`
- `POST /api/ai/chat` - Send message and get AI response
- `GET /api/ai/conversations` - List user's conversations
- `GET /api/ai/conversations/{id}/messages` - Get conversation messages
- `DELETE /api/ai/conversations/{id}` - Delete conversation

**Key Features**:
- **Context-Aware**: AI has access to workspace data (tasks, releases, members, artists)
- **Role-Specific Context**: Different information available based on user role
- **Persistent Conversations**: Messages stored in MongoDB, conversation history maintained
- **French Language**: All responses in French

**Frontend**: `/app/frontend/src/components/ai/AIChatAssistant.js`
- **Floating Button**: "Assistant IA" button always visible for authenticated users
- **Suggested Prompts**: Pre-defined questions for quick start
- **Conversation History**: View and manage past conversations
- **Real-time Responses**: Loading indicator while AI thinks

**Database Collections**:
- `ai_conversations`: Conversation metadata (title, last_message, timestamps)
- `ai_chat_messages`: Individual messages (role, content, timestamp)

### ✅ Phase 6: Communication Core (Complete - Feb 12, 2026)
**Backend: `/app/backend/communication_core.py`**
- Unified feed API: `/api/comm/feed`
- Notifications: `/api/comm/notifications/*`
- Service Notes: `/api/comm/service-notes/*`
- @Mentions: `/api/comm/mentions`
- WebSocket: `/api/comm/ws` (real-time)
- User search: `/api/comm/users/search`

**Frontend:**
- `CommunicationFeed.js` - Integrated in LabelAdminCockpit
- `NotificationsCenter.js` - Updated for Phase 6 API

### ✅ P0 — Cockpit Assistant Widgets V2 (Complete - Feb 2026)
**"Aujourd'hui" Widget - Full Department Assistants with Missions, Risks, Actions**

Major upgrade from V1 to V2 with complete "cockpit assistant" system:

**Backend V2**: `/app/backend/cockpit_assistants_v2.py`
- `GET /api/cockpits/v2/assistant` - Complete assistant data with missions, risks, actions
- `POST /api/cockpits/v2/handoffs` - Create handoff between departments
- `POST /api/cockpits/v2/handoffs/{id}/accept` - Accept pending handoff
- `GET /api/cockpits/v2/daily-closure` - Daily closure summary with audit logs

**Frontend V2**: `/app/frontend/src/components/cockpits/CockpitAssistantV2.js`
- **Missions Tab**: Role-specific daily missions with P0/P1/P2 priority badges and status
- **Risks Tab**: Severity-based alerts (critical, warning, info) with CTAs
- **Actions Tab**: Quick action buttons navigating to key pages
- **Counters Row**: Role-specific metrics with warning/critical highlighting
- **Handoffs Section**: Pending transfers between departments
- **Footer**: Workspace name, department badge, timestamp

**Role-Specific Features:**
| Role | Greeting | Key Counters | Sample Missions |
|------|----------|--------------|-----------------|
| SYSTEM_ADMIN | "Bonjour Chef" | Active members, Sessions, Overdue tasks | Security audit, Pending approvals |
| LABEL_ADMIN | "Bonjour Admin" | Releases pending, Total artists, Active tasks | Validate releases, Send to DSP |
| OPS_MANAGER | "Bonjour Ops" | My tasks, Overdue, Today events | Handle overdue, Distribute releases |
| CREATIVE_USER | "Bonjour Créatif" | Tasks due, Covers needed | Deliver tasks, Create covers |
| ARTIST_USER | "Salut" | My releases, My tasks | Complete metadata, Next release |
| FINANCE_RESTRICT | "Bonjour Finance" | Finance tasks, Documents | Process finance items |
| PARTNER_VIEW | "Bienvenue" | Shared documents, Projects | View shared content |

**Handoff System**: 
- Departments can transfer work to each other
- Receiving department sees pending handoffs in widget
- Accept button to acknowledge receipt
- Audit logged for traceability

**Daily Closure**:
- Summary of day's activity
- Action breakdown by type
- Unique active users count
- Department summaries

### ✅ P0 — Entry Flow Blueprint v1.1 (Complete - Feb 12, 2026)
**Clean Entry System with /welcome Hub, Join Requests, Admin Approvals, Demo Tunnel**

Major implementation with a clean `/welcome` hub and 3 distinct tunnels:

**Entry Tunnels from /welcome**:
| Tunnel | Action Button | Destination | Description |
|--------|--------------|-------------|-------------|
| **Découvrir la démo** | "Lancer la démo" | `/demo` → Dashboard | Creates demo workspace with pre-filled data |
| **Créer mon label** | "Créer mon label" | `/register` | Standard account creation flow |
| **Rejoindre un label** | "Rejoindre" | `/join` | Request access to existing workspace |

**Bug Fixes Applied (Feb 12, 2026)**:
1. ✅ "Créer mon label" button now navigates to `/register` (not `/create-label` which showed duplicate options)
2. ✅ Demo tunnel stores token in localStorage before redirect (DemoTunnel.js lines 126-132)
3. ✅ `/api/entry/membership-status` returns `mode` field in `primary_workspace`
4. ✅ `CreateWorkspaceFlow.js` uses `window.location.href = '/'` for full page reload after registration
5. ✅ `demo_system.py` calls `create_access_token()` with all required parameters

**New Routes**:
| Route | Purpose | Access |
|-------|---------|--------|
| `/welcome` | Entry hub with 3 tunnels | Public |
| `/demo` | Demo mode selector (readonly/editable) | Public |
| `/join` | Join workspace by code/name | Public |
| `/requests` | View user's pending/approved requests | Authenticated |
| `/admin/approvals` | Admin approval center | Admin only |

**Backend**: `/app/backend/entry_system.py` + `/app/backend/demo_system.py`
- `GET /api/entry/workspaces/lookup` - Lookup workspace by code or name
- `POST /api/entry/workspaces/{id}/join-request` - Create PENDING membership
- `GET /api/entry/memberships/my-requests` - Get user's requests by status
- `GET /api/entry/membership-status` - Check user's membership status (for redirects) **+ mode field**
- `GET /api/entry/admin/approvals` - Admin approval center
- `POST /api/entry/admin/approvals/{id}/approve` - Approve with role assignment
- `POST /api/entry/admin/approvals/{id}/reject` - Reject request
- `GET /api/entry/admin/pending-count` - Badge count for sidebar
- `POST /api/demo/start` - Create demo workspace with JWT token
- `POST /api/demo/reset` - Reset demo data
- `GET /api/demo/status` - Check demo mode status

**Frontend Components**:
- `WelcomeHubPage.js` - 3-card entry hub with auto-redirect for authenticated users
- `DemoTunnel.js` - Demo mode selector with readonly/editable options
- `JoinPage.js` - Code lookup → workspace preview → join request
- `MyRequestsPage.js` - PENDING/ACTIVE/REJECTED requests with "Enter workspace" button
- `AdminApprovalsPage.js` - Role selector, approve/reject buttons, invited users list

**Membership Status Redirect Logic**:
| Status | Redirect |
|--------|----------|
| Has ACTIVE membership (not DEMO) | Dashboard (/) |
| Has PENDING only | /requests |
| No memberships | /welcome |
| Demo mode | Dashboard with demo banner |

**Test Results**: 100% backend tests pass, all frontend tunnels verified (iteration_10.json).

### ✅ Phase 11: AI Systems Suite (Complete - Feb 23, 2026)

**AI Orchestrator (`/app/backend/ai_orchestrator.py`)**:
- Central AI hub with routing, caching, and automatic fallback
- Provider routing: Claude → OpenAI → Gemini per intent type
- Response caching with configurable TTL per intent
- Task tracking and history
- Endpoints:
  - `POST /api/ai/orchestrator/process` - Main AI processing
  - `GET /api/ai/orchestrator/health` - Health check
  - `GET /api/ai/orchestrator/tasks` - Task history
  - `GET /api/ai/orchestrator/cache/stats` - Cache metrics

**KPI Engine (`/app/backend/kpi_engine.py`)**:
- 17 default KPIs across 6 categories
- Categories: Finance, Ops, Releases, Artists, Legal, Team
- Real-time calculation from MongoDB collections
- Threshold-based alerting (normal/warning/critical/excellent)
- Historical snapshots for trend analysis
- Endpoints:
  - `GET /api/kpi/dashboard` - Complete KPI dashboard
  - `GET /api/kpi/alerts` - KPIs in warning/critical status
  - `GET /api/kpi/{kpi_code}` - Single KPI value
  - `GET /api/kpi/{kpi_code}/history` - Historical values

**Report Scheduler (`/app/backend/report_scheduler.py`)**:
- 8 default report templates
- Templates: Finance Monthly, KPI Dashboard, Release Calendar, Task Report, Artist Portfolio, Contract Status, Audit Trail, Team Activity
- Multiple output formats: JSON, CSV, HTML
- Beautiful HTML reports with styled tables
- Download and regeneration capabilities
- Endpoints:
  - `GET /api/reports/templates` - List templates
  - `POST /api/reports/generate` - Generate report
  - `GET /api/reports/download/{id}` - Download report

**Department Prompts (`/app/backend/department_prompts.py`)**:
- 7 department-specific AI prompt systems
- Departments: Finance, Legal, Ops, Creative, Artist, Admin, General
- 6 intent types: Chat, Analysis, Summary, Generation, Planning, Extraction
- Context injection from workspace data
- Custom prompt override capability per workspace
- Endpoints:
  - `GET /api/ai/prompts/departments` - List departments
  - `GET /api/ai/prompts/intents` - List intents
  - `POST /api/ai/prompts/preview` - Preview prompt

**Frontend AI Cockpit (`/app/frontend/src/pages/ai-cockpit/AICockpit.jsx`)**:
- Route: `/ai`
- 3 tabs: AI Orchestrator, KPI Dashboard, Rapports
- Department and intent selectors
- Real-time KPI visualization with alerts
- Report generation and download interface
- Navigation link in sidebar under "Système > Centre IA"

**Test Results**: 100% pass rate - 27 backend tests + 12 frontend tests (iteration_19.json)

### ✅ Phase 12: Strategic Systems - Executive Intelligence (Complete - Feb 23, 2026)

**Risk Engine (`/app/backend/risk_engine.py`)**:
- Proactive risk detection across 6 categories: Financial, Contractual, Operational, Market, Human, Compliance
- 17 risk detection rules with severity-based scoring
- Risk categories include: low_cash_runway, revenue_concentration, contracts_expiring, etc.
- Trend analysis based on historical assessments
- Endpoints:
  - `GET /api/risk/assess` - Full risk assessment
  - `GET /api/risk/summary` - Risk summary with counts
  - `GET /api/risk/critical` - Critical and high risks only
  - `GET /api/risk/category/{category}` - Risks by category
  - `GET /api/risk/rules` - List all detection rules
  - `GET /api/risk/history` - Historical assessments

**Executive Intelligence (`/app/backend/executive_intelligence.py`)**:
- 18 strategic metrics across 6 dimensions: Financial, Operational, Legal, Creative, Market, Human
- Real-time health scoring with weighted averages
- Threshold-based alerting with recommendations
- Immutable snapshots for audit compliance
- Endpoints:
  - `GET /api/executive/health` - Complete entity health score
  - `GET /api/executive/metrics` - List all strategic metrics
  - `GET /api/executive/metrics/{code}` - Single metric detail
  - `GET /api/executive/alerts` - All active alerts
  - `POST /api/executive/snapshot` - Create immutable snapshot
  - `GET /api/executive/history` - Historical scores
  - `GET /api/executive/summary` - Executive summary view

**Simulation Engine (`/app/backend/simulation_engine.py`)**:
- Financial scenario modeling with custom variables
- Time horizons: 3m, 6m, 12m, 24m
- Impact projections on revenue, expenses, profitability
- Monte Carlo simulation for uncertainty modeling

**Frontend Executive Dashboard (`/app/frontend/src/pages/executive/ExecutiveDashboard.jsx`)**:
- Route: `/executive`
- 3 tabs: Vue d'ensemble (Overview), Risques, Simulation
- Real-time health score visualization with status badges
- Category-based metric breakdown with progress bars
- Risk alerts with severity indicators
- Simulation interface with scenario modeling

**Bug Fixes (Feb 23, 2026)**:
1. ✅ Fixed `NotImplementedError` in `production_readiness.py` - Changed `if self.db:` to `if self.db is not None:` (pymongo database objects don't support boolean testing)
2. ✅ Fixed `ObjectId serialization` in `risk_engine.py` - Added `"_id": 0` to MongoDB projections in `detect_artists_without_contracts` to prevent ObjectId leaking into JSON responses
3. ✅ Fixed MongoDB index errors - Cleaned up null `user_id` records in `workspace_memberships` collection (10 records) and null `id` records in `sessions` collection (399 records) that were blocking unique index creation
4. ✅ Added `"_id": 0` projections to internal queries across multiple modules for consistency:
   - `executive_intelligence.py`: `_calc_time_to_market`, `_calc_operational_efficiency`, `_calculate_trend`
   - `ai_orchestrator.py`: `_check_cache`
   - `kpi_engine.py`: `budget_utilization` calc, `_get_previous_value`
5. ✅ Updated sidebar navigation with intelligent role-based access:
   - Executive Dashboard: Strategic roles only (`SYSTEM_ADMIN`, `LABEL_ADMIN`, `OPS_MANAGER`, `FINANCE_RESTRICT`)
   - Centre IA: Internal team only (all except `ARTIST_USER`, `PARTNER_VIEW`)

**Test Results**: All strategic APIs verified via curl and screenshot testing

### 🟡 Phase 6: Human Error Safety (Upcoming)
- Undo actions
- Soft delete with recovery center
- Action confirmation modals

## Test Credentials

### Admin Account
- **Email**: factorymaker.records@gmail.com
- **Password**: LabelOS2025!

## Phase 13: Enterprise Hardening (Complete - Feb 23, 2026)

### 1. Rate Limiting System (`/app/backend/core/rate_limiter.py`)
- Token bucket algorithm for smooth rate limiting
- Tiered limits by subscription: anonymous, free, pro, business, enterprise
- API key based (not IP based) for accurate tracking
- Standard headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
- Usage tracking for billing analytics

### 2. API Versioning (`/app/backend/core/api_versioning.py`)
- Explicit versioning: `/api/v1/public/`, `/api/v1/internal/`
- Version headers: `X-API-Version`, `X-API-Version-Status`
- Deprecation warnings with sunset dates
- Migration guides for breaking changes
- Public endpoints:
  - `GET /api/v1/public/info` - API information
  - `GET /api/v1/public/versions` - List supported versions
  - `GET /api/v1/public/health` - Health check

### 3. Cryptographic Ledger with Merkle Tree (`/app/backend/core/crypto_ledger.py`)
- Immutable audit entries with SHA-256 hashing
- Blockchain-style chain linking (previous_hash)
- Merkle tree for efficient verification
- HMAC signatures for authenticity
- Exportable proof certificates
- Endpoints:
  - `GET /api/ledger/entries` - List ledger entries
  - `GET /api/ledger/entry/{id}` - Get specific entry
  - `GET /api/ledger/verify/{id}` - Verify entry integrity
  - `GET /api/ledger/verify-chain` - Verify chain integrity
  - `GET /api/ledger/certificate/{id}` - Export proof certificate
  - `GET /api/ledger/blocks` - List Merkle blocks

### Test Credentials
- **Email**: joiner.test@labelos.io
- **Password**: TestJoin2025!

### Workspace Info
- **ID**: 82768f08-a031-417e-9857-18481bd99e69
- **Name**: Factory Maker Studio
- **Invite Code**: FMS-D1A632

### Role-Based Test Accounts (All same password: `TestLabelOS2025!`)
| Email | Role | Cockpit |
|-------|------|---------|
| admin.test@labelos.io | SYSTEM_ADMIN | CommandCockpit |
| label.admin@labelos.io | LABEL_ADMIN | LabelAdminCockpit |
| ops.manager@labelos.io | OPS_MANAGER | OpsManagerCockpit |
| creative@labelos.io | CREATIVE_USER | CreativeCockpit |
| artist@labelos.io | ARTIST_USER | ArtistCockpit |
| finance@labelos.io | FINANCE_RESTRICT | FinanceCockpit |
| partner@labelos.io | PARTNER_VIEW | PartnerCockpit |
| Role | Email | Department |
|------|-------|------------|
| SYSTEM_ADMIN | admin.test@labelos.io | Direction |
| LABEL_ADMIN | label.admin@labelos.io | Administration |
| OPS_MANAGER | ops.manager@labelos.io | Opérations |
| CREATIVE_USER | creative@labelos.io | Créatif |
| ARTIST_USER | artist@labelos.io | Artistes |
| FINANCE_RESTRICT | finance@labelos.io | Finance |
| PARTNER_VIEW | partner@labelos.io | Partenaires |

## Key API Endpoints

### AI Chat (NEW - Feb 2026)
- `POST /api/ai/chat` - Send message to AI assistant
- `GET /api/ai/conversations` - List user's conversations  
- `GET /api/ai/conversations/{id}/messages` - Get conversation messages
- `DELETE /api/ai/conversations/{id}` - Delete conversation

### P0 Entry System (NEW - Feb 12, 2026)
- `GET /api/entry/workspaces/lookup` - Lookup workspace by code or name
- `POST /api/entry/workspaces/{id}/join-request` - Create PENDING membership
- `GET /api/entry/memberships/my-requests` - Get user's requests by status
- `GET /api/entry/membership-status` - Check user's membership status
- `GET /api/entry/admin/approvals` - Admin approval center
- `POST /api/entry/admin/approvals/{id}/approve` - Approve request
- `POST /api/entry/admin/approvals/{id}/reject` - Reject request
- `GET /api/entry/admin/pending-count` - Badge count for sidebar
- `GET /api/entry/notifications` - User notifications

### Cockpit Assistant V2 (NEW - Feb 2026)
- `GET /api/cockpits/v2/assistant` - Complete assistant with missions, risks, actions
- `POST /api/cockpits/v2/handoffs` - Create handoff between departments
- `POST /api/cockpits/v2/handoffs/{id}/accept` - Accept pending handoff
- `GET /api/cockpits/v2/daily-closure` - Daily closure summary

### Cockpit Assistant V1 (Legacy)
- `GET /api/cockpits/assistant/today` - Get role-specific assistant messages

### Enterprise Access
- `POST /api/enterprise/request-access` - Submit join request
- `GET /api/enterprise/workspaces/{id}/admin/pending-requests` - List pending requests
- `POST /api/enterprise/workspaces/{id}/admin/approve-request/{id}` - Approve request
- `POST /api/enterprise/workspaces/{id}/admin/create-member` - Direct member creation
- `POST /api/enterprise/activate` - Activate account with token

### Workspace Membership
- `POST /api/workspaces/{id}/invite` - Invite member (with department support)
- `POST /api/workspaces/activate` - Activate account
- `GET /api/workspaces/{id}/members` - List members
- `POST /api/admin/memberships/{id}/approve` - Approve pending membership

### Workflow Engine
- `GET /api/workflow/risks/deadlines` - Get risk alerts
- `GET /api/workflow/templates` - List workflow templates
- `POST /api/workflow/workflows` - Create workflow automation

### Communication
- `POST /api/communication/comments` - Post comment
- `GET /api/communication/activity/workspace` - Activity feed
- `GET /api/communication/notifications` - User notifications

## Key Files Reference

### Backend
- `/app/backend/server.py` - Main server with all routers
- `/app/backend/entry_system.py` - P0 Entry Flow APIs (NEW - Feb 12, 2026)
- `/app/backend/ai_chat.py` - AI Chat Assistant API (NEW)
- `/app/backend/cockpit_assistants_v2.py` - Cockpit assistant V2 API (NEW)
- `/app/backend/cockpit_assistants.py` - Cockpit assistant V1 API
- `/app/backend/auth_enhanced.py` - Authentication with system_role support
- `/app/backend/enterprise_access.py` - Enterprise access control
- `/app/backend/workspace_membership.py` - Membership management with department
- `/app/backend/workflow_engine.py` - Workflow automation
- `/app/backend/communication.py` - Comments, activity, notifications

### Frontend
- `/app/frontend/src/components/cockpits/` - Role-specific cockpits
- `/app/frontend/src/components/entry/WelcomeHubPage.js` - P0 Entry hub (NEW)
- `/app/frontend/src/components/entry/JoinPage.js` - P0 Join workspace (NEW)
- `/app/frontend/src/components/entry/MyRequestsPage.js` - P0 User requests (NEW)
- `/app/frontend/src/components/entry/AdminApprovalsPage.js` - P0 Admin approvals (NEW)
- `/app/frontend/src/components/ai/AIChatAssistant.js` - AI Chat component (NEW)
- `/app/frontend/src/components/ai/AIChatAssistant.css` - AI Chat styles (NEW)
- `/app/frontend/src/components/cockpits/CockpitAssistantV2.js` - Assistant V2 widget (NEW)
- `/app/frontend/src/components/cockpits/CockpitAssistantV2.css` - V2 widget styles (NEW)
- `/app/frontend/src/components/cockpits/CockpitTodayWidget.js` - V1 widget (legacy)
- `/app/frontend/src/components/entry/` - Onboarding flow
- `/app/frontend/src/components/workflow/RiskAlerts.js` - Risk alerts component
- `/app/frontend/src/components/communication/` - Communication components

### Tests
- `/app/backend/tests/test_entry_system.py` - 12 tests for P0 entry system (NEW)
- `/app/backend/tests/test_entry_system_p0.py` - 20 additional P0 tests (NEW)
- `/app/backend/tests/test_cockpit_assistants.py` - 10 tests for cockpit assistants

## Database Collections

### Core
- `users` - User accounts with system_role, department, tenant_id
- `tenants` - Workspaces with workspace_mode
- `workspace_memberships` - User-workspace relationships with department

### Phase-Specific
- `comments` - Entity comments
- `activities` - Activity feed
- `notifications` - User notifications
- `workflows` - Workflow automations
- `workflow_logs` - Execution logs
- `access_requests` - Join requests
- `audit_logs` - All audit events including ASSISTANT_TODAY_VIEWED

## Known Issues

### P2 - Non-Blocking
1. **Email Sending Blocked**: Resend domain not verified - workaround with token-based activation
2. **Pytest Async Failures**: `test_workspace_membership.py` has async connection issues

## Remaining Work

### P1 - Notification Center Réel
- Alertes → priorités → file d'attente
- Actions depuis les notifications

### P2 - Department Workflow
- Comment chaque département travaille en chaîne
- Handoffs automatiques

### P3 - Human Safety (Phase 6)
- Undo actions
- Soft delete + Recovery center

### P4+ Future Phases
- Royalties Engine
- Sync Engine
- AI Agents
- Strategic Dashboards

---

## ✅ LCX — LabelOS Certified Export System (COMPLETE - Feb 12, 2026)

**Purpose**: Certification layer for creating integrity-sealed, verifiable data exports for legal, audit, and compliance purposes.

### Backend: `/app/backend/certified_export.py`

**API Endpoints:**
- `POST /api/exports` - Create certified export job
- `GET /api/exports` - List workspace exports
- `GET /api/exports/{id}` - Get export status
- `GET /api/exports/{id}/download` - Download ZIP bundle
- `POST /api/exports/{id}/verify` - Server-side integrity verification

**Export Types:**
| Type | Content | Use Case |
|------|---------|----------|
| `audit_trail` | Immutable audit logs | Compliance audit |
| `contract_pack` | Contracts + parties | Legal verification |
| `work_registration` | Works + artists + rights holders | SACEM/SABAM registration |
| `finance_pack` | Budgets + expenses + revenues | Financial audit |
| `artist_portfolio` | Artist data + discography | Artist management |
| `project_dossier` | Project + tasks + documents | Project audit |
| `full_tenant` | Complete workspace export | Backup / Migration |

**Redaction Modes:**
| Mode | Redacted Fields | Use Case |
|------|-----------------|----------|
| `full_internal` | None | Internal backup |
| `legal_partner` | IBAN, bank details, SSN | Legal partners |
| `collecting_society` | Email, phone, address, financial | SACEM/SABAM |
| `dsp_partner` | All PII + contract values | DSP delivery |
| `public_audit` | Maximum redaction | Public disclosure |

**Bundle Structure:**
```
lcx_{export_id}.zip/
├── manifest.json           # Source of truth
├── index.html              # Offline verification tool
├── human/summary.html      # Human-readable summary
├── machine/entities.jsonl  # Machine-readable data
├── machine/events.jsonl    # Audit trail
├── proofs/digests.json     # SHA-256 per file
├── proofs/merkle_root.txt  # Root hash
└── proofs/audit_chain.jsonl # Immutable audit chain
```

**Security Invariants:**
1. **Tenant Isolation**: Exports only include data from requesting tenant
2. **RBAC Enforcement**: Only LABEL_ADMIN+ can create exports
3. **Determinism**: Same inputs produce same Merkle root (sorted file paths)
4. **Tamper Detection**: Any modification invalidates verification
5. **Offline Verification**: index.html allows browser-based integrity check

### Frontend: `/app/frontend/src/components/admin/CertifiedExport.js`

**Features:**
- Export type grid selection (7 types with icons)
- Redaction mode dropdown
- Include audit trail checkbox
- Export list with status badges
- Download button (completed exports)
- Verify button with integrity result modal

**Test Results**: 34/34 tests passed (11 unit + 23 API)

### Documentation: `/app/EXPORT_CERTIFIED_SPEC.md`

---

## ✅ TICKET 1 — Design System & UI Kit (COMPLETE - Feb 12, 2026)

**Objective**: Créer un langage visuel stable, dev-ready, Apple-level, servant de base à toute l'app.

### Tokens de Design

**Source de vérité**: `/app/design/tokens.json`

| Token Category | Values |
|----------------|--------|
| **Colors** | Black scale (50-950), Brand (#00D4AA), Status (success/warning/error/info) |
| **Typography** | Font: Inter, Sizes: xs-5xl, Weights: normal-bold |
| **Spacing** | 0-32 (0.25rem - 8rem) |
| **Radius** | none-full (0 - 9999px) |
| **Shadows** | sm-xl, glow, inner |
| **Motion** | Durations: instant-slower, Easings: default/spring |
| **Z-index** | hide(-1) → max(9999) |
| **Layout** | max-width: 1200px, sidebar: 260px, topbar: 64px |

**CSS Variables**: `/app/design/tokens.css` (synchronisé depuis tokens.json)

### UI Kit Components (33 composants)

**Location**: `/app/frontend/src/ui-kit/components/`

| Category | Components |
|----------|------------|
| **Layout** | AppShell, PageHeader, Card, Container |
| **Navigation** | TopBar, SideNav, Breadcrumb |
| **Forms** | Button, TextField, Select, Checkbox, DatePicker, CurrencyField, UploadDropzone |
| **Data Display** | Table, StatusPill, Badge, Avatar, EmptyState, Stat |
| **Feedback** | Toast, ConfirmDialog, Spinner, Progress |
| **Overlay** | Modal, Dropdown, Tooltip |
| **Specialized** | FilterBar, NotificationBell, ActivityFeed, ExportJobCard, RoleEditor, PlanCard |

### Hooks

| Hook | Usage |
|------|-------|
| `useClickOutside` | Détecte clics hors d'un élément |
| `useKeyPress` | Détecte raccourcis clavier |
| `useMediaQuery` | Responsive breakpoints |

### Utils

| Function | Usage |
|----------|-------|
| `cn()` | Merge conditionnel de classes |
| `formatDate()` | "12/02/2026" |
| `formatCurrency()` | "10 000 €" |
| `formatBytes()` | "43.9 KB" |
| `formatRelativeTime()` | "Il y a 5 min" |

### Documentation

- `/app/design/UI_KIT_DOCS.md` — Guide complet d'utilisation

### Design Principles

- **Dark-first**: Mode sombre par défaut
- **Enterprise-grade**: Pro, pas startup flashy
- **Accessible**: WCAG 2.1 AA
- **Zero dependencies**: CSS pur, pas de runtime externe
- **Typé**: JSDoc annotations

---

## Access URLs
- **App**: `${REACT_APP_BACKEND_URL}`
- **API**: `${REACT_APP_BACKEND_URL}/api`
- **LCX Exports**: `${REACT_APP_BACKEND_URL}/admin/exports`



---

## ✅ TICKET 2 — UX Flows & Blueprint (COMPLETE - Feb 12, 2026)

**Objective**: Définir l'architecture UX et refactorer progressivement le frontend avec le Design System.

### A) Documentation UX — COMPLET ✅

**UX Flows**: `/app/UX_FLOWS.md`
- 12 flows définis (F01-F12)
- State machines avec transitions
- Entry points et screen sequences
- Edge cases et recovery paths
- Copywriting français Apple-level

**Interface Blueprint**: `/app/BLUEPRINT_INTERFACE.md`
- Architecture globale (ASCII diagrams)
- Layer stack Z-index
- Navigation architecture
- Route protection layers
- Component hierarchy

### B) Pages Refactorées — COMPLET ✅

**Toutes les pages créées et actives**:
| Page | Location | Status |
|------|----------|--------|
| Login | `/app/frontend/src/pages/auth/LoginPage.jsx` | ✅ Créé |
| Register | `/app/frontend/src/pages/auth/RegisterPage.jsx` | ✅ Créé |
| ForgotPassword | `/app/frontend/src/pages/auth/ForgotPasswordPage.jsx` | ✅ Créé |
| ResetPassword | `/app/frontend/src/pages/auth/ResetPasswordPage.jsx` | ✅ Créé |
| Pricing | `/app/frontend/src/pages/billing/PricingPage.jsx` | ✅ ACTIF |
| CreateWorkspace | `/app/frontend/src/pages/billing/CreateWorkspacePage.jsx` | ✅ ACTIF |
| Dashboard | `/app/frontend/src/pages/dashboard/DashboardHome.jsx` | ✅ Créé |
| Artists | `/app/frontend/src/pages/artists/ArtistsPage.jsx` | ✅ Créé |
| Projects | `/app/frontend/src/pages/projects/ProjectsPage.jsx` | ✅ Créé |
| **Finance** | `/app/frontend/src/pages/finance/FinanceCockpit.jsx` | ✅ ACTIF |
| **Legal** | `/app/frontend/src/pages/legal/LegalCockpit.jsx` | ✅ ACTIF |
| **Admin LCX** | `/app/frontend/src/pages/admin/AdminLCXExports.jsx` | ✅ ACTIF |
| **Communication** | `/app/frontend/src/pages/communication/CommFeed.jsx` | ✅ ACTIF |

### C) Routes Actives dans App.js

```
/pricing          → PricingPage (refactored)
/create-workspace → CreateWorkspacePage (refactored)
/finance          → FinanceCockpit (NEW)
/legal            → LegalCockpit (NEW)
/admin/exports    → AdminLCXExports (NEW)
/communication    → CommFeed (NEW)
```

### D) Tests TICKET 2 — COMPLET ✅

**Test Reports**:
- `/app/test_reports/iteration_16.json` — Phase 1: 100% PASS
- `/app/test_reports/iteration_17.json` — Phase 2: 100% PASS

**Tests validés**:
- ✅ Login/Logout flows
- ✅ Pricing page avec nouveau design
- ✅ Finance Cockpit
- ✅ Legal Cockpit
- ✅ Admin LCX Exports
- ✅ Communication Feed
- ✅ Sidebar navigation
- ✅ Artists & Projects pages
- ✅ Zéro régression fonctionnelle
- ✅ RBAC intact

### Checklist Finale

Voir `/app/TICKET2_CHECKLIST.md` pour le détail complet.

---

## ✅ TICKET 3 — Docs Ops + Training + Handbook (COMPLETE - Feb 12, 2026)

**Objectif**: Créer une documentation opérationnelle enterprise-grade permettant à LabelOS d'être exploitable sans l'équipe de développement originale.

### Documents Créés/Enrichis

| Document | Lignes | Contenu |
|----------|--------|---------|
| `/app/ADMIN_PLAYBOOK.md` | ~500 | Guide admin complet avec RBAC détaillé, LCX, subscription states |
| `/app/HANDBOOK.md` | ~520 | Handbook produit avec gouvernance, doctrine, sécurité |
| `/app/TRAINING_MANUAL.md` | ~650 | Formation utilisateur avec 9 modules et cas pratiques |
| `/app/RUNBOOKS/INCIDENT_RESPONSE.md` | ~400 | Procédures incidents + diagnostic LabelOS |
| `/app/RUNBOOKS/RECOVERY.md` | ~390 | Procédures de récupération et DR |
| `/app/RUNBOOKS/ONBOARDING.md` | ~390 | Intégration utilisateurs et migration |
| `/app/RUNBOOKS/DEVELOPER.md` | ~450 | **NOUVEAU** - Onboarding technique développeurs |

### Contenu Enterprise-Grade

**ADMIN_PLAYBOOK.md** enrichi avec :
- Système RBAC complet (9 rôles, 3 niveaux de permissions)
- 7 types d'export LCX avec modes de redaction
- 6 états de workspace avec transitions valides
- Procédures API documentées

**HANDBOOK.md** enrichi avec :
- Partie Gouvernance & Doctrine (5 principes)
- Sécurité multi-tenant avec diagrammes
- Audit log immuable (conformité SOX)
- Glossaire étendu (17 termes)

**TRAINING_MANUAL.md** enrichi avec :
- Module 8: Fonctionnalités avancées (IA, cockpits)
- Module 9: Cas pratiques métier (3 scénarios)
- Quiz étendu (8 questions)
- Parcours de certification

**RUNBOOKS** enrichis avec :
- Procédures spécifiques LabelOS (workspace suspendu, LCX bloqué)
- Procédure fuite cross-tenant (CRITIQUE)
- Requêtes MongoDB de diagnostic
- Templates de communication

### Caractéristiques

✅ **Enterprise-grade**: Niveau de détail adapté aux audits
✅ **Lisible par non-dev**: Langage accessible avec exemples concrets
✅ **Techniquement exact**: Basé sur l'architecture réelle
✅ **Procédures réelles**: Commandes et APIs testables
✅ **Utilisable en audit**: Conformité SOX, RGPD, SACEM/SABAM

---

## Next Priority: P1 — Auth Pages Activation

Activation des pages d'authentification refactorisées :
1. Wiring `LoginPage.jsx` et `RegisterPage.jsx` dans `App.js`
2. Tests d'intégration
3. Validation UX
