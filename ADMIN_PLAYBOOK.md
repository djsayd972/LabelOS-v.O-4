# LabelOS — Admin Playbook

```
Version: 1.0
Dernière mise à jour: 2026-02-12
Classification: INTERNE — Usage opérationnel uniquement
```

---

## 1. Introduction

### 1.1 Objectif de ce document

Ce playbook est le guide opérationnel quotidien pour les administrateurs LabelOS. Il couvre:
- La gestion des tenants et workspaces
- L'administration des utilisateurs et rôles
- Le monitoring et la supervision
- Les procédures d'escalade
- Les tâches de maintenance courantes

### 1.2 Audience cible

| Rôle | Responsabilités |
|------|-----------------|
| **Super Admin** | Gestion globale de la plateforme, tous les tenants |
| **Label Admin** | Gestion d'un workspace spécifique |
| **Ops Engineer** | Maintenance technique et incidents |

### 1.3 Prérequis

- Accès au panel admin (`/admin`)
- Compte avec rôle `SUPER_ADMIN` ou `LABEL_ADMIN`
- Connaissance de base de l'architecture LabelOS

---

## 2. Architecture Système

### 2.1 Vue d'ensemble

```
┌─────────────────────────────────────────────────────────────┐
│                      LabelOS Platform                        │
├─────────────────────────────────────────────────────────────┤
│  Frontend (React)     │  Backend (FastAPI)   │  Database    │
│  - Port 3000          │  - Port 8001         │  - MongoDB   │
│  - Ingress /          │  - Ingress /api      │  - MONGO_URL │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Collections MongoDB

| Collection | Description | Tenant-isolé |
|------------|-------------|--------------|
| `users` | Comptes utilisateurs | Non |
| `workspaces` | Workspaces/Labels | Oui |
| `workspace_memberships` | Associations user-workspace | Oui |
| `artists` | Fiches artistes | Oui |
| `projects` | Projets musicaux | Oui |
| `documents` | Documents et contrats | Oui |
| `budgets` | Budgets financiers | Oui |
| `expenses` | Dépenses | Oui |
| `subscriptions` | Abonnements Stripe | Oui |
| `export_jobs` | Jobs d'export LCX | Oui |
| `audit_logs` | Logs d'audit | Oui |

### 2.3 Isolation Multi-tenant

**RÈGLE FONDAMENTALE**: Chaque requête authentifiée doit être filtrée par `tenant_id`.

```python
# Pattern obligatoire pour toute requête
db.collection.find({"tenant_id": current_user.tenant_id, ...})
```

---

## 3. Gestion des Utilisateurs

### 3.1 Création d'un utilisateur

**Via Panel Admin** (`/admin/users`):
1. Cliquer sur "Nouvel utilisateur"
2. Renseigner: Email, Nom, Rôle initial
3. L'utilisateur reçoit un email d'invitation

**Via API**:
```bash
curl -X POST "$API_URL/api/admin/users" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "name": "Jean Dupont",
    "role": "TEAM_MEMBER"
  }'
