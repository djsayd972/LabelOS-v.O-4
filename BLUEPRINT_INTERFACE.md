# LabelOS — Interface Architecture Blueprint

```
Document: BLUEPRINT_INTERFACE.md
Version: 1.0.0
Date: 2026-02-12
Status: NORMATIVE
Classification: System Architecture
```

---

## Document Purpose

This document defines the structural architecture of the LabelOS user interface.
It specifies the hierarchical organization, navigation logic, and component relationships.

**This is not a design document.**
**This is an engineering specification.**

---

## I — Global Architecture

### System Hierarchy

```
┌─────────────────────────────────────────────────────────────────┐
│                        APPLICATION SHELL                         │
├─────────────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                      GLOBAL NAV BAR                       │  │
│  │  [Logo] [Workspace Selector] [Search] [Notifications] [User]│
│  └───────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────────────────────────────────┐  │
│  │             │  │                                         │  │
│  │   SIDEBAR   │  │              MAIN VIEWPORT              │  │
│  │             │  │                                         │  │
│  │  [Cockpit   │  │  ┌─────────────────────────────────┐   │  │
│  │   Selector] │  │  │         PAGE HEADER             │   │  │
│  │             │  │  └─────────────────────────────────┘   │  │
│  │  [Module    │  │  ┌─────────────────────────────────┐   │  │
│  │   Nav]      │  │  │                                 │   │  │
│  │             │  │  │         PAGE CONTENT            │   │  │
│  │  [Quick     │  │  │                                 │   │  │
│  │   Actions]  │  │  │                                 │   │  │
│  │             │  │  └─────────────────────────────────┘   │  │
│  └─────────────┘  └─────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────────────┐  │
│  │                    ASSISTANT LAYER                        │  │
│  │                 [Floating AI Chat]                        │  │
│  └───────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Layer Stack (Z-Index)

```
z-max (9999)  ─┬─ System Modals (errors, confirmations)
              │
z-toast (600) ─┼─ Toast Notifications
              │
z-modal (400) ─┼─ Feature Modals (forms, dialogs)
              │
z-popover(500)─┼─ Dropdown Menus, Tooltips
              │
z-overlay(300)─┼─ Backdrop Overlays
              │
z-sticky (200)─┼─ Sticky Headers, Floating Actions
              │
z-dropdown(100)┼─ Dropdown Panels
              │
z-raised (10) ─┼─ Cards, Elevated Surfaces
              │
z-base (0)    ─┴─ Page Content
```

---

## II — Navigation Architecture

### Primary Navigation Structure

```
ROOT (/)
│
├── PUBLIC ROUTES (no auth)
│   ├── /welcome          Landing page
│   ├── /login            Authentication
│   ├── /register         Account creation
│   ├── /join/:code       Invitation acceptance
│   ├── /pricing          Plan selection
│   └── /demo             Demo mode entry
│
├── PENDING ROUTES (auth, no workspace)
│   ├── /create-workspace Workspace creation
│   ├── /payment/success  Payment confirmation
│   └── /pending          Awaiting approval
│
├── WORKSPACE ROUTES (auth + workspace)
│   │
│   ├── COCKPITS (role-based entry points)
│   │   ├── /                 Dashboard (adaptive)
│   │   ├── /cockpit/ar       A&R Cockpit
│   │   ├── /cockpit/legal    Legal Cockpit
│   │   ├── /cockpit/finance  Finance Cockpit
│   │   ├── /cockpit/marketing Marketing Cockpit
│   │   └── /cockpit/executive Executive Cockpit
│   │
│   ├── ENTITY MODULES
│   │   ├── /artists          Artist management
│   │   │   ├── /artists/:id  Artist detail
│   │   │   └── /artists/new  Create artist
│   │   │
│   │   ├── /projects         Project management
│   │   │   ├── /projects/:id Project detail
│   │   │   └── /projects/new Create project
│   │   │
│   │   ├── /releases         Release management
│   │   │   ├── /releases/:id Release detail
│   │   │   └── /releases/new Create release
│   │   │
│   │   └── /contracts        Contract management
│   │       ├── /contracts/:id Contract detail
│   │       └── /contracts/new Create contract
│   │
│   ├── FUNCTION MODULES
│   │   ├── /finance          Finance module
│   │   │   ├── /finance/budgets
│   │   │   ├── /finance/expenses
│   │   │   └── /finance/reports
│   │   │
│   │   ├── /legal            Legal module
│   │   │   ├── /legal/contracts
│   │   │   ├── /legal/splits
│   │   │   └── /legal/compliance
│   │   │
│   │   └── /marketing        Marketing module
│   │       ├── /marketing/campaigns
│   │       └── /marketing/assets
│   │
│   └── SYSTEM MODULES
│       ├── /admin            Administration
│       │   ├── /admin/members
│       │   ├── /admin/roles
│       │   ├── /admin/exports
│       │   └── /admin/approvals
│       │
│       ├── /billing          Billing management
│       │
│       ├── /settings         User settings
│       │
│       └── /audit            Audit trail viewer
│
└── ERROR ROUTES
    ├── /404              Not found
    └── /error            System error
