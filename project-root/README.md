# Customer Data Pipeline

A 3-service Docker data pipeline:
**Flask (mock data)** → **FastAPI (ingest + query)** → **PostgreSQL (storage)**

JWT authentication protects all customer endpoints.

---

## Project Structure

```
project-root/
├── .env                        ← secrets (never commit this)
├── .env.example                ← safe template to commit
├── .gitignore
├── docker-compose.yml
├── mock-server/
│   ├── app.py
│   ├── data/customers.json
│   ├── Dockerfile
│   └── requirements.txt
└── pipeline-service/
    ├── main.py
    ├── auth.py                 ← JWT logic (PyJWT + pwdlib/bcrypt)
    ├── database.py
    ├── schemas.py              ← Pydantic models
    ├── wait-for-db.sh          ← waits for Postgres before starting
    ├── Dockerfile
    ├── requirements.txt
    ├── models/
    │   ├── customer.py
    │   └── user.py
    ├── routers/
    │   └── auth.py             ← /register, /token, /me
    └── services/
        └── ingestion.py        ← bulk upsert via INSERT ON CONFLICT
```

---

## Prerequisites

- Docker Desktop (running)
- Docker Compose v2+

---

## How to Run

```bash
# 1. Enter the project folder
cd project-root

# 2. Build and start all 3 services
docker-compose up -d --build

# 3. Check all services are running
docker-compose ps

# 4. Watch logs if something looks wrong
docker-compose logs -f pipeline-service
```

---

## Step-by-Step API Usage

### Step 1 — Register a user
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "myuser", "email": "me@email.com", "password": "secret123"}'
```

### Step 2 — Login and get a token
```bash
curl -X POST http://localhost:8000/api/auth/token \
  -d "username=myuser&password=secret123"

# Response:
# {"access_token": "eyJ...", "token_type": "bearer"}
```

### Step 3 — Ingest data (requires token)
```bash
curl -X POST http://localhost:8000/api/ingest \
  -H "Authorization: Bearer eyJ..."
```

### Step 4 — Query customers (requires token)
```bash
# Paginated list
curl "http://localhost:8000/api/customers?page=1&limit=5" \
  -H "Authorization: Bearer eyJ..."

# Single customer
curl http://localhost:8000/api/customers/CUST001 \
  -H "Authorization: Bearer eyJ..."
```

---

## All Endpoints

| Service | Endpoint | Method | Auth | Description |
|---|---|---|---|---|
| Flask | `/api/health` | GET | ❌ | Health check |
| Flask | `/api/customers` | GET | ❌ | Paginated list |
| Flask | `/api/customers/{id}` | GET | ❌ | Single customer |
| FastAPI | `/api/health` | GET | ❌ | Health check |
| FastAPI | `/api/auth/register` | POST | ❌ | Register user |
| FastAPI | `/api/auth/token` | POST | ❌ | Login → JWT |
| FastAPI | `/api/auth/me` | GET | 🔒 | Current user |
| FastAPI | `/api/ingest` | POST | 🔒 | Ingest from Flask |
| FastAPI | `/api/customers` | GET | 🔒 | Paginated from DB |
| FastAPI | `/api/customers/{id}` | GET | 🔒 | Single from DB |

**Swagger UI**: http://localhost:8000/docs

---

## Stopping

```bash
docker-compose down        # stop containers, keep DB data
docker-compose down -v     # stop + delete DB volume (fresh start)
```

---

## Troubleshooting

```bash
# Pipeline service keeps restarting?
docker-compose logs pipeline-service

# Database not ready?
docker-compose logs postgres

# Rebuild from scratch
docker-compose down -v
docker-compose up -d --build
```
