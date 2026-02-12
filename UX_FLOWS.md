# LabelOS — UX Flows Technical Specification

```
Document: UX_FLOWS.md
Version: 1.0.0
Date: 2026-02-12
Status: NORMATIVE
Classification: Internal Architecture
```

---

## Document Purpose

This document defines the complete user journey protocols for LabelOS.
Each flow is specified as a state machine with explicit transitions, edge cases, and recovery paths.

**Audience**: Engineers, Product Architects, QA
**Scope**: All user-facing interactions

---

## Flow Index

| ID | Flow | Priority | Status |
|----|------|----------|--------|
| F01 | Authentication Flow | P0 | Implemented |
| F02 | Workspace Creation Flow | P0 | Implemented |
| F03 | Workspace Join Flow | P0 | Implemented |
| F04 | Project Lifecycle Flow | P1 | Implemented |
| F05 | Financial Tracking Flow | P1 | Implemented |
| F06 | Legal / Rights Flow | P1 | Partial |
| F07 | Export & Delivery Flow | P0 | Implemented (LCX) |
| F08 | Admin / Role Management Flow | P1 | Implemented |
| F09 | Error Recovery Flow | P2 | Partial |
| F10 | Offline / Network Failure Flow | P2 | Planned |
| F11 | Onboarding Flow | P1 | Implemented |
| F12 | Billing Flow | P0 | Implemented |

---

## F01 — Authentication Flow

### Goal
Authenticate user identity and establish session context.

### State Machine

```
┌─────────────┐
│  ANONYMOUS  │
└──────┬──────┘
       │
       ▼
┌─────────────┐    ┌─────────────┐
│   LOGIN     │───▶│  REGISTER   │
└──────┬──────┘    └──────┬──────┘
       │                  │
       ▼                  ▼
┌─────────────┐    ┌─────────────┐
│  VALIDATE   │    │  VALIDATE   │
└──────┬──────┘    └──────┬──────┘
       │                  │
       ├──────────────────┤
       ▼
┌─────────────┐
│ AUTHENTICATED│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ROUTE_DECISION│
└─────────────┘
```

### Entry Points

| Route | Trigger | Context |
|-------|---------|---------|
| `/login` | Direct navigation, session expired, protected route redirect | None |
| `/register` | Direct navigation, marketing CTA | Optional: invite_code |
| `/join/:code` | Invitation link | invite_code in URL |

### Screen Sequence — Login

```
1. /login
   ├── Components: TextField(email), TextField(password), Button(submit)
   ├── Actions: [submit, forgot_password, switch_to_register]
   │
   ├─▶ [submit]
   │   ├── POST /api/auth/login
   │   ├── Success → Store token → Route decision
   │   └── Failure → Display error → Stay
   │
   ├─▶ [forgot_password]
   │   └── Navigate → /forgot-password
   │
   └─▶ [switch_to_register]
       └── Navigate → /register
```

### Screen Sequence — Register

```
1. /register
   ├── Components: TextField(email), TextField(password), TextField(full_name), Button(submit)
   ├── Validation: email format, password strength (8+ chars)
   │
   ├─▶ [submit]
   │   ├── POST /api/auth/register
   │   ├── Success → Store token → /pricing
   │   └── Failure → Display error → Stay
   │
   └─▶ [has_invite_code]
       └── Pre-fill invite_code → POST includes workspace_id
```

### Route Decision Logic

```python
def route_after_auth(user):
    memberships = get_user_memberships(user.id)
    
    if len(memberships) == 0:
        if user.has_pending_payment:
            return "/pricing"
        return "/create-workspace"
    
    if len(memberships) == 1:
        workspace = memberships[0].workspace
        if workspace.subscription_state == "ACTIVE":
            return "/"  # Dashboard
        if workspace.subscription_state == "TRIAL":
            return "/"  # Dashboard with trial banner
        if workspace.subscription_state in ["SUSPENDED", "PAST_DUE"]:
            return "/billing"  # Force billing resolution
        return "/pending"  # DEMO or pending state
    
    if len(memberships) > 1:
        return "/workspaces"  # Workspace selector
```

