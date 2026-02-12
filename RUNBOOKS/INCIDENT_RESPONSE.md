# LabelOS Runbook — Incident Response

```
Version: 1.0
Classification: OPÉRATIONNEL — Procédure d'urgence
Dernière mise à jour: 2026-02-12
```

---

## 1. Vue d'ensemble

Ce runbook décrit les procédures à suivre en cas d'incident sur la plateforme LabelOS.

**Objectif** : Minimiser l'impact et restaurer le service rapidement.

---

## 2. Classification des Incidents

### 2.1 Niveaux de sévérité

| Niveau | Code | Description | Délai de réponse |
|--------|------|-------------|------------------|
| **Critique** | SEV-1 | Service totalement indisponible | Immédiat |
| **Majeur** | SEV-2 | Fonctionnalité majeure impactée | 15 min |
| **Mineur** | SEV-3 | Fonctionnalité secondaire impactée | 1h |
| **Faible** | SEV-4 | Anomalie sans impact utilisateur | 24h |

### 2.2 Exemples par sévérité

**SEV-1 (Critique)**:
- API totalement down
- Base de données inaccessible
- Perte de données confirmée
- Faille de sécurité active

**SEV-2 (Majeur)**:
- Authentification défaillante
- Exports LCX impossibles
- Paiements Stripe échouent
- Performance dégradée (>10s de latence)

**SEV-3 (Mineur)**:
- Une page spécifique ne charge pas
- Upload de fichiers échoue
- Notifications ne partent pas
- Erreur intermittente

**SEV-4 (Faible)**:
- Bug visuel mineur
- Texte mal affiché
- Fonctionnalité non critique lente

---

## 3. Procédure de Réponse

### 3.1 Étape 1 : Détection et Qualification

**Durée cible** : 5 minutes

```
┌─────────────────────────────────────────┐
│           INCIDENT DÉTECTÉ              │
│                                         │
│  1. Qui a détecté ? (monitoring/user)   │
│  2. Quand ? (timestamp exact)           │
│  3. Quoi ? (symptôme observé)           │
│  4. Impact ? (nombre d'utilisateurs)    │
└─────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│         QUALIFICATION SÉVÉRITÉ          │
│                                         │
│  □ SEV-1 : Service down total           │
│  □ SEV-2 : Fonction majeure impactée    │
│  □ SEV-3 : Fonction secondaire          │
│  □ SEV-4 : Anomalie mineure             │
└─────────────────────────────────────────┘
```

### 3.2 Étape 2 : Escalade

**SEV-1** :
```
1. Alerter immédiatement :
   - Tech Lead (SMS + appel)
   - CTO (SMS)
   
2. Créer un canal de communication dédié
   
3. Mettre à jour la page de status (si existante)
```

**SEV-2** :
```
1. Alerter :
   - Tech Lead (Slack/Email)
   - Admin on-call
   
2. Documenter dans le système de tickets
```

**SEV-3/4** :
```
1. Créer un ticket
2. Assigner à l'équipe appropriée
3. Planifier la résolution
```

### 3.3 Étape 3 : Diagnostic

**Checklist de diagnostic rapide** :

```bash
# 1. Vérifier le health check
curl -s "$API_URL/api/health"

# 2. Vérifier la connexion DB
curl -s "$API_URL/api/db/test"

# 3. Consulter les logs backend
tail -100 /var/log/supervisor/backend.err.log

# 4. Vérifier le statut des services
sudo supervisorctl status

# 5. Vérifier l'espace disque
df -h

# 6. Vérifier la mémoire
free -m
```

### 3.4 Étape 4 : Résolution

**Actions possibles par type de problème** :

| Problème | Action immédiate |
|----------|------------------|
| Service down | `sudo supervisorctl restart backend` |
| DB timeout | Vérifier MONGO_URL, redémarrer connexion |
| Espace disque plein | Nettoyer /tmp, archives exports |
| Erreur 500 répétée | Consulter logs, identifier la cause |
| Mémoire saturée | Redémarrer services, analyser leaks |

### 3.5 Étape 5 : Vérification

```
□ Le service répond normalement
□ Les utilisateurs peuvent se connecter
□ Les fonctionnalités critiques marchent
□ Pas de nouvelles erreurs dans les logs
```

### 3.6 Étape 6 : Communication

**Template de communication utilisateur** :

