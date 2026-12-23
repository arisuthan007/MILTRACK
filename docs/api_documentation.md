# API documentation

Base URL: `http://127.0.0.1:5000/api`

Except for `POST /auth/login`, endpoints require `Authorization: Bearer <access_token>`.

| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/auth/login` | Public | Authenticate and return access token |
| POST | `/auth/logout` | Authenticated | Client discards access token |
| GET | `/auth/me` | Authenticated | Current identity and role |
| GET | `/meta` | Authenticated | Accessible bases, categories and equipment |
| GET | `/dashboard` | Authenticated | Metrics, charts and movement detail; supports `start_date`, `end_date`, `base_id`, `equipment_id` |
| GET / POST | `/purchases` | Admin, commander, logistics | List or create purchases |
| GET / POST | `/transfers` | Admin, commander, logistics | List or create transfers |
| GET / POST | `/assignments` | Admin, commander | List or create assignments |
| PUT | `/assignments/{id}` | Admin, commander | Mark an active assignment returned |
| GET / POST | `/expenditures` | Admin, commander | List or create expenditure records |
| GET | `/inventory` | Authenticated | Current stock by base and equipment |
| GET / POST | `/users` | Admin | List or create accounts |
| PUT | `/users/{id}` | Admin | Enable, disable or reassign a user |
| GET | `/audit-logs` | Admin, commander | Read scoped audit history |

## Example purchase request

```json
{
  "base_id": 1,
  "equipment_id": 1,
  "quantity": 4,
  "date": "2026-12-21",
  "reference": "PO-DEMO-1004",
  "remarks": "Fictional training dataset"
}
```

## Example transfer request

```json
{
  "source_base_id": 1,
  "destination_base_id": 2,
  "equipment_id": 1,
  "quantity": 2,
  "date": "2026-12-21",
  "reference": "TRF-DEMO-1004"
}
```

## Response conventions

Successful creation returns HTTP 201. Invalid data returns HTTP 400, unauthorized requests return HTTP 401, forbidden role/base access returns HTTP 403, missing records return HTTP 404, and stock or uniqueness conflicts return HTTP 409.
