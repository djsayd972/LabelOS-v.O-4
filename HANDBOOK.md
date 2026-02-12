# LabelOS — Product Handbook

```
Version: 1.0
Dernière mise à jour: 2026-02-12
Classification: PUBLIC — Destiné aux équipes et utilisateurs
```

---

## Préface

Bienvenue dans le Handbook LabelOS.

Ce document est la référence centrale pour comprendre LabelOS : sa mission, son fonctionnement, ses principes et son utilisation. Il s'adresse à tous — équipes internes, nouveaux collaborateurs, et partenaires.

LabelOS n'est pas un simple logiciel. C'est une **infrastructure culturelle** conçue pour durer.

---

## Partie 1 : Vision & Mission

### 1.1 Ce qu'est LabelOS

LabelOS est un **système d'exploitation pour labels musicaux indépendants**.

Il centralise et sécurise l'ensemble des opérations d'un label :
- Gestion des artistes et de leur catalogue
- Suivi des projets musicaux
- Administration financière (budgets, dépenses)
- Gestion juridique (contrats, droits)
- Communication interne
- Export certifié des données (LCX)

### 1.2 Notre mission

> **Donner aux labels indépendants les outils des majors, sans en subir les contraintes.**

Nous croyons que :
- Les données d'un label lui appartiennent souverainement
- La technologie doit servir la création, pas l'inverse
- La transparence et l'auditabilité sont des droits, pas des privilèges

### 1.3 Les principes fondateurs (La Doctrine)

LabelOS repose sur cinq principes non-négociables :

| Principe | Description |
|----------|-------------|
| **Souveraineté** | Vos données vous appartiennent. Export garanti. |
| **Résilience** | Le système doit survivre aux individus. |
| **Auditabilité** | Chaque action est tracée et vérifiable. |
| **Simplicité** | Un outil complexe est un outil inutilisé. |
| **Pérennité** | Construit pour 10 ans, pas 10 mois. |

---

## Partie 2 : Architecture Fonctionnelle

### 2.1 Les Cockpits

LabelOS est organisé en **cockpits** — des espaces de travail spécialisés.

```
┌─────────────────────────────────────────────────────────┐
│                    LabelOS Shell                         │
├──────────┬──────────┬──────────┬──────────┬─────────────┤
│  Label   │ Artistes │ Projets  │ Finance  │   Legal     │
│ Cockpit  │ Cockpit  │ Cockpit  │ Cockpit  │   Cockpit   │
├──────────┴──────────┴──────────┴──────────┴─────────────┤
│                   Communication                          │
├─────────────────────────────────────────────────────────┤
│                   Admin / LCX                            │
└─────────────────────────────────────────────────────────┘
```

#### Label Cockpit (Dashboard)
- Vue d'ensemble du label
- Statistiques clés
- Activité récente
- Accès rapide aux actions fréquentes

#### Artistes Cockpit
- Fiches artistes complètes
- Biographies, contacts, réseaux sociaux
- Historique des projets
- Documents associés

#### Projets Cockpit
- Cycle de vie des projets (planification → production → terminé)
- Documents et livrables
- Timeline et jalons
- Budget associé

#### Finance Cockpit
- Budgets par projet ou global
- Suivi des dépenses
- Workflow d'approbation
- Rapports et exports

#### Legal Cockpit
- Contrats et avenants
- Dates d'expiration et alertes
- Coffre-fort juridique
- Export certifié pour audit

#### Communication
- Fil d'actualités interne
- Notes et mentions
- Notifications

#### Admin / LCX
- Gestion des membres
- Configuration du workspace
- Exports certifiés LCX

### 2.2 Le Multi-tenant

LabelOS est **multi-tenant** : chaque label (workspace) est isolé des autres.

```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   Label A       │  │   Label B       │  │   Label C       │
│   (tenant_1)    │  │   (tenant_2)    │  │   (tenant_3)    │
│                 │  │                 │  │                 │
│  - 5 artistes   │  │  - 12 artistes  │  │  - 3 artistes   │
│  - 8 projets    │  │  - 25 projets   │  │  - 5 projets    │
│  - 3 membres    │  │  - 8 membres    │  │  - 2 membres    │
└─────────────────┘  └─────────────────┘  └─────────────────┘
         │                   │                   │
         └───────────────────┴───────────────────┘
                            │
                    ┌───────────────┐
                    │   LabelOS     │
                    │   Platform    │
                    └───────────────┘
```