```

### Navigation State Machine

```
┌─────────────────────────────────────────────────────────────┐
│                    NAVIGATION STATE MACHINE                  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌───────────┐                                              │
│  │ANONYMOUS  │                                              │
│  └─────┬─────┘                                              │
│        │                                                    │
│        ▼                                                    │
│  ┌───────────┐    login     ┌───────────┐                  │
│  │  PUBLIC   │─────────────▶│AUTHENTICATED                 │
│  │  ROUTES   │              │(no workspace)│                │
│  └───────────┘              └─────┬─────┘                  │
│                                   │                         │
│                    ┌──────────────┼──────────────┐         │
│                    │              │              │         │
│                    ▼              ▼              ▼         │
│              ┌──────────┐  ┌──────────┐  ┌──────────┐     │
│              │ CREATE   │  │  SELECT  │  │   JOIN   │     │
│              │WORKSPACE │  │WORKSPACE │  │WORKSPACE │     │
│              └────┬─────┘  └────┬─────┘  └────┬─────┘     │
│                   │             │             │            │
│                   └──────────┬──┴─────────────┘            │
│                              │                              │
│                              ▼                              │
│                    ┌───────────────┐                       │
│                    │  WORKSPACE    │                       │
│                    │   CONTEXT     │                       │
│                    │   ACTIVE      │                       │
│                    └───────┬───────┘                       │
│                            │                                │
│                            ▼                                │
│                    ┌───────────────┐                       │
│                    │   COCKPIT     │                       │
│                    │   ROUTING     │                       │
│                    └───────────────┘                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## III — Cockpit Architecture

### Cockpit Definition

A **Cockpit** is a role-specific workstation interface.
It is NOT a dashboard. It is an operational control center.

```
COCKPIT = {
  role: Role[],                    // Authorized roles
  primary_actions: Action[],       // Main workflow actions
  data_feeds: DataFeed[],         // Real-time data sources
  alert_rules: AlertRule[],       // Condition-based alerts
  quick_nav: QuickNav[],          // Contextual navigation
  default_view: View,             // Initial screen state
}
```

### Cockpit Registry

```
┌─────────────────────────────────────────────────────────────────┐
│                       COCKPIT REGISTRY                           │
├─────────────┬──────────────┬──────────────────────────────────┤
│ Cockpit     │ Roles        │ Primary Focus                     │
├─────────────┼──────────────┼──────────────────────────────────┤
│ Dashboard   │ ALL          │ Adaptive overview by role         │
│ A&R         │ A_AND_R,ADMIN│ Artist + Release management       │
│ Legal       │ LEGAL, ADMIN │ Contracts + Compliance            │
│ Finance     │ FINANCE,ADMIN│ Budgets + Cash flow               │
│ Marketing   │ MARKETING    │ Campaigns + Assets                │
│ Executive   │ ADMIN only   │ KPIs + Strategic overview         │
│ Artist      │ ARTIST       │ Self-service artist portal        │
└─────────────┴──────────────┴──────────────────────────────────┘
```

### Cockpit Internal Structure