```

### 3.2 Système RBAC — Rôles et Permissions

LabelOS utilise un système RBAC (Role-Based Access Control) à 3 niveaux : Module → Action → Champ.

#### 3.2.1 Les 9 Rôles Système

| Rôle | Code | Niveau | Description |
|------|------|--------|-------------|
| **Super Admin** | `SYSTEM_ADMIN` | 1000 | Contrôle total, tous workspaces |
| **Admin Label** | `LABEL_ADMIN` | 500 | Administration du workspace |
| **Finance Director** | `FINANCE_ADMIN` | 400 | Contrôle total module finance |
| **Legal Director** | `LEGAL_ADMIN` | 400 | Contrôle total module juridique |
| **Ops Manager** | `OPS_MANAGER` | 300 | Gestion opérationnelle quotidienne |
| **Créatif** | `CREATIVE_USER` | 200 | Équipe créative, tâches & projets |
| **Finance Restreint** | `FINANCE_RESTRICT` | 150 | Finance lecture seule |
| **Artiste** | `ARTIST_USER` | 100 | Accès artiste personnel |
| **Partenaire** | `PARTNER_VIEW` | 50 | Lecture seule externe |

#### 3.2.2 Portées d'Accès (Scopes)

| Scope | Description |
|-------|-------------|
| `NONE` | Aucun accès |
| `OWN` | Ses propres données uniquement |
| `ASSIGNED` | Données assignées à l'utilisateur |
| `TEAM` | Données de l'équipe (non-restreintes) |
| `ALL` | Toutes les données du workspace |

#### 3.2.3 Modules et Actions

| Module | Actions disponibles |
|--------|---------------------|
| `dashboard` | read |
| `artists` | create, read, update, delete |
| `projects` | create, read, update, delete, approve |
| `releases` | create, read, update, delete, approve |
| `finance` | create, read, update, delete, approve, export |
| `legal` | create, read, update, delete, approve |
| `contracts` | create, read, update, delete, approve |
| `team` | create, read, update, delete, admin |
| `audit` | read, export |

#### 3.2.4 Champs Restreints

Certains champs sensibles nécessitent des permissions élevées :

| Module | Champ | Rôles autorisés |
|--------|-------|-----------------|
| Finance | `salary` | FINANCE_ADMIN, SYSTEM_ADMIN |
| Finance | `bank_account` | FINANCE_ADMIN, SYSTEM_ADMIN |
| Finance | `tax_id` | FINANCE_ADMIN, SYSTEM_ADMIN, LEGAL_ADMIN |
| Finance | `profit_margin` | FINANCE_ADMIN, SYSTEM_ADMIN, LABEL_ADMIN |
| Legal | `contract_terms` | LEGAL_ADMIN, SYSTEM_ADMIN |
| Legal | `settlement_amount` | LEGAL_ADMIN, SYSTEM_ADMIN, FINANCE_ADMIN |
| Team | `salary` | SYSTEM_ADMIN uniquement |

#### 3.2.5 Vérifier les Permissions

```bash
# Obtenir la matrice de permissions d'un rôle
curl "$API_URL/api/admin/rbac/roles/OPS_MANAGER" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

**Réponse**:
```json
{
  "name": "OPS_MANAGER",
  "display_name": "Ops Manager",
  "level": 300,
  "permissions": {
    "artists": {"create": "all", "read": "all", "update": "all"},
    "projects": {"create": "all", "read": "all", "update": "all"},
    "tasks": {"create": "all", "read": "all", "update": "all", "delete": "own"}
  },
  "can_manage_roles": ["CREATIVE_USER", "ARTIST_USER"]
}
```

#### 3.2.6 Hiérarchie de Gestion

Chaque rôle ne peut gérer que les rôles inférieurs définis dans `can_manage_roles` :

| Rôle | Peut gérer |
|------|------------|
| SYSTEM_ADMIN | Tous sauf lui-même |
| LABEL_ADMIN | OPS, CREATIVE, ARTIST, FINANCE_RESTRICT, PARTNER |
| OPS_MANAGER | CREATIVE, ARTIST |
| Autres | Aucun |

### 3.3 Modification de rôle

```bash
curl -X PATCH "$API_URL/api/admin/users/{user_id}/role" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"role": "MANAGER"}'
```

### 3.4 Désactivation d'un utilisateur

⚠️ **Ne jamais supprimer un utilisateur** — Désactiver uniquement.

```bash
curl -X PATCH "$API_URL/api/admin/users/{user_id}/status" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "inactive"}'
```

---

## 4. Gestion des Workspaces

### 4.1 Création d'un workspace

**Via API**:
```bash
curl -X POST "$API_URL/api/workspaces" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Factory Maker Records",
    "mode": "COMMERCIAL"
  }'
```

**Modes disponibles**:
- `COMMERCIAL`: Workspace facturable (Stripe)
- `INTERNAL`: Workspace interne (pas de facturation)

### 4.2 Ajout d'un membre à un workspace

```bash
curl -X POST "$API_URL/api/workspaces/{workspace_id}/members" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "...",
    "role": "TEAM_MEMBER"
  }'
```

### 4.3 Suppression d'un membre

```bash
curl -X DELETE "$API_URL/api/workspaces/{workspace_id}/members/{user_id}" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

### 4.4 Changement de plan d'abonnement

Via Stripe Customer Portal:
```bash
curl -X POST "$API_URL/api/billing/portal-session" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"return_url": "https://app.labelos.io/billing"}'
```

---

## 5. Monitoring & Supervision

### 5.1 Health Check

```bash
# Backend health
curl "$API_URL/api/health"