**Garanties d'isolation** :
- Aucun utilisateur ne peut accéder aux données d'un autre tenant
- Les exports LCX ne contiennent que les données du tenant concerné
- Les recherches sont automatiquement filtrées par tenant

### 2.3 Les Rôles

| Rôle | Accès | Cas d'usage |
|------|-------|-------------|
| **Label Admin** | Total sur le workspace | Fondateur, gérant |
| **Manager** | CRUD complet | Directeur artistique, A&R |
| **Team Member** | Lecture + création | Assistant, stagiaire |
| **External** | Lecture limitée | Avocat, comptable externe |

---

## Partie 3 : Fonctionnalités Clés

### 3.1 Gestion des Artistes

**Créer un artiste** :
1. Aller dans Artistes > Nouvel artiste
2. Renseigner : Nom de scène, nom légal, genre principal
3. Ajouter les informations de contact
4. Uploader une photo (optionnel)
5. Sauvegarder

**Informations d'un artiste** :
- Identité (nom de scène, nom légal)
- Contact (email, téléphone)
- Réseaux sociaux
- Genre musical principal
- Biographie
- Documents associés
- Projets liés

### 3.2 Gestion des Projets

**Cycle de vie d'un projet** :

```
┌──────────┐    ┌────────────┐    ┌───────────┐    ┌──────────┐
│ Planning │ →  │ Production │ →  │ Completed │    │ On Hold  │
└──────────┘    └────────────┘    └───────────┘    └──────────┘
     │                                                   ↑
     └───────────────────────────────────────────────────┘
```

**Types de projets** :
- Album
- EP
- Single
- Compilation
- Remix
- Autre

**Créer un projet** :
1. Aller dans Projets > Nouveau projet
2. Titre, type, artiste associé
3. Date de sortie prévue
4. Budget initial (optionnel)
5. Sauvegarder

### 3.3 Gestion Financière

**Budgets** :
- Un budget est associé à un projet ou au label global
- Montant total défini à la création
- Suivi des dépenses en temps réel
- Alertes de dépassement

**Dépenses** :
- Enregistrement manuel ou import
- Catégorisation (studio, marketing, juridique, etc.)
- Workflow d'approbation selon le montant
- Pièces justificatives attachées

**Workflow d'approbation** :

```
┌──────────┐    ┌──────────┐    ┌──────────┐
│ Pending  │ →  │ Approved │    │ Rejected │
└──────────┘    └──────────┘    └──────────┘
     │               ↑               ↑
     └───────────────┴───────────────┘
        (Label Admin ou Manager)
```

### 3.4 Gestion Juridique

**Types de contrats** :
- Contrat d'artiste
- Contrat de licence
- Contrat de distribution
- Accord de confidentialité
- Autre

**Coffre-fort juridique** :
- Stockage sécurisé des documents
- Versioning automatique
- Alertes d'expiration
- Export certifié pour audit

### 3.5 Export Certifié (LCX)

**LCX = LabelOS Certified Export**

Un export LCX est un bundle ZIP contenant :
- Toutes vos données en JSON
- Un manifeste signé
- Une empreinte cryptographique (Merkle root)

**Pourquoi LCX ?**
- Preuve légale de l'état de vos données à un instant T
- Portabilité totale (quitter LabelOS sans perte)
- Audit externe sans accès à la plateforme
- Conformité RGPD (droit à la portabilité)

**Créer un export LCX** :
1. Aller dans Admin > Exports
2. Cliquer sur "Nouvel export"
3. Attendre la génération (quelques minutes)
4. Télécharger le ZIP
5. Vérifier l'intégrité si nécessaire

---

## Partie 4 : Abonnements & Facturation

### 4.1 Plans disponibles

| Plan | Prix | Idéal pour |
|------|------|------------|
| **Trial** | Gratuit (14j) | Découverte |
| **Starter** | 29€/mois | Petit label, solo |
| **Pro** | 79€/mois | Label établi |
| **Enterprise** | Sur devis | Structure importante |