```
┌─────────────────────────────────────────────────────────────┐
│                     COCKPIT TEMPLATE                         │
├─────────────────────────────────────────────────────────────┤
│  ┌───────────────────────────────────────────────────────┐  │
│  │                    COCKPIT HEADER                     │  │
│  │  [Role Icon] [Cockpit Name] [Context Selector]        │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                    ALERT ZONE                         │  │
│  │  [Critical alerts requiring immediate action]          │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                             │
│  ┌─────────────────────┐  ┌─────────────────────────────┐  │
│  │                     │  │                             │  │
│  │    PRIMARY FEED     │  │      SECONDARY ZONE        │  │
│  │                     │  │                             │  │
│  │  [Main work queue]  │  │  [Stats / Charts]          │  │
│  │  [Action items]     │  │  [Activity feed]           │  │
│  │  [Priority tasks]   │  │  [Quick links]             │  │
│  │                     │  │                             │  │
│  └─────────────────────┘  └─────────────────────────────┘  │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                   QUICK ACTIONS BAR                   │  │
│  │  [New Project] [New Artist] [Upload] [Report]         │  │
│  └───────────────────────────────────────────────────────┘  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Cockpit Data Contracts

```typescript
// Each cockpit must implement this contract
interface CockpitContract {
  // Identity
  id: string;
  name: string;
  icon: IconComponent;
  
  // Access control
  allowedRoles: Role[];
  
  // Data requirements
  requiredFeeds: {
    endpoint: string;
    refreshInterval: number;
    priority: 'critical' | 'normal' | 'background';
  }[];
  
  // Alert definitions
  alerts: {
    condition: (data: any) => boolean;
    severity: 'critical' | 'warning' | 'info';
    message: string;
    action?: NavigationTarget;
  }[];
  
  // Navigation
  primaryNav: NavItem[];
  quickActions: Action[];
}
```

---

## IV — Component Zones

### Zone Definitions

```
┌─────────────────────────────────────────────────────────────┐
│                      ZONE ARCHITECTURE                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  SYSTEM ZONE (always visible, always accessible)            │
│  ├── Global Navigation                                      │
│  ├── Workspace Selector                                     │
│  ├── User Menu                                              │
│  ├── Notification Center                                    │
│  └── AI Assistant Trigger                                   │
│                                                             │
│  CONTEXT ZONE (workspace-scoped)                            │
│  ├── Sidebar Navigation                                     │
│  ├── Cockpit Selector                                       │
│  ├── Module Navigation                                      │
│  └── Quick Actions                                          │
│                                                             │
│  CONTENT ZONE (route-specific)                              │
│  ├── Page Header                                            │
│  ├── Breadcrumb                                             │
│  ├── Tab Navigation                                         │
│  ├── Filter Bar                                             │
│  ├── Data Table / Grid                                      │
│  ├── Detail Panel                                           │
│  └── Action Footer                                          │
│                                                             │
│  OVERLAY ZONE (temporary, modal)                            │
│  ├── Modal Dialogs                                          │
│  ├── Slide-out Panels                                       │
│  ├── Dropdown Menus                                         │
│  ├── Toast Notifications                                    │
│  └── Confirmation Dialogs                                   │
│                                                             │
│  ASSISTANT ZONE (floating, contextual)                      │
│  ├── AI Chat Panel                                          │
│  ├── Contextual Help                                        │
│  └── Command Palette                                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Zone Visibility Matrix

```
┌────────────────┬───────┬─────────┬─────────┬─────────┬───────┐
│ Zone           │Public │Pending  │Workspace│Modal    │Error  │
├────────────────┼───────┼─────────┼─────────┼─────────┼───────┤
│ System Zone    │ ✗     │ Partial │ ✓       │ ✓       │ ✗     │
│ Context Zone   │ ✗     │ ✗       │ ✓       │ ✓       │ ✗     │
│ Content Zone   │ ✓     │ ✓       │ ✓       │ Dimmed  │ ✓     │
│ Overlay Zone   │ ✓     │ ✓       │ ✓       │ Active  │ ✓     │
│ Assistant Zone │ ✗     │ ✗       │ ✓       │ ✓       │ ✗     │
└────────────────┴───────┴─────────┴─────────┴─────────┴───────┘
```