### Edge Cases

| Case | Condition | Behavior |
|------|-----------|----------|
| EC01 | Expired token | Redirect to /login with `?expired=true` |
| EC02 | Account locked | Display lockout message, suggest contact |
| EC03 | Invalid credentials (3x) | Add CAPTCHA, increase delay |
| EC04 | Email not verified | Show verification reminder banner |
| EC05 | Password reset required | Force redirect to /reset-password |
| EC06 | Concurrent session | Allow or invalidate based on plan |

### Recovery Paths

```
[Session Expired]
  └── Auto-redirect to /login
      └── After re-auth, restore previous route

[Network Error during login]
  └── Show retry button
      └── Cache credentials locally (encrypted)
      └── Retry on network restore

[Account Locked]
  └── Display unlock instructions
      └── Link to support contact
```

### Components Used

- `TextField` — Email, password inputs
- `Button` — Submit, secondary actions
- `Toast` — Error/success feedback
- `Spinner` — Loading state

---

## F02 — Workspace Creation Flow

### Goal
Create a new workspace with billing subscription established.

### Prerequisites
- Authenticated user
- No existing workspace OR explicit "create new" action

### State Machine

```
┌─────────────┐
│ AUTHENTICATED│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  /pricing   │ ◀── Plan selection
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   STRIPE    │ ◀── Payment processing
│  CHECKOUT   │
└──────┬──────┘
       │
       ├── Success ─────────────────┐
       │                            │
       ▼                            ▼
┌─────────────┐            ┌─────────────┐
│  /payment   │            │   WEBHOOK   │
│  /success   │            │  RECEIVED   │
└──────┬──────┘            └──────┬──────┘
       │                          │
       ▼                          ▼
┌─────────────┐            ┌─────────────┐
│  /create-   │            │  WORKSPACE  │
│  workspace  │───────────▶│  CREATED    │
└─────────────┘            └──────┬──────┘
                                  │
                                  ▼
                           ┌─────────────┐
                           │  DASHBOARD  │
                           └─────────────┘
```

### Screen Sequence

```
1. /pricing
   ├── Components: PlanCard[], Button(select)
   ├── Data: plans from /api/billing/plans
   │
   ├─▶ [select_plan]
   │   ├── POST /api/billing/create-checkout
   │   ├── Response: { checkout_url }
   │   └── Redirect → Stripe Checkout
   │
   └─▶ [internal_mode]
       └── Skip payment → /create-workspace

2. Stripe Checkout (external)
   ├── Handle payment
   └── Redirect → /payment/success?session_id=xxx

3. /payment/success
   ├── Components: Spinner, StatusPill
   ├── Poll: /api/billing/session/{session_id}/status
   │
   ├─▶ [status: completed]
   │   └── Navigate → /create-workspace
   │
   └─▶ [status: pending]
       └── Continue polling (max 30s)

4. /create-workspace
   ├── Components: TextField(label_name), Button(create)
   ├── Validation: name length (3-100), uniqueness
   │
   └─▶ [submit]
       ├── POST /api/workspaces
       ├── Body: { name, subscription_id }
       ├── Success → Navigate → /
       └── Failure → Display error
```

### Workspace Modes

| Mode | Billing Required | Features |
|------|------------------|----------|
| `INTERNAL` | No | Full access, no limits |
| `DEMO` | No | Read-only, sample data |
| `TRIAL` | No (14 days) | Full access, time-limited |
| `COMMERCIAL` | Yes | Plan-based limits |

### Edge Cases

| Case | Condition | Behavior |
|------|-----------|----------|
| EC01 | Payment failed | Stay on Stripe, show error |
| EC02 | Webhook delayed | Poll /api/billing/session until confirmed |
| EC03 | Duplicate workspace name | Suggest alternative, allow override |
| EC04 | User abandons checkout | Send reminder email after 24h |
| EC05 | Network error during creation | Retry with idempotency key |

### Recovery Paths

