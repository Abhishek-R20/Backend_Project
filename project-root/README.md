# Customer Data Pipeline

A 3-service Docker data pipeline:  
**Flask (mock data)** → **FastAPI (ingest + query)** → **PostgreSQL (storage)**

---

## Project Structure

```
project-root/
├── docker-compose.yml
├── README.md
├── mock-server/
│   ├── app.py                  # Flask REST API
│   ├── data/customers.json     # 22 customer records
│   ├── Dockerfile
│   └── requirements.txt
└── pipeline-service/
    ├── main.py                 # FastAPI endpoints
    ├── database.py             # SQLAlchemy engine + session
    ├── models/
    │   └── customer.py         # Customer ORM model
    ├── services/
    │   └── ingestion.py        # Fetch + upsert logic
    ├── Dockerfile
    └── requirements.txt
```

---

## Prerequisites

- Docker Desktop (running)
- Docker Compose v2+

---

## How to Run

```bash
# 1. Clone / enter the project folder
cd project-root

# 2. Build and start all 3 services
docker-compose up -d --build

# 3. Wait ~10 seconds for services to be ready
```

---

## API Endpoints

### Flask Mock Server — port 5000

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | GET | Health check |
| `/api/customers` | GET | Paginated list (`?page=1&limit=10`) |
| `/api/customers/{id}` | GET | Single customer |

```bash
# Health check
curl http://localhost:5000/api/health

# Get first 5 customers
curl "http://localhost:5000/api/customers?page=1&limit=5"

# Get specific customer
curl http://localhost:5000/api/customers/CUST001
```

---

### FastAPI Pipeline — port 8000

| Endpoint | Method | Description |
|---|---|---|
| `/api/health` | GET | Health check |
| `/api/ingest` | POST | Fetch all from Flask → upsert to PostgreSQL |
| `/api/customers` | GET | Paginated list from DB (`?page=1&limit=10`) |
| `/api/customers/{id}` | GET | Single customer from DB |

```bash
# Trigger data ingestion (run this first!)
curl -X POST http://localhost:8000/api/ingest

# Get customers from database
curl "http://localhost:8000/api/customers?page=1&limit=5"

# Get single customer
curl http://localhost:8000/api/customers/CUST001
```

---

## Stopping Services

```bash
docker-compose down          # stop containers
docker-compose down -v       # stop + delete database volume
```

---

## FastAPI Interactive Docs

Visit **http://localhost:8000/docs** in your browser for auto-generated Swagger UI.
