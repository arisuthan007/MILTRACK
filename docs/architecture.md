# Architecture

MILTRACK uses a three-layer architecture. The React client presents role-aware screens and sends JSON requests through Axios. The Flask REST API authenticates users with JWTs, enforces role and base scope on protected routes, validates requests and coordinates transactional business operations. PostgreSQL stores users, base records, equipment, operational records, an inventory transaction ledger and audit events.

```mermaid
flowchart TD
  U[User / Browser] --> R[React + Vite]
  R -->|HTTPS JSON + JWT| A[Flask REST API]
  A --> AUTH[JWT and RBAC checks]
  AUTH --> S[Business services and validation]
  S --> DB[(PostgreSQL)]
  S --> LEDGER[Inventory transaction ledger]
  S --> AUDIT[Audit log]
```

## Transaction boundaries

Purchases, transfers and expenditures write their operational record, ledger entry or entries, and audit event within a database transaction. Transfers write both the source decrement and destination increment together. Assignments are tracked independently because issuing an asset to personnel does not consume the asset.

## Data handling

The application is configured for fictional demonstration records. The local frontend uses Vite's development proxy to forward `/api` and `/health` requests to Flask.
