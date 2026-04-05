#  Finance Tracker API

A production-ready **Finance Tracking System** built with **FastAPI**, **SQLAlchemy 2.0 (Async)**, and **JWT-based RBAC**. It supports full transaction CRUD, role-gated analytics, and ships with Docker, Alembic migrations, and a comprehensive test suite.

---

##  Architecture

The system follows a strict **layered Clean Architecture**:

```
HTTP Request
     │
     ▼
┌─────────────┐
│   Routers   │  ← Thin: parse request, call service, return response
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Services   │  ← Business logic, RBAC rules, analytics aggregation
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    CRUD     │  ← Pure DB I/O only; no logic
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Models    │  ← SQLAlchemy ORM definitions
└─────────────┘
```

**Core principle:** _No business logic in route handlers. No database queries in service methods that could be reused as plain functions._

---

##  Project Structure

```
finance-tracker/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── __init__.py          # Aggregated APIRouter
│   │       ├── auth.py              # /register, /login, /me
│   │       ├── users.py             # Admin user management
│   │       ├── transactions.py      # Transaction CRUD + filtering
│   │       ├── analytics.py         # Analyst/Admin analytics endpoints
│   │       └── dependencies.py      # get_current_user, RoleChecker
│   ├── core/
│   │   ├── exceptions.py            # AppError hierarchy
│   │   └── security.py              # JWT + bcrypt helpers
│   ├── crud/
│   │   ├── user.py                  # User DB operations
│   │   └── transaction.py           # Transaction DB operations
│   ├── models/
│   │   ├── user.py                  # User ORM model + UserRole enum
│   │   └── transaction.py           # Transaction ORM model + enums
│   ├── schemas/
│   │   ├── user.py                  # Pydantic v2 user schemas
│   │   ├── transaction.py           # Pydantic v2 transaction schemas
│   │   └── analytics.py             # Pydantic v2 analytics response schemas
│   ├── services/
│   │   ├── auth.py                  # AuthService (register, login)
│   │   └── finance.py               # FinanceService (CRUD + analytics)
│   ├── config.py                    # Pydantic Settings (env vars)
│   ├── database.py                  # Async engine, session, Base
│   └── main.py                      # App factory, middleware, exception handlers
├── alembic/
│   ├── versions/
│   │   └── 0001_initial.py          # Initial schema migration
│   ├── env.py                       # Async migration environment
│   └── script.py.mako
├── tests/
│   ├── conftest.py                  # Fixtures: DB, client, users, auth headers
│   ├── test_auth.py                 # Auth endpoint integration tests
│   ├── test_transactions.py         # Transaction CRUD + RBAC tests
│   ├── test_analytics.py            # Analytics access control tests
│   └── test_users.py                # User management tests
├── scripts/
│   └── seed.py                      # Realistic dummy data seeder
├── Dockerfile                       # Multi-stage, non-root user
├── docker-compose.yml               # API + PostgreSQL + seed service
├── requirements.txt
├── pytest.ini
├── alembic.ini
└── .env.example
```

---

##  RBAC — Role-Based Access Control

| Capability | Viewer | Analyst | Admin |
|---|:---:|:---:|:---:|
| Create own transactions | ✅ | ✅ | ✅ |
| Read own transactions | ✅ | ✅ | ✅ |
| Update own transactions | ✅ | ❌ | ✅ |
| Delete transactions | ❌ | ❌ | ✅ |
| Read **all** users' transactions | ❌ | ❌ | ✅ |
| Balance summary | ❌ | ✅ | ✅ |
| Category breakdown | ❌ | ✅ | ✅ |
| Monthly summaries | ❌ | ✅ | ✅ |
| Full analytics dashboard | ❌ | ✅ | ✅ |
| User management | ❌ | ❌ | ✅ |

> **Analysts** scope all analytics to their own transactions.  
> **Admins** see analytics and records across **all** users.

---

##  Quick Start

### Option A — Docker Compose (Recommended)

```bash
# 1. Copy environment file
cp .env.example .env

# 2. Start the API + PostgreSQL
docker compose up --build -d

# 3. Seed the database with demo data
docker compose --profile seed up seed

# 4. Open the interactive docs
open http://localhost:8000/docs
```

### Option B — Local Development (SQLite)

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy and configure environment variables
cp .env.example .env
# Edit .env — the default SQLite URL works out of the box

