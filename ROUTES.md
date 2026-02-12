# LabelOS - Route Map

## Public Routes (No Auth Required)

| Route | Component | Description |
|-------|-----------|-------------|
| `/welcome` | WelcomeHubPage | **P0 Entry Hub** - Join/Create/Demo |
| `/join` | JoinPage | Join workspace by code |
| `/demo` | EntryScreen | Demo workspace |
| `/login` | LoginPage | User login |
| `/register` | RegisterPage | User registration |
| `/forgot-password` | ForgotPasswordPage | Password reset request |
| `/reset-password` | ResetPasswordPage | Password reset |
| `/invite/accept` | InviteAcceptPage | Accept workspace invite |
| `/activate` | ActivateAccountPage | Activate invited account |
| `/terms` | TermsPage | Terms of service |
| `/privacy` | PrivacyPage | Privacy policy |
| `/cookies` | CookiesPage | Cookie policy |

## Entry Routes (Auth Required, No Sidebar)

| Route | Component | Description |
|-------|-----------|-------------|
| `/requests` | MyRequestsPage | User's pending/approved join requests |
| `/create-workspace` | EntryScreen | Create new workspace |
| `/onboarding` | OnboardingWizard | New workspace setup wizard |

## Main App Routes (Auth + Sidebar)

### Dashboard & Cockpits
| Route | Component | Access |
|-------|-----------|--------|
| `/` | CockpitRouter | Role-based dashboard |
| `/activity` | ActivityPage | Activity feed |

### Core Modules
| Route | Component | Access |
|-------|-----------|--------|
| `/artists` | ListPage | All roles |
| `/artists/new` | CreateEditPage | Admin/Manager |
| `/artists/:id` | DetailPage | All roles |
| `/artists/:id/edit` | CreateEditPage | Admin/Manager |
| `/projects` | ListPage | All roles |
| `/projects/new` | CreateEditPage | Admin/Manager |
| `/projects/:id` | DetailPage | All roles |
| `/projects/:id/edit` | CreateEditPage | Admin/Manager |
| `/partners` | ListPage | All roles |
| `/partners/new` | CreateEditPage | Admin |
| `/partners/:id` | DetailPage | All roles |
| `/documents` | ListPage | All roles |
| `/documents/new` | CreateEditPage | Admin/Manager |

### Specialized Modules
| Route | Component | Access |
|-------|-----------|--------|
| `/legal-vault` | LegalVaultPage | RBAC filtered |
| `/dsp-ops` | DSPOpsPage | Admin/Manager/Creative |
| `/pms` | PMSDashboardPage | All roles |
| `/pms/planning` | **PlanningPage** | All roles |
| `/finance/budgets` | **FinanceBudgetsPage** | Finance/Admin |
| `/team-matrix` | TeamMatrixPage | Admin |

### User & Settings
| Route | Component | Access |
|-------|-----------|--------|
| `/profile` | ProfilePage | All roles |
| `/settings` | SettingsPageEnhanced | All roles |
| `/search` | SearchPage | All roles |

### Billing (Commercial Mode)
| Route | Component | Access |
|-------|-----------|--------|
| `/billing` | BillingPage | Admin |
| `/billing/success` | BillingSuccessPage | Admin |

### Admin Routes
| Route | Component | Access |
|-------|-----------|--------|
| `/admin` | AdminDashboard | Super Admin |
| `/admin/tenants` | AdminTenantsList | Super Admin |
| `/admin/users` | AdminUsersList | Super Admin |
| `/admin/members` | WorkspaceMembersPage | Admin |
| `/admin/enterprise` | EnterpriseAdminPanel | Admin |
| `/admin/requests` | PendingRequestInbox | Admin |
| `/admin/approvals` | **AdminApprovalsPage** | LABEL_ADMIN/SYSTEM_ADMIN |

---

## 404 Fixes Applied (P0-1)

| Original Route | Issue | Fix Applied |
|----------------|-------|-------------|
| `/artist/profile` | 404 | → `/profile` |
| `/artist/releases` | 404 | → `/dsp-ops` |
| `/artist/stats` | 404 | Disabled (bientôt) |
| `/messages` | 404 | Disabled (bientôt) |
| `/assets` | 404 | → `/legal-vault` |
| `/assets/upload` | 404 | → `/legal-vault` |
| `/finance/budgets` | 404 | **Created page** |
| `/finance/transactions` | 404 | Disabled (bientôt) |
| `/pms/artists` | 404 | → `/artists` |
| `/pms/calendar` | 404 | **Created `/pms/planning`** |
| `/pms/releases` | 404 | → `/dsp-ops` |
| `/pms/releases/new` | 404 | → `/dsp-ops` |
| `/pms/tasks` | 404 | → `/pms` |
| `/pms/tasks/:id` | 404 | → `/pms` |

---

## Role-Based Redirect Logic

| User Status | Redirect |
|-------------|----------|
| Not authenticated | → `/welcome` |
| Auth + ACTIVE membership | → `/` (Cockpit by role) |
| Auth + PENDING only | → `/requests` |
| Auth + No membership | → `/welcome` |
| Demo mode | → `/demo` + banner |

---

## Cockpit Routes by Role

| Role | Cockpit Component |
|------|-------------------|
| SYSTEM_ADMIN | CommandCockpit |
| LABEL_ADMIN | LabelAdminCockpit |
| OPS_MANAGER | OpsManagerCockpit |
| CREATIVE_USER | CreativeCockpit |
| ARTIST_USER | ArtistCockpit |
| FINANCE_RESTRICT | FinanceCockpit |
| PARTNER_VIEW | PartnerCockpit |

---

## API Endpoints Reference

### Entry System (`/api/entry/*`)
- `GET /api/entry/workspaces/lookup?code=X` - Find workspace
- `POST /api/entry/workspaces/{id}/join-request` - Request to join
- `GET /api/entry/memberships/my-requests` - User's requests
- `GET /api/entry/membership-status` - Redirect logic
- `GET /api/entry/admin/approvals` - Pending approvals
- `POST /api/entry/admin/approvals/{id}/approve` - Approve
- `POST /api/entry/admin/approvals/{id}/reject` - Reject
- `GET /api/entry/admin/pending-count` - Badge count
- `GET /api/entry/notifications` - Notifications
- `POST /api/entry/notifications/mark-read` - Mark read

### Planning (`/api/pms/*`)
- `GET /api/pms/planning` - Get events
- `POST /api/pms/planning` - Create event
- `PATCH /api/pms/planning/{id}` - Update event
- `DELETE /api/pms/planning/{id}` - Delete event
- `GET /api/pms/calendar` - Calendar view

---

*Updated: February 12, 2026*
