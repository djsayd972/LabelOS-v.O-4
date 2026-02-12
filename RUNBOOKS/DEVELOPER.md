# LabelOS Runbook — Developer Onboarding

```
Version: 1.0
Classification: TECHNIQUE — Guide d'intégration développeur
Dernière mise à jour: 2026-02-12
```

---

## 1. Vue d'ensemble

Ce runbook est le guide technique complet pour les nouveaux développeurs rejoignant l'équipe LabelOS. Il couvre l'architecture, les conventions, et les procédures de développement.

**Durée estimée d'onboarding** : 3-5 jours

---

## 2. Architecture Technique

### 2.1 Stack Technologique

| Couche | Technologie | Version |
|--------|-------------|---------|
| **Frontend** | React | 18.x |
| **Backend** | FastAPI (Python) | 0.100+ |
| **Base de données** | MongoDB | 6.x |
| **Authentification** | JWT (PyJWT) | 2.x |
| **Paiements** | Stripe | API v2023 |
| **IA** | Claude Sonnet 4.5 | Via Emergent |

### 2.2 Architecture des Services

```
┌─────────────────────────────────────────────────────────────────┐
│                         KUBERNETES INGRESS                       │
│                    (*.stage-preview.emergentagent.com)           │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│    /api/*  ──────────────►  Backend (FastAPI)                    │
│                              Port 8001                           │
│                              supervisor: backend                  │
│                                                                  │
│    /*  ─────────────────►  Frontend (React)                      │
│                              Port 3000                           │
│                              supervisor: frontend                 │
│                                                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│                         MongoDB                                   │
│                         MONGO_URL (env)                          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.3 Structure des Répertoires

```
/app/
├── backend/
│   ├── server.py                 # Point d'entrée FastAPI
│   ├── core/                     # Modules fondamentaux
│   │   ├── tenant.py             # Multi-tenant middleware
│   │   ├── rbac.py               # Système de permissions
│   │   ├── events.py             # Event bus
│   │   └── audit.py              # Audit log immuable
│   ├── auth_enhanced.py          # Authentification JWT
│   ├── billing_system.py         # Intégration Stripe
│   ├── certified_export.py       # Système LCX
│   ├── subscription_state.py     # Machine d'états workspace
│   ├── finance_engine.py         # Budgets & dépenses
│   ├── communication_core.py     # Notifications & feed
│   ├── tests/                    # Tests unitaires & API
│   └── requirements.txt          # Dépendances Python
│
├── frontend/
│   ├── src/
│   │   ├── App.js                # Router principal
│   │   ├── pages/                # Pages par domaine
│   │   ├── components/           # Composants réutilisables
│   │   └── ui-kit/               # Design System interne
│   ├── public/
│   └── package.json              # Dépendances Node
│
├── design/
│   ├── tokens.json               # Tokens de design (source)
│   ├── tokens.css                # Variables CSS générées
│   └── UI_KIT_DOCS.md            # Documentation UI Kit
│
└── memory/
    └── PRD.md                    # Product Requirements Document
```

---

## 3. Core Modules

### 3.1 Multi-Tenant Isolation

**Fichier**: `/app/backend/core/tenant.py`

**Principe fondamental**: Chaque requête est isolée par `tenant_id`. Aucune fuite de données cross-tenant possible.

```python
# Pattern obligatoire pour TOUTE requête DB
from core.tenant import TenantQueryBuilder

async def get_artists(tenant_id: str, db):
    query = TenantQueryBuilder(tenant_id).build({"status": "active"})
    # query = {"tenant_id": tenant_id, "status": "active"}
    return await db.artists.find(query).to_list(100)
```

**Routes publiques** (pas de tenant requis):
```python
PUBLIC_ROUTES = {
    "/api/health",
    "/api/auth/login",
    "/api/auth/register",
    "/api/billing/plans",
    "/api/demo/start"
}
```

### 3.2 RBAC — Role-Based Access Control

**Fichier**: `/app/backend/core/rbac.py`

**9 rôles par défaut** (niveau = priorité):

| Rôle | Niveau | Description |
|------|--------|-------------|
| `SYSTEM_ADMIN` | 1000 | Super admin, tous accès |
| `LABEL_ADMIN` | 500 | Admin du workspace |
| `FINANCE_ADMIN` | 400 | Directeur finance |
| `LEGAL_ADMIN` | 400 | Directeur juridique |
| `OPS_MANAGER` | 300 | Ops quotidiennes |
| `CREATIVE_USER` | 200 | Équipe créative |
| `FINANCE_RESTRICT` | 150 | Finance lecture seule |
| `ARTIST_USER` | 100 | Artistes |
| `PARTNER_VIEW` | 50 | Partenaires externes |

**Vérifier une permission**:
```python
from core.rbac import RBACEngine, Module, ActionType, AccessScope

