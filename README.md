# LabelOS v1.0

**Label Management System** — A full-stack application for managing music labels, artists, projects, partners, and documents.

## Tech Stack

- **Frontend**: React 19 + Tailwind CSS + Lucide Icons
- **Backend**: FastAPI (Python)
- **Database**: MongoDB

## Features

- **Dashboard**: Overview stats, recent activity, DB status
- **Artists**: CRUD operations for artist management
- **Projects**: Track albums, tours, EPs with status pipeline
- **Partners**: Manage media, sponsors, institutions
- **Documents**: Contract and document management

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/version` | GET | App version info |
| `/api/dashboard/stats` | GET | Dashboard statistics |
| `/api/artists` | GET/POST | List/Create artists |
| `/api/artists/{id}` | GET/PATCH/DELETE | Get/Update/Delete artist |
| `/api/projects` | GET/POST | List/Create projects |
| `/api/projects/{id}` | GET/PATCH/DELETE | Get/Update/Delete project |
| `/api/partners` | GET/POST | List/Create partners |
| `/api/documents` | GET/POST | List/Create documents |
| `/api/db/test` | GET | Test MongoDB connection |

## Running Locally

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn server:app --reload --port 8001

# Frontend
cd frontend
yarn install
yarn start
```

## Environment Variables

**Backend** (`backend/.env`):
```
MONGO_URL=mongodb://localhost:27017
DB_NAME=labelos
CORS_ORIGINS=*
```

**Frontend** (`frontend/.env`):
```
REACT_APP_BACKEND_URL=http://localhost:8001
```

## Database Schema

Based on the LabelOS specification with 28 tables including:
- artists, projects, partners, documents
- workspaces, dashboards, label_structure
- roles_permissions, users, tasks
- releases, tracks, events, and more

## License

Proprietary — CVLN Group / Factory Maker Studio
