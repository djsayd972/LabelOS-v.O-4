# LabelOS — Training Manual

```
Version: 1.0
Dernière mise à jour: 2026-02-12
Classification: FORMATION — Guide d'apprentissage progressif
```

---

## Introduction

Ce manuel de formation vous guide pas à pas dans la maîtrise de LabelOS. Il est structuré en modules progressifs, du débutant à l'expert.

**Durée estimée** : 4-6 heures pour le parcours complet

**Prérequis** : Aucun (compte LabelOS requis pour les exercices)

---

## Module 1 : Prise en Main (45 min)

### 1.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Vous connecter à LabelOS
- [ ] Naviguer dans l'interface
- [ ] Comprendre la structure des cockpits
- [ ] Personnaliser votre profil

### 1.2 Première connexion

**Étape 1 : Accéder à LabelOS**
1. Ouvrir votre navigateur (Chrome recommandé)
2. Aller sur l'URL de votre instance LabelOS
3. Cliquer sur "Se connecter"

**Étape 2 : S'authentifier**
1. Entrer votre email
2. Entrer votre mot de passe
3. Cliquer sur "Sign In"

**Étape 3 : Premier écran**
- Vous arrivez sur le **Dashboard** (Cockpit Label)
- C'est votre page d'accueil

### 1.3 L'interface LabelOS

```
┌─────────────────────────────────────────────────────────────┐
│ [Logo]  LabelOS                    [Notifications] [Profil] │ ← TopBar
├─────────────┬───────────────────────────────────────────────┤
│             │                                               │
│  Dashboard  │                                               │
│  Artistes   │           Zone de contenu                     │
│  Projets    │                                               │
│  Documents  │           (change selon le cockpit)           │
│  Finance    │                                               │
│  Legal      │                                               │
│             │                                               │
│  ─────────  │                                               │
│  Admin      │                                               │
│             │                                               │
└─────────────┴───────────────────────────────────────────────┘
     ↑ Sidebar                      ↑ Content Area
```

**La Sidebar** (menu latéral) :
- Navigation entre les cockpits
- Toujours visible
- Cliquez pour changer de section

**La TopBar** (barre supérieure) :
- Logo et nom du workspace
- Notifications (cloche)
- Menu profil (avatar)

**La Zone de Contenu** :
- Affiche le cockpit sélectionné
- S'adapte à chaque section

### 1.4 Exercice pratique #1

**Objectif** : Explorer l'interface

1. Cliquez sur chaque élément de la sidebar
2. Observez comment la zone de contenu change
3. Cliquez sur votre avatar en haut à droite
4. Explorez les options du menu profil

**Temps estimé** : 5 minutes

---

## Module 2 : Gestion des Artistes (60 min)

### 2.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Créer une fiche artiste
- [ ] Modifier les informations d'un artiste
- [ ] Rechercher et filtrer les artistes
- [ ] Supprimer un artiste (avec précaution)

### 2.2 Créer un artiste

**Chemin** : Sidebar > Artistes > Bouton "Nouvel artiste"

**Étape 1 : Informations de base**
| Champ | Obligatoire | Description |
|-------|-------------|-------------|
| Nom de scène | Oui | Le nom artistique |
| Nom légal | Non | Nom civil complet |
| Genre principal | Oui | Style musical dominant |
| Pays | Non | Pays de résidence |

**Étape 2 : Contact**
| Champ | Description |
|-------|-------------|
| Email | Email de contact |
| Téléphone | Numéro avec indicatif |
| Adresse | Adresse postale |

**Étape 3 : Réseaux sociaux**
- Instagram, Spotify, YouTube, etc.
- Format : URL complète

**Étape 4 : Sauvegarder**
- Cliquer sur "Créer" ou "Sauvegarder"
- L'artiste apparaît dans la liste

### 2.3 Modifier un artiste

1. Aller dans la liste des artistes
2. Cliquer sur l'artiste concerné
3. Cliquer sur l'icône "Modifier" (crayon)
4. Effectuer les changements
5. Sauvegarder

### 2.4 Rechercher un artiste