rbac = RBACEngine(db)

# Vérifier si l'utilisateur peut créer un artiste
scope = rbac.check_permission(
    role_name="OPS_MANAGER",
    module=Module.ARTISTS.value,
    action=ActionType.CREATE.value
)

if scope != AccessScope.NONE:
    # Permission accordée avec scope: OWN, TEAM, ALL
    pass
```

**Champs restreints** (Finance/Legal):
```python
RESTRICTED_FIELDS = {
    Module.FINANCE: {
        "salary": ["FINANCE_ADMIN", "SYSTEM_ADMIN"],
        "bank_account": ["FINANCE_ADMIN", "SYSTEM_ADMIN"],
    }
}
```

### 3.3 Subscription State Machine

**Fichier**: `/app/backend/subscription_state.py`

**6 états workspace**:

```
┌─────────┐     ┌─────────┐     ┌─────────┐
│  DEMO   │     │  TRIAL  │────▶│  ACTIVE │
└─────────┘     └────┬────┘     └────┬────┘
    │                │               │
    │                ▼               ▼
    │          ┌──────────┐   ┌──────────┐
    │          │SUSPENDED │◀──│ PAST_DUE │
    │          └────┬─────┘   └──────────┘
    │               │
    │               ▼
    │          ┌──────────┐
    │          │CANCELLED │
    │          └──────────┘
    │
    └────────▶ [Isolation totale, pas de conversion]
```

| État | Lecture | Écriture | Billing | Export |
|------|---------|----------|---------|--------|
| DEMO | ✅ | ✅ | ❌ | ❌ |
| TRIAL | ✅ | ✅ | ✅ | ❌ |
| ACTIVE | ✅ | ✅ | ✅ | ✅ |
| PAST_DUE | ✅ | ✅ | ✅ | ✅ |
| SUSPENDED | ✅ | ❌ | ✅ | ✅ |
| CANCELLED | ✅ | ❌ | ✅ | ✅ |

**Règle critique**: Un workspace DEMO ne peut JAMAIS être converti. Isolation totale.

### 3.4 Event Bus & Audit

**Fichier**: `/app/backend/core/events.py`

**61 types d'événements** répartis en 12 catégories. Chaque action significative émet un événement.

```python
from core.events import EventBus, EventTypes

event_bus = EventBus(db)

# Émettre un événement
await event_bus.publish(
    event_type=EventTypes.ARTIST_CREATED,
    tenant_id=tenant_id,
    user_id=user_id,
    payload={"artist_id": artist_id, "name": name}
)
```

**Consumers intégrés**:
1. `AuditLogConsumer` → Log immuable
2. `NotificationConsumer` → Notifications utilisateur
3. `ActivityFeedConsumer` → Feed d'activité

### 3.5 Audit Log Immuable

**Fichier**: `/app/backend/core/audit.py`

**Conformité SOX** - Log append-only avec chaîne cryptographique.

```python
# Structure d'une entrée audit
{
    "id": "uuid",
    "workspace_id": "tenant_id",
    "action": "ARTIST_CREATED",
    "user_id": "user_id",
    "timestamp": "ISO8601",
    "before_state": {...},
    "after_state": {...},
    "hash": "sha256_chain",
    "prev_hash": "previous_entry_hash",
    "immutable": true
}
```

**Rétention**: 7 ans (2555 jours) par défaut.

---

## 4. LCX — Certified Export System

**Fichier**: `/app/backend/certified_export.py`

Le système LCX génère des bundles certifiés pour audit, conformité, et portabilité.

### 4.1 Types d'Export

| Type | Contenu | Cas d'usage |
|------|---------|-------------|
| `audit_trail` | Logs immuables | Conformité audit |
| `contract_pack` | Contrats + parties | Vérification juridique |
| `work_registration` | Œuvres + artistes | SACEM/SABAM |
| `finance_pack` | Budgets + dépenses | Audit financier |
| `artist_portfolio` | Artiste + discographie | Management |
| `project_dossier` | Projet + tâches + docs | Audit projet |
| `full_tenant` | Export complet | Backup / Migration |

### 4.2 Modes de Redaction

| Mode | Champs redactés | Usage |
|------|-----------------|-------|
| `full_internal` | Aucun | Backup interne |
| `legal_partner` | IBAN, SSN, bank | Partenaires juridiques |
| `collecting_society` | Email, phone, address, financial | SACEM/SABAM |
| `dsp_partner` | Tout PII + contract values | Livraison DSP |
| `public_audit` | Maximum | Disclosure publique |

### 4.3 Structure Bundle LCX

```
lcx_{export_id}.zip/
├── manifest.json           # Métadonnées + signature
├── index.html              # Vérification offline
├── human/
│   └── summary.html        # Résumé lisible
├── machine/
│   ├── entities.jsonl      # Données (machine)
│   └── mappings.json       # Schéma
└── proofs/
    ├── digests.json        # SHA-256 par fichier
    ├── merkle_root.txt     # Racine Merkle
    └── audit_chain.jsonl   # Chaîne audit
