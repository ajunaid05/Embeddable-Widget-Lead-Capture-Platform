# BUILDLOG.md - AI Usage & Architecture Decisions Log

## 1. Architectural Strategy & Design Choices
- **Language & Framework**: Python 3.10+ using FastAPI. Chosen for high-performance async processing, Pydantic data boundary validation, and automatic OpenAPI documentation generation.
- **Database & Containerization**: Full Docker support added via `Dockerfile` and `docker-compose.yml` deploying a **PostgreSQL 16** container (`postgres:16-alpine`), the FastAPI application container, and the customer test page container. Supports SQLite fallback out-of-the-box for quick local dev without Docker.
- **Multi-Tenant Isolation**: Every `Widget` is explicitly tied to a `User` (tenant) record. Authenticated API routes verify tenant ownership on every query and mutation (`WHERE user_id = current_user.id`), preventing cross-tenant data leaks.
- **Widget Delivery & Isolation**: Form elements are dynamically injected inside a closed **Shadow DOM** (`element.attachShadow({mode: 'open'})`). This prevents host website CSS (like global `input` or `button` styles) from distorting widget aesthetics, while also preventing widget CSS from bleeding into the host page.
- **Hardened Public Submission Endpoint**:
  - **CORS**: Handles preflight `OPTIONS` requests seamlessly with configurable CORS headers allowing submissions from external origins.
  - **Payload Limits**: Custom FastAPI middleware rejects payloads exceeding 100KB with HTTP `413 Payload Too Large`.
  - **Boundary Validation**: Pydantic schemas enforce type safety and required fields. Invalid payloads return clean HTTP `400 Bad Request` JSON responses.
  - **Abuse Defense**: Sliding-window rate limiter per IP / per widget returning HTTP `429 Too Many Requests`. Honeypot field (`website_hp`) filters automated spam bots without executing business logic.
  - **Enrichment Fallback Chain**: Asynchronous lookup tries Provider A (`ip-api.com`), falling back to Provider B (`ipapi.co`) if A fails or times out. If both providers fail or IP is private/localhost, submission succeeds gracefully with fallback geo values.
  - **Resilient Side Effects**: Background confirmation email / webhook notifications run inside an isolated `try/except` wrapper. Failures are logged without altering the HTTP response or aborting the database save.

## 2. AI Assistance & Refinements
- **Where AI Helped**:
  - Structuring boilerplate FastAPI models, schemas, and routes cleanly across decoupled app layers.
  - Creating `Dockerfile` and `docker-compose.yml` multi-container setup with Postgres health checks and dependency ordering.
  - Generating test cases for edge-case HTTP behaviors (CORS preflight, payload size rejection, rate limit bursts).
  - Crafting the client-side JavaScript loader (`widget.js`) with Shadow DOM injection.
- **Corrections & Adjustments**:
  - Added `psycopg2-binary` to `requirements.txt` for PostgreSQL database engine connectivity.
  - Adjusted rate limiting to handle IPv4/IPv6 client IP detection behind proxy headers (`X-Forwarded-For`).
  - Hardened geo enrichment timeout logic (2.0s timeout per provider) to prevent network stalls on public submissions.

## 3. Verification & Compliance
- System thoroughly verified via automated pytest suite (17/17 PASSED) and cross-origin manual tests (`http://localhost:8001` customer site calling `http://localhost:8000` API).
