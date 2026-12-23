# MILTRACK

MILTRACK is a web-based asset inventory and logistics management application. It provides base-scoped stock visibility, purchase records, inter-base transfers, personnel assignments, expenditure records and an audit trail. The included demonstration dataset uses fictional bases and generic equipment.

## Technology

- Frontend: React, Vite, Tailwind CSS, React Router, Axios, Recharts and Lucide React
- Backend: Python, Flask, SQLAlchemy, Flask-Migrate and JWT authentication
- Database: PostgreSQL 16
- Local development: Windows 11, VS Code and Docker Desktop

## Project structure

- `frontend/` React application
- `backend/` Flask API, ORM models, seed utility and tests
- `database/` PostgreSQL schema and sample reference data
- `docs/` architecture, schema, access-control, API and setup documentation

## Requirements

- Python 3.11 or later
- Node.js 20 or later
- Docker Desktop with Docker Compose, or a local PostgreSQL 15+ installation

## Run on Windows 11

Open PowerShell in the `MILTRACK` folder.

### 1. Start PostgreSQL

```powershell
docker compose up -d db
```

### 2. Configure the backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` if your database credentials differ. The supplied local Docker configuration uses:

`postgresql+psycopg://miltrack:miltrack_dev@localhost:5432/miltrack`

Initialize and seed the database:

```powershell
python -c "from app import create_app,db; app=create_app(); app.app_context().push(); db.create_all()"
python seed.py
python app.py
```

The API runs at `http://127.0.0.1:5000`. Check `http://127.0.0.1:5000/health`.

### 3. Start the frontend

Open a second PowerShell terminal in the project folder:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Demonstration accounts

The seed script creates these local demonstration accounts:

| Role | Email | Password |
|---|---|---|
| Administrator | admin@miltrack.local | AdminDemo!2026 |
| Base Commander | commander@miltrack.local | AdminDemo!2026 |
| Logistics Officer | logistics@miltrack.local | AdminDemo!2026 |

Change demonstration credentials and secrets before deploying outside a local development environment.

## Inventory rules

- Opening balance is the sum of ledger entries before the selected reporting period.
- Net movement is purchases plus transfers in minus transfers out.
- Closing physical balance is opening balance plus period net movement minus period expenditure.
- Active assignments are reported separately and reduce available stock, not physical closing balance.
- Transfers create paired source and destination ledger entries in one database transaction.
- Negative stock and transfers of assigned stock are rejected by the API.

## Tests

From `backend/` with the virtual environment active:

```powershell
pip install pytest
pytest
```

## Database backup

```powershell
docker exec miltrack-db pg_dump -U miltrack -d miltrack -F c -f /tmp/miltrack.dump
docker cp miltrack-db:/tmp/miltrack.dump ../miltrack.dump
```

Restore a custom-format dump with `pg_restore` after creating an empty database.

## API reference

See `docs/api_documentation.md`. All `/api` endpoints except login require a bearer access token unless explicitly noted.

## Security and deployment notes

This repository is a local academic demonstration, not a certified operational military system. Use fictional information only. The API uses role checks and base scoping, but production deployment requires a security review, managed secrets, TLS, stronger token revocation/session handling, rate limiting, backup testing, monitoring and independent penetration testing. Do not deploy with the demonstration passwords or development secrets.