```

### 4.4 Vérification d'Intégrité

**Tier A** (actuel): Hash-based verification (Merkle tree)
**Tier B** (futur): Signature cryptographique

```python
# Vérifier un bundle
result = await export_service.verify_bundle(export_id, tenant_id)
# result.valid = True/False
# result.merkle_root_match = True/False
```

---

## 5. Conventions de Code

### 5.1 Backend (Python/FastAPI)

**Imports**:
```python
# Standard library
import os
import uuid
from datetime import datetime, timezone

# Third-party
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

# Internal
from core.tenant import TenantMiddleware
from auth_enhanced import decode_token
```

**Endpoints**:
```python
@router.post("/api/artists", response_model=ArtistResponse)
async def create_artist(
    data: ArtistCreate,
    user: dict = Depends(get_current_user)
):
    """
    Créer un nouvel artiste.
    
    Requires: CREATIVE_USER+ role
    """
    # Toujours valider le tenant
    tenant_id = user.get("tenant_id")
    if not tenant_id or tenant_id == "pending":
        raise HTTPException(status_code=400, detail="No workspace")
    
    # ...
```

**Réponses MongoDB**:
```python
# TOUJOURS exclure _id des réponses
artist = await db.artists.find_one(
    {"id": artist_id, "tenant_id": tenant_id},
    {"_id": 0}  # ← OBLIGATOIRE
)
```

### 5.2 Frontend (React)

**Composants** (utiliser UI Kit):
```jsx
// Imports UI Kit
import { Button, Card, TextField } from '../ui-kit/components';
import { PageHeader } from '../ui-kit/components/layout/PageHeader';

// Export nommé pour composants
export const ArtistCard = ({ artist }) => {
    return (
        <Card>
            <Card.Header>
                <h3>{artist.stage_name}</h3>
            </Card.Header>
            <Card.Content>
                {/* ... */}
            </Card.Content>
        </Card>
    );
};
```

**API Calls**:
```jsx
const API_URL = process.env.REACT_APP_BACKEND_URL;

const fetchArtists = async () => {
    const token = localStorage.getItem('token');
    const response = await fetch(`${API_URL}/api/artists`, {
        headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
        }
    });
    
    if (!response.ok) {
        throw new Error('Failed to fetch artists');
    }
    
    return response.json();
};
```

**data-testid**:
```jsx
// OBLIGATOIRE pour tous les éléments interactifs
<Button 
    data-testid="create-artist-btn"
    onClick={handleCreate}
>
    Créer
</Button>

<input 
    data-testid="artist-name-input"
    value={name}
    onChange={e => setName(e.target.value)}
/>
```

### 5.3 Tests

**Backend** (pytest):
```python
# /app/backend/tests/test_artists.py

