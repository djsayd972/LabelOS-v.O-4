# LabelOS v1.0

> Music Label Management System with SaaS Features

## Tech Stack

- **Frontend**: React 19 + Tailwind CSS + Lucide Icons
- **Backend**: FastAPI (Python)
- **Database**: MongoDB
- **Auth**: JWT + bcrypt
- **Payments**: Stripe

## Features

### Core (Label Management)
- Dashboard with stats and activity
- Artists CRUD management
- Projects CRUD management
- Partners management
- Documents management

### SaaS Features (Added)
- **Authentication**: Email/password login & registration
- **Roles**: Admin, Manager, Viewer (RBAC)
- **Billing**: Stripe subscription integration
- **Legal**: Terms, Privacy, Cookies pages

## Quick Start (Local Development)

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ (for frontend dev)
- Python 3.11+ (for backend dev)

### Run with Docker

```bash
# Clone the repository
git clone https://github.com/djsayd972/LabelOS-v.01.git
cd LabelOS-v.01

# Copy environment files
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# Edit .env files with your values (especially JWT_SECRET and STRIPE_API_KEY)

# Start all services
docker-compose up -d

# Access the app
# Frontend: http://localhost:3000
# Backend API: http://localhost:8001
# API Docs: http://localhost:8001/docs
```

### Run without Docker

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your MongoDB URL and secrets
uvicorn server:app --reload --port 8001
```

**Frontend:**
```bash
cd frontend
yarn install
cp .env.example .env
yarn start
```

## API Endpoints

### Health & Version
- `GET /api/health` - Health check
- `GET /api/version` - API version

### Authentication
- `POST /api/auth/register` - Create account
- `POST /api/auth/login` - Login
- `GET /api/auth/me` - Get current user
- `POST /api/auth/logout` - Logout

### Billing (Stripe)
- `GET /api/billing/plans` - Get subscription plans
- `POST /api/billing/checkout` - Create checkout session
- `GET /api/billing/checkout/status/{id}` - Check payment status
- `GET /api/billing/subscription` - Get current subscription

### Core CRUD
- `GET/POST /api/artists` - List/Create artists
- `GET/PATCH/DELETE /api/artists/{id}` - Get/Update/Delete artist
- `GET/POST /api/projects` - List/Create projects
- `GET/POST /api/partners` - List/Create partners
- `GET/POST /api/documents` - List/Create documents

### Admin (requires admin role)
- `GET /api/users` - List all users
- `PATCH /api/users/{id}` - Update user
- `DELETE /api/users/{id}` - Delete user

## Environment Variables

### Backend (.env)
```
MONGO_URL=mongodb://localhost:27017
DB_NAME=labelos
JWT_SECRET=change-this-in-production
STRIPE_API_KEY=sk_test_your_key
CORS_ORIGINS=http://localhost:3000
```

### Frontend (.env)
```
REACT_APP_BACKEND_URL=http://localhost:8001
REACT_APP_ANALYTICS_ENABLED=false
```

## Testing Auth/Billing

### Test Authentication
1. Go to http://localhost:3000
2. Click "Create Account" or go to /register
3. Fill in name, email, password
4. After registration, you'll be logged in with a 14-day trial

### Test Billing
1. Login to the app
2. Click the credit card icon or go to /billing
3. Select a plan and click Subscribe
4. Use Stripe test card: `4242 4242 4242 4242`
5. After payment, subscription will be active

## Roles & Permissions

| Role | Read | Write | Delete | Manage Users | Billing |
|------|------|-------|--------|--------------|---------|
| Admin | ✓ | ✓ | ✓ | ✓ | ✓ |
| Manager | ✓ | ✓ | ✓ | ✗ | ✗ |
| Viewer | ✓ | ✗ | ✗ | ✗ | ✗ |

## License

Proprietary — CVLN Group / Factory Maker Studio
