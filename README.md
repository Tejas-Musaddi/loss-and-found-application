# Lost & Found Management System

A community-based platform connecting people who lose items with people who find them. Built for college communities.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript, Supabase JS SDK |
| Backend | Python 3.11+, FastAPI, Uvicorn |
| Database | Supabase PostgreSQL |
| Auth | Supabase Auth |
| Storage | Supabase Storage |
| AI | Google Gemini API |

## Architecture

```
Frontend → FastAPI → Supabase (PostgreSQL / Auth / Storage)
                  → Gemini API (AI features)
```

## Quick Start

### Prerequisites

- Python 3.11+
- A Supabase project ([supabase.com](https://supabase.com))
- Git

### 1. Clone and navigate

```bash
cd "community project"
```

### 2. Create virtual environment

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
copy .env.example .env
# Edit .env with your Supabase credentials
```

Required variables:
- `SUPABASE_URL` — Your Supabase project URL
- `SUPABASE_ANON_KEY` — Public anon key
- `SUPABASE_SERVICE_ROLE_KEY` — Service role key

### 5. Run the server

```bash
uvicorn app.main:app --reload --port 8000
```

### 6. Verify

- API docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health check: [http://localhost:8000/api/health](http://localhost:8000/api/health)

### 7. Run tests

```bash
pytest tests/ -v
```

### 8. Open the frontend

Open `frontend/index.html` in a browser (or use Live Server on port 5500).

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── core/                # Config, Supabase client, security
│   ├── models/              # Database models
│   ├── schemas/             # Request/response schemas
│   ├── api/                 # Route handlers
│   ├── services/            # Business logic
│   ├── repositories/        # Data access
│   ├── chatbot/             # FindMate AI
│   ├── middleware/          # Custom middleware
│   └── utils/               # Helpers
├── tests/
├── requirements.txt
└── .env.example

supabase/
└── migrations/              # SQL migration files

frontend/
├── index.html
├── pages/
├── css/
├── js/
└── assets/
```

## Development Phases

1. ✅ Project setup & Supabase configuration
2. ⬜ PostgreSQL schema, migrations & RLS
3. ⬜ Authentication & profiles
4. ⬜ Lost/found reporting APIs
5. ⬜ Frontend foundation
6. ⬜ Search & filtering
7. ⬜ Matching engine
8. ⬜ Claims & recovery
9. ⬜ FindMate AI integration
10. ⬜ Admin/security dashboards
11. ⬜ Testing & bug fixing
12. ⬜ Documentation & deployment

## License

This project is developed for educational and community use.