# 4. Start the development server
uvicorn app.main:app --reload --port 8000

# 5. (Optional) Seed with demo data
python scripts/seed.py
```

---

##  API Endpoints

### Authentication
| Method | Path | Description | Auth Required |
|---|---|---|:---:|
| `POST` | `/api/v1/auth/register` | Register a new user | ❌ |
| `POST` | `/api/v1/auth/login` | Login and get JWT | ❌ |
| `GET` | `/api/v1/auth/me` | Get current user profile | ✅ |

### Transactions
| Method | Path | Description | Min Role |
|---|---|---|---|
| `GET` | `/api/v1/transactions/` | List transactions (with filters) | Viewer |
| `POST` | `/api/v1/transactions/` | Create a transaction | Viewer |
| `GET` | `/api/v1/transactions/{id}` | Get a single transaction | Viewer |
| `PATCH` | `/api/v1/transactions/{id}` | Update a transaction | Viewer |
| `DELETE` | `/api/v1/transactions/{id}` | Delete a transaction | Admin |

**Query Parameters for `GET /transactions/`:**
- `start_date` — ISO date (e.g. `2024-01-01`)
- `end_date` — ISO date
- `category` — e.g. `salary`, `food`, `housing`
- `type` — `income` or `expense`
- `min_amount` / `max_amount`
- `skip` / `limit` (pagination)

### Analytics _(Analyst + Admin only)_
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/analytics/balance` | Net balance summary |
| `GET` | `/api/v1/analytics/breakdown` | Per-category totals + percentages |
| `GET` | `/api/v1/analytics/monthly` | Month-by-month history |
| `GET` | `/api/v1/analytics/dashboard` | Full dashboard (all of the above) |

### Users _(Admin only)_
| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/users/` | List all users |
| `GET` | `/api/v1/users/{id}` | Get user by ID |
| `PATCH` | `/api/v1/users/{id}` | Update role / status |
| `DELETE` | `/api/v1/users/{id}` | Delete user (cascades transactions) |

---

##  Running Tests

```bash
# Install dependencies (if not already done)
pip install -r requirements.txt

# Run full test suite
pytest

# With coverage report
pytest --cov=app --cov-report=term-missing

# Run a specific test file
pytest tests/test_transactions.py -v
```

Tests use an **in-memory SQLite** database that is created fresh and torn down for every test function, ensuring full isolation.

---

##  Database Migrations (Alembic)

```bash
# Apply all pending migrations
alembic upgrade head

# Generate a new migration after model changes
alembic revision --autogenerate -m "add description column"

# Downgrade one revision
alembic downgrade -1

# View migration history
alembic history --verbose
```

---

##  Demo Credentials (after running seed.py)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@financeapp.com` | `Admin@secure1` |
| Analyst | `analyst@financeapp.com` | `Analyst@secure1` |
| Viewer | `viewer@financeapp.com` | `Viewer@secure1` |

---

##  Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | SQLite file | SQLAlchemy async DSN |
| `SECRET_KEY` | _(placeholder)_ | JWT signing key — **change in production** |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Token lifetime (24 hrs) |
| `DEBUG` | `false` | Enable SQLAlchemy echo |
| `ALLOWED_ORIGINS` | `[...]` | CORS allowed origins |

---

##  Design Decisions & Assumptions

1. **SQLite in development, PostgreSQL in production.** The async drivers (`aiosqlite` / `asyncpg`) are swapped via `DATABASE_URL` with no code changes.

2. **Amount stored as Float.** For a production financial system, consider `Decimal` / `NUMERIC(12,2)` to avoid floating-point drift. The current choice keeps the demo simple.

3. **JWT claims embed the role** for fast, DB-free permission checks on every request. If a role is changed by an Admin, the user must re-login to receive an updated token.

4. **Analysts are read-only on transactions.** Their value is in analytics, not in data entry, which maps to a real-world segregation of duties.

5. **Cascade deletes.** Deleting a user removes all their transactions. An alternative production pattern is a soft-delete with `is_deleted` flags.

6. **Single currency assumed.** A `currency` column and FX rate table would be needed for multi-currency support.

7. **No email verification.** For production, integrate an SMTP service (e.g. SendGrid) with a verification flow before account activation.

---

##  License

MIT
