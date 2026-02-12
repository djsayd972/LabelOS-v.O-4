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

## 5. Contacts d'Escalade

| Niveau | Contact | Méthode |
|--------|---------|---------|
| L1 | Admin on-call | Slack |
| L2 | Tech Lead | Slack + SMS |
| L3 | CTO | Téléphone |

---

## 6. Outils de Diagnostic

### 6.1 Commandes utiles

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
```

### 6.2 Endpoints de diagnostic

| Endpoint | Description |
|----------|-------------|
| `/api/health` | Health check général |
| `/api/db/test` | Test connexion MongoDB |

---

## Changelog

| Date | Version | Changements |
|------|---------|-------------|
| 2026-02-12 | 1.0 | Version initiale |
