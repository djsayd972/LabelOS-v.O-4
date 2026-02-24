# 🚀 Guide de Déploiement Railway - LabelOS

## Architecture

```
Railway Project
├── MongoDB (déjà configuré ✅)
├── Backend (FastAPI) ← à déployer
└── Frontend (React)  ← à déployer
```

---

## 📦 Étape 1 : Déployer le Backend

### 1.1 Créer le service Backend
1. Dans votre projet Railway, cliquez **"+ New"** → **"GitHub Repo"** ou **"Empty Service"**
2. Si GitHub : connectez votre repo et sélectionnez le dossier `/backend`
3. Si Empty Service : vous déploierez via upload

### 1.2 Configurer les variables d'environnement
Dans **Settings** → **Variables**, ajoutez :

```env
# Base de données (IMPORTANT - utilisez votre URL Railway MongoDB)
MONGO_URL=mongodb://mongo:wjEubAInhHqscsCZeYnrBSXNMMSvDovg@trolley.proxy.rlwy.net:57923
DB_NAME=labelos

# Sécurité
JWT_SECRET=votre-secret-jwt-production-32-chars-minimum
CORS_ORIGINS=https://votre-frontend.up.railway.app

# Email (optionnel pour l'instant)
RESEND_API_KEY=
SENDER_EMAIL=

# LLM (optionnel)
EMERGENT_LLM_KEY=sk-emergent-xxxxx

# Stripe (à ajouter plus tard)
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
```

### 1.3 Configurer le domaine
1. Allez dans **Settings** → **Networking**
2. Cliquez **"Generate Domain"**
3. Notez l'URL générée (ex: `labelos-backend.up.railway.app`)

---

## 🎨 Étape 2 : Déployer le Frontend

### 2.1 Créer le service Frontend
1. Cliquez **"+ New"** → **"GitHub Repo"** ou **"Empty Service"**
2. Sélectionnez le dossier `/frontend`

### 2.2 Configurer les variables d'environnement
Dans **Settings** → **Variables**, ajoutez :

```env
# URL du backend (IMPORTANT - utilisez l'URL du backend déployé)
REACT_APP_BACKEND_URL=https://labelos-backend.up.railway.app

# Build
NODE_ENV=production
```

### 2.3 Configurer le domaine
1. Allez dans **Settings** → **Networking**
2. Cliquez **"Generate Domain"**
3. Notez l'URL générée (ex: `labelos-frontend.up.railway.app`)

---

## 🔄 Étape 3 : Connecter Frontend ↔ Backend

### Mettre à jour CORS
Retournez dans les variables du **Backend** et mettez à jour :
```env
CORS_ORIGINS=https://labelos-frontend.up.railway.app
```

Redéployez le backend si nécessaire.

---

## ✅ Étape 4 : Vérification

### Tester le Backend
```bash
curl https://labelos-backend.up.railway.app/api/health
# Devrait retourner: {"status":"ok","service":"LabelOS API",...}
```

### Tester le Frontend
Ouvrez `https://labelos-frontend.up.railway.app` dans votre navigateur.

### Tester l'authentification
```bash
curl -X POST https://labelos-backend.up.railway.app/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"label.admin@labelos.io","password":"TestLabelOS2025!"}'
```

---

## 🔧 Dépannage

### Le backend ne démarre pas
- Vérifiez les logs dans Railway
- Assurez-vous que `MONGO_URL` est correcte
- Vérifiez que toutes les variables sont définies

### Erreur CORS
- Vérifiez que `CORS_ORIGINS` contient l'URL exacte du frontend
- Pas de slash final (❌ `https://xxx.up.railway.app/`)

### Le frontend affiche une page blanche
- Vérifiez que `REACT_APP_BACKEND_URL` est correcte
- Ouvrez la console du navigateur pour voir les erreurs

---

## 📋 Checklist finale

- [ ] Backend déployé et accessible
- [ ] Frontend déployé et accessible
- [ ] Variables d'environnement configurées
- [ ] CORS configuré correctement
- [ ] Login fonctionne
- [ ] Données visibles (artistes, releases, etc.)

---

## 🎯 URLs de production (à remplir)

| Service | URL |
|---------|-----|
| Backend | `https://_________________.up.railway.app` |
| Frontend | `https://_________________.up.railway.app` |
| MongoDB | ✅ Déjà configuré |
