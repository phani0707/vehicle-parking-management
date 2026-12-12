# Vehicle Parking Management System

A production-oriented Vehicle Parking Management application built with **Python (FastAPI)**, **React (Vite)**, and **PostgreSQL**, instrumented with **OpenTelemetry** (distributed tracing & OTLP metrics), **Prometheus**-compatible metrics, and **structured JSON logging** ready for containerization and deployment on **Docker / Kubernetes / Amazon EKS**.

> [!IMPORTANT]
> **Scope Boundary**: This repository contains **application source code, container build definitions (`Dockerfile`), and application telemetry instrumentation only**. Infrastructure and monitoring platforms (Terraform, Kubernetes/EKS manifests, Helm charts, CI/CD pipelines, Prometheus, Grafana, OpenTelemetry Collector, Jaeger, Fluent Bit, Elasticsearch, Kibana, AWS CloudWatch) are intentionally excluded and configured independently.

---

## 1. Application Architecture

The backend follows a clean, layered architecture so business logic remains independent of HTTP transport, database SQL, and observability vendors:

```mermaid
flowchart LR
    React["React SPA + OTel Web SDK"] -->|"REST + W3C traceparent"| API["FastAPI Routes (/api/v1)"]
    API --> Auth["JWT Auth & RBAC"]
    API --> Services["Business Services (Parking, Fee, QR Ticket, Reports)"]
    Services --> Repos["SQLAlchemy Repositories"]
    Repos --> PG[("PostgreSQL")]

    AppObs["App Telemetry Layer"] -->|"/metrics"| Prom["Prometheus (External)"]
    AppObs -->|"OTLP (4317/4318)"| OTelCol["OTel Collector (External)"]
    OTelCol --> Jaeger["Jaeger (External)"]
    AppObs -->|"JSON stdout/stderr"| FB["Fluent Bit (External)"]
    FB --> ES["Elasticsearch -> Kibana (External)"]
    FB --> CW["AWS CloudWatch (External)"]
```

### Parking Rules & Capacity Defaults
- **Floor 1**: 100 Car slots (`C-001` to `C-100`) — **₹50.00 / hour** (`INR`)
- **Floor 2**: 500 Bike slots (`B-001` to `B-500`) — **₹30.00 / hour** (`INR`)
- **Fee Calculation**: `ceil(duration_hours) × hourly_rate` with a **1-hour minimum** charge.
- **Initial Admin Seed**: On startup, if the `users` table is empty, a `superadmin` user is created from `INITIAL_ADMIN_USERNAME` / `INITIAL_ADMIN_EMAIL` / `INITIAL_ADMIN_PASSWORD` (development default: `admin` / `Admin@123456`).
- **Production Guard**: With `APP_ENV=production`, the API refuses to start while `JWT_SECRET_KEY` (32+ chars), `PAYMENT_WEBHOOK_SECRET` or `INITIAL_ADMIN_PASSWORD` still hold their development defaults.

---

## 2. Repository Structure

```text
vehicle-parking-management/
├── backend/
│   ├── alembic/                  # Database migrations (env.py + versions/)
│   ├── app/
│   │   ├── api/v1/               # REST API routes (auth, vehicles, parking, reports)
│   │   ├── core/                 # Settings, bcrypt/JWT security, domain exceptions
│   │   ├── database/             # SQLAlchemy DeclarativeBase & pooled SessionLocal
│   │   ├── health/               # /health (liveness) and /ready (DB readiness)
│   │   ├── middleware/           # CORS, HTTP metrics context, structured error handler
│   │   ├── models/               # ORM models (User, Vehicle, ParkingSlot, ParkingSession, ParkingTicket)
│   │   ├── observability/        # JSON logging, Prometheus + OTLP metrics, OTel tracing
│   │   ├── repositories/         # Data access layer
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # Business logic
│   │   └── main.py               # FastAPI app & graceful lifespan
│   ├── tests/                    # pytest unit, API, DB, and telemetry tests
│   ├── .env.example
│   ├── alembic.ini
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/           # Reusable UI, dashboard, vehicle, and parking components
│   │   ├── context/              # AuthContext
│   │   ├── hooks/                # useAuth, usePagination, useApi
│   │   ├── observability/        # OpenTelemetry browser tracing + error/perf tracking
│   │   ├── pages/                # Login, Dashboard, Vehicles, Slots, Entry, Exit, History, Reports
│   │   ├── services/             # Axios API client & domain service wrappers
│   │   ├── utils/                # Constants, INR/date formatters, form validators
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── tests/                    # Vitest + React Testing Library tests
│   ├── .env.example
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   └── vite.config.js
├── docker-compose.yml            # Local development convenience only
└── README.md
```

