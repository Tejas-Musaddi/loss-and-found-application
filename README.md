# FindMate — Campus Lost & Found Community Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110.0-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://python.org)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL%20%7C%20Auth%20%7C%20Storage-3ECF8E.svg?logo=supabase&logoColor=white)](https://supabase.com)
[![Google Gemini](https://img.shields.io/badge/Gemini%20AI-Function%20Calling-4285F4.svg?logo=google&logoColor=white)](https://ai.google.dev)
[![Tests](https://img.shields.io/badge/Tests-68%2F68%20Passing-brightgreen.svg)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/backend/tests)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A production-ready, secure, and intelligent Lost & Found management platform engineered specifically for collegiate campus communities. FindMate combines an intuitive, responsive web experience with a high-performance **FastAPI** backend, **Supabase PostgreSQL** (with rigorous Row-Level Security), a **5-Attribute Weighted Matching Engine**, an audited **Claims & Custody Handover Workflow**, and **FindMate AI** — a conversational assistant powered by Google Gemini function calling with 8 backend tools.

---

## Key Features

- **Responsive Web Application (12 Pages)**: Clean, accessible, mobile-first interface designed with CSS variables, accessible color contrasts, and interactive toast/modal components.
- **Privacy-Preserving Reporting**: Public listings mask serial numbers, confidential marks, and lock screen wallpapers. Only the verified reporter, campus administrators, or security officers can access private verification attributes.
- **5-Attribute Weighted Matching Engine**: Evaluates item candidates in real-time across Category (30%), Text Semantics (30%), Campus Location (20%), Temporal Proximity (15%), and Physical Attributes (5%), returning a 0–100 score and transparent human explanations.
- **Ownership Claim & Verification Lifecycle**: Multi-step state machine (`SUBMITTED` -> `UNDER_REVIEW` -> `APPROVED` -> `HANDOVER_COMPLETE` / `RECOVERED`).
- **Campus Security Custody Handover**: Physical item handovers are verified in-person with government/student photo IDs, officer badge signatures, recipient tokens, and immutable audit logs.
- **FindMate AI (Gemini Function Calling)**: Conversational assistant capable of executing 8 authorized backend tools (searching found items, checking claim status, recommending categories, scheduling custody visits, drafting reports) with intelligent local fallback.
- **Role-Based Access Control (RBAC)**: Strict role separation between `MEMBER`, `ADMINISTRATOR`, and `SECURITY` enforced at both the API layer (FastAPI dependencies) and database layer (Supabase RLS).

---

## Architectural Overview

```
┌────────────────────────────────────────────────────────────────────────┐
│                        FRONTEND WEB PORTAL                             │
│     (HTML5 / CSS3 / Vanilla ES6+ / Supabase JS / Modern SVG Icons)     │
└──────────────────┬─────────────────────────────────┬───────────────────┘
                   │ HTTPS / REST (Supabase JWT)     │ Supabase Storage Upload
                   ▼                                 ▼
┌─────────────────────────────────────────┐   ┌──────────────────────────┐
│             FASTAPI BACKEND             │   │     SUPABASE STORAGE     │
│  - JWT Verification & RBAC Middleware   │   │  - item-images (Public)  │
│  - Privacy Masking Serialization        │   │  - claim-proofs (Priv)   │
│  - 5-Attribute Weighted Matching Engine │   └──────────────────────────┘
│  - Claim State Machine & Handover Logic │
│  - FindMate AI Orchestrator (Gemini)    │
└────────────┬────────────────────────────┘
             │ Service Role / PostgREST
             ▼
┌────────────────────────────────────────────────────────────────────────┐
│                          SUPABASE POSTGRESQL                           │
│  - 10 Normalized Tables & Custom Postgres Enums                        │
│  - Row-Level Security (RLS) on all tables                              │
│  - GIN Full-Text Search Indexes                                        │
│  - Auto-updating timestamp triggers                                    │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Technology Stack

| Layer | Component | Description |
|---|---|---|
| **Frontend** | HTML5, CSS3, Vanilla JS | 12 responsive pages, tokenized CSS theme, toast notifications, Supabase JS SDK v2 |
| **Backend** | Python 3.11+, FastAPI, Uvicorn | Async REST API, Pydantic v2 schemas, Dependency Injection, Swagger UI |
| **Database** | PostgreSQL 15+ via Supabase | 10 normalized tables, RLS policies, GIN indexes, CASCADE FKs |
| **Authentication** | Supabase Auth | Secure email/password login, JWT tokens, RBAC roles (`MEMBER`, `ADMINISTRATOR`, `SECURITY`) |
| **Storage** | Supabase Storage | S3-compatible buckets (`item-images`, `claim-proofs`) |
| **AI Assistant** | Google Gemini API | `gemini-1.5-flash` / `gemini-2.0-flash` with 8 backend tools and local rule fallback |
| **Testing** | Pytest, HTTPX TestClient | 68 automated unit, integration, RBAC, and end-to-end lifecycle tests |

---

## Platform Pages & Interfaces

1. [Landing Page (`frontend/index.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/index.html): Hero search, live counter stats, interactive how-it-works, recent campus listings.
2. [Authentication (`frontend/pages/auth.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/auth.html): Login, account registration, email-confirmation guidance, visible authentication errors, and password recovery.
3. [Member Dashboard (`frontend/pages/dashboard.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/dashboard.html): Overview of personal active reports, claims status, and quick-action shortcuts.
4. [Report Lost Item (`frontend/pages/report-lost.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/report-lost.html): Detailed report submission with private proof disclosure guidance.
5. [Report Found Item (`frontend/pages/report-found.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/report-found.html): Found item logging with custody drop-off location selection.
6. [Explore & Search (`frontend/pages/explore.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/explore.html): Real-time keyword filter, category chips, status pills, date pickers, and responsive grid.
7. [Item Details (`frontend/pages/item-detail.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/item-detail.html): High-resolution image view, timeline, confidential proof banner (owner/staff only), and claim trigger.
8. [Matches Comparison (`frontend/pages/matches.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/matches.html): Side-by-side comparison cards, score breakdown tags, and relevance feedback (👍/👎).
9. [My Claims (`frontend/pages/my-claims.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/my-claims.html): Historical timeline of submitted claims with review status and withdrawal actions.
10. [FindMate AI Assistant (`frontend/pages/chat.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/chat.html): Multi-session conversational UI with tool execution badges and suggestion action chips.
11. [Administrator Dashboard (`frontend/pages/admin.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/admin.html): Platform analytics, claims decision review center, report moderation, and user role management.
12. [Security Custody Desk (`frontend/pages/security.html`)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/pages/security.html): Approved handover queue, photo ID verification modal, and physical custody audit logs.

---

## Quick Start Guide

### Prerequisites
- Python 3.11+
- Git
- A Supabase project (Free tier works perfectly at [supabase.com](https://supabase.com))
- Google AI Studio API Key (Optional; fallback works offline)

### 1. Setup Database
1. Open the **SQL Editor** in your Supabase dashboard.
2. Run [`supabase/migrations/20261111000001_initial_schema.sql`](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/supabase/migrations/20261111000001_initial_schema.sql).
3. Run [`supabase/migrations/20261111000002_row_level_security.sql`](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/supabase/migrations/20261111000002_row_level_security.sql).
4. Run [`supabase/seed.sql`](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/supabase/seed.sql) to populate test campus locations.

### 2. Configure Backend
```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env and supply your SUPABASE_URL, SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY
```

### 3. Start the Backend Server
```bash
uvicorn app.main:app --reload --port 8000
```
- Interactive Swagger API Documentation: [http://localhost:8000/docs](http://localhost:8000/docs)
- API Health Status: [http://localhost:8000/api/health](http://localhost:8000/api/health)

### 4. Launch the Web Client
Serve the `frontend/` directory with any static server:
```bash
# Using Python built-in HTTP server:
cd frontend
python -m http.server 3000
```
Visit [http://localhost:3000](http://localhost:3000) in your web browser.

---

## Running the Automated Test Suite

The test suite covers schema validation, JWT auth, RBAC permissions, privacy masking, the 5-attribute matching algorithm, claim transitions, security custody handovers, FindMate AI tool execution, and full end-to-end user journeys:

```bash
cd backend
venv\Scripts\activate
pytest tests/ -v
```

**Results: 68 passed in ~1.1 seconds.**

```
tests/test_admin_service.py ...........                                  [ 16%]
tests/test_claims_service.py ..........                                  [ 30%]
tests/test_e2e_workflow.py .                                             [ 32%]
tests/test_findmate_tools.py ..........                                  [ 47%]
tests/test_health.py ..                                                  [ 50%]
tests/test_matching_service.py .........                                 [ 63%]
tests/test_rbac.py ........                                              [ 75%]
tests/test_reports_service.py ...............                            [ 97%]
tests/test_security_service.py ..                                        [100%]
============================== 68 passed in 1.10s ==============================
```

---

## Comprehensive Documentation Links

- **[System Architecture Guide](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/docs/ARCHITECTURE.md)**: Layered architecture, entity relationship flow, RBAC security matrix, matching weight formula, and FindMate tool calling sequence diagram.
- **[Database Entity Relationship Diagram (ERD)](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/docs/ERD.md)**: Full 10-table schema diagram with column types, keys, triggers, and foreign key relations.
- **[REST API Reference](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/docs/API.md)**: Detailed specifications for all 24 API endpoints, query parameters, auth roles, and request/response payloads.
- **[Production Deployment Guide](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/docs/DEPLOYMENT.md)**: Production guide covering Supabase cloud settings, Storage buckets, Docker containerization, systemd service, Nginx reverse proxy, and CDN frontend hosting.

---

## Project Structure

```
community project/
├── backend/
│   ├── app/
│   │   ├── api/                 # Endpoint routers (auth, reports, matches, claims, chat, admin, security)
│   │   ├── chatbot/             # FindMate AI (orchestrator, 8 tools, fallback parser)
│   │   ├── core/                # App config, dual Supabase clients, JWT/RBAC security
│   │   ├── middleware/          # Security headers, logging, error handling
│   │   ├── models/              # Postgres table models, enum definitions
│   │   ├── repositories/        # Data access layer (reports, claims, profiles, feedback)
│   │   ├── schemas/             # Pydantic v2 validation & privacy masking schemas
│   │   ├── services/            # Business logic (matching engine, claims, handover, admin)
│   │   └── main.py              # FastAPI app initialization, CORS, router mounting
│   ├── tests/                   # Pytest automated test suite (68 tests)
│   ├── requirements.txt         # Pinned production dependencies
│   └── .env.example             # Environment configuration template
├── frontend/
│   ├── css/
│   │   └── style.css            # Production CSS theme, design tokens, badges, cards, modals
│   ├── js/
│   │   ├── api.js               # API client, fetch wrapper, token handling, toast notifications
│   │   └── auth.js              # Supabase Auth client, session observer, role helpers
│   ├── pages/                   # 11 web application page views
│   └── index.html               # Main public portal landing page
├── supabase/
│   ├── migrations/              # SQL migrations (Initial schema + Row Level Security)
│   └── seed.sql                 # Sample campus data
├── docs/
│   ├── ARCHITECTURE.md          # Architecture & Sequence flows
│   ├── ERD.md                   # Database Entity Relationship Diagram
│   ├── API.md                   # Complete REST API reference
│   └── DEPLOYMENT.md            # Cloud deployment & hardening guide
└── README.md                    # Project overview & quickstart
```

---

## Development Phases Completed

- [x] **Phase 1**: Project Setup, Architecture Planning & Supabase Configuration
- [x] **Phase 2**: PostgreSQL Schema (10 Tables), SQL Migrations, GIN Indexes & RLS Policies
- [x] **Phase 3**: Authentication, JWT Verification, Profile Service & RBAC Middleware
- [x] **Phase 4**: Lost & Found Reporting APIs with Strict Privacy Masking
- [x] **Phase 5**: Frontend Foundation, Modern CSS Design Tokens & Base Pages
- [x] **Phase 6**: Multi-Criteria Search, Real-Time Filters & Item Detail Views
- [x] **Phase 7**: 5-Attribute Weighted Matching Engine (0–100 Score) & Feedback Loop
- [x] **Phase 8**: Ownership Claims State Machine & Campus Security Handover Auditing
- [x] **Phase 9**: FindMate AI Assistant (Gemini Function Calling + 8 Authorized Backend Tools)
- [x] **Phase 10**: Administrator Dashboard & Campus Security Custody Management Desk
- [x] **Phase 11**: Automated Testing Suite (68/68 Passing Unit, RBAC, and E2E Tests)
- [x] **Phase 12**: Technical Documentation, ERD, API Reference & Production Deployment Guide

---

## License

This project is licensed under the MIT License — open for collegiate institutions and community deployments.