**Barre de recherche** :
- Tapez le nom de scène ou nom légal
- Les résultats s'affichent en temps réel

**Filtres** :
- Par statut (actif/inactif)
- Par genre musical
- Par date d'ajout

### 2.5 Exercice pratique #2

**Objectif** : Créer votre premier artiste

1. Allez dans Artistes
2. Cliquez sur "Nouvel artiste"
3. Créez un artiste fictif :
   - Nom de scène : "DJ Test"
   - Genre : "Electronic"
   - Email : test@example.com
4. Sauvegardez
5. Retrouvez-le dans la liste
6. Modifiez son genre en "House"
7. Sauvegardez à nouveau

**Temps estimé** : 10 minutes

---

## Module 3 : Gestion des Projets (60 min)

### 3.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Créer un projet musical
- [ ] Associer un projet à un artiste
- [ ] Gérer le cycle de vie d'un projet
- [ ] Attacher des documents à un projet

### 3.2 Créer un projet

**Chemin** : Sidebar > Projets > Bouton "Nouveau projet"

**Informations requises** :

| Champ | Obligatoire | Description |
|-------|-------------|-------------|
| Titre | Oui | Nom du projet |
| Type | Oui | Album, EP, Single, etc. |
| Artiste | Oui | Artiste principal |
| Date de sortie | Non | Date prévue |
| Description | Non | Notes sur le projet |

### 3.3 Cycle de vie d'un projet

```
┌────────────┐
│  PLANNING  │ → Projet en préparation, pas encore démarré
└─────┬──────┘
      ↓
┌────────────┐
│ PRODUCTION │ → Travail en cours (studio, mix, master)
└─────┬──────┘
      ↓
┌────────────┐
│ COMPLETED  │ → Projet terminé et sorti
└────────────┘
```

**Changer le statut** :
1. Ouvrir le projet
2. Cliquer sur le badge de statut
3. Sélectionner le nouveau statut
4. Confirmer

### 3.4 Documents de projet

Chaque projet peut avoir des documents attachés :
- Contrats
- Artwork
- Press kit
- Audio masters
- Factures

**Ajouter un document** :
1. Ouvrir le projet
2. Section "Documents"
3. Cliquer sur "Ajouter"
4. Sélectionner le fichier
5. Choisir la catégorie

### 3.5 Exercice pratique #3

**Objectif** : Créer un projet complet

1. Créez un artiste "Maria Nova" (Pop)
2. Créez un projet :
   - Titre : "Premier Album"
   - Type : Album
   - Artiste : Maria Nova
   - Date : Dans 6 mois
3. Passez le statut à "Production"
4. Ajoutez une note : "Mix prévu en studio X"

**Temps estimé** : 15 minutes

---

## Module 4 : Finance & Budgets (45 min)

### 4.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Créer un budget
- [ ] Enregistrer une dépense
- [ ] Comprendre le workflow d'approbation
- [ ] Lire les rapports financiers

### 4.2 Créer un budget

**Chemin** : Sidebar > Finance > Onglet Budgets > "Nouveau budget"

| Champ | Description |
|-------|-------------|
| Nom | Ex: "Budget Album 2026" |
| Montant total | Enveloppe budgétaire |
| Projet associé | Optionnel |
| Description | Notes |

### 4.3 Enregistrer une dépense

**Chemin** : Finance > "Nouvelle dépense"

| Champ | Description |
|-------|-------------|
| Description | Nature de la dépense |
| Montant | En euros |
| Catégorie | Studio, Marketing, etc. |
| Budget | À imputer sur quel budget |
| Date | Date de la dépense |
| Justificatif | Facture, reçu (optionnel) |

### 4.4 Workflow d'approbation

Selon votre rôle et le montant :

| Montant | Approbation requise |
|---------|---------------------|
| < 100€ | Automatique |
| 100€ - 1000€ | Manager |
| > 1000€ | Label Admin |

**États d'une dépense** :
- `Pending` : En attente d'approbation
- `Approved` : Validée
- `Rejected` : Refusée

