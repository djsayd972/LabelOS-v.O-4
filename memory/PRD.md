# LabelOS PRD — Product Requirements Document

## Original Problem Statement
Build LabelOS as a professional SaaS music label management platform with workspace-based multi-tenancy, artist collaboration, modular architecture, and enterprise-grade security.

**Latest Update (Feb 24, 2026)**: Real-time WebSocket synchronization implemented

---

## Session Summary - Feb 24, 2026 (Session 2 - Final)

### Completed Work This Session

#### 1. Real-Time WebSocket Synchronization (P1) ✅
**Full implementation of real-time data sync across the application**

**Backend Changes:**
- Created `/app/backend/realtime_broadcast.py` - Utility module for broadcasting updates
- Modified `/app/backend/pms_core.py` - Added broadcasts for task/release CRUD operations
- Integrated with existing WebSocket manager at `/app/backend/websocket_manager.py`

**Frontend Changes:**
- Created `/app/frontend/src/components/RealtimeHooks.js` - Custom hooks for real-time data:
  - `useRealtimeSync` - Auto-refresh on entity updates
  - `useRealtimeSyncMultiple` - Watch multiple entity types
  - `useRealtimeNotifications` - Real-time notifications
  - `usePresence` - User presence tracking
  - `useDashboardSync` - Dashboard auto-refresh
- Updated `/app/frontend/src/components/cockpits/LabelAdminCockpit.js`:
  - Added WebSocket subscription for release/task updates
  - Added "Temps réel" indicator badge
  - Auto-refresh data when updates arrive
- Updated `/app/frontend/src/App.js`:
  - Added RealtimeIndicator in header
  - Shows connection status to all users

**Visual Indicators:**
- Green "Temps réel" badge in header shows WebSocket is connected
- "Temps réel" badge in cockpit header
- Connection status changes color based on state (connected/reconnecting/error)

#### 2. Light Mode Design Fixes (P0) ✅ (Previous)
- AdminApprovalsPage.css - Converted to light mode
- TeamMatrix.css - Converted to light mode
- DSPOps.css - Converted to light mode

#### 3. Error Boundary (P1) ✅ (Previous)
- Added ErrorBoundary in index.js for graceful error handling

#### 4. Navigation Crash Fixes (P0) ✅ (Previous)
- Added isMounted cleanups to multiple components

---

## WebSocket Architecture

### Backend (Python/FastAPI)
```
/app/backend/
├── websocket_manager.py     # Core WebSocket connection manager
│   ├── ConnectionManager    # Manages all WebSocket connections
│   ├── /ws endpoint         # WebSocket connection endpoint
│   └── broadcast_*          # Broadcasting helper functions
├── realtime_broadcast.py    # NEW: High-level broadcast utilities
│   ├── broadcast_entity_change()
│   ├── broadcast_user_notification()
│   ├── broadcast_workspace_notification()
│   └── Entity-specific helpers (task, release, artist, etc.)
└── pms_core.py              # MODIFIED: Broadcasts on CRUD operations
```

### Frontend (React)
```
/app/frontend/src/components/
├── WebSocketContext.jsx     # WebSocket provider and hooks
│   ├── WebSocketProvider    # Context provider
│   ├── useWebSocket         # Main WebSocket hook
│   ├── useRealtimeData      # Auto-refresh on updates
│   └── useOnlinePresence    # Presence tracking
├── RealtimeHooks.js         # NEW: Additional real-time hooks
│   ├── useRealtimeSync      # Entity-specific sync
│   ├── useDashboardSync     # Dashboard auto-refresh
│   └── useRealtimeNotifications
└── RealtimeIndicator.jsx    # Visual connection status
```

### Message Types
| Type | Description |
|------|-------------|
| `data_update` | Entity created/updated/deleted |
| `data_update:{entity}` | Specific entity type update |
| `notification` | User notification |
| `presence` | User online/offline status |
| `connected` | Initial connection confirmation |

---

## Test Credentials

- **Email**: label.admin@labelos.io
- **Password**: TestLabelOS2025!

---

## Remaining Work

### P2 - Future Tasks
- Redis/Cloudflare R2 integration (user requested)
- Write unit tests for backend endpoints
- Configure SendGrid with user API key

---

## Access URLs
- **App**: https://sidebar-fix-19.preview.emergentagent.com
- **API**: https://sidebar-fix-19.preview.emergentagent.com/api
- **WebSocket**: wss://sidebar-fix-19.preview.emergentagent.com/ws

---

## Files Modified This Session

### Real-Time Synchronization
- `/app/backend/realtime_broadcast.py` - NEW
- `/app/backend/pms_core.py` - Added broadcasts
- `/app/frontend/src/components/RealtimeHooks.js` - NEW
- `/app/frontend/src/components/cockpits/LabelAdminCockpit.js` - Real-time updates
- `/app/frontend/src/App.js` - RealtimeIndicator in header

### Design Fixes (Previous)
- `/app/frontend/src/components/entry/AdminApprovalsPage.css`
- `/app/frontend/src/components/TeamMatrix.css`
- `/app/frontend/src/components/DSPOps.css`
- `/app/frontend/src/index.js` - ErrorBoundary

---

## Architecture Overview

```
LabelOS Real-Time Architecture
==============================

┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND                                 │
├─────────────────────────────────────────────────────────────────┤
│  WebSocketProvider (Context)                                     │
│       │                                                          │
│       ├── useWebSocket() → subscribe/send/broadcast              │
│       ├── useRealtimeSync() → auto-refresh on updates           │
│       └── RealtimeIndicator → visual status                      │
│                                                                  │
│  Components subscribe to:                                        │
│  - data_update:release → refresh releases                        │
│  - data_update:task → refresh tasks                              │
│  - notification → show toast                                     │
│  - presence → update online users                                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ WebSocket (wss://)
                              │
┌─────────────────────────────────────────────────────────────────┐
│                         BACKEND                                  │
├─────────────────────────────────────────────────────────────────┤
│  ConnectionManager                                               │
│       │                                                          │
│       ├── channels: {workspace:id, user:id, global}             │
│       └── broadcast_to_channel() / broadcast_to_workspace()      │
│                                                                  │
│  On CRUD operations:                                             │
│  1. Save to MongoDB                                              │
│  2. Log audit                                                    │
│  3. broadcast_entity_change() → all connected clients            │
└─────────────────────────────────────────────────────────────────┘
```
