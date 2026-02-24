# Guide de Déploiement Railway - LabelOS (via GitHub)

## Votre Projet Railway
https://railway.com/project/befd9255-ed89-440b-a1c9-5342a2b35a51

---

## 🚀 Déploiement via GitHub (Recommandé)

### Étape 1: Sauvegarder le code sur GitHub

1. Cliquez sur **"Save to GitHub"** dans l'interface Emergent (icône GitHub dans la barre d'input)
2. Créez un nouveau repo ou utilisez un existant
3. Notez l'URL du repo (ex: `github.com/votre-user/labelos`)

### Étape 2: Créer le Service Backend sur Railway

1. Dans Railway: **"+ New"** → **"GitHub Repo"**
2. Sélectionnez votre repo GitHub
3. **IMPORTANT**: Dans "Root Directory", entrez: `/backend`
4. Railway détectera automatiquement Python/FastAPI

### Étape 3: Variables d'Environnement Backend

Dans Railway → Service Backend → Variables, ajoutez:

```
MONGO_URL=mongodb://mongo:wjEubAInhHqscsCZeYnrBSXNMMSvDovg@trolley.proxy.rlwy.net:57923
DB_NAME=labelos
JWT_SECRET=6e591e62c6bbce60230606633f27090a265c5173f70f8ab9d66c6fe270a9111c
CORS_ORIGINS=*
```

### Étape 4: Créer le Service Frontend sur Railway

1. **"+ New"** → **"GitHub Repo"** (même repo)
2. **IMPORTANT**: Dans "Root Directory", entrez: `/frontend`
3. Railway détectera automatiquement Node.js/React

### Étape 5: Variables d'Environnement Frontend

```
REACT_APP_BACKEND_URL=https://[URL-BACKEND-GENEREE].railway.app
```

⚠️ Remplacez `[URL-BACKEND-GENEREE]` par l'URL de votre service backend (Settings → Networking → Generate Domain)

### Étape 6: Générer les Domaines Publics

Pour chaque service:
1. Railway → Settings → Networking
2. Cliquez **"Generate Domain"**

---

## Architecture à Déployer

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Frontend     │────▶│    Backend      │────▶│    MongoDB      │
│   (React/Serve) │     │    (FastAPI)    │     │   (Railway)     │
│    Port 3000    │     │    Port 8001    │     │   Port 57923    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

---

## Étape 1: Créer le Service Backend

1. Dans Railway, cliquez **"+ New"** → **"GitHub Repo"** ou **"Empty Service"**
2. Si GitHub: Connectez votre repo et sélectionnez le dossier `/backend`
3. Si Empty: Vous uploadez le code manuellement

### Variables d'Environnement Backend (OBLIGATOIRES)

```
MONGO_URL=mongodb://mongo:wjEubAInhHqscsCZeYnrBSXNMMSvDovg@trolley.proxy.rlwy.net:57923
DB_NAME=labelos
JWT_SECRET=6e591e62c6bbce60230606633f27090a265c5173f70f8ab9d66c6fe270a9111c
CORS_ORIGINS=*
PORT=8001
```

### Commande de Build Backend
```
pip install -r requirements.txt
```

### Commande de Start Backend
```
uvicorn server:app --host 0.0.0.0 --port $PORT
```

---

## Étape 2: Créer le Service Frontend

1. Dans Railway, cliquez **"+ New"** → **"GitHub Repo"** ou **"Empty Service"**
2. Sélectionnez le dossier `/frontend`

### Variables d'Environnement Frontend (OBLIGATOIRES)

```
REACT_APP_BACKEND_URL=https://[VOTRE-BACKEND-URL].railway.app
PORT=3000
```

**IMPORTANT**: Remplacez `[VOTRE-BACKEND-URL]` par l'URL générée par Railway pour votre service backend.

### Commande de Build Frontend
```
yarn install && yarn build
```

### Commande de Start Frontend
```
npx serve -s build -l $PORT
```

---

## Étape 3: Configurer les Domaines

1. **Backend**: Railway → Settings → Networking → Generate Domain
   - Copiez l'URL (ex: `labelos-backend-xxx.railway.app`)
   
2. **Frontend**: Railway → Settings → Networking → Generate Domain
   - Copiez l'URL (ex: `labelos-frontend-xxx.railway.app`)

3. **Mettre à jour** la variable `REACT_APP_BACKEND_URL` du frontend avec l'URL du backend

---

## Étape 4: Vérification

### Test Backend
```bash
curl https://[BACKEND-URL].railway.app/api/health
```

Réponse attendue:
```json
{"status":"ok","service":"LabelOS API","timestamp":"..."}
```

### Test Frontend
Ouvrez `https://[FRONTEND-URL].railway.app` dans votre navigateur.

---

## Structure des Fichiers de Déploiement

Les fichiers suivants sont déjà configurés:

| Fichier | Emplacement | Description |
|---------|-------------|-------------|
| `Dockerfile` | `/backend/` | Image Docker pour FastAPI |
| `Dockerfile` | `/frontend/` | Image Docker multi-stage pour React |
| `nixpacks.toml` | `/backend/` | Config Nixpacks (alternatif) |
| `nixpacks.toml` | `/frontend/` | Config Nixpacks (alternatif) |
| `railway.json` | `/backend/` | Config Railway spécifique |

---

## Dépannage

### Erreur de connexion MongoDB
- Vérifiez que `MONGO_URL` est correctement copié (pas d'espaces)
- La base Railway MongoDB est déjà active sur `trolley.proxy.rlwy.net:57923`

### Erreur CORS
- Assurez-vous que `CORS_ORIGINS=*` est défini dans le backend
- Ou spécifiez l'URL exacte du frontend

### Frontend ne charge pas les données
- Vérifiez `REACT_APP_BACKEND_URL` dans les variables d'environnement
- L'URL doit inclure `https://` et ne pas avoir de `/` à la fin

---

## Contact Support

Une fois déployé, partagez les URLs et je lancerai les tests complets de l'application.

**Credentials de test:**
- Email: `label.admin@labelos.io`
- Password: `TestLabelOS2025!`