### 4.5 Exercice pratique #4

**Objectif** : Gérer un budget

1. Créez un budget "Marketing Q1" de 5000€
2. Enregistrez 3 dépenses :
   - Publicité Instagram : 500€
   - Flyers : 200€
   - Vidéo promo : 1500€
3. Vérifiez le pourcentage consommé
4. (Si Manager/Admin) Approuvez les dépenses en attente

**Temps estimé** : 15 minutes

---

## Module 5 : Juridique & Contrats (45 min)

### 5.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Créer un contrat
- [ ] Gérer les alertes d'expiration
- [ ] Utiliser le coffre-fort juridique
- [ ] Exporter pour audit

### 5.2 Créer un contrat

**Chemin** : Sidebar > Legal > "Nouveau contrat"

| Champ | Description |
|-------|-------------|
| Titre | Nom du contrat |
| Type | Artiste, Licence, Distribution |
| Partie | Nom du co-contractant |
| Date de début | Entrée en vigueur |
| Date de fin | Expiration |
| Document | Fichier PDF/Word |

### 5.3 Alertes d'expiration

LabelOS vous alerte automatiquement :
- **30 jours avant** : Notification jaune
- **7 jours avant** : Notification orange
- **Expiré** : Notification rouge

Les alertes apparaissent :
- Sur le Dashboard
- Dans le cockpit Legal
- Par email (si activé)

### 5.4 Coffre-fort juridique

Le coffre-fort est un espace sécurisé pour :
- Les contrats originaux signés
- Les documents sensibles
- Les preuves légales

**Accès** : Legal > Coffre-fort

### 5.5 Exercice pratique #5

**Objectif** : Gérer un contrat

1. Créez un contrat :
   - Titre : "Contrat Artiste DJ Test"
   - Type : Contrat d'artiste
   - Partie : DJ Test
   - Durée : 2 ans à partir d'aujourd'hui
2. Ajoutez une note
3. Vérifiez qu'il apparaît dans la liste

**Temps estimé** : 10 minutes

---

## Module 6 : Export Certifié LCX (30 min)

### 6.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Comprendre ce qu'est un export LCX
- [ ] Créer un export
- [ ] Vérifier l'intégrité d'un export
- [ ] Utiliser un export pour un audit

### 6.2 Qu'est-ce que LCX ?

**LCX = LabelOS Certified Export**

C'est un fichier ZIP contenant :
```
export_lcx_2026-02-12.zip
├── manifest.json       ← Métadonnées et signature
├── artists.json        ← Données artistes
├── projects.json       ← Données projets
├── documents.json      ← Métadonnées documents
├── budgets.json        ← Budgets
├── expenses.json       ← Dépenses
├── contracts.json      ← Contrats
└── checksum.txt        ← Empreinte Merkle
```

### 6.3 Créer un export

**Chemin** : Admin > Exports > "Nouvel export"

1. Cliquez sur "Nouvel export"
2. Attendez la génération (1-5 minutes)
3. Le statut passe à "Terminé"
4. Téléchargez le ZIP

### 6.4 Vérifier l'intégrité

1. Dans la liste des exports, cliquez sur l'icône "œil"
2. LabelOS vérifie automatiquement le Merkle root
3. Résultat : ✅ Valide ou ❌ Invalide

### 6.5 Cas d'usage

| Situation | Action LCX |
|-----------|------------|
| Audit comptable | Fournir l'export au cabinet |
| Litige juridique | Prouver l'état des données à une date |
| Migration | Exporter avant de quitter LabelOS |
| Backup | Archive périodique |

### 6.6 Exercice pratique #6

**Objectif** : Créer et vérifier un export

1. Allez dans Admin > Exports
2. Créez un nouvel export
3. Attendez qu'il soit "Terminé"
4. Cliquez sur l'icône de vérification
5. Confirmez que l'export est valide
6. Téléchargez-le sur votre ordinateur
7. Dézippez et explorez le contenu

**Temps estimé** : 10 minutes

---

## Module 7 : Administration (30 min)