# Database connectivity
curl "$API_URL/api/db/test"
```

**Réponse attendue**:
```json
{
  "status": "ok",
  "service": "LabelOS API",
  "db_connected": true
}
```

### 5.2 Logs applicatifs

```bash
# Backend logs
tail -f /var/log/supervisor/backend.err.log
tail -f /var/log/supervisor/backend.out.log

# Frontend logs
tail -f /var/log/supervisor/frontend.err.log
```

### 5.3 Métriques clés à surveiller

| Métrique | Seuil d'alerte | Action |
|----------|----------------|--------|
| Latence API | > 2s | Investiguer load |
| Erreurs 5xx | > 1% | Voir logs backend |
| Connexions DB | > 80% pool | Scale ou optimiser |
| Espace disque | > 85% | Nettoyer exports |

### 5.4 Dashboard Admin

Accès: `/admin`

**Sections disponibles**:
- **Tenants**: Liste et gestion des workspaces
- **Users**: Tous les utilisateurs de la plateforme
- **Approvals**: Demandes en attente de validation
- **Exports**: Exports certifiés LCX
- **Enterprise**: Configuration entreprise

---

## 6. Exports Certifiés (LCX)

Le système LCX (LabelOS Certified Export) génère des bundles d'export certifiés avec intégrité cryptographique pour audit, conformité juridique et migration.

### 6.1 Types d'Export

| Type | Contenu | Cas d'usage |
|------|---------|-------------|
| `audit_trail` | Logs d'audit immuables | Conformité SOX, audit externe |
| `contract_pack` | Contrats + signataires | Vérification juridique |
| `work_registration` | Œuvres + artistes + ayants droit | Dépôt SACEM/SABAM |
| `finance_pack` | Budgets + dépenses + revenus | Audit comptable |
| `artist_portfolio` | Artiste + discographie | Management artistique |
| `project_dossier` | Projet + tâches + documents | Audit de projet |
| `full_tenant` | Export complet du workspace | Backup / Migration |

### 6.2 Modes de Redaction PII

| Mode | Champs masqués | Usage |
|------|----------------|-------|
| `full_internal` | Aucun | Backup interne uniquement |
| `legal_partner` | IBAN, BIC, SSN | Partage avec cabinet juridique |
| `collecting_society` | Email, tel, adresse, finance | Dépôt SACEM/SABAM |
| `dsp_partner` | Tout PII + valeurs contrats | Livraison DSP |
| `public_audit` | Maximum de redaction | Disclosure publique |

### 6.3 Créer un export

```bash
curl -X POST "$API_URL/api/exports" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "export_type": "finance_pack",
    "mode": "legal_partner",
    "date_from": "2026-01-01",
    "date_to": "2026-02-12",
    "include_audit_trail": true
  }'
```

**Paramètres**:
- `export_type`: Type d'export (voir tableau ci-dessus)
- `mode`: Mode de redaction PII
- `date_from`/`date_to`: Période (optionnel)
- `entity_ids`: IDs spécifiques à inclure (optionnel)
- `include_audit_trail`: Inclure la chaîne d'audit (défaut: true)

### 6.4 Vérifier le statut

```bash
curl "$API_URL/api/exports/{job_id}" \
  -H "Authorization: Bearer $TOKEN"
```

**Statuts possibles**:
- `pending`: En file d'attente
- `processing`: Génération en cours
- `completed`: Prêt au téléchargement
- `failed`: Échec (voir champ `error`)
- `expired`: Expiré (7 jours après création)

### 6.5 Télécharger un export

```bash
curl -o export.zip "$API_URL/api/exports/{job_id}/download" \
  -H "Authorization: Bearer $TOKEN"
```

### 6.6 Vérifier l'intégrité

```bash
curl -X POST "$API_URL/api/exports/{job_id}/verify" \
  -H "Authorization: Bearer $TOKEN"
