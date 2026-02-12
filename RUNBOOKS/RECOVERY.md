# LabelOS Runbook — Recovery Procedures

```
Version: 1.0
Classification: OPÉRATIONNEL — Procédures de récupération
Dernière mise à jour: 2026-02-12
```

---

## 1. Vue d'ensemble

Ce runbook décrit les procédures de récupération après un incident majeur ou une perte de données sur LabelOS.

---

## 2. Types de Recovery

| Type | Description | Déclencheur |
|------|-------------|-------------|
| **Service Recovery** | Remettre le service en ligne | Service down > 5min |
| **Data Recovery** | Restaurer des données perdues | Perte de données confirmée |
| **Disaster Recovery** | Reconstruction complète | Perte totale infra |

---

## 3. Service Recovery

### 3.1 Prérequis

- Accès SSH au serveur
- Droits sudo
- Accès aux logs

### 3.2 Procédure Standard

```
┌─────────────────────────────────────────┐
│         SERVICE RECOVERY FLOW           │
├─────────────────────────────────────────┤
│                                         │
│  1. Vérifier l'état des services        │
│              ↓                          │
│  2. Identifier le service défaillant    │
│              ↓                          │
│  3. Consulter les logs d'erreur         │
│              ↓                          │
│  4. Appliquer la correction             │
│              ↓                          │
│  5. Redémarrer le service               │
│              ↓                          │
│  6. Vérifier le fonctionnement          │
│              ↓                          │
│  7. Documenter l'incident               │
│                                         │
└─────────────────────────────────────────┘
```

### 3.3 Commandes de Recovery

**Étape 1 : Vérifier l'état**
```bash
sudo supervisorctl status
```

**Étape 2 : Redémarrer un service**
```bash
# Backend
sudo supervisorctl restart backend

# Frontend
sudo supervisorctl restart frontend

# Tous les services
sudo supervisorctl restart all
```

**Étape 3 : Vérifier les logs**
```bash
# Dernières erreurs backend
tail -100 /var/log/supervisor/backend.err.log

# Dernières erreurs frontend
tail -100 /var/log/supervisor/frontend.err.log
```

**Étape 4 : Vérifier le service**
```bash
# Health check
curl -s http://localhost:8001/api/health

# Test DB
curl -s http://localhost:8001/api/db/test
```

### 3.4 Recovery après crash

Si le service ne redémarre pas :

```bash
# 1. Vérifier les dépendances Python
cd /app/backend
pip install -r requirements.txt

# 2. Vérifier les dépendances Node
cd /app/frontend
yarn install

# 3. Vérifier les variables d'environnement
cat /app/backend/.env
cat /app/frontend/.env

# 4. Redémarrer
sudo supervisorctl restart all
```

---

## 4. Data Recovery

### 4.1 Sources de données

| Source | Description | Fraîcheur |
|--------|-------------|-----------|
| MongoDB Atlas | Base principale | Temps réel |
| Exports LCX | Snapshots certifiés | Selon fréquence |
| Logs d'audit | Historique actions | Temps réel |

### 4.2 Recovery depuis MongoDB

**Prérequis** : Accès à MongoDB Atlas ou au serveur MongoDB

```bash
# Exporter une collection
mongoexport --uri="$MONGO_URL" --collection=artists --out=artists_backup.json

# Importer une collection
mongoimport --uri="$MONGO_URL" --collection=artists --file=artists_backup.json
```

### 4.3 Recovery depuis Export LCX

Un export LCX contient toutes les données d'un tenant.

**Procédure** :

```bash
# 1. Dézipper l'export
unzip export_lcx_YYYY-MM-DD.zip -d recovery_data/

# 2. Vérifier le manifeste
cat recovery_data/manifest.json

# 3. Importer les données (script custom requis)
python3 /app/backend/scripts/lcx_import.py recovery_data/
```

**Structure d'un export LCX** :
```
recovery_data/
├── manifest.json      # Métadonnées
├── artists.json       # Artistes
├── projects.json      # Projets
├── documents.json     # Documents (métadonnées)
├── budgets.json       # Budgets
├── expenses.json      # Dépenses
├── contracts.json     # Contrats
└── checksum.txt       # Vérification intégrité
```

### 4.4 Recovery d'un document spécifique

Si un utilisateur a supprimé un document par erreur :

1. **Vérifier les logs d'audit** :
```bash
# Via MongoDB
db.audit_logs.find({
  "action": "delete",
  "collection": "documents",
  "timestamp": {$gte: ISODate("2026-02-12")}
})
```

2. **Si soft-delete** : Réactiver le document
```javascript
db.documents.updateOne(
  {_id: ObjectId("...")},
  {$set: {deleted: false, deleted_at: null}}
)
```

3. **Si hard-delete** : Restaurer depuis backup/LCX

---