### 7.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Inviter un nouveau membre
- [ ] Gérer les rôles
- [ ] Consulter les logs d'activité
- [ ] Gérer l'abonnement

### 7.2 Inviter un membre

**Chemin** : Admin > Membres > "Inviter"

1. Entrez l'email du nouveau membre
2. Choisissez son rôle initial
3. Cliquez sur "Inviter"
4. Le membre reçoit un email d'invitation

### 7.3 Modifier un rôle

1. Admin > Membres
2. Trouvez le membre
3. Cliquez sur "Modifier"
4. Changez le rôle
5. Sauvegardez

### 7.4 Logs d'activité

Chaque action est enregistrée :
- Qui a fait quoi
- Quand
- Sur quel objet

**Consulter** : Admin > Logs (si disponible selon plan)

### 7.5 Exercice pratique #7

**Objectif** : Administrer votre workspace

1. Allez dans Admin > Membres
2. Consultez la liste des membres
3. (Si Admin) Simulez l'invitation d'un membre test
4. Explorez les options d'administration

**Temps estimé** : 10 minutes

---

## Module 8 : Fonctionnalités Avancées (45 min)

### 8.1 Objectifs d'apprentissage

À la fin de ce module, vous saurez :
- [ ] Utiliser l'assistant IA
- [ ] Configurer les notifications
- [ ] Comprendre les états de workspace
- [ ] Utiliser les cockpits par rôle

### 8.2 L'Assistant IA

LabelOS intègre un assistant IA (Claude Sonnet 4.5) pour vous aider.

**Accès** : Bouton "Assistant IA" en bas à droite

**Capacités** :
- Répondre à vos questions sur LabelOS
- Analyser vos données (tâches, releases, artistes)
- Suggérer des actions prioritaires
- Fournir de l'aide contextuelle

**Exemples de questions** :
- "Quelles sont mes tâches urgentes ?"
- "Résume l'activité de mon workspace cette semaine"
- "Comment créer un budget ?"

**Limitations** :
- L'IA suggère, elle ne décide jamais
- Les réponses sont en français
- Historique conservé par conversation

### 8.3 Les États de Workspace

Votre workspace traverse différents états :

| État | Signification | Actions possibles |
|------|---------------|-------------------|
| **DEMO** | Mode découverte | Explorer, pas d'upgrade possible |
| **TRIAL** | Période d'essai | Tout sauf exports certifiés |
| **ACTIVE** | Abonnement actif | Toutes fonctionnalités |
| **PAST_DUE** | Paiement en retard | Grâce de 7 jours |
| **SUSPENDED** | Compte suspendu | Lecture seule + export |

**Vérifier votre état** : Icône d'information dans le header

### 8.4 Cockpits par Rôle

Chaque rôle a un cockpit adapté à ses missions :

| Rôle | Cockpit | Focus principal |
|------|---------|-----------------|
| Admin | Label Admin | Vue globale, approbations |
| Ops | Ops Manager | Tâches, planning, releases |
| Créatif | Creative | Projets assignés, livrables |
| Artiste | Artist | Mes releases, mes tâches |
| Finance | Finance | Budgets, dépenses |

### 8.5 Notifications et Feed

**Centre de notifications** (cloche en haut à droite) :
- Approbations en attente
- Mentions (@votreNom)
- Alertes système
- Échéances proches

**Feed d'activité** (Communication) :
- Actions récentes du workspace
- Notes de service
- Activité par département

### 8.6 Exercice pratique #8

**Objectif** : Explorer les fonctionnalités avancées

1. Ouvrez l'assistant IA
2. Posez la question : "Quelles sont les tâches urgentes ?"
3. Consultez vos notifications
4. Allez dans Communication pour voir l'activité
5. Vérifiez l'état de votre workspace

**Temps estimé** : 15 minutes

---

## Module 9 : Cas Pratiques Métier (60 min)

### 9.1 Cas #1 : Sortie d'un Single

**Scénario** : Vous préparez la sortie d'un single pour un artiste.

