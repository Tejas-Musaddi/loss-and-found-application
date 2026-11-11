# Lost & Found Management System — Architecture Documentation

## 1. System Overview

The platform connects members of a college community who lose personal property with individuals who find items. It is designed to be **secure, scalable, and multi-tenant** (supporting multiple campuses/institutions).

```
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND LAYER                         │
│  HTML5 + Modern CSS3 + Vanilla JavaScript (Fetch API)       │
│  Supabase Client SDK (Client-side Session & Auth Storage)   │
└──────────────────────────────┬──────────────────────────────┘
                               │
                HTTP REST (Bearer JWT Auth)
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                    FASTAPI BACKEND LAYER                    │
│  - API Routing & Input Validation (Pydantic v2)             │
│  - JWT Verification & Server-Side RBAC (Member/Admin/Sec)   │
│  - Weighted Matching Engine (5 Attributes)                  │
│  - Claim Verification & Recovery State Machines             │
│  - FindMate AI Orchestrator (Google Gemini 1.5 Flash)       │
│  - Controlled Tool Calling (8 Authorized Backend Tools)     │
└──────────────────────────────┬──────────────────────────────┘
                               │
             Supabase Python SDK (PostgREST / Auth)
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                   SUPABASE PLATFORM LAYER                   │
│  - PostgreSQL Database (10 Normalized Tables + Indexes)     │
│  - Row Level Security (RLS) Policies                        │
│  - Supabase Auth (auth.users + Auto-Profile Sync Trigger)   │
│  - Supabase Storage (Public Images / Private Evidence)      │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Core Architecture Components

### A. Frontend Layer
- **No Heavy Framework Overhead**: Built with clean, standard HTML5, CSS3, and modern JavaScript for maximum responsiveness and browser compatibility.
- **Client-Side Auth**: Supabase JS SDK manages user sessions, refreshes access tokens, and securely passes Bearer JWTs to FastAPI.
- **Privacy Masking**: Public views (Explore, Search) never render `private_details` or confidential proof.

### B. FastAPI Backend Layer
- **Security Boundary**: Frontend is never trusted for user IDs, community IDs, or permissions. Every protected endpoint extracts and validates the Supabase JWT.
- **Service & Repository Pattern**:
  - `Repositories`: Manage table queries, index usage, and transactions.
  - `Services`: Enforce business logic, state transitions, and privacy rules.
  - `API Routers`: Handle serialization, query parameter validation, and HTTP status codes.

### C. Supabase PostgreSQL & RLS Layer
- **Multi-Tenant Community Isolation**: Every report, claim, session, and profile references a `community_id`.
- **Automatic User Provisioning**: PostgreSQL trigger `on_auth_user_created` synchronizes `auth.users` into `public.profiles` with safe default `MEMBER` role.
- **Row Level Security (RLS)**: Enforces access control at the database engine level.

---

## 3. Role-Based Access Control (RBAC) Matrix

| Operation | MEMBER | ADMINISTRATOR | SECURITY PERSONNEL |
|---|:---:|:---:|:---:|
| Browse & Search Reports | ✅ | ✅ | ✅ |
| Report Lost / Found Item | ✅ | ✅ | ✅ |
| View `private_details` on Report | Own Item Only | ✅ | ✅ |
| Edit Report | Own (if OPEN) | ✅ | Own (if OPEN) |
| Hard Delete Report | ❌ (Unless no claims) | ✅ | ❌ |
| Submit Ownership Claim | ✅ | ✅ | ✅ |
| Approve / Reject Claim | ❌ | ✅ | ❌ |
| View Approved Custody Queue | ❌ | ✅ | ✅ |
| Record Physical Item Handover | ❌ | ✅ | ✅ |
| Manage User Roles & Verification | ❌ | ✅ | ❌ |
| Use FindMate AI Assistant | ✅ | ✅ | ✅ |

---

## 4. Weighted Matching Engine (Section 8)

The engine calculates similarity scores ($0-100\%$) between items of opposite types (`LOST` $\leftrightarrow$ `FOUND`) within the same community:

$$\text{Total Score} = S_{\text{cat}} + S_{\text{text}} + S_{\text{loc}} + S_{\text{date}} + S_{\text{attr}}$$

| Attribute | Max Weight | Calculation Logic |
|---|:---:|---|
| **Category** | 30% | Exact match = 30 pts; mismatch = 0 pts. |
| **Item Name & Description** | 30% | Tokenized Jaccard overlap on Title (65%) and Description (35%) after stop-word removal. |
| **Location** | 20% | Identical location name = 20 pts; shared location keywords = proportional overlap. |
| **Date Proximity** | 15% | Same day / 24 hrs = 15 pts; $\le 3\text{ days} = 12.75\text{ pts}$; $\le 7\text{ days} = 9.75\text{ pts}$; $\le 14\text{ days} = 6.0\text{ pts}$; $\le 30\text{ days} = 2.25\text{ pts}$. |
| **Colour & Brand** | 5% | Colour match = 3 pts; Brand match = 2 pts. |

---

## 5. FindMate AI Tool Architecture (Section 6)

FindMate interacts with the database exclusively through **authorized backend services**:

```mermaid
sequenceDiagram
    actor User
    participant FindMate as FindMate Orchestrator
    participant Gemini as Google Gemini 1.5 Flash
    participant Tools as FindMateToolExecutor
    participant DB as FastAPI Services & Supabase

    User->>FindMate: "I lost my black wallet in the library yesterday"
    FindMate->>Gemini: Prompt + Conversation History + 8 Tool Declarations
    Gemini-->>FindMate: functionCall: create_lost_report(title, category, color, location)
    FindMate->>Tools: execute_tool("create_lost_report", args, user)
    Tools->>DB: ReportService.create_report(user, report_data)
    DB-->>Tools: Report created (ID: 550e8400-...)
    Tools-->>FindMate: {"status": "success", "report_id": "550e8400-..."}
    FindMate->>Gemini: functionResponse: {"report_id": "550e8400-..."}
    Gemini-->>FindMate: "I have filed your lost report for your Black Wallet! Report ID: 550e8400..."
    FindMate-->>User: Conversational response with actual ID & match monitoring
```