---

## V — Sidebar Architecture

### Sidebar Structure

```
┌─────────────────────────────────────────┐
│              SIDEBAR (260px)             │
├─────────────────────────────────────────┤
│                                         │
│  ┌─────────────────────────────────┐   │
│  │      WORKSPACE HEADER           │   │
│  │  [Logo] [Label Name] [▼]        │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │      COCKPIT SELECTOR           │   │
│  │  ○ Dashboard                    │   │
│  │  ● A&R Cockpit                  │   │
│  │  ○ Finance Cockpit              │   │
│  │  ○ Legal Cockpit                │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ─────────────────────────────────────  │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │      MODULE NAVIGATION          │   │
│  │                                 │   │
│  │  CRÉATION                       │   │
│  │    ├─ Artistes                  │   │
│  │    ├─ Projets                   │   │
│  │    └─ Releases                  │   │
│  │                                 │   │
│  │  GESTION                        │   │
│  │    ├─ Contrats                  │   │
│  │    ├─ Finance                   │   │
│  │    └─ Documents                 │   │
│  │                                 │   │
│  │  SYSTÈME                        │   │
│  │    ├─ Équipe                    │   │
│  │    ├─ Exports                   │   │
│  │    └─ Paramètres                │   │
│  │                                 │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ─────────────────────────────────────  │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │      USER FOOTER                │   │
│  │  [Avatar] [Name] [Settings]     │   │
│  └─────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

### Sidebar State Machine

```
┌───────────┐     collapse      ┌───────────┐
│  EXPANDED │ ◀───────────────▶ │ COLLAPSED │
│  (260px)  │     expand        │  (72px)   │
└───────────┘                   └───────────┘
      │                               │
      │                               │
      ▼                               ▼
┌───────────┐                   ┌───────────┐
│  HOVER    │                   │   HOVER   │
│  EXPAND   │                   │  PREVIEW  │
└───────────┘                   └───────────┘

Mobile:
┌───────────┐     toggle        ┌───────────┐
│  HIDDEN   │ ◀───────────────▶ │  OVERLAY  │
│           │                   │  (100%)   │
└───────────┘                   └───────────┘
```

### Role-Based Navigation Visibility

```
┌──────────────────┬──────┬───────┬───────┬───────┬──────┬───────┐
│ Nav Item         │ADMIN │ A&R   │FINANCE│ LEGAL │ARTIST│VIEWER │
├──────────────────┼──────┼───────┼───────┼───────┼──────┼───────┤
│ Dashboard        │  ✓   │   ✓   │   ✓   │   ✓   │  ✓   │   ✓   │
│ A&R Cockpit      │  ✓   │   ✓   │   ✗   │   ✗   │  ✗   │   ✗   │
│ Finance Cockpit  │  ✓   │   ✗   │   ✓   │   ✗   │  ✗   │   ✗   │
│ Legal Cockpit    │  ✓   │   ✗   │   ✗   │   ✓   │  ✗   │   ✗   │
│ Executive        │  ✓   │   ✗   │   ✗   │   ✗   │  ✗   │   ✗   │
├──────────────────┼──────┼───────┼───────┼───────┼──────┼───────┤
│ Artistes         │  ✓   │   ✓   │   R   │   R   │  ✓*  │   R   │
│ Projets          │  ✓   │   ✓   │   R   │   R   │  R   │   R   │
│ Releases         │  ✓   │   ✓   │   R   │   R   │  R   │   R   │
│ Contrats         │  ✓   │   R   │   R   │   ✓   │  R   │   R   │
│ Finance          │  ✓   │   R   │   ✓   │   R   │  ✗   │   ✗   │
├──────────────────┼──────┼───────┼───────┼───────┼──────┼───────┤
│ Équipe           │  ✓   │   ✗   │   ✗   │   ✗   │  ✗   │   ✗   │
│ Exports (LCX)    │  ✓   │   ✗   │   ✗   │   ✓   │  ✗   │   ✗   │
│ Billing          │  ✓   │   ✗   │   ✓   │   ✗   │  ✗   │   ✗   │
│ Audit Trail      │  ✓   │   ✗   │   ✗   │   ✓   │  ✗   │   ✗   │
└──────────────────┴──────┴───────┴───────┴───────┴──────┴───────┘