## 5. Disaster Recovery

### 5.1 Scénarios couverts

- Perte totale du serveur
- Corruption de la base de données
- Compromission de sécurité majeure

### 5.2 Procédure DR Complète

```
┌─────────────────────────────────────────────────────────┐
│              DISASTER RECOVERY PLAN                      │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  Phase 1 : CONTAINMENT (0-30 min)                       │
│  ─────────────────────────────────────────              │
│  □ Couper l'accès public si compromission               │
│  □ Documenter l'état actuel                             │
│  □ Notifier les parties prenantes                       │
│                                                         │
│  Phase 2 : ASSESSMENT (30 min - 2h)                     │
│  ─────────────────────────────────────────              │
│  □ Évaluer l'étendue des dommages                       │
│  □ Identifier les données perdues                       │
│  □ Déterminer le point de restauration                  │
│                                                         │
│  Phase 3 : RECOVERY (2h - 24h)                          │
│  ─────────────────────────────────────────              │
│  □ Provisionner nouvelle infrastructure                 │
│  □ Restaurer la base de données                         │
│  □ Déployer le code                                     │
│  □ Configurer les variables d'environnement             │
│                                                         │
│  Phase 4 : VALIDATION (24h - 48h)                       │
│  ─────────────────────────────────────────              │
│  □ Tests fonctionnels complets                          │
│  □ Vérification de l'intégrité des données              │
│  □ Tests de performance                                 │
│                                                         │
│  Phase 5 : RETURN TO SERVICE                            │
│  ─────────────────────────────────────────              │
│  □ Rétablir l'accès utilisateur                         │
│  □ Communiquer aux utilisateurs                         │
│  □ Monitoring renforcé                                  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 5.3 Checklist DR

**Infrastructure** :
- [ ] Nouveau serveur provisionné
- [ ] Certificats SSL configurés
- [ ] DNS pointant vers nouvelle IP
- [ ] Firewall configuré

**Base de données** :
- [ ] MongoDB accessible
- [ ] Données restaurées depuis backup
- [ ] Intégrité vérifiée
- [ ] Indexes reconstruits

**Application** :
- [ ] Code déployé
- [ ] Variables d'environnement configurées
- [ ] Supervisor configuré
- [ ] Services démarrés

**Validation** :
- [ ] Health check OK
- [ ] Login fonctionne
- [ ] CRUD fonctionne
- [ ] Exports LCX fonctionnent

---

## 6. Rollback Procedures

### 6.1 Rollback de code

Si un déploiement cause des problèmes :

```bash
# Voir les derniers commits
git log --oneline -10

# Revenir au commit précédent
git checkout <commit_hash>

# Redémarrer les services
sudo supervisorctl restart all
```

### 6.2 Rollback de données

⚠️ **DANGER** : Opération destructive

```bash
# 1. Créer un backup de l'état actuel
mongodump --uri="$MONGO_URL" --out=backup_before_rollback/

# 2. Restaurer depuis un backup antérieur
mongorestore --uri="$MONGO_URL" --drop backup_YYYY-MM-DD/

# 3. Vérifier
curl http://localhost:8001/api/db/test
```

---

## 7. Communication Templates

### 7.1 Notification initiale

```
[INCIDENT] LabelOS - Service dégradé

Nous avons détecté un problème affectant le service LabelOS.

Statut : En cours d'investigation
Impact : {DESCRIPTION}
Début : {HEURE}

Nous vous tiendrons informés de l'évolution.
```

### 7.2 Mise à jour

```
[MISE À JOUR] Incident LabelOS

Statut : En cours de résolution
ETA restauration : {HEURE_ESTIMÉE}

Prochaine mise à jour dans 30 minutes.
```

### 7.3 Résolution

```
[RÉSOLU] Incident LabelOS

Le service LabelOS est rétabli.

Durée de l'incident : {DURÉE}
Cause : {CAUSE}

Un rapport complet sera disponible sous 48h.
```

---

## 8. Contacts

| Rôle | Contact | Disponibilité |
|------|---------|---------------|
| Admin on-call | Rotation | 24/7 |
| Tech Lead | {NOM} | Heures ouvrées |
| CTO | {NOM} | Escalade SEV-1 |
| Hébergeur | Support ticket | 24/7 |

---

## 9. Tests de Recovery

### 9.1 Fréquence recommandée

| Test | Fréquence |
|------|-----------|
| Service restart | Hebdomadaire |
| Backup restore | Mensuel |
| Full DR | Trimestriel |

### 9.2 Checklist de test DR

```
□ Provisionner environnement de test
□ Restaurer backup
□ Vérifier intégrité données
□ Tester fonctionnalités critiques
□ Mesurer le temps de recovery (RTO)
□ Documenter les résultats
□ Mettre à jour les procédures si nécessaire
```

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