import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_artist():
    async with AsyncClient() as client:
        response = await client.post(
            f"{API_URL}/api/artists",
            headers={"Authorization": f"Bearer {token}"},
            json={"stage_name": "Test Artist", "genre": "Pop"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["stage_name"] == "Test Artist"
```

---

## 6. Flux de Développement

### 6.1 Environnement Local

```bash
# Services gérés par Supervisor
sudo supervisorctl status

# Redémarrer après changement .env
sudo supervisorctl restart backend
sudo supervisorctl restart frontend

# Hot reload actif pour code changes
# Pas besoin de restart pour modifications code
```

### 6.2 Logs

```bash
# Logs backend
tail -f /var/log/supervisor/backend.err.log
tail -f /var/log/supervisor/backend.out.log

# Logs frontend
tail -f /var/log/supervisor/frontend.err.log
```

### 6.3 Dépendances

```bash
# Backend (Python)
cd /app/backend
pip install -r requirements.txt
pip freeze > requirements.txt  # Après ajout

# Frontend (Node)
cd /app/frontend
yarn add package-name
# package.json mis à jour automatiquement
```

### 6.4 Tests

```bash
# Backend unit tests
cd /app/backend
pytest tests/ -v

# Test spécifique
pytest tests/test_artists.py::test_create_artist -v

# Frontend (si configuré)
cd /app/frontend
yarn test
```

---

## 7. Checklist Premier Jour

### 7.1 Setup (2h)

- [ ] Lire ce document complètement
- [ ] Lire `/app/DOCTRINE.md` (principes fondamentaux)
- [ ] Lire `/app/memory/PRD.md` (état du produit)
- [ ] Vérifier que les services tournent (`sudo supervisorctl status`)
- [ ] Tester le login avec compte test

### 7.2 Exploration (4h)

- [ ] Explorer le backend: `server.py` → core modules
- [ ] Explorer le frontend: `App.js` → pages
- [ ] Créer un artiste test via l'UI
- [ ] Créer un artiste test via curl
- [ ] Consulter les logs

### 7.3 Première Contribution (2h)

- [ ] Choisir une issue "good first issue"
- [ ] Créer une branche
- [ ] Implémenter le fix
- [ ] Écrire un test
- [ ] Soumettre pour review

---

## 8. Ressources

### 8.1 Documentation Interne

| Document | Chemin | Description |
|----------|--------|-------------|
| Doctrine | `/app/DOCTRINE.md` | Principes fondamentaux |
| PRD | `/app/memory/PRD.md` | Spécifications produit |
| UI Kit | `/app/design/UI_KIT_DOCS.md` | Guide composants |
| UX Flows | `/app/UX_FLOWS.md` | Parcours utilisateur |
| Blueprint | `/app/BLUEPRINT_INTERFACE.md` | Architecture UI |

### 8.2 Contacts

| Rôle | Responsabilité |
|------|----------------|
| Tech Lead | Architecture, code review |
| Product Owner | Priorités, specs |
| DevOps | Infrastructure, déploiement |

---

## 9. FAQ Développeur

### Q: Comment ajouter un nouvel endpoint API?

```python
# 1. Créer le router dans le fichier approprié
@router.post("/api/new-feature")
async def new_feature(user: dict = Depends(get_current_user)):
    tenant_id = user.get("tenant_id")
    # ... logique
    return {"status": "ok"}

# 2. Enregistrer dans server.py
from new_module import new_router
app.include_router(new_router)

# 3. Écrire un test
# 4. Documenter
```

### Q: Comment ajouter une nouvelle page frontend?

```jsx
// 1. Créer le composant dans /pages/
// /app/frontend/src/pages/new-feature/NewFeaturePage.jsx

export default function NewFeaturePage() {
    return (
        <PageHeader title="Nouvelle Feature" />
        // ...
    );
}

// 2. Ajouter la route dans App.js
<Route path="/new-feature" element={<NewFeaturePage />} />
```

### Q: Comment débugger un problème de permission?

```python
# 1. Vérifier le rôle de l'utilisateur
print(user.get("system_role"))

# 2. Vérifier les permissions du rôle
from core.rbac import RBACEngine
rbac = RBACEngine(db)
perms = rbac.export_permissions_matrix()
print(perms)

# 3. Consulter les logs d'audit
audit_logs = await db.audit_logs.find(
    {"user_id": user_id}
).sort("timestamp", -1).limit(10).to_list(10)
```

### Q: Comment tester l'isolation multi-tenant?

```bash
# Créer deux users dans deux workspaces différents
# Vérifier qu'ils ne voient pas les données de l'autre

curl -H "Authorization: Bearer $TOKEN_WORKSPACE_A" \
    "$API_URL/api/artists"
# Ne doit retourner que les artistes de A

curl -H "Authorization: Bearer $TOKEN_WORKSPACE_B" \
    "$API_URL/api/artists"
# Ne doit retourner que les artistes de B
```

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