Legend: ✓ = Full access, R = Read-only, ✗ = Hidden, * = Own data only
```

---

## VI — Modal Architecture

### Modal Categories

```
┌─────────────────────────────────────────────────────────────┐
│                     MODAL TAXONOMY                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  CATEGORY 1: Confirmation Modals (blocking)                 │
│  ├── Delete confirmation                                    │
│  ├── Destructive action warning                             │
│  ├── Session timeout warning                                │
│  └── Unsaved changes warning                                │
│                                                             │
│  CATEGORY 2: Form Modals (task completion)                  │
│  ├── Quick create forms                                     │
│  ├── Edit forms                                             │
│  ├── Settings dialogs                                       │
│  └── Upload dialogs                                         │
│                                                             │
│  CATEGORY 3: Information Modals (non-blocking)              │
│  ├── Detail previews                                        │
│  ├── Help content                                           │
│  ├── Success confirmations                                  │
│  └── Error details                                          │
│                                                             │
│  CATEGORY 4: Selection Modals (picker)                      │
│  ├── Entity picker (artist, project)                        │
│  ├── Date range picker                                      │
│  ├── File picker                                            │
│  └── Role picker                                            │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Modal Sizing

```
┌────────────┬──────────────┬───────────────────────────────┐
│ Size       │ Width        │ Use Case                      │
├────────────┼──────────────┼───────────────────────────────┤
│ sm         │ 400px        │ Confirmations, simple forms   │
│ md         │ 520px        │ Standard forms, dialogs       │
│ lg         │ 680px        │ Complex forms, previews       │
│ xl         │ 900px        │ Multi-step wizards            │
│ full       │ 100% - 32px  │ Full document views           │
└────────────┴──────────────┴───────────────────────────────┘
```

### Modal Stacking Rules

```
1. Maximum stack depth: 2 modals
2. Second modal must be smaller than first
3. Confirmation modals can appear over any modal
4. Toast notifications appear above all modals
5. ESC closes topmost modal only
6. Click outside closes non-confirmation modals
```

---

## VII — Notification Architecture

### Notification Types

```
┌─────────────────────────────────────────────────────────────┐
│                  NOTIFICATION SYSTEM                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  TOAST NOTIFICATIONS (transient, 5s default)                │
│  ├── Success: Action completed                              │
│  ├── Error: Action failed                                   │
│  ├── Warning: Attention required                            │
│  └── Info: General information                              │
│                                                             │
│  PERSISTENT NOTIFICATIONS (inbox)                           │
│  ├── System: Platform updates, maintenance                  │
│  ├── Workflow: Approvals, assignments                       │
│  ├── Alert: Deadlines, budget warnings                      │
│  ├── Social: Mentions, comments                             │
│  └── Activity: Team updates                                 │
│                                                             │
│  BANNER NOTIFICATIONS (page-level)                          │
│  ├── Trial expiry warning                                   │
│  ├── Payment past due                                       │
│  ├── Maintenance scheduled                                  │
│  └── Feature announcement                                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Notification Priority Matrix

```
┌────────────┬──────────┬───────────┬──────────┬──────────────┐
│ Type       │ Priority │ Sound     │ Badge    │ Push         │
├────────────┼──────────┼───────────┼──────────┼──────────────┤
│ Critical   │ P0       │ Alert     │ Red      │ Immediate    │
│ Warning    │ P1       │ Subtle    │ Orange   │ Batched      │
│ Action Req │ P2       │ None      │ Blue     │ Batched      │
│ Info       │ P3       │ None      │ None     │ Daily digest │
└────────────┴──────────┴───────────┴──────────┴──────────────┘
```

### Notification Center Layout

```
┌─────────────────────────────────────────┐
│       NOTIFICATION CENTER (320px)        │
├─────────────────────────────────────────┤
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  [All] [Unread] [Actions]       │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  TODAY                          │   │
│  │  ─────────────────────────────  │   │
│  │  ● Contract requires approval   │   │
│  │    Contrat #C-2024-089 ...      │   │
│  │    [View] [Dismiss]             │   │
│  │  ─────────────────────────────  │   │
│  │  ○ Project deadline tomorrow    │   │
│  │    Album "Solar" release ...    │   │
│  │  ─────────────────────────────  │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  YESTERDAY                      │   │
│  │  ─────────────────────────────  │   │
│  │  ○ Budget exceeded warning      │   │
│  │  ○ New team member joined       │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  [Mark all as read] [Settings]  │   │
│  └─────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