```

**Réponse**:
```json
{
  "export_id": "uuid",
  "valid": true,
  "merkle_root_match": true,
  "files_verified": 8,
  "files_failed": [],
  "timestamp": "2026-02-12T10:30:00Z"
}
```

### 6.7 Structure du Bundle LCX

```
lcx_{export_id}.zip/
├── manifest.json           # Source de vérité (métadonnées)
├── index.html              # Outil de vérification offline
├── human/
│   └── summary.html        # Résumé lisible humain
├── machine/
│   ├── entities.jsonl      # Données (format machine)
│   ├── events.jsonl        # Trail d'audit
│   └── mappings.json       # Schéma des données
└── proofs/
    ├── digests.json        # SHA-256 par fichier
    ├── merkle_root.txt     # Racine Merkle
    └── audit_chain.jsonl   # Chaîne d'audit immuable
```

### 6.8 Vérification Offline

1. Dézipper le bundle
2. Ouvrir `index.html` dans un navigateur
3. Cliquer sur "Vérifier l'intégrité"
4. Le script JavaScript vérifie chaque fichier localement

**Note**: Aucune connexion internet requise pour la vérification.

---

## 7. États de Workspace (Subscription States)

LabelOS utilise une machine d'états stricte pour gérer le cycle de vie des workspaces.

### 7.1 Les 6 États

```
┌─────────┐     ┌─────────┐     ┌─────────┐
│  DEMO   │     │  TRIAL  │────▶│  ACTIVE │
└─────────┘     └────┬────┘     └────┬────┘
    ↓                │               │
  [Isolation]        ▼               ▼
                ┌──────────┐   ┌──────────┐
                │SUSPENDED │◀──│ PAST_DUE │
                └────┬─────┘   └──────────┘
                     │
                     ▼
                ┌──────────┐
                │CANCELLED │
                └──────────┘
```

| État | Description | Durée max |
|------|-------------|-----------|
| **DEMO** | Sandbox isolé, ne peut pas convertir | 24h auto-delete |
| **TRIAL** | Période d'essai, peut upgrader | 3-14 jours |
| **ACTIVE** | Abonnement payé, accès complet | Illimité |
| **PAST_DUE** | Paiement échoué, période de grâce | 7 jours |
| **SUSPENDED** | Grâce expirée, lecture seule | 30 jours |
| **CANCELLED** | Annulé, données conservées | 30 jours |

### 7.2 Permissions par État

| État | Lecture | Écriture | Billing | Export | Invitations |
|------|---------|----------|---------|--------|-------------|
| DEMO | ✅ | ✅ | ❌ | ❌ | ❌ |
| TRIAL | ✅ | ✅ | ✅ | ❌ | ✅ (3 max) |
| ACTIVE | ✅ | ✅ | ✅ | ✅ | ✅ |
| PAST_DUE | ✅ | ✅ | ✅ | ✅ | ❌ |
| SUSPENDED | ✅ | ❌ | ✅ | ✅ | ❌ |
| CANCELLED | ✅ | ❌ | ✅ | ✅ | ❌ |

### 7.3 Vérifier l'état d'un workspace

```bash
curl "$API_URL/api/subscription/state" \
  -H "Authorization: Bearer $TOKEN"
```

**Réponse**:
```json
{
  "workspace_id": "uuid",
  "state": "ACTIVE",
  "tier": "pro",
  "trial_ends_at": null,
  "grace_period_ends_at": null,
  "is_demo": false,
  "is_internal": false,
  "max_users": 20,
  "max_artists": 100,
  "permissions": {
    "read": true,
    "write": true,
    "billing": true,
    "export": true
  }
}
```

### 7.4 Transitions Valides

| De | Vers | Déclencheur |
|----|------|-------------|
| TRIAL | ACTIVE | Paiement réussi |
| TRIAL | SUSPENDED | Trial expiré |
| TRIAL | CANCELLED | Abandon utilisateur |
| ACTIVE | PAST_DUE | Paiement échoué |
| ACTIVE | CANCELLED | Annulation volontaire |
| PAST_DUE | ACTIVE | Paiement régularisé |
| PAST_DUE | SUSPENDED | Grâce expirée |
| SUSPENDED | ACTIVE | Réactivation + paiement |
| SUSPENDED | CANCELLED | Abandon définitif |
| CANCELLED | ACTIVE | Réactivation (< 30 jours) |

**⚠️ DEMO ne peut JAMAIS transitionner.** Les workspaces DEMO sont complètement isolés.

### 7.5 Transition Manuelle (Admin)

```bash
curl -X POST "$API_URL/api/subscription/transition" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "target_state": "ACTIVE",
    "reason": "Support ticket #1234 - reactivation manuelle"
  }'
