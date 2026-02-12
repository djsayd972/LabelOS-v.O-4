# LabelOS — Runbooks Index

```
Version: 1.0
Dernière mise à jour: 2026-02-12
```

---

## Qu'est-ce qu'un Runbook ?

Un runbook est une procédure opérationnelle documentée, étape par étape, pour gérer des situations spécifiques. Les runbooks permettent :

- **Standardisation** : Toujours la même approche pour un problème donné
- **Transfert de connaissances** : N'importe qui peut exécuter la procédure
- **Réduction du stress** : Pas besoin de réfléchir sous pression
- **Auditabilité** : Documentation de ce qui a été fait

---

## Runbooks Disponibles

| Runbook | Description | Quand l'utiliser |
|---------|-------------|------------------|
| [INCIDENT_RESPONSE.md](./INCIDENT_RESPONSE.md) | Gestion des incidents | Panne, bug critique, faille |
| [RECOVERY.md](./RECOVERY.md) | Procédures de récupération | Restauration service/données |
| [ONBOARDING.md](./ONBOARDING.md) | Intégration utilisateurs | Nouveau workspace/membre |
| [DEVELOPER.md](./DEVELOPER.md) | Onboarding développeur | Nouveau dev rejoignant l'équipe |

---

## Comment utiliser ces Runbooks

### 1. En situation normale

- **Lire** : Familiarisez-vous avec les procédures AVANT d'en avoir besoin
- **Pratiquer** : Simulez les scénarios en environnement de test
- **Améliorer** : Proposez des mises à jour si vous identifiez des lacunes

### 2. En situation d'urgence

```
1. RESPIRER
   └─▶ Prenez 10 secondes pour vous calmer

2. IDENTIFIER
   └─▶ Quel runbook correspond à ma situation ?

3. SUIVRE
   └─▶ Exécutez les étapes dans l'ordre
   └─▶ Ne sautez pas d'étapes

4. DOCUMENTER
   └─▶ Notez ce que vous faites
   └─▶ Notez les écarts au runbook

5. ESCALADER SI BESOIN
   └─▶ Si le runbook ne suffit pas, escaladez
```

---

## Matrice de décision

| Symptôme | Runbook | Première action |
|----------|---------|-----------------|
| Service inaccessible | INCIDENT_RESPONSE | Vérifier health check |
| Erreur 500 répétée | INCIDENT_RESPONSE | Consulter logs |
| Données perdues | RECOVERY | Identifier la source de restauration |
| Nouveau client | ONBOARDING | Suivre le parcours workspace |
| Nouvel employé utilisateur | ONBOARDING | Invitation membre |
| Nouveau développeur | DEVELOPER | Setup environnement + architecture |
| Workspace suspendu | INCIDENT_RESPONSE | Vérifier subscription state |
| Export LCX bloqué | INCIDENT_RESPONSE | Voir section 5.2 |

---

## Contribuer aux Runbooks

### Format standard

Chaque runbook doit contenir :

1. **En-tête** : Version, classification, date de mise à jour
2. **Vue d'ensemble** : Objectif du runbook
3. **Prérequis** : Ce dont on a besoin avant de commencer
4. **Procédure** : Étapes numérotées, avec commandes exactes
5. **Vérification** : Comment savoir que c'est résolu
6. **Escalade** : Quand et qui contacter
7. **Changelog** : Historique des modifications

### Processus de mise à jour

1. Identifier une amélioration
2. Créer une branche ou une copie
3. Modifier le runbook
4. Faire relire par un pair
5. Mettre à jour la version et la date
6. Merger/Déployer

---

## Contacts

| Rôle | Responsabilité |
|------|----------------|
| Ops Lead | Maintien des runbooks |
| Tech Lead | Validation technique |
| Tous | Signalement des problèmes |

---

## Changelog

| Date | Changement |
|------|------------|
| 2026-02-12 | Création initiale des runbooks |
