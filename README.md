# FlyRank Lead Capture & Embeddable Widget Platform

A production-hardened embeddable lead-capture platform in Python (FastAPI). Customers construct customizable widgets (signup forms, call-to-action cards, popovers), embed them on any website with a single `<script>` snippet, and capture validated, rate-limited, enriched, and dashboarded submissions.

---

## 🏗️ Architecture Overview

```
Widget Owner (Authenticated JWT)
  ├──► POST /api/v1/auth/register & login
  ├──► CRUD /api/v1/widgets (Multi-tenant isolated)
  └──► GET  /api/v1/dashboard/stats & submissions

Customer Site (External Origin: http://localhost:8001)
  ├──► <script src="http://localhost:8000/widget.js" data-widget-id="..."></script>
  ├──► GET /api/v1/public/widgets/:id/config (Public · Cached 60s · CORS)
  └──► Renders Encapsulated Form inside Shadow DOM

Website Visitor
  └──► POST /api/v1/public/widgets/:id/submissions (Public · CORS)
        ├── 1. Boundary Validation (Malformed -> 400, >100KB -> 413)
        ├── 2. Rate Limiter & Spam Check (Burst -> 429, Honeypot -> 400)
        ├── 3. Geo Enrichment Fallback Chain:
        │      Provider A (ip-api.com) ──(fails)──► Provider B (ipapi.co) ──(fails)──► Store anyway
        ├── 4. Database Persistence (PostgreSQL / SQLite)
        └── 5. Resilient Notification Side Effect (Failures logged, NEVER block submission response)
```

---

## 🐳 Running with Docker & Docker Compose (Recommended)

Boot the full stack (PostgreSQL database + FastAPI backend + Customer test website) with a single command:

```bash
docker compose up --build
```

### What Docker spins up automatically:
- 🐘 **PostgreSQL Container (`db`)**: Running on port `5432` with automatic health checks.
- ⚡ **FastAPI App Container (`app`)**: Running on `http://localhost:8000` connected to Postgres.
- 🌐 **Customer Test Website (`customer_site`)**: Running on `http://localhost:8001` (second origin).

### Seed Docker Database:
To seed demo tenants, widgets, and submissions inside the running app container:
```bash
docker exec -it flyrank_platform_app python seed.py
```

---

## 💻 Running Locally Without Docker

### 1. Prerequisites & Dependencies
```bash
pip install -r requirements.txt
```

### 2. Seed Demo Data
```bash
python seed.py
```

### 3. Run FastAPI Application
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
Interactive OpenAPI documentation: `http://localhost:8000/docs`

### 4. Serve Customer Test Site (Second Origin)
```bash
python -m http.server 8001 --directory customer_site
```
Visit `http://localhost:8001` to view the live form embedded cross-origin inside a Shadow DOM!

---

## 🧪 Running Automated Tests

Run the full `pytest` suite:
```bash
python -m pytest -v
```

The test suite covers:
- Tenant isolation & multi-tenant authorization
- Widget CRUD & snippet generation
- Script delivery & config caching headers
- OPTIONS CORS preflight compliance
- Boundary validation (400, 413)
- Rate limiting (429) & honeypot spam filter
- 3-tier Geo Enrichment fallback chain
- Resilient notification side-effect handling