```

### 7.6 Actions par État

**DEMO expiré**:
- Cleanup automatique après 24h
- Données supprimées définitivement

**TRIAL expirant**:
1. Notification 3 jours avant
2. Notification 1 jour avant
3. Transition automatique vers SUSPENDED

**PAST_DUE**:
1. Email de relance immédiat
2. Relance J+3
3. Transition SUSPENDED à J+7

**SUSPENDED**:
1. Accès lecture seule
2. Export LCX toujours possible
3. Suppression données à J+30

---

## 8. Gestion des Abonnements (Stripe)

### 7.1 Plans disponibles

| Plan | Prix | Durée | Fonctionnalités |
|------|------|-------|-----------------|
| Trial | 0€ | 14 jours | Toutes (limité) |
| Starter | 29€/mois | Mensuel | 5 artistes, 10 projets |
| Pro | 79€/mois | Mensuel | Illimité, LCX, Support |
| Enterprise | Sur devis | Annuel | Custom, SLA, Dédié |

### 7.2 Vérifier un abonnement

```bash
curl "$API_URL/api/billing/subscription" \
  -H "Authorization: Bearer $TOKEN"
```

### 7.3 Gérer les webhooks Stripe

Les webhooks sont configurés sur `/api/billing/webhook`.

**Événements gérés**:
- `checkout.session.completed` → Activation abonnement
- `customer.subscription.updated` → Changement de plan
- `customer.subscription.deleted` → Annulation
- `invoice.payment_failed` → Échec paiement

---

## 8. Procédures d'Urgence

### 8.1 Utilisateur bloqué

1. Vérifier le statut du compte: `/admin/users/{id}`
2. Si `inactive`, réactiver via API
3. Si problème de mot de passe, déclencher reset:
   ```bash
   curl -X POST "$API_URL/api/auth/password-reset" \
     -H "Content-Type: application/json" \
     -d '{"email": "user@example.com"}'
   ```

### 8.2 Workspace inaccessible

1. Vérifier l'abonnement: `/api/billing/subscription`
2. Si expiré, rediriger vers `/pricing`
3. Si problème technique, vérifier les logs backend

### 8.3 Export LCX échoué

1. Vérifier le statut: `/api/exports/{job_id}`
2. Consulter les logs: `grep "export" /var/log/supervisor/backend.err.log`
3. Si erreur persistante, créer un nouveau job
4. Escalader si le problème persiste après 3 tentatives

### 8.4 Escalade

| Niveau | Délai | Contact |
|--------|-------|---------|
| L1 | Immédiat | Admin on-call |
| L2 | 15 min | Tech Lead |
| L3 | 30 min | CTO |

---

## 9. Maintenance Planifiée

### 9.1 Checklist quotidienne

- [ ] Vérifier health check API
- [ ] Consulter les logs d'erreur
- [ ] Vérifier les demandes d'approbation en attente
- [ ] Monitorer l'espace disque

### 9.2 Checklist hebdomadaire

- [ ] Revue des nouveaux utilisateurs
- [ ] Vérifier les abonnements expirés
- [ ] Analyser les métriques de performance
- [ ] Backup vérification (si applicable)

### 9.3 Checklist mensuelle

- [ ] Audit des accès utilisateurs
- [ ] Revue des exports LCX générés
- [ ] Mise à jour de la documentation si nécessaire
- [ ] Test de restauration (si applicable)

---

## 10. Contacts & Ressources

### 10.1 Documentation

| Document | Chemin |
|----------|--------|
| PRD | `/app/memory/PRD.md` |
| Doctrine | `/app/DOCTRINE.md` |
| UX Flows | `/app/UX_FLOWS.md` |
| Blueprint | `/app/BLUEPRINT_INTERFACE.md` |
| UI Kit | `/app/design/UI_KIT_DOCS.md` |

### 10.2 Endpoints clés

| Endpoint | Description |
|----------|-------------|
| `/api/health` | Health check |
| `/api/db/test` | Test DB |
| `/api/admin/*` | Admin APIs |
| `/api/billing/*` | Stripe APIs |
| `/api/exports/*` | LCX APIs |

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