```
[Payment abandoned]
  └── User returns to /pricing
      └── Previous session invalidated
      └── Start new checkout

[Webhook timeout]
  └── Manual reconciliation via /api/billing/reconcile
      └── Admin can force-activate workspace

[Creation error]
  └── Payment already captured
      └── Show support contact
      └── Mark for manual resolution
```

---

## F03 — Workspace Join Flow

### Goal
Join an existing workspace via invitation.

### Entry Points

| Route | Source | Data |
|-------|--------|------|
| `/join/:code` | Email link | invite_code |
| `/join?code=xxx` | QR code, shared link | invite_code |

### State Machine

```
┌─────────────┐
│  /join/:code│
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  VALIDATE   │
│   INVITE    │
└──────┬──────┘
       │
       ├── Valid, user exists ────────┐
       │                              │
       ├── Valid, new user ───────────┼──▶ /register?invite=xxx
       │                              │
       └── Invalid ───────────────────┼──▶ /join/error
                                      │
                                      ▼
                               ┌─────────────┐
                               │  CONFIRM    │
                               │   JOIN      │
                               └──────┬──────┘
                                      │
                                      ▼
                               ┌─────────────┐
                               │  DASHBOARD  │
                               └─────────────┘
```

### Screen Sequence

```
1. /join/:code
   ├── GET /api/invitations/:code/validate
   │
   ├─▶ [valid, user_authenticated]
   │   └── Show workspace info → Confirm button
   │
   ├─▶ [valid, user_not_authenticated]
   │   └── Show workspace info → Login/Register buttons
   │
   └─▶ [invalid]
       └── Show error (expired, used, not found)

2. Confirmation
   ├── POST /api/invitations/:code/accept
   │
   ├─▶ [success]
   │   ├── Create membership with default role
   │   └── Navigate → /
   │
   └─▶ [failure]
       └── Display error (already member, workspace full)
```

### Role Assignment on Join

```python
def assign_join_role(invitation):
    if invitation.role:
        return invitation.role  # Explicit role in invitation
    
    if invitation.type == "ADMIN_INVITE":
        return "LABEL_ADMIN"
    
    if invitation.type == "ARTIST_INVITE":
        return "ARTIST"
    
    return "VIEWER"  # Default minimal access
```

### Edge Cases

| Case | Condition | Behavior |
|------|-----------|----------|
| EC01 | Expired invitation | Show expiry message, suggest contact admin |
| EC02 | Already member | Show "already member" → redirect to dashboard |
| EC03 | Workspace at capacity | Show upgrade prompt → notify admin |
| EC04 | Role no longer exists | Assign default VIEWER role |

---

## F04 — Project Lifecycle Flow

### Goal
Manage a project (release/album/campaign) through its complete lifecycle.

### Lifecycle States

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│  DRAFT  │────▶│ ACTIVE  │────▶│ REVIEW  │────▶│APPROVED │
└─────────┘     └─────────┘     └─────────┘     └────┬────┘
     │               │               │               │
     │               │               │               ▼
     │               │               │          ┌─────────┐
     │               │               └─────────▶│REJECTED │
     │               │                          └─────────┘
     │               │
     ▼               ▼
┌─────────┐     ┌─────────┐
│CANCELLED│     │  HOLD   │
└─────────┘     └─────────┘
```

### State Transitions

| From | To | Trigger | Permissions |
|------|----|---------|-------------|
| DRAFT | ACTIVE | Start project | A&R, ADMIN |
| DRAFT | CANCELLED | Cancel | A&R, ADMIN |
| ACTIVE | REVIEW | Submit for approval | A&R |
| ACTIVE | HOLD | Pause | ADMIN |
| ACTIVE | CANCELLED | Cancel | ADMIN |
| REVIEW | APPROVED | Approve | LEGAL, ADMIN |
| REVIEW | REJECTED | Reject with reason | LEGAL, ADMIN |
| REJECTED | ACTIVE | Revise and resubmit | A&R |
| APPROVED | (terminal) | - | - |

### Screen Sequence — Create Project

```
1. /projects/new
   ├── Components: TextField(name), Select(type), DatePicker(target_date)
   ├── Types: ALBUM, SINGLE, EP, COMPILATION, CAMPAIGN
   │
   └─▶ [submit]
       ├── POST /api/projects
       ├── Success → Navigate → /projects/:id
       └── Event: PROJECT_CREATED

