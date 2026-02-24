# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, modular architecture, and enterprise-grade security.

**Latest Priority (Feb 2026)**: Light Mode Design System Rollout - Complete visual overhaul from dark theme to elegant Apple-style light theme.

---

## Recent Updates (Feb 24, 2026)

### Light Mode Design System Rollout - IN PROGRESS

**Completed CSS Refactoring:**
- `/app/frontend/src/pages/PlanningPage.css` - Converted to light theme
- `/app/frontend/src/components/LegalVault.css` - Converted to light theme  
- `/app/frontend/src/components/communication/CommunicationFeed.css` - Converted to light theme

**Key Changes:**
- Dark backgrounds (#1a1a2e, #0f1820) → Light backgrounds (var(--bg-card), var(--bg-primary))
- Cyan accents (#00E0C6) → Gold accents (var(--accent-gold, #B8973A))
- White text → Dark text (var(--text-primary, #1D1D1F))
- Updated all form inputs, modals, cards to use design tokens

**P0 Navigation Crash - RESOLVED:**
- The crash reported in handoff was investigated - application is now stable
- `/api/pms/releases` endpoint exists and works correctly
- All navigation flows tested and working

---

## Design System v2 — Apple-Style Light Theme

**Source of Truth:** `/app/frontend/src/styles/tokens.css`

### Color Palette
| Token | Value | Usage |
|-------|-------|-------|
| --bg-primary | #F5F5F7 | App background |
| --bg-secondary | #FFFFFF | Card/surface backgrounds |
| --bg-tertiary | #FAFAFA | Hover states, alternate backgrounds |
| --text-primary | #1D1D1F | Main text |
| --text-secondary | #6E6E73 | Secondary text |
| --accent-gold | #B8973A | Primary brand accent, CTAs |
| --accent-gold-hover | #A6872F | Hover state |

### Typography
- Title font: Playfair Display (serif)
- Body font: Inter (sans-serif)

### Components
- Cards: White background, subtle borders, light shadows
- Buttons: Pill-shaped (border-radius: 100px), gold CTA
- Forms: White inputs, gold focus border

---

## Architecture Overview

### Entry Flow
```
/welcome → 3 Tunnels:
  1. "Découvrir la démo" → /demo → Workspace demo
  2. "Créer mon label" → /pricing → Stripe checkout → /create-workspace
  3. "Rejoindre un label" → /join → Demande PENDING → Admin approuve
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

---

## Test Credentials

### Admin Account
- **Email**: label.admin@labelos.io
- **Password**: TestLabelOS2025!

### Workspace Info
- **ID**: 82768f08-a031-417e-9857-18481bd99e69
- **Name**: Factory Maker Studio
- **Invite Code**: FMS-D1A632

---

## Remaining Work

### P1 - Light Mode Completion
Files still needing light theme conversion:
- `/app/frontend/src/pages/PricingPage.css`
- `/app/frontend/src/pages/CreateWorkspacePage.css`
- `/app/frontend/src/components/admin/CertifiedExport.css`
- Various cockpit CSS files

### P1 - Navigation Clarity
- Unify navigation logic between App.js and AppShell.jsx
- Clarify distinction between "Executive Intelligence", "Centre IA", and "Dashboard"

### P2 - French Translations
- Audit all pages for hardcoded English text
- Move strings to /app/frontend/src/translations.js

### P2+ - Future Tasks
- Implement "Commentaire" feature in AI command center
- Write unit tests for 292 untested endpoints
- Integrate Redis for caching
- CVL Academy Module (Vimeo + Stripe)
- Activate refactored auth pages (LoginPage.jsx, RegisterPage.jsx)

---

## Key Files Reference

### Design System
- `/app/frontend/src/styles/tokens.css` - CSS custom properties
- `/app/frontend/src/index.css` - Global styles
- `/app/frontend/src/App.css` - App-level styles

### Backend Core
- `/app/backend/server.py` - Main server
- `/app/backend/pms_core.py` - PMS module with releases endpoint
- `/app/backend/auth_enhanced.py` - Authentication

### Frontend Pages
- `/app/frontend/src/App.js` - Main routing
- `/app/frontend/src/translations.js` - i18n dictionary

---

## Known Issues

### P2 - Non-Blocking
1. **SendGrid API Key**: Email service integrated but disabled (RESEND_API_KEY not set)
2. **Auth Pages**: New LoginPage.jsx/RegisterPage.jsx not wired into main router

---

## Access URLs
- **App**: https://ui-refactor-debug.preview.emergentagent.com
- **API**: https://ui-refactor-debug.preview.emergentagent.com/api
