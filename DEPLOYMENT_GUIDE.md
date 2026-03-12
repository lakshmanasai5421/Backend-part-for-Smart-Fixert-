# 🔧 SmartFixers — 3-Tier Azure Deployment Guide

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER BROWSER                            │
└─────────────────────────┬───────────────────────────────────────┘
                          │ HTTPS
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│         TIER 1 — FRONTEND                                       │
│         Azure Web App: SmartFixers-FEapp                        │
│         URL: https://smartfixers-feapp.azurewebsites.net        │
│         Stack: Python/Flask (serves HTML templates only)        │
│         No DB connection — pure HTML/CSS/JS delivery            │
└─────────────────────────┬───────────────────────────────────────┘
                          │ fetch() REST API calls
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│         TIER 2 — BACKEND API                                    │
│         Azure Web App: SmartFixers-BEapp                        │
│         URL: https://smartfixers-beapp.azurewebsites.net        │
│         Stack: Python/Flask REST API (JSON responses only)      │
│         Handles: Auth, Bookings, AI, Admin                      │
└─────────────────────────┬───────────────────────────────────────┘
                          │ pyodbc / TCP 1433
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│         TIER 3 — DATABASE                                       │
│         Azure SQL Server: devanalytiq-sqlserver                 │
│         Database: SmartFixers                                   │
│         Tables: Users, Bookings, CarBrands, CarModels,          │
│                 BikeBrands, BikeModels, Services,               │
│                 Mechanics, Drivers                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## PART A — Database Setup (Do This First)

### 1. Create the SmartFixers database
- Go to Azure Portal → `devanalytiq-sqlserver` → **+ Create database**
- Database name: `SmartFixers`
- Tier: Basic (for testing) or Standard S2 (production)

### 2. Allow Azure services through firewall
- `devanalytiq-sqlserver` → **Networking**
- ✅ Check **"Allow Azure services and resources to access this server"**
- Add your **local IP** for testing from your machine

### 3. Run the SQL setup
- Open **Query Editor** (in Azure Portal) with: `sai5421` / `Lakshmana@123`
- Paste and run: `SmartFixers-BEapp/AZURE_SQL_SETUP.sql`
- ✅ The backend will auto-seed all data on first startup

---

## PART B — Deploy Backend (SmartFixers-BEapp)

### 1. Create Azure Web App
- Portal → **Create a resource → Web App**
- Name: `SmartFixers-BEapp`
- Runtime: **Python 3.12**
- OS: Linux
- Region: Same as your SQL server (West US 3)
- Plan: B1 Basic or higher

### 2. Set Application Settings (Environment Variables)
- Web App → **Configuration → Application settings**
- Add these:

| Key | Value |
|-----|-------|
| `DB_SERVER` | `devanalytiq-sqlserver.database.windows.net` |
| `DB_NAME` | `SmartFixers` |
| `DB_USER` | `sai5421` |
| `DB_PASSWORD` | `Lakshmana@123` |
| `SECRET_KEY` | `smartfixers_prod_secret_xK9pL2mN8qR3` |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` |

### 3. Set startup command
- Configuration → **General settings → Startup Command**:
```
gunicorn --bind=0.0.0.0:8000 --workers=4 --timeout=120 app:app
```

### 4. Install ODBC Driver (via startup script)
- Create `SmartFixers-BEapp/startup.sh`:
```bash
#!/bin/bash
curl https://packages.microsoft.com/keys/microsoft.asc | apt-key add -
curl https://packages.microsoft.com/config/ubuntu/20.04/prod.list > /etc/apt/sources.list.d/mssql-release.list
apt-get update
ACCEPT_EULA=Y apt-get install -y msodbcsql18
gunicorn --bind=0.0.0.0:8000 --workers=4 --timeout=120 app:app
```

### 5. Deploy via ZIP
```bash
cd SmartFixers-BEapp
zip -r ../backend.zip . --exclude "__pycache__/*" "*.pyc"
az webapp deploy --resource-group DevAnalytiqRG \
  --name SmartFixers-BEapp \
  --src-path ../backend.zip
```

### 6. Verify backend is running
Visit: `https://smartfixers-beapp.azurewebsites.net/api/health`
You should see: `{"status":"ok","message":"SmartFixers API is running 🚀"}`

---

## PART C — Deploy Frontend (SmartFixers-FEapp)

### 1. Create Azure Web App
- Name: `SmartFixers-FEapp`
- Runtime: **Python 3.12**
- OS: Linux
- Same region as backend

### 2. Set Application Settings
| Key | Value |
|-----|-------|
| `API_BASE` | `https://smartfixers-beapp.azurewebsites.net` |
| `SECRET_KEY` | `fe_session_secret_xK9pL2mN` |
| `SCM_DO_BUILD_DURING_DEPLOYMENT` | `true` |

### 3. Set startup command
```
gunicorn --bind=0.0.0.0:8000 --workers=2 app:app
```

### 4. Deploy via ZIP
```bash
cd SmartFixers-FEapp
zip -r ../frontend.zip . --exclude "__pycache__/*" "*.pyc"
az webapp deploy --resource-group DevAnalytiqRG \
  --name SmartFixers-FEapp \
  --src-path ../frontend.zip
```

### 5. Verify
Visit: `https://smartfixers-feapp.azurewebsites.net`
You should see the Smart Fixers landing page!

---

## PART D — Configure CORS on Backend

After both apps are deployed, update CORS in `SmartFixers-BEapp/app.py`:
```python
CORS(app, supports_credentials=True, origins=[
    "https://smartfixers-feapp.azurewebsites.net",
    "https://your-custom-domain.com",  # if using custom domain
])
```
Redeploy the backend after this change.

---

## Demo Accounts

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@smartfixers.com | admin123 |
| User | ravi@example.com | user123 |

---

## API Endpoints Reference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/health` | None | Health check |
| POST | `/api/auth/signup` | None | Register |
| POST | `/api/auth/login` | None | Login |
| POST | `/api/auth/logout` | User | Logout |
| GET | `/api/auth/me` | User | Current session |
| GET/PUT | `/api/profile` | User | Profile |
| GET | `/api/car/brands` | User | Car brands |
| GET | `/api/car/models/{id}` | User | Car models |
| GET | `/api/bike/brands` | User | Bike brands |
| GET | `/api/bike/models/{id}` | User | Bike models |
| GET | `/api/services/{type}` | User | Services (car/bike) |
| GET | `/api/drivers` | User | Available drivers |
| GET/POST | `/api/bookings` | User | Bookings CRUD |
| POST | `/api/bookings/{id}/cancel` | User | Cancel booking |
| GET | `/api/bookings/stats` | User | Booking stats |
| POST | `/api/ai/detect` | User | Issue detection |
| POST | `/api/ai/chat` | User | FixBot chat |
| GET | `/api/admin/stats` | Admin | Dashboard stats |
| GET | `/api/admin/bookings` | Admin | All bookings |
| PUT | `/api/admin/bookings/{id}/status` | Admin | Update status |
| GET | `/api/admin/users` | Admin | All users |
| PUT | `/api/admin/users/{id}/toggle` | Admin | Enable/disable |
| GET/POST | `/api/admin/mechanics` | Admin | Mechanics CRUD |
| DELETE | `/api/admin/mechanics/{id}` | Admin | Delete mechanic |
| GET/POST | `/api/admin/drivers` | Admin | Drivers CRUD |
| DELETE | `/api/admin/drivers/{id}` | Admin | Delete driver |
| GET | `/api/admin/services` | Admin | All services |
| PUT | `/api/admin/services/{id}` | Admin | Update price |