---

## VIII — Assistant Architecture

### AI Assistant Modes

```
┌─────────────────────────────────────────────────────────────┐
│                   AI ASSISTANT MODES                         │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  MODE 1: CHAT (conversational)                              │
│  ├── Natural language queries                               │
│  ├── Task guidance                                          │
│  ├── Data lookup                                            │
│  └── Workflow assistance                                    │
│                                                             │
│  MODE 2: CONTEXTUAL HELP (page-aware)                       │
│  ├── Field explanations                                     │
│  ├── Feature documentation                                  │
│  ├── Best practices                                         │
│  └── Troubleshooting                                        │
│                                                             │
│  MODE 3: COMMAND PALETTE (⌘K)                               │
│  ├── Quick navigation                                       │
│  ├── Entity search                                          │
│  ├── Action shortcuts                                       │
│  └── Settings access                                        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Assistant Panel Layout

```
┌─────────────────────────────────────────┐
│        AI ASSISTANT PANEL (400px)        │
├─────────────────────────────────────────┤
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  [←] Assistant      [−] [×]     │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │                                 │   │
│  │         MESSAGE AREA            │   │
│  │                                 │   │
│  │  ┌─────────────────────────┐   │   │
│  │  │ User message            │   │   │
│  │  └─────────────────────────┘   │   │
│  │                                 │   │
│  │  ┌─────────────────────────┐   │   │
│  │  │ Assistant response      │   │   │
│  │  │ with markdown support   │   │   │
│  │  └─────────────────────────┘   │   │
│  │                                 │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  SUGGESTED ACTIONS              │   │
│  │  [Create artist] [View budget]  │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │  [📎] [                    ] [→]│   │
│  └─────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

### Context Injection

```python
# Assistant receives context from current view
assistant_context = {
    "current_route": "/projects/123",
    "current_entity": {
        "type": "project",
        "id": "123",
        "name": "Album Solar",
        "status": "ACTIVE"
    },
    "user_role": "A_AND_R",
    "recent_actions": [...],
    "available_actions": [
        "update_status",
        "assign_task",
        "view_budget"
    ]
}
```

---

## IX — Permission Boundaries

### UI Permission Enforcement

```
┌─────────────────────────────────────────────────────────────┐
│                 PERMISSION ENFORCEMENT                       │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  LAYER 1: Navigation Filtering                              │
│  └── Hide nav items user cannot access                      │
│                                                             │
│  LAYER 2: Route Protection                                  │
│  └── Redirect unauthorized route access                     │
│                                                             │
│  LAYER 3: Component Visibility                              │
│  └── Hide/disable actions user cannot perform               │
│                                                             │
│  LAYER 4: Field-level Protection                            │
│  └── Mask sensitive fields (IBAN, SSN)                      │
│                                                             │
│  LAYER 5: API Enforcement                                   │
│  └── Backend validates all operations                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Permission Check Flow

```
User clicks action
       │
       ▼
┌─────────────┐
│ UI Visible? │ ──No──▶ (action hidden)
└──────┬──────┘
       │ Yes
       ▼
┌─────────────┐
│ UI Enabled? │ ──No──▶ (button disabled)
└──────┬──────┘
       │ Yes
       ▼
┌─────────────┐
│ Optimistic  │
│ Update UI   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ API Request │
└──────┬──────┘
       │
       ├── 200 OK ──────▶ Confirm UI update
       │
       └── 403 Forbidden ──▶ Revert UI + Show error