### 4.2 Fonctionnalités par plan

| Fonctionnalité | Trial | Starter | Pro | Enterprise |
|----------------|-------|---------|-----|------------|
| Artistes | 3 | 5 | Illimité | Illimité |
| Projets | 5 | 10 | Illimité | Illimité |
| Membres | 2 | 3 | 10 | Illimité |
| Export LCX | 1 | 3/mois | Illimité | Illimité |
| Support | Email | Email | Prioritaire | Dédié |
| SLA | - | - | - | ✓ |

### 4.3 Paiement

- Paiement sécurisé par Stripe
- Carte bancaire uniquement
- Facturation mensuelle ou annuelle
- Annulation possible à tout moment

---

## Partie 5 : Gouvernance & Doctrine

### 5.1 Les 5 Principes Fondateurs

LabelOS repose sur une doctrine immuable qui guide toutes les décisions :

| Principe | Description | Implication |
|----------|-------------|-------------|
| **Souveraineté** | Vos données vous appartiennent | Export garanti, pas de lock-in |
| **Résilience** | Le système survit aux individus | Documentation, procédures, traçabilité |
| **Auditabilité** | Chaque action est traçable | Log immuable, exports certifiés |
| **Simplicité** | Un outil complexe est inutilisé | UX épurée, fonctions essentielles |
| **Pérennité** | Construit pour 10 ans | Architecture stable, formats ouverts |

### 5.2 Ce que LabelOS N'est PAS

- ❌ Une plateforme sociale
- ❌ Un marché public
- ❌ Un juge artistique
- ❌ Un outil de surveillance
- ❌ Une prison à données

### 5.3 Neutralité Structurelle

LabelOS ne juge pas :
- La qualité artistique des œuvres
- La valeur économique des projets
- Les stratégies commerciales des labels
- Les décisions créatives

**LabelOS enregistre. Il ne décide pas.**

### 5.4 Traçabilité Avant Visibilité

L'industrie musicale a historiquement privilégié la vitrine avant la preuve. LabelOS inverse cet ordre :

```
1. Preuve          ← Priorité maximale
2. Traçabilité
3. Responsabilité
4. Visibilité      ← Priorité minimale
```

### 5.5 IA Assistée, Jamais Décisionnaire

L'intelligence artificielle dans LabelOS :
- ✅ Assiste
- ✅ Suggère
- ✅ Organise
- ❌ Ne décide jamais
- ❌ Ne remplace pas la responsabilité humaine

### 5.6 Anti-Capture

LabelOS refuse toute architecture qui rendrait les utilisateurs captifs :
- Formats ouverts
- Migration toujours possible
- Sortie sans pénalité technique
- Absence de verrou contractuel

> **Un outil qui empêche de partir n'est pas une infrastructure, c'est une prison.**

---

## Partie 6 : Sécurité & Confidentialité

### 6.1 Sécurité des données

- **Chiffrement** : TLS 1.3 en transit, AES-256 au repos
- **Authentification** : JWT avec expiration courte (15 min access, 7 jours refresh)
- **Mots de passe** : Hachage bcrypt, minimum 8 caractères
- **Sessions** : Révocation possible, audit des connexions

### 6.2 Isolation Multi-Tenant