---

## 3. Backend Setup

```bash
cd vehicle-parking-management/backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS:        source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

---

## 4. Frontend Setup

```bash
cd vehicle-parking-management/frontend
npm install
cp .env.example .env
```

---

## 5. Database Setup (PostgreSQL & Alembic)

1. Provision a PostgreSQL 16+ database and user matching `DATABASE_URL`.
2. Run Alembic migrations from `backend/`:

```bash
alembic upgrade head
```

The initial migration (`0001_initial_schema`) creates `users`, `vehicles`, `parking_slots`, `parking_sessions`, and `parking_tickets` with indexes and foreign keys.

---

## 6. Environment Variables

### Backend (`backend/.env.example`)

| Variable | Default (Local Dev) | Description |
|---|---|---|
| `APP_NAME` | `vehicle-parking-management` | Service identifier |
| `APP_VERSION` | `1.0.0` | Application version |
| `APP_ENV` | `development` | Deployment environment (`development`, `staging`, `production`) |
| `DEBUG` | `false` | Enables SQL echo when `true` |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Uvicorn bind address and port |
| `DATABASE_URL` | `postgresql://parking_user:parking_pass@localhost:5432/parking_db` | PostgreSQL connection string |
| `DB_POOL_SIZE` | `10` | SQLAlchemy connection pool size |
| `DB_MAX_OVERFLOW` | `20` | Max extra overflow connections |
| `DB_POOL_TIMEOUT` | `30` | Connection pool wait timeout (seconds) |
| `DB_POOL_RECYCLE` | `1800` | Connection recycle age (seconds) |
| `JWT_SECRET_KEY` | `change-me-...` | **Required secret** for HS256 JWT signing |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `JWT_EXPIRATION_MINUTES` | `60` | Access token lifetime |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:3000,http://localhost:5173` | Comma-separated allowed frontend origins |
| `LOG_LEVEL` | `INFO` | Python root log level |
| `OTEL_SERVICE_NAME` | `vehicle-parking-management` | OTel `service.name` resource attribute |
| `OTEL_SERVICE_VERSION` | `1.0.0` | OTel `service.version` resource attribute |
| `OTEL_ENVIRONMENT` | `development` | OTel `deployment.environment` attribute |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:4317` | OTel Collector OTLP endpoint |
| `OTEL_EXPORTER_OTLP_PROTOCOL` | `grpc` | `grpc` or `http` |
| `OTEL_TRACES_ENABLED` | `true` | Enable/disable OTel trace export |
| `OTEL_METRICS_ENABLED` | `true` | Enable/disable OTel OTLP metrics export |
| `OTEL_METRICS_EXPORT_INTERVAL_MS` | `60000` | OTLP metric push interval (ms) |
| `CAR_HOURLY_RATE` | `50.00` | Car hourly parking fee |
| `BIKE_HOURLY_RATE` | `30.00` | Bike hourly parking fee |
| `TOTAL_CAR_SLOTS` | `100` | Floor 1 car capacity |
| `TOTAL_BIKE_SLOTS` | `500` | Floor 2 bike capacity |
| `FEE_CURRENCY` | `INR` | Currency code |
| `UPI_MERCHANT_VPA` | `parkops@upi` | Merchant UPI VPA used for dynamic exit QR codes |
| `UPI_MERCHANT_NAME` | `ParkOps Parking` | Payee display name in UPI deep links |
| `UPI_PAYMENT_GATEWAY_URL` | *(empty)* | Optional external UPI gateway QR creation endpoint |
| `UPI_PAYMENT_GATEWAY_API_KEY` | *(empty)* | Optional Bearer API key for external UPI gateway |
| `PAYMENT_WEBHOOK_SECRET` | `change-me-...` | HMAC-SHA256 secret verifying `X-Webhook-Signature` |

### Frontend (`frontend/.env.example`)

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend REST API base URL |
| `VITE_APP_ENV` | `development` | Environment attribute for browser traces |
| `VITE_APP_VERSION` | `1.0.0` | Frontend version attribute |
| `VITE_OTEL_SERVICE_NAME` | `vehicle-parking-frontend` | Browser OTel `service.name` |
| `VITE_OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:4318` | OTLP/HTTP Collector endpoint (CORS enabled on collector) |
| `VITE_OTEL_TRACES_ENABLED` | `true` | Enable/disable browser OTLP trace export |

---

## 7. Running Locally

### Option A: Local Processes
1. Start PostgreSQL and run `alembic upgrade head`.
2. Start backend:
   ```bash
   cd backend
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
3. Start frontend:
   ```bash
   cd frontend
   npm run dev
   ```