```

---

## X — State Management Architecture

### Global State Structure

```
ApplicationState
├── auth
│   ├── user: User | null
│   ├── token: string | null
│   └── loading: boolean
│
├── workspace
│   ├── current: Workspace | null
│   ├── memberships: Membership[]
│   └── permissions: Permission[]
│
├── ui
│   ├── sidebar: { collapsed: boolean }
│   ├── theme: 'dark' | 'light'
│   ├── modals: Modal[]
│   └── toasts: Toast[]
│
├── notifications
│   ├── items: Notification[]
│   ├── unreadCount: number
│   └── lastFetched: Date
│
└── assistant
    ├── open: boolean
    ├── messages: Message[]
    └── context: AssistantContext
```

### Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                      DATA FLOW                               │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌─────────┐        ┌─────────┐        ┌─────────┐        │
│  │  USER   │───────▶│ ACTION  │───────▶│  STATE  │        │
│  │  INPUT  │        │         │        │  UPDATE │        │
│  └─────────┘        └─────────┘        └────┬────┘        │
│                                              │              │
│                          ┌───────────────────┘              │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────┐        ┌─────────┐        ┌─────────┐        │
│  │   UI    │◀───────│  STORE  │◀───────│   API   │        │
│  │  RENDER │        │         │        │ RESPONSE│        │
│  └─────────┘        └─────────┘        └─────────┘        │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## XI — Responsive Architecture

### Breakpoint System

```
┌────────────┬───────────┬────────────────────────────────────┐
│ Breakpoint │ Width     │ Layout Adaptation                  │
├────────────┼───────────┼────────────────────────────────────┤
│ xs         │ < 640px   │ Stack all, hide sidebar            │
│ sm         │ 640px+    │ Stack main, compact sidebar        │
│ md         │ 768px+    │ Two-column, collapsed sidebar      │
│ lg         │ 1024px+   │ Full layout, expanded sidebar      │
│ xl         │ 1280px+   │ Wide content area                  │
│ 2xl        │ 1440px+   │ Max content width applied          │
└────────────┴───────────┴────────────────────────────────────┘
```

### Mobile Adaptations

```
Desktop                          Mobile
─────────────────────           ─────────────────────
┌─────────────────┐             ┌─────────────────┐
│[Side][  Main   ]│             │[≡][   Main    ]│
│[bar ][  Content]│             │                │
│[    ][         ]│             │    Content     │
└─────────────────┘             │                │
                                └─────────────────┘
                                        │
                                        ▼
                                ┌─────────────────┐
                                │ Slide-out       │
                                │ sidebar on      │
                                │ hamburger tap   │
                                └─────────────────┘
```

### Touch Adaptations

```
Desktop             →    Mobile
─────────────────────────────────
Hover states        →    Tap states
Right-click menu    →    Long-press menu
Drag & drop         →    Swipe actions
Small click targets →    44px min touch targets
Tooltips on hover   →    Tooltips on tap
```

---

## XII — Error State Architecture

### Error Hierarchy

```
┌─────────────────────────────────────────────────────────────┐
│                    ERROR HIERARCHY                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  LEVEL 1: Field Errors (inline)                             │
│  ├── Validation failures                                    │
│  ├── Format errors                                          │
│  └── Constraint violations                                  │
│                                                             │
│  LEVEL 2: Form Errors (toast)                               │
│  ├── Submission failures                                    │
│  ├── Conflict errors                                        │
│  └── Business rule violations                               │
│                                                             │
│  LEVEL 3: Page Errors (empty state)                         │
│  ├── Not found                                              │
│  ├── Access denied                                          │
│  └── Data load failure                                      │
│                                                             │
│  LEVEL 4: Application Errors (full page)                    │
│  ├── Authentication failure                                 │
│  ├── Network offline                                        │
│  └── Critical system error                                  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Error Recovery UI