2. /projects/:id
   ├── Tabs: Overview, Tasks, Documents, Finance, Timeline
   │
   ├── Overview
   │   ├── StatusPill(status), Progress(completion)
   │   ├── Key dates, assigned team
   │   └── Quick actions based on state
   │
   ├── Tasks
   │   ├── Table(tasks), FilterBar
   │   └── Kanban view option
   │
   ├── Documents
   │   ├── UploadDropzone, Table(documents)
   │   └── Version history per document
   │
   ├── Finance
   │   ├── Budget summary, expense list
   │   └── Link to Finance cockpit
   │
   └── Timeline
       ├── ActivityFeed(project_events)
       └── Milestone markers
```

### Approval Workflow

```
Project in REVIEW state:

1. /projects/:id/review
   ├── Components: checklist of requirements
   │
   ├── Requirements:
   │   ├── All metadata complete
   │   ├── Audio files uploaded
   │   ├── Artwork approved
   │   ├── Contracts signed
   │   └── Budget approved
   │
   ├─▶ [all_requirements_met]
   │   └── Enable "Approve" button
   │
   └─▶ [missing_requirements]
       └── Show blockers, disable approve
```

### Edge Cases

| Case | Condition | Behavior |
|------|-----------|----------|
| EC01 | Delete project with expenses | Soft delete, archive expenses |
| EC02 | Change target date after approval | Require re-approval |
| EC03 | Concurrent edits | Optimistic locking, merge or conflict |
| EC04 | Large file upload interrupted | Resume upload, chunk-based |

---

## F05 — Financial Tracking Flow

### Goal
Track budgets, expenses, revenues, and financial health per project/workspace.

### Financial Hierarchy

```
Workspace (Label)
├── Budget (Annual/Quarterly)
│   ├── Project Budget
│   │   ├── Expense
│   │   └── Revenue
│   └── Department Budget
│       ├── Expense
│       └── Revenue
└── Account (Chart of Accounts)
```

### Screen Sequence — Budget Management

```
1. /finance
   ├── Tabs: Overview, Budgets, Expenses, Revenues, Reports
   │
   ├── Overview (Dashboard)
   │   ├── Stat(total_budget), Stat(spent), Stat(remaining)
   │   ├── Progress(budget_utilization)
   │   └── Chart(monthly_trend)
   │
   ├── Budgets
   │   ├── Table(budgets), FilterBar(period, department)
   │   │
   │   └─▶ [create_budget]
   │       ├── Modal: TextField(name), CurrencyField(amount), Select(period)
   │       └── POST /api/finance/budgets
   │
   ├── Expenses
   │   ├── Table(expenses), FilterBar(category, status, date_range)
   │   │
   │   └─▶ [create_expense]
   │       ├── Modal: CurrencyField(amount), Select(category), TextField(description)
   │       ├── UploadDropzone(receipt)
   │       └── POST /api/finance/expenses
   │
   └── Reports
       ├── Select(report_type), DatePicker(range)
       └── Export: PDF, CSV, LCX
```

### Expense Approval Flow

```
┌─────────┐     ┌─────────┐     ┌─────────┐
│ PENDING │────▶│APPROVED │────▶│  PAID   │
└────┬────┘     └─────────┘     └─────────┘
     │
     ▼
┌─────────┐
│REJECTED │
└─────────┘

Approval thresholds:
- < €500: Auto-approve (configurable)
- €500 - €5000: Manager approval
- > €5000: Finance + Admin approval
```

### Edge Cases

| Case | Condition | Behavior |
|------|-----------|----------|
| EC01 | Budget exceeded | Warning banner, require override |
| EC02 | Currency mismatch | Auto-convert at daily rate |
| EC03 | Fiscal period closed | Prevent new entries, allow adjustments |
| EC04 | Duplicate expense | Detect and warn |

---

## F06 — Legal / Rights Flow

### Goal
Manage contracts, rights, splits, and compliance documentation.

### Contract Lifecycle

```
┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
│  DRAFT  │────▶│ REVIEW  │────▶│ SIGNING │────▶│ ACTIVE  │
└─────────┘     └─────────┘     └─────────┘     └────┬────┘
                                                     │
                    ┌────────────────────────────────┤
                    │                                │
                    ▼                                ▼
               ┌─────────┐                    ┌─────────┐
               │ EXPIRED │                    │TERMINATED│
               └─────────┘                    └─────────┘
