# FindMate Lost & Found Platform — Production Deployment Guide

This guide provides step-by-step instructions for deploying the FindMate Lost & Found platform to staging and production environments.

---

## 1. System Requirements & Architecture Summary

| Component | Technology | Recommended Host |
|---|---|---|
| **Database & Auth** | Supabase (PostgreSQL 15+, Supabase Auth, GoTrue) | Supabase Managed Cloud |
| **Object Storage** | Supabase Storage (S3-compatible) | Supabase Managed Cloud |
| **Backend API** | FastAPI (Python 3.10+ / 3.11+), Uvicorn | Railway / Render / DigitalOcean / AWS ECS |
| **AI Assistant** | Gemini API (`gemini-1.5-flash` / `gemini-2.0-flash`) | Google AI Studio |
| **Frontend Web** | Vanilla HTML5 / CSS3 / ES6+ JavaScript | Vercel / Netlify / Cloudflare Pages / S3 |

---

## 2. Supabase Cloud Configuration

### 2.1 Create Supabase Project
1. Log in to [Supabase Console](https://supabase.com).
2. Click **New Project**, select an organization, name your project (e.g., `findmate-production`), and set a strong database password.
3. Choose the geographic region closest to your campus.

### 2.2 Run Database Migrations
Navigate to the **SQL Editor** in your Supabase dashboard and execute the migration files in this exact order:

1. **Schema & Indices**:
   Copy and run the contents of [`supabase/migrations/20261111000001_initial_schema.sql`](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/supabase/migrations/20261111000001_initial_schema.sql).
   - Creates custom enum types (`user_role`, `report_type`, `report_status`, `item_category`, `claim_status`, `verification_method`).
   - Provisions all 10 normalized tables with primary keys, foreign keys, cascade constraints, and updated-at triggers.
   - Installs GIN full-text search indexes on report titles and descriptions.

2. **Row-Level Security (RLS)**:
   Copy and run the contents of [`supabase/migrations/20261111000002_row_level_security.sql`](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/supabase/migrations/20261111000002_row_level_security.sql).
   - Enables RLS on all 10 tables.
   - Establishes helper functions (`get_user_role()`, `is_admin_or_security()`).
   - Grants read access to public listings while restricting `private_details` access.
   - Restricts claims, handovers, and admin audits according to the principle of least privilege.

3. **Initial Campus Seed (Optional)**:
   Copy and run [`supabase/seed.sql`](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/supabase/seed.sql) to seed default campus categories and test listings.

### 2.3 Storage Buckets Configuration
In Supabase dashboard, navigate to **Storage** and create two buckets:

1. **`item-images`**:
   - **Public Bucket**: **Enabled (Checked)**
   - **File Size Limit**: 5 MB
   - **Allowed MIME Types**: `image/jpeg`, `image/png`, `image/webp`
   - **Policy**:
     - *SELECT*: Allow public read (`bucket_id = 'item-images'`).
     - *INSERT*: Allow authenticated users (`auth.role() = 'authenticated'`).

2. **`claim-proofs`**:
   - **Public Bucket**: **Disabled (Unchecked - Private)**
   - **File Size Limit**: 10 MB
   - **Allowed MIME Types**: `image/jpeg`, `image/png`, `image/webp`, `application/pdf`
   - **Policy**:
     - *SELECT*: Allow owner of the claim or users with `ADMINISTRATOR` / `SECURITY` role.
     - *INSERT*: Allow authenticated users.

### 2.4 Authentication Settings
In Supabase dashboard, navigate to **Authentication -> URL Configuration**:
- **Site URL**: `https://your-domain.edu` (or `http://localhost:3000` for local dev)
- **Redirect URLs**:
  - `https://your-domain.edu/**`
  - `https://your-domain.edu/pages/auth.html`

---

## 3. Gemini AI Configuration

1. Visit [Google AI Studio](https://aistudio.google.com/) and sign in with your Google account.
2. Click **Get API key** and generate a new key for your project.
3. Save the key securely; it will be injected into the backend environment as `GEMINI_API_KEY`.
4. *Fallback Note*: If `GEMINI_API_KEY` is not set or network egress to Google AI is unavailable, FindMate automatically switches to its built-in rule-based intent fallback system without throwing runtime errors.

---

## 4. Backend API Deployment

### 4.1 Environment Configuration (`.env`)
Create a production `.env` file on your backend server:

```ini
# Supabase Configuration
SUPABASE_URL=https://<your-project-id>.supabase.co
SUPABASE_ANON_KEY=<your-supabase-anon-key>
SUPABASE_SERVICE_ROLE_KEY=<your-supabase-service-role-key>

# Gemini AI Configuration
GEMINI_API_KEY=<your-google-ai-studio-api-key>
GEMINI_MODEL=gemini-1.5-flash

# Backend Settings
PROJECT_NAME="FindMate Lost & Found API"
ENVIRONMENT=production
DEBUG=False
CORS_ORIGINS=["https://your-domain.edu", "https://admin.your-domain.edu"]
```

> [!CAUTION]
> Never commit `SUPABASE_SERVICE_ROLE_KEY` or `GEMINI_API_KEY` to public version control. In cloud platforms, set these via the host's encrypted environment variable dashboard.

### 4.2 Docker Deployment (Recommended)

Build and run using the production Docker configuration:

```bash
# Build Docker image
docker build -t findmate-api:latest -f backend/Dockerfile backend/

# Run container
docker run -d \
  --name findmate-api \
  -p 8000:8000 \
  --env-file backend/.env \
  --restart unless-stopped \
  findmate-api:latest
```

Example `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4", "--proxy-headers"]
```

### 4.3 Direct Linux / systemd Deployment

1. Set up system user and virtualenv:
   ```bash
   sudo useradd -m -s /bin/bash findmate
   sudo -u findmate git clone <repository-url> /home/findmate/app
   cd /home/findmate/app/backend
   python3 -m venv venv
   source venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

2. Create systemd service `/etc/systemd/system/findmate-api.service`:
   ```ini
   [Unit]
   Description=FindMate FastAPI Backend
   After=network.target

   [Service]
   User=findmate
   Group=findmate
   WorkingDirectory=/home/findmate/app/backend
   EnvironmentFile=/home/findmate/app/backend/.env
   ExecStart=/home/findmate/app/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 4

   Restart=always
   RestartSec=5

   [Install]
   WantedBy=multi-user.target
   ```

3. Enable and start:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now findmate-api
   ```

4. Nginx Reverse Proxy with TLS (Let's Encrypt):
   ```nginx
   server {
       server_name api.your-domain.edu;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
           proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
           proxy_set_header X-Forwarded-Proto $scheme;
       }
   }
   ```

---

## 5. Frontend Web Deployment

### 5.1 Environment Configuration (`frontend/js/api.js`)
Update the client-side configuration constants in [`frontend/js/api.js`](file:///c:/Users/tejas%20musaddi/Desktop/community%20project/frontend/js/api.js):

```javascript
window.CONFIG = {
  API_BASE: 'https://api.your-domain.edu/api',
  SUPABASE_URL: 'https://<your-project-id>.supabase.co',
  SUPABASE_ANON_KEY: '<your-supabase-anon-key>',
};
```

> [!NOTE]
> `SUPABASE_ANON_KEY` is designed to be public and safe in browser client code because data access is secured by Supabase Row-Level Security policies. **Never place `SUPABASE_SERVICE_ROLE_KEY` here.**

### 5.2 Static Hosting Deployment

The `frontend/` directory is 100% static (HTML, CSS, Vanilla JS) and can be deployed instantly to any CDN or edge host:

- **Vercel / Netlify**:
  - Root directory: `frontend/`
  - Build command: None (pure static)
  - Output directory: `.`
- **Cloudflare Pages**:
  - Connect your GitHub repository.
  - Set build directory to `frontend/`.
- **AWS S3 + CloudFront**:
  ```bash
  aws s3 sync frontend/ s3://findmate-static-frontend/ --delete
  aws cloudfront create-invalidation --distribution-id <DIST_ID> --paths "/*"
  ```

---

## 6. Pre-Flight Verification & Smoke Testing Checklist

After deployment, perform this end-to-end verification sequence:

- [ ] **1. Health Check**: Visit `https://api.your-domain.edu/api/health` -> verify `status: "healthy"`.
- [ ] **2. Swagger Docs**: Open `https://api.your-domain.edu/docs` -> inspect all 24 endpoints.
- [ ] **3. User Registration**: Open web portal -> Register new student account (`test@campus.edu`). Verify profile row created in Supabase `profiles` table.
- [ ] **4. Report Creation**:
  - Post a Lost report -> confirm upload to `item-images` bucket.
  - Post a Found report -> confirm public listing visibility.
- [ ] **5. Privacy Masking**: View the Lost report while logged out -> verify `private_details` is omitted from JSON and hidden on the web page.
- [ ] **6. Matching Engine**: Check matches tab -> verify score 0–100 calculation and explanation list.
- [ ] **7. Ownership Claim**: Submit a claim with proof upload -> verify document stored in private `claim-proofs` bucket.
- [ ] **8. Admin Decision**: Sign in as `ADMINISTRATOR` -> approve claim -> check status updates to `APPROVED`.
- [ ] **9. Security Handover**: Sign in as `SECURITY` -> custody queue displays item -> record ID verification and complete handover -> check item status becomes `RECOVERED`.
- [ ] **10. FindMate AI**: Open FindMate chat -> ask natural language question -> verify function calling and suggestion chip actions.