```
[RÉSOLU] Incident LabelOS - {DATE}

Bonjour,

Un incident a affecté le service LabelOS entre {HEURE_DÉBUT} et {HEURE_FIN}.

Impact : {DESCRIPTION_IMPACT}

Cause : {CAUSE_SIMPLIFIÉE}

Résolution : Le service est maintenant rétabli.

Nous vous prions de nous excuser pour la gêne occasionnée.

L'équipe LabelOS
```

### 3.7 Étape 7 : Post-mortem

**À remplir dans les 48h suivant un incident SEV-1 ou SEV-2** :

```markdown
## Post-mortem Incident {ID}

**Date** : 
**Durée** : 
**Sévérité** : 
**Responsable** : 

### Timeline
- HH:MM : Détection
- HH:MM : Diagnostic
- HH:MM : Résolution
- HH:MM : Vérification

### Cause racine
{Description technique}

### Impact
- Nombre d'utilisateurs affectés : 
- Données perdues : Oui/Non
- Durée d'indisponibilité : 

### Actions correctives
1. {Action 1} - Responsable - Deadline
2. {Action 2} - Responsable - Deadline

### Leçons apprises
- 
```

---

## 4. Procédures Spécifiques

### 4.1 API totalement down

```
1. Vérifier si le processus tourne :
   sudo supervisorctl status backend

2. Si stopped, démarrer :
   sudo supervisorctl start backend

3. Si running mais ne répond pas :
   sudo supervisorctl restart backend

4. Vérifier les logs :
   tail -50 /var/log/supervisor/backend.err.log

5. Si erreur de dépendance :
   cd /app/backend && pip install -r requirements.txt

6. Si erreur de connexion DB :
   Voir section 4.2
```

### 4.2 Base de données inaccessible

```
1. Vérifier la variable d'environnement :
   grep MONGO_URL /app/backend/.env

2. Tester la connexion manuellement :
   python3 -c "from pymongo import MongoClient; c = MongoClient('$MONGO_URL'); print(c.server_info())"

3. Si timeout :
   - Vérifier que MongoDB est accessible
   - Vérifier les règles firewall
   - Contacter l'hébergeur MongoDB

4. Redémarrer le backend après correction :
   sudo supervisorctl restart backend
```

### 4.3 Exports LCX échouent

```
1. Vérifier le statut du job :
   curl "$API_URL/api/exports/{job_id}" -H "Authorization: Bearer $TOKEN"

2. Consulter les logs :
   grep "export" /var/log/supervisor/backend.err.log

3. Vérifier l'espace disque :
   df -h /tmp

4. Si espace insuffisant :
   rm -rf /tmp/lcx_export_*

5. Relancer l'export :
   curl -X POST "$API_URL/api/exports" -H "Authorization: Bearer $TOKEN"
```

### 4.4 Authentification défaillante

```
1. Vérifier que le backend répond :
   curl "$API_URL/api/health"

2. Tester un login :
   curl -X POST "$API_URL/api/auth/login" \
     -H "Content-Type: application/json" \
     -d '{"email":"test@test.com","password":"test"}'

3. Si erreur JWT :
   - Vérifier SECRET_KEY dans .env
   - Redémarrer le backend

4. Si erreur DB :
   - Voir section 4.2
```

---

## 5. Procédures Spécifiques LabelOS

### 5.1 Workspace bloqué en état SUSPENDED

**Symptôme**: Utilisateurs ne peuvent plus écrire de données

```bash
# 1. Vérifier l'état du workspace
curl "$API_URL/api/subscription/state" \
  -H "Authorization: Bearer $TOKEN"

# 2. Si SUSPENDED, vérifier la raison
# - Trial expiré
# - Paiement échoué > 7 jours
# - Annulation

# 3. Pour réactiver (ADMIN uniquement)
curl -X POST "$API_URL/api/subscription/transition" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"target_state": "ACTIVE", "reason": "Ticket #XXX - reactivation"}'

# 4. Vérifier que l'abonnement Stripe est actif
# Dashboard Stripe > Customer > Subscription status
```

### 5.2 Export LCX bloqué en "processing"

**Symptôme**: Export reste en status "processing" > 10 min

```bash
# 1. Vérifier le statut
curl "$API_URL/api/exports/{job_id}" \
  -H "Authorization: Bearer $TOKEN"

# 2. Consulter les logs
grep "export" /var/log/supervisor/backend.err.log | tail -50

# 3. Causes possibles :
# - Espace disque insuffisant
# - Timeout sur collection volumineuse
# - Erreur de sérialisation JSON

# 4. Nettoyer et relancer
rm -rf /tmp/labelos_exports/lcx_{job_id}*
# Créer un nouvel export via l'UI
```