4. Open `http://localhost:3000` and log in with `admin` / `Admin@123456`.

### Option B: Local Docker Compose
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API & Swagger UI: `http://localhost:8000/docs`

---

## 8. Running Tests

### Backend (`pytest`)
Tests use isolated per-test SQLite databases so they run without external PostgreSQL:
```bash
cd backend
pytest -v
```

### Frontend (`vitest`)
```bash
cd frontend
npm test
npm run build
```

---

## 9. API Endpoints (`/api/v1`)

| Domain | Method & Path | Description | Auth |
|---|---|---|---|
| Auth | `POST /api/v1/auth/login` | Exchange username/password for JWT | Public |
| Auth | `POST /api/v1/auth/register` | Create new admin account | Superadmin |
| Auth | `GET /api/v1/auth/me` | Current user profile | Bearer JWT |
| Vehicles | `POST /api/v1/vehicles/` | Register car or bike | Bearer JWT |
| Vehicles | `GET /api/v1/vehicles/` | List vehicles (paginated, `vehicle_type` filter) | Bearer JWT |
| Vehicles | `GET /api/v1/vehicles/search?q=` | Search by registration # or owner | Bearer JWT |
| Vehicles | `GET /api/v1/vehicles/{id}` | Get vehicle by UUID | Bearer JWT |
| Vehicles | `PUT /api/v1/vehicles/{id}` | Update owner contact details | Bearer JWT |
| Vehicles | `DELETE /api/v1/vehicles/{id}` | Delete vehicle | Bearer JWT |
| Parking | `POST /api/v1/parking/entry` | Allocate slot + create session + QR ticket | Bearer JWT |
| Parking | `POST /api/v1/parking/exit/{session_id}` | Complete session + calculate INR fee + generate UPI QR + free slot | Bearer JWT |
| Parking | `POST /api/v1/parking/exit/{session_id}/confirm-payment` | Operator fallback to mark UPI payment as `paid` | Bearer JWT |
| Payments | `POST /api/v1/payments/upi-webhook` | Gateway callback (`payment.captured` / `payment.failed`) | HMAC-SHA256 (`X-Webhook-Signature`) |
| Parking | `GET /api/v1/parking/slots` | Car/bike/overall availability summary | Bearer JWT |
| Parking | `GET /api/v1/parking/slots/all` | Filter slots by `slot_type`, `status`, `floor` | Bearer JWT |
| Parking | `GET /api/v1/parking/sessions` | Paginated sessions (`status`, `vehicle_type`) | Bearer JWT |
| Parking | `GET /api/v1/parking/sessions/{id}` | Get session details | Bearer JWT |
| Parking | `GET /api/v1/parking/active` | List currently parked vehicles | Bearer JWT |
| Parking | `GET /api/v1/parking/ticket/{session_id}` | Retrieve QR parking ticket | Bearer JWT |
| Reports | `GET /api/v1/reports/daily?report_date=` | Hourly & daily summary | Bearer JWT |
| Reports | `GET /api/v1/reports/weekly?start_date=` | 7-day summary & daily revenue | Bearer JWT |
| Reports | `GET /api/v1/reports/monthly?year=&month=` | Monthly summary & peak day | Bearer JWT |
| Reports | `GET /api/v1/reports/revenue` | Overall INR revenue by vehicle type | Bearer JWT |

---

## 10. Health & Readiness Endpoints

- `GET /health` (**Liveness**): Returns `200 OK` whenever the FastAPI process is alive. Does **not** query PostgreSQL so transient DB hiccups do not trigger unnecessary pod restarts.
- `GET /ready` (**Readiness**): Executes `SELECT 1` against PostgreSQL. Returns `200 OK` (`ready`) when connected, or `503 Service Unavailable` (`not_ready`) if the database is unreachable.

---

## 11. Application Metrics (`/metrics`)

Served in Prometheus text exposition format at `GET /metrics` (and optionally pushed via OTLP when `OTEL_METRICS_ENABLED=true`). All labels are strictly bounded-cardinality:

- **HTTP**: `http_requests_total`, `http_request_duration_seconds`, `http_errors_total`, `http_active_requests`
- **Database & Runtime**: `db_operation_duration_seconds`, `db_connection_errors_total`, `app_uptime_seconds`, `app_exceptions_total`
- **Parking Business Metrics**:
  - `parking_slots_available{slot_type, floor}` / `parking_slots_total{slot_type, floor}`
  - `registered_vehicles_total{vehicle_type}`
  - `active_parking_sessions{vehicle_type}`
  - `vehicle_entry_total{vehicle_type}` / `vehicle_exit_total{vehicle_type}`
  - `parking_fee_transactions_total{vehicle_type, currency}` / `parking_fee_failed_total{vehicle_type}`

---

## 12. OpenTelemetry Tracing & W3C Correlation

- Backend initializes `TracerProvider` with `service.name`, `service.version`, and `deployment.environment` resource attributes, auto-instrumenting **FastAPI**, **SQLAlchemy**, and **httpx**, plus custom spans (`auth.*`, `vehicle.*`, `parking.*`, `ticket.*`, `report.*`).
- Frontend initializes `WebTracerProvider` and propagates W3C `traceparent` headers on API requests to `VITE_API_BASE_URL`, plus spans for JS errors, API failures, and navigation timing.
- Neither backend nor frontend records passwords, JWTs, or personal details in span attributes.

---

## 13. Structured JSON Logging Format

All backend logs are written to `stdout` in JSON format for container log collectors:

```json
{
  "timestamp": "2026-12-07 11:10:04,619",
  "level": "INFO",
  "logger": "app.services.parking_service",
  "message": "Vehicle entered parking facility",
  "vehicle_type": "car",
  "slot_number": "C-001",
  "floor": "1",
  "service": "vehicle-parking-management",
  "version": "1.0.0",
  "environment": "production",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "span_id": "00f067aa0ba902b7"
}
```

---

## 14. External Telemetry Integration Guide (Your Infrastructure Responsibilities)

| Signal | Completed in Application | What You Must Configure Externally |
|---|---|---|
| **Metrics → Prometheus → Grafana** | Exposes Prometheus `/metrics` on port `8000` (+ optional OTLP metrics push) | Deploy Prometheus with scrape config (`path: /metrics`, `port: 8000`) or EKS `ServiceMonitor`; import/create Grafana dashboards pointing to Prometheus. |
| **Logs → Fluent Bit → Elasticsearch → Kibana** | Emits single-line JSON logs with `trace_id` & `span_id` to container `stdout`/`stderr` | Deploy Fluent Bit DaemonSet on EKS with CRI/Docker JSON parser reading pod logs, and configure output plugin to your Elasticsearch cluster + Kibana index patterns. |
| **Traces → OTel Collector → Jaeger** | Backend exports OTLP (gRPC `4317` / HTTP `4318`); frontend exports OTLP/HTTP (`4318`) with W3C `traceparent` | Deploy OpenTelemetry Collector with `otlp` receiver (enable CORS for browser OTLP/HTTP), configure `otlp` exporter to Jaeger, and set `OTEL_EXPORTER_OTLP_ENDPOINT` on app pods. |
| **AWS CloudWatch** | Standard JSON `stdout` logs and OTLP metrics/traces | Configure Fluent Bit `cloudwatch_logs` output or AWS Distro for OpenTelemetry (ADOT) Collector on EKS with IAM IRSA permissions to send logs/metrics/traces to CloudWatch & X-Ray. |

### Checklist for Your EKS / Terraform / CI/CD Setup
1. **Database**: Provision Amazon RDS for PostgreSQL, store connection string in Secrets Manager, inject `DATABASE_URL` into backend pods, and run `alembic upgrade head` as a pre-deploy job/init step.
2. **Secrets & Env**: Generate a strong `JWT_SECRET_KEY` and configure `CORS_ALLOWED_ORIGINS` to your production frontend domain.
3. **Kubernetes Probes**: Point `livenessProbe` to `GET /health` (port `8000`) and `readinessProbe` to `GET /ready` (port `8000`). Frontend container serves on port `8080` with `GET /health`.
4. **CI/CD**: Build and push `backend/Dockerfile` and `frontend/Dockerfile` (passing `VITE_API_BASE_URL` and `VITE_OTEL_EXPORTER_OTLP_ENDPOINT` build args for frontend).
