# LabelOS Runbook — User Onboarding

```
Version: 1.0
Classification: OPÉRATIONNEL — Procédure d'intégration
Dernière mise à jour: 2026-02-12
```

---

## 1. Vue d'ensemble

Ce runbook décrit les procédures d'onboarding pour les nouveaux utilisateurs et workspaces LabelOS.

---

## 2. Types d'Onboarding

| Type | Description | Responsable |
|------|-------------|-------------|
| **Nouveau Workspace** | Création d'un nouveau label | Sales/Admin |
| **Nouveau Membre** | Ajout à un workspace existant | Label Admin |
| **Migration** | Import depuis un autre système | Support |

---

## 3. Onboarding Nouveau Workspace

### 3.1 Parcours utilisateur

```
┌─────────────────────────────────────────────────────────┐
│            ONBOARDING NOUVEAU WORKSPACE                  │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  1. INSCRIPTION                                         │
│     └─▶ /register                                       │
│         • Email                                         │
│         • Mot de passe                                  │
│         • Nom                                           │
│                                                         │
│  2. CHOIX DU PLAN                                       │
│     └─▶ /pricing                                        │
│         • Trial (14j gratuit)                           │
│         • Starter (29€/mois)                            │
│         • Pro (79€/mois)                                │
│         • Enterprise (sur devis)                        │
│                                                         │
│  3. PAIEMENT (si plan payant)                           │
│     └─▶ Stripe Checkout                                 │
│         • Carte bancaire                                │
│         • Confirmation                                  │
│                                                         │
│  4. CRÉATION DU WORKSPACE                               │
│     └─▶ /create-workspace                               │
│         • Nom du label                                  │
│         • Mode (Commercial)                             │
│                                                         │
│  5. DASHBOARD                                           │
│     └─▶ /                                               │
│         • Premier accès                                 │
│         • Wizard de bienvenue (optionnel)               │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 3.2 Checklist Admin

**Avant l'onboarding** :
- [ ] Plan tarifaire défini
- [ ] Accord commercial signé (si Enterprise)
- [ ] Contact principal identifié

**Pendant l'onboarding** :
- [ ] Compte créé avec succès
- [ ] Paiement validé (si applicable)
- [ ] Workspace créé
- [ ] Premier login réussi

**Après l'onboarding** :
- [ ] Email de bienvenue envoyé
- [ ] Accès au Training Manual fourni
- [ ] Call de kickoff planifié (si Pro/Enterprise)
- [ ] Suivi à J+7 programmé

### 3.3 Email de bienvenue (Template)

```
Objet: Bienvenue sur LabelOS 🎵

Bonjour {NOM},

Votre espace de travail "{NOM_WORKSPACE}" est maintenant actif !

Voici vos premiers pas :

1. Connectez-vous : {URL_LOGIN}
2. Créez votre premier artiste
3. Consultez le guide de démarrage : {URL_TRAINING}

Ressources utiles :
- Handbook : {URL_HANDBOOK}
- Support : support@labelos.io

Des questions ? Répondez à cet email, nous sommes là pour vous aider.

L'équipe LabelOS
```

---

## 4. Onboarding Nouveau Membre

### 4.1 Parcours

```
┌─────────────────────────────────────────────────────────┐
│             ONBOARDING NOUVEAU MEMBRE                    │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  1. INVITATION (par Label Admin)                        │
│     └─▶ Admin > Membres > Inviter                       │
│         • Email du nouveau membre                       │
│         • Rôle initial                                  │
│                                                         │
│  2. EMAIL D'INVITATION                                  │
│     └─▶ Réception par le nouveau membre                 │
│         • Lien d'activation                             │
│         • Instructions                                  │
│                                                         │
│  3. ACTIVATION                                          │
│     └─▶ Création du mot de passe                        │
│         • Définir mot de passe                          │
│         • Accepter les conditions                       │
│                                                         │
│  4. PREMIER ACCÈS                                       │
│     └─▶ Dashboard du workspace                          │
│         • Vue selon le rôle                             │
│         • Accès aux fonctionnalités autorisées          │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 4.2 Invitation via Admin

**Procédure Label Admin** :

1. Aller dans **Admin > Membres**
2. Cliquer sur **"Inviter un membre"**
3. Renseigner :
   - Email : adresse du nouveau membre
   - Rôle : sélectionner le rôle approprié
4. Cliquer sur **"Envoyer l'invitation"**

**Rôles disponibles** :

| Rôle | Cas d'usage |
|------|-------------|
| Manager | Directeur artistique, A&R |
| Team Member | Assistant, coordinateur |
| External | Consultant, avocat, comptable |

### 4.3 Checklist Label Admin

**Avant l'invitation** :
- [ ] Besoin métier identifié
- [ ] Rôle approprié déterminé
- [ ] Email du nouveau membre confirmé

**Après l'invitation** :
- [ ] Invitation envoyée confirmée
- [ ] Nouveau membre a activé son compte
- [ ] Briefing interne effectué
- [ ] Accès aux documents partagés si nécessaire

### 4.4 Email d'invitation (Template système)

```
Objet: Vous êtes invité à rejoindre {NOM_WORKSPACE} sur LabelOS

Bonjour,

{NOM_ADMIN} vous invite à rejoindre l'espace de travail "{NOM_WORKSPACE}" sur LabelOS.

Votre rôle : {ROLE}

Pour accepter l'invitation :
{LIEN_ACTIVATION}

Ce lien expire dans 7 jours.

À bientôt sur LabelOS !
```