### 5.3 Fuite de données cross-tenant (CRITIQUE)

**Symptôme**: Un utilisateur voit des données d'un autre workspace

⚠️ **SÉVÉRITÉ CRITIQUE - ESCALADE IMMÉDIATE**

```bash
# 1. ISOLATION IMMÉDIATE
# Désactiver l'utilisateur concerné

# 2. Collecter les preuves
# - Screenshot de ce qui a été vu
# - Timestamp exact
# - User ID et Tenant ID

# 3. Analyser les logs d'audit
db.audit_logs.find({
  "user_id": "USER_ID",
  "timestamp": {"$gte": "TIMESTAMP_INCIDENT"}
}).sort({"timestamp": -1})

# 4. Vérifier le middleware tenant
# /app/backend/core/tenant.py

# 5. ESCALADE L3 IMMÉDIATE
```

### 5.4 Échec paiement Stripe récurrent

**Symptôme**: Webhook Stripe ne met pas à jour l'état workspace

```bash
# 1. Vérifier les webhooks Stripe
# Dashboard Stripe > Developers > Webhooks > Logs

# 2. Vérifier que l'endpoint répond
curl -X POST "$API_URL/api/billing/webhook" \
  -H "Content-Type: application/json" \
  -d '{}'
# Doit retourner 400 "Invalid signature" (preuve que ça fonctionne)

# 3. Vérifier les événements récents
db.billing_events.find({
  "workspace_id": "WORKSPACE_ID"
}).sort({"timestamp": -1}).limit(10)

# 4. Forcer la synchronisation manuelle
# Consulter Stripe pour l'état réel
# Mettre à jour manuellement si nécessaire
```

---

## 6. Contacts d'Escalade

| Niveau | Contact | Méthode | Délai |
|--------|---------|---------|-------|
| L1 | Admin on-call | Slack | Immédiat |
| L2 | Tech Lead | Slack + SMS | < 15 min |
| L3 | CTO | Téléphone | < 30 min |
| L3+ | Security Team | Téléphone direct | Immédiat (faille sécu) |

---

## 7. Outils de Diagnostic

### 7.1 Commandes utiles

```bash
# Statut des services
sudo supervisorctl status

# Logs en temps réel
tail -f /var/log/supervisor/backend.err.log

# Espace disque
df -h

# Mémoire
free -m

# Processus
ps aux | grep python

# Connexions réseau
netstat -tlnp

# Logs MongoDB (si local)
tail -f /var/log/mongodb/mongod.log
```

### 7.2 Endpoints de diagnostic

| Endpoint | Description | Réponse attendue |
|----------|-------------|------------------|
| `/api/health` | Health check général | `{"status": "ok"}` |
| `/api/health/live` | Liveness probe K8s | `{"status": "live"}` |
| `/api/health/ready` | Readiness probe K8s | `{"status": "ready"}` |
| `/api/db/test` | Test connexion MongoDB | `{"connected": true}` |

### 7.3 Requêtes MongoDB de diagnostic

```javascript
// Vérifier les workspaces suspendus
db.tenants.find({subscription_state: "SUSPENDED"}).count()

// Exports en cours depuis > 30 min
db.export_jobs.find({
  status: "processing",
  created_at: {$lt: new Date(Date.now() - 30*60*1000).toISOString()}
})

// Utilisateurs bloqués (dernière connexion > 7 jours avec sessions actives)
db.users.find({
  status: "active",
  last_login: {$lt: new Date(Date.now() - 7*24*60*60*1000).toISOString()}
})

// Audit logs récents
db.audit_logs.find({}).sort({timestamp: -1}).limit(20)
```

---

## 8. Templates de Communication

### 8.1 Notification interne (Slack)

```
🚨 INCIDENT SEV-{LEVEL}

Service: LabelOS
Impact: {DESCRIPTION}
Début: {TIMESTAMP}
Assigné: {NAME}

Status: 🔴 En cours
```

### 8.2 Communication client

```
Objet: [LabelOS] Incident en cours - {DATE}

Bonjour,

Nous avons identifié un problème technique affectant {SERVICE}.

Impact: {DESCRIPTION_SIMPLE}
Début: {HEURE}
Statut: En cours de résolution

Nous vous tiendrons informés de l'évolution.

Cordialement,
L'équipe LabelOS
```

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
| 2026-02-12 | 1.1 | Ajout procédures spécifiques LabelOS |