```
┌─────────────────────────────────────────────────────────────┐
│                                                             │
│                    ┌──────────────┐                         │
│                    │     ⚠️       │                         │
│                    └──────────────┘                         │
│                                                             │
│              Une erreur est survenue                        │
│                                                             │
│         Nous n'avons pas pu charger cette page.            │
│         Veuillez réessayer ou contacter le support.         │
│                                                             │
│              ┌──────────┐  ┌──────────┐                    │
│              │ Réessayer │  │ Support  │                    │
│              └──────────┘  └──────────┘                    │
│                                                             │
│              ────────────────────────────                   │
│              Code erreur: ERR_500_xyz                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## XIII — Loading State Architecture

### Loading Patterns

```
┌─────────────────────────────────────────────────────────────┐
│                   LOADING PATTERNS                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  PATTERN 1: Skeleton Loading                                │
│  └── Use for: Lists, cards, tables                          │
│  └── Replace content shapes with animated placeholders      │
│                                                             │
│  PATTERN 2: Spinner Loading                                 │
│  └── Use for: Buttons, small areas                          │
│  └── Replace content with centered spinner                  │
│                                                             │
│  PATTERN 3: Progress Loading                                │
│  └── Use for: Uploads, exports, long operations             │
│  └── Show determinate progress bar                          │
│                                                             │
│  PATTERN 4: Optimistic Loading                              │
│  └── Use for: Quick updates (toggle, simple edits)          │
│  └── Update UI immediately, revert on error                 │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### Loading State Duration

```
┌─────────────────┬──────────────┬──────────────────────────┐
│ Duration        │ Treatment    │ Example                  │
├─────────────────┼──────────────┼──────────────────────────┤
│ < 100ms         │ None         │ Cached data              │
│ 100ms - 1s      │ Subtle       │ Button spinner           │
│ 1s - 10s        │ Visible      │ Page skeleton            │
│ > 10s           │ Progressive  │ Progress bar + message   │
└─────────────────┴──────────────┴──────────────────────────┘
```

---

## XIV — Keyboard Navigation

### Global Shortcuts

```
┌─────────────────────────────────────────────────────────────┐
│                    KEYBOARD SHORTCUTS                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  NAVIGATION                                                 │
│  ├── ⌘K / Ctrl+K     Command palette                       │
│  ├── ⌘/ / Ctrl+/     Toggle assistant                      │
│  ├── ⌘B / Ctrl+B     Toggle sidebar                        │
│  ├── G then D        Go to Dashboard                        │
│  ├── G then A        Go to Artists                          │
│  ├── G then P        Go to Projects                         │
│  └── G then S        Go to Settings                         │
│                                                             │
│  ACTIONS                                                    │
│  ├── ⌘S / Ctrl+S     Save current form                     │
│  ├── ⌘N / Ctrl+N     New (context-aware)                   │
│  ├── Escape          Close modal / Cancel                   │
│  ├── Enter           Confirm / Submit                       │
│  └── ⌘Z / Ctrl+Z     Undo (where supported)                │
│                                                             │
│  TABLE NAVIGATION                                           │
│  ├── ↑ / ↓           Move row selection                    │
│  ├── Enter           Open selected item                     │
│  ├── Space           Toggle row selection                   │
│  └── ⌘A / Ctrl+A     Select all visible                    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## XV — Implementation Checklist

### Phase 1: Shell & Navigation (Current)

- [ ] Implement AppShell with tokens.css
- [ ] Build responsive sidebar
- [ ] Add cockpit selector
- [ ] Implement notification center
- [ ] Add keyboard navigation

### Phase 2: Cockpit Refactor

- [ ] Dashboard cockpit
- [ ] A&R cockpit
- [ ] Finance cockpit
- [ ] Legal cockpit
- [ ] Executive cockpit

### Phase 3: Module Pages

- [ ] Artists list/detail
- [ ] Projects list/detail
- [ ] Releases list/detail
- [ ] Contracts list/detail

### Phase 4: System Pages

- [ ] Admin members
- [ ] Admin roles
- [ ] LCX exports
- [ ] Billing
- [ ] Settings

---

## Document Control

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0.0 | 2026-02-12 | LabelOS Architecture | Initial specification |

---

**END OF DOCUMENT**