```

### Screen Sequence — Contract Management

```
1. /legal/contracts
   ├── Table(contracts), FilterBar(status, type, artist)
   │
   └─▶ [create_contract]
       └── /legal/contracts/new

2. /legal/contracts/new
   ├── Wizard steps:
   │   ├── Step 1: Type selection (recording, publishing, distribution, sync)
   │   ├── Step 2: Parties (artists, rights holders)
   │   ├── Step 3: Terms (duration, territory, splits)
   │   ├── Step 4: Financial terms (advances, royalty rates)
   │   └── Step 5: Review & Generate
   │
   └─▶ [generate]
       ├── POST /api/legal/contracts
       └── Generate PDF → Ready for signing

3. /legal/contracts/:id
   ├── Document viewer (PDF)
   ├── Signature status per party
   ├── Amendment history
   └── Related works/projects
```

### Splits Management

```
/legal/splits/:work_id

Components:
├── Work identification (ISRC, ISWC)
├── Rights holder table
│   ├── Party name
│   ├── Role (writer, composer, performer, producer)
│   ├── Share percentage
│   └── PRO affiliation
├── Validation: total = 100%
└── Export for collection societies
```

### Edge Cases

| Case | Condition | Behavior |
|------|-----------|----------|
| EC01 | Splits don't sum to 100% | Block save, show error |
| EC02 | Contract expiring soon | Dashboard alert 90/60/30 days |
| EC03 | Territory conflict | Warn about overlapping rights |
| EC04 | Missing signatures | Reminder workflow |

---

## F07 — Export & Delivery Flow (LCX)

### Goal
Create certified, verifiable data exports for legal, audit, and compliance purposes.

### Export Types

| Type | Content | Use Case |
|------|---------|----------|
| `audit_trail` | Immutable audit logs | Compliance audit |
| `contract_pack` | Contracts + parties | Legal verification |
| `work_registration` | Works + metadata | SACEM/SABAM |
| `finance_pack` | Financial records | Tax audit |
| `full_tenant` | Complete workspace | Migration/Backup |

### State Machine

```
┌─────────┐     ┌─────────┐     ┌─────────┐
│ PENDING │────▶│PROCESSING│───▶│COMPLETED│
└─────────┘     └─────────┘     └────┬────┘
                    │                │
                    ▼                ▼
               ┌─────────┐     ┌─────────┐
               │ FAILED  │     │ EXPIRED │
               └─────────┘     └─────────┘
```

### Screen Sequence

```
1. /admin/exports
   ├── Components: ExportJobCard[], Button(create)
   │
   └─▶ [create_export]
       ├── Modal:
       │   ├── Select(export_type)
       │   ├── Select(redaction_mode)
       │   ├── Checkbox(include_audit_trail)
       │   └── Button(generate)
       │
       └── POST /api/exports

2. Export Processing (async)
   ├── Background job creates ZIP
   ├── Merkle root calculated
   └── Status updates via polling

3. /admin/exports/:id
   ├── StatusPill(status)
   ├── Download button (when completed)
   ├── Verify button → integrity check
   └── Manifest preview
```

### Bundle Structure

```
lcx_{export_id}.zip/
├── manifest.json           # Source of truth
├── index.html              # Offline verification
├── human/
│   └── summary.html        # Human-readable
├── machine/
│   ├── entities.jsonl      # Structured data
│   └── events.jsonl        # Audit trail
└── proofs/
    ├── digests.json        # SHA-256 per file
    ├── merkle_root.txt     # Root hash
    └── audit_chain.jsonl   # Hash chain