```
┌─────────────────────────────────────────────────────────┐
│                 ISOLATION STRICTE                        │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Workspace A          Workspace B          Workspace C  │
│  ┌──────────┐         ┌──────────┐         ┌──────────┐│
│  │ Données  │    ✗    │ Données  │    ✗    │ Données  ││
│  │    A     │◀───────▶│    B     │◀───────▶│    C     ││
│  └──────────┘         └──────────┘         └──────────┘│
│                                                         │
│  Aucun accès croisé possible                           │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**Garanties** :
- Chaque requête est filtrée par `tenant_id`
- Middleware de validation sur TOUTES les routes
- Exports LCX isolés par tenant
- Recherche automatiquement scopée

### 6.3 Audit Log Immuable

Chaque action significative est enregistrée dans un log immuable :

```json
{
  "id": "uuid",
  "action": "ARTIST_CREATED",
  "user_id": "user_uuid",
  "workspace_id": "tenant_uuid",
  "timestamp": "2026-02-12T10:30:00Z",
  "before_state": null,
  "after_state": {"name": "DJ Test", "genre": "House"},
  "hash": "sha256...",
  "prev_hash": "sha256_previous...",
  "immutable": true
}
```

**Caractéristiques** :
- Append-only (aucune modification possible)
- Chaîne cryptographique (détection de tampering)
- Rétention 7 ans (conformité SOX)
- Export certifié via LCX

### 6.4 Conformité

| Réglementation | Support LabelOS |
|----------------|-----------------|
| **RGPD** | Droit d'accès, rectification, suppression, portabilité |
| **SOX** | Audit log immuable, chaîne de preuve |
| **SACEM/SABAM** | Exports certifiés format collecting society |

### 6.5 Signalement d'incident

En cas de suspicion de faille de sécurité :
1. Ne pas tenter d'exploiter la faille
2. Contacter immédiatement security@labelos.io
3. Décrire précisément le problème observé
4. Ne pas divulguer publiquement

---

## Partie 6 : Support & Assistance

### 6.1 Canaux de support

| Canal | Disponibilité | Délai de réponse |
|-------|---------------|------------------|
| Email (support@labelos.io) | 24/7 | < 24h |
| Chat in-app | Heures ouvrées | < 2h |
| Téléphone (Pro/Enterprise) | Heures ouvrées | Immédiat |

### 6.2 Ressources d'aide

- **Ce Handbook** : Vue d'ensemble complète
- **Training Manual** : Guides pas à pas
- **FAQ** : Questions fréquentes
- **Changelog** : Nouveautés et mises à jour

### 6.3 Feedback

Vos retours sont essentiels. Utilisez :
- Le bouton feedback dans l'application
- L'email feedback@labelos.io
- Les enquêtes de satisfaction périodiques

---

## Partie 8 : Glossaire

| Terme | Définition |
|-------|------------|
| **Cockpit** | Espace de travail spécialisé par métier dans LabelOS |
| **LCX** | LabelOS Certified Export — Bundle de données certifié avec intégrité cryptographique |
| **Tenant** | Un workspace/label isolé dans la plateforme |
| **Workspace** | Espace de travail d'un label (synonyme de tenant) |
| **RBAC** | Role-Based Access Control — Contrôle d'accès par rôle à 3 niveaux |
| **Merkle Root** | Empreinte cryptographique d'un ensemble de données pour vérification d'intégrité |
| **Subscription State** | État du cycle de vie d'un workspace (DEMO, TRIAL, ACTIVE, etc.) |
| **Audit Log** | Journal immuable de toutes les actions significatives |
| **Redaction Mode** | Niveau de masquage des données personnelles dans les exports |
| **Grace Period** | Période de grâce (7 jours) après échec de paiement |
| **Event Bus** | Système de publication/souscription pour les événements système |
| **SOX** | Sarbanes-Oxley Act — Réglementation américaine sur l'audit financier |
| **SACEM** | Société des Auteurs, Compositeurs et Éditeurs de Musique |
| **SABAM** | Société belge des Auteurs, Compositeurs et Éditeurs |
| **DSP** | Digital Service Provider — Plateforme de streaming (Spotify, Apple Music, etc.) |
| **PII** | Personally Identifiable Information — Données personnelles identifiantes |
| **Hash Chain** | Chaîne de hachages cryptographiques pour garantir l'intégrité |

---

## Annexes

### A. Raccourcis clavier

| Raccourci | Action |
|-----------|--------|
| `Ctrl/Cmd + K` | Recherche rapide |
| `Ctrl/Cmd + N` | Nouvelle entrée |
| `Escape` | Fermer le modal |

### B. Limites techniques

| Élément | Limite |
|---------|--------|
| Taille fichier upload | 50 MB |
| Nom de fichier | 255 caractères |
| Champs texte | 10 000 caractères |

### C. Navigateurs supportés

- Chrome 90+
- Firefox 90+
- Safari 14+
- Edge 90+

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