**Workflow** :
```
1. Créer le projet (type: Single)
   └─▶ Associer à l'artiste
   
2. Créer le budget
   └─▶ Catégories: production, marketing
   
3. Ajouter les tâches
   ├─▶ Mixage
   ├─▶ Mastering  
   ├─▶ Artwork
   └─▶ Distribution
   
4. Upload des documents
   ├─▶ Contrat
   └─▶ Métadonnées
   
5. Passage en Production
   └─▶ Suivi des dépenses
   
6. Finalisation
   └─▶ Statut: Completed
```

**Exercice** : Créez un projet single complet pour DJ Test.

### 9.2 Cas #2 : Onboarding d'un Artiste

**Scénario** : Un nouvel artiste rejoint votre label.

**Checklist** :
- [ ] Créer la fiche artiste
- [ ] Renseigner les réseaux sociaux
- [ ] Uploader le contrat signé
- [ ] Créer un premier projet
- [ ] Inviter l'artiste sur le workspace (rôle: ARTIST_USER)

**Exercice** : Onboardez un artiste fictif "Luna Nova".

### 9.3 Cas #3 : Audit Financier

**Scénario** : Un cabinet comptable demande l'historique financier Q1.

**Procédure** :
1. Aller dans Admin > Exports
2. Créer un export `finance_pack`
3. Mode: `legal_partner` (masque les données sensibles)
4. Période: Q1 2026
5. Télécharger le bundle
6. Transmettre au cabinet

**Exercice** : Créez un export financier pour Q1.

---

## Évaluation Finale

### Quiz de validation

Répondez à ces questions pour valider votre formation :

1. **Où trouve-t-on la liste des artistes ?**
   - [ ] Dashboard
   - [ ] Sidebar > Artistes
   - [ ] TopBar

2. **Quel est le workflow d'un projet ?**
   - [ ] Planning → Production → Completed
   - [ ] Draft → Active → Closed
   - [ ] New → In Progress → Done

3. **Qu'est-ce qu'un export LCX ?**
   - [ ] Un rapport PDF
   - [ ] Un bundle certifié de toutes vos données
   - [ ] Une sauvegarde automatique

4. **Qui peut approuver une dépense > 1000€ ?**
   - [ ] Tout le monde
   - [ ] Manager uniquement
   - [ ] Label Admin ou Finance Admin

5. **Comment vérifier l'intégrité d'un export LCX ?**
   - [ ] Ouvrir le ZIP
   - [ ] Cliquer sur l'icône de vérification dans Admin > Exports
   - [ ] Contacter le support

6. **L'assistant IA peut-il prendre des décisions pour vous ?**
   - [ ] Oui, automatiquement
   - [ ] Non, il suggère uniquement
   - [ ] Oui, si autorisé

7. **Quel mode de redaction utiliser pour un partenaire DSP ?**
   - [ ] full_internal
   - [ ] dsp_partner
   - [ ] public_audit

8. **Un workspace DEMO peut-il être converti en workspace payant ?**
   - [ ] Oui, via upgrade
   - [ ] Non, jamais
   - [ ] Oui, après 24h

**Réponses** : 2, 1, 2, 3, 2, 2, 2, 2

---

## Ressources Complémentaires

| Document | Description |
|----------|-------------|
| Handbook | Vue d'ensemble complète |
| Admin Playbook | Guide opérationnel admin |
| Runbooks | Procédures d'urgence |
| UI Kit Docs | Documentation technique |
| Doctrine | Principes fondamentaux |

---

## Parcours de Certification

Après cette formation de base, vous pouvez poursuivre avec :

| Parcours | Public | Durée |
|----------|--------|-------|
| **Admin Certifié** | Admins | +4h |
| **Finance Certifié** | Finance | +3h |
| **Ops Certifié** | Ops Managers | +3h |

---

## Félicitations !

Vous avez terminé la formation LabelOS.

**Prochaines étapes** :
1. Pratiquez sur votre workspace
2. Consultez le Handbook pour approfondir
3. Contactez le support si besoin
4. Envisagez un parcours de certification

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
| 2026-02-12 | 1.1 | Ajout modules 8-9, cas pratiques |