```

### Verification Protocol

```
1. Open index.html in browser
2. System recalculates all file hashes
3. Rebuilds Merkle tree
4. Compares with stored merkle_root.txt
5. Display: VALID or COMPROMISED
```

---

## F08 — Admin / Role Management Flow

### Goal
Manage workspace members, roles, and permissions.

### RBAC Hierarchy

```
SUPER_ADMIN (system-level)
└── LABEL_ADMIN (workspace owner)
    ├── A_AND_R (artist management)
    ├── LEGAL (contracts, compliance)
    ├── FINANCE (budgets, expenses)
    ├── MARKETING (campaigns, assets)
    └── VIEWER (read-only)

ARTIST (external, limited)
PARTNER_VIEW (external, minimal)
```

### Screen Sequence

```
1. /admin/members
   ├── Table(members), FilterBar(role, status)
   ├── Columns: Avatar, Name, Email, Role, Status, Actions
   │
   ├─▶ [invite_member]
   │   ├── Modal: TextField(email), Select(role)
   │   └── POST /api/admin/invitations
   │
   ├─▶ [change_role]
   │   ├── RoleEditor component
   │   └── PUT /api/admin/memberships/:id/role
   │
   └─▶ [remove_member]
       ├── ConfirmDialog
       └── DELETE /api/admin/memberships/:id

2. /admin/roles (custom roles)
   ├── Table(roles)
   │
   └─▶ [create_role]
       ├── TextField(name)
       ├── Permission matrix (checkboxes)
       └── POST /api/admin/roles
```

### Permission Matrix

```
Module × Action matrix:

             | view | create | edit | delete | approve | export |
-------------|------|--------|------|--------|---------|--------|
projects     |  ✓   |   ✓    |  ✓   |   ✓    |    ✓    |   ✓    |
artists      |  ✓   |   ✓    |  ✓   |   -    |    -    |   ✓    |
contracts    |  ✓   |   ✓    |  ✓   |   -    |    ✓    |   ✓    |
finance      |  ✓   |   ✓    |  ✓   |   ✓    |    ✓    |   ✓    |
exports      |  ✓   |   ✓    |  -   |   -    |    -    |   -    |
admin        |  ✓   |   ✓    |  ✓   |   ✓    |    -    |   -    |
```

### Edge Cases

| Case | Condition | Behavior |
|------|-----------|----------|
| EC01 | Remove last admin | Block action, require transfer |
| EC02 | Downgrade own role | Require confirmation |
| EC03 | Remove self | Block action |
| EC04 | Invite existing member | Show "already member" error |

---

## F09 — Error Recovery Flow

### Goal
Handle system errors gracefully with clear recovery paths.

### Error Categories

| Category | Code Range | Recovery |
|----------|------------|----------|
| Validation | 400-422 | Fix input, retry |
| Authentication | 401 | Re-login |
| Authorization | 403 | Contact admin |
| Not Found | 404 | Navigate back |
| Server Error | 500+ | Retry or contact support |
| Network | - | Retry when online |

### Error Display Protocol

```
1. Field-level errors
   └── Display below field (TextField error prop)

2. Form-level errors
   └── Toast notification (warning)

3. Page-level errors
   └── EmptyState with retry action

4. System-level errors
   └── Modal with support contact
```

### Recovery Actions

```
[Validation Error]
  └── Highlight fields
      └── Focus first error
      └── Clear on edit

[Auth Error]
  └── Store intended route
      └── Redirect to /login
      └── After auth, restore route

[Server Error]
  └── Show retry button
      └── Log error to telemetry
      └── After 3 failures, show support contact

[Network Error]
  └── Show offline banner
      └── Queue action locally
      └── Retry on reconnect
```

---

## F10 — Offline / Network Failure Flow

### Goal
Maintain usability during network interruptions.

### Offline Capabilities

| Feature | Offline Support | Sync Strategy |
|---------|-----------------|---------------|
| View cached data | Yes | Read from IndexedDB |
| Create draft | Yes | Queue for sync |
| Edit existing | Partial | Optimistic update |
| Delete | No | Requires confirmation |
| Export | No | Requires server |

### State Detection

```javascript
// Network state machine
const networkState = {
  ONLINE: 'online',
  OFFLINE: 'offline',
  RECONNECTING: 'reconnecting',
  SYNCING: 'syncing'
};