---

## 5. Onboarding Migration

### 5.1 Prérequis

- Export des données de l'ancien système
- Mapping des données défini
- Fenêtre de migration planifiée

### 5.2 Procédure

```
┌─────────────────────────────────────────────────────────┐
│              MIGRATION VERS LABELOS                      │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  PHASE 1 : PRÉPARATION (1-2 semaines avant)             │
│  ─────────────────────────────────────────              │
│  □ Audit des données existantes                         │
│  □ Définition du mapping                                │
│  □ Création du workspace LabelOS                        │
│  □ Test d'import sur environnement de test              │
│                                                         │
│  PHASE 2 : MIGRATION (Jour J)                           │
│  ─────────────────────────────────────────              │
│  □ Export final de l'ancien système                     │
│  □ Import dans LabelOS                                  │
│  □ Vérification de l'intégrité                          │
│  □ Tests fonctionnels                                   │
│                                                         │
│  PHASE 3 : VALIDATION (J+1 à J+7)                       │
│  ─────────────────────────────────────────              │
│  □ Formation des utilisateurs                           │
│  □ Période de double-run (optionnel)                    │
│  □ Correction des anomalies                             │
│  □ Validation finale                                    │
│                                                         │
│  PHASE 4 : CLÔTURE (J+7 à J+14)                         │
│  ─────────────────────────────────────────              │
│  □ Désactivation de l'ancien système                    │
│  □ Archive des anciennes données                        │
│  □ Documentation de la migration                        │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 5.3 Mapping de données

| Donnée source | Donnée LabelOS | Notes |
|---------------|----------------|-------|
| Artiste.nom | artist.stage_name | |
| Artiste.email | artist.contact_email | |
| Projet.titre | project.title | |
| Projet.statut | project.status | Mapper les valeurs |
| Contrat.* | contract.* | |
| Budget.* | budget.* | |

### 5.4 Script d'import (exemple)

```python
# /app/backend/scripts/migration_import.py

import json
from pymongo import MongoClient

def import_artists(source_file, db):
    with open(source_file) as f:
        artists = json.load(f)
    
    for artist in artists:
        # Mapper les champs
        labelos_artist = {
            "stage_name": artist.get("nom"),
            "legal_name": artist.get("nom_legal"),
            "contact_email": artist.get("email"),
            "main_genre": artist.get("genre"),
            "tenant_id": TARGET_TENANT_ID,
            # ... autres champs
        }
        db.artists.insert_one(labelos_artist)
```

---

## 6. Formation Post-Onboarding

### 6.1 Parcours de formation recommandé

| Jour | Activité | Durée |
|------|----------|-------|
| J+0 | Prise en main (Module 1) | 45 min |
| J+1 | Gestion artistes (Module 2) | 60 min |
| J+2 | Gestion projets (Module 3) | 60 min |
| J+3 | Finance (Module 4) | 45 min |
| J+4 | Juridique & LCX (Module 5-6) | 75 min |
| J+5 | Administration (Module 7) | 30 min |

### 6.2 Ressources de formation

| Ressource | Lien |
|-----------|------|
| Training Manual | `/app/TRAINING_MANUAL.md` |
| Handbook | `/app/HANDBOOK.md` |
| Videos (si dispo) | {URL_VIDEOS} |
| FAQ | {URL_FAQ} |

### 6.3 Support onboarding

**Canal dédié** : onboarding@labelos.io

**SLA onboarding** :
- Réponse < 4h en heures ouvrées
- Call de support inclus (Pro/Enterprise)

---

## 7. Suivi Post-Onboarding

### 7.1 Check-ins recommandés

| Timing | Action |
|--------|--------|
| J+1 | Email de suivi automatique |
| J+7 | Call de check-in (Pro/Enterprise) |
| J+14 | Enquête de satisfaction |
| J+30 | Revue d'adoption |

### 7.2 Métriques d'adoption

| Métrique | Cible |
|----------|-------|
| Premier artiste créé | < 24h |
| Premier projet créé | < 72h |
| Nombre de logins J+7 | ≥ 5 |
| Fonctionnalités utilisées | ≥ 3 cockpits |

### 7.3 Email de suivi J+7 (Template)

```
Objet: Comment se passe votre première semaine sur LabelOS ?

Bonjour {NOM},

Vous utilisez LabelOS depuis une semaine maintenant. 
Comment ça se passe ?

Vos statistiques :
- Artistes créés : {N_ARTISTS}
- Projets en cours : {N_PROJECTS}
- Documents ajoutés : {N_DOCS}

Besoin d'aide pour aller plus loin ?
- Consultez notre Training Manual
- Répondez à cet email pour poser vos questions

Bonne continuation !

L'équipe LabelOS
```

---

## 8. Dépannage Onboarding

### 8.1 Problèmes fréquents

| Problème | Solution |
|----------|----------|
| Email d'invitation non reçu | Vérifier spam, renvoyer |
| Lien d'activation expiré | Générer nouveau lien |
| Paiement échoué | Vérifier carte, contacter Stripe |
| Workspace non créé | Vérifier paiement, créer manuellement |

### 8.2 Renvoyer une invitation

**Via Admin Panel** :
1. Admin > Membres
2. Trouver l'invitation en attente
3. Cliquer sur "Renvoyer"

**Via API** :
```bash
curl -X POST "$API_URL/api/workspaces/{ws_id}/invitations/{inv_id}/resend" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