// Detection
window.addEventListener('online', () => transition(RECONNECTING));
window.addEventListener('offline', () => transition(OFFLINE));
```

### UI Indicators

```
[OFFLINE]
  └── Persistent banner: "Mode hors ligne - modifications enregistrées localement"
      └── Icon: Cloud with slash

[RECONNECTING]
  └── Banner: "Reconnexion en cours..."
      └── Spinner

[SYNCING]
  └── Banner: "Synchronisation des modifications..."
      └── Progress bar

[SYNC_CONFLICT]
  └── Modal: "Conflit détecté"
      └── Options: Keep local | Keep server | Merge
```

### Queue Management

```
Offline action queue:
├── Store in IndexedDB
├── Timestamp each action
├── Replay in order on reconnect
├── Handle conflicts
└── Clear after successful sync
```

---

## F11 — Onboarding Flow

### Goal
Guide new users through initial setup and feature discovery.

### Onboarding Steps

```
┌─────────────┐
│   WELCOME   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   PROFILE   │ ◀── Name, avatar
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  WORKSPACE  │ ◀── Label info, logo
│    SETUP    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ FIRST_ARTIST│ ◀── Optional guided creation
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   INVITE    │ ◀── Optional team invite
│    TEAM     │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  COMPLETE   │
└─────────────┘
```

### Progress Tracking

```
/api/onboarding/status returns:
{
  "completed_steps": ["welcome", "profile"],
  "current_step": "workspace_setup",
  "total_steps": 5,
  "progress_percent": 40,
  "can_skip": true
}
```

### Skip Logic

```
Users can skip onboarding:
- After minimum required steps (profile)
- Show "Complete later" option
- Track incomplete for reminder
```

---

## F12 — Billing Flow

### Goal
Manage subscription, payments, and plan changes.

### Billing States

```
FREE/TRIAL
    │
    ▼
ACTIVE ◀──────────────┐
    │                 │
    ├── missed ───▶ PAST_DUE ──┐
    │                          │
    └── cancel ───▶ CANCELLED  │
                       ▲       │
                       └───────┘
                     (grace period)
```

### Screen Sequence

```
1. /billing
   ├── Current plan card
   ├── Usage stats (artists, projects, storage)
   ├── Invoice history
   └── Actions: Upgrade, Manage, Cancel

2. /billing/upgrade
   ├── PlanCard[] for available plans
   └── Stripe checkout for upgrade

3. /billing/portal
   └── Redirect to Stripe Customer Portal
       └── Update payment method
       └── View invoices
       └── Cancel subscription
```

### Webhook Handling

```
Stripe webhooks → /api/billing/webhook

Events handled:
├── checkout.session.completed → Activate subscription
├── invoice.paid → Update payment status
├── invoice.payment_failed → Mark PAST_DUE
├── customer.subscription.deleted → Mark CANCELLED
└── customer.subscription.updated → Sync plan changes
```

---

## Appendix: Component Usage by Flow

| Flow | Key Components |
|------|----------------|
| F01 Authentication | TextField, Button, Toast |
| F02 Workspace Creation | PlanCard, Spinner, TextField |
| F03 Workspace Join | Card, Button, StatusPill |
| F04 Project Lifecycle | Table, StatusPill, Progress, Tabs |
| F05 Financial | CurrencyField, Table, Stat, Chart |
| F06 Legal | Table, Modal, UploadDropzone |
| F07 Export (LCX) | ExportJobCard, StatusPill, Modal |
| F08 Admin | Table, RoleEditor, ConfirmDialog |
| F09 Error Recovery | EmptyState, Toast, Modal |
| F10 Offline | Banner, Progress |
| F11 Onboarding | Progress, Card, TextField |
| F12 Billing | PlanCard, Table, Button |

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2026-02-12 | LabelOS Architecture | Initial specification |

---

**END OF DOCUMENT**
