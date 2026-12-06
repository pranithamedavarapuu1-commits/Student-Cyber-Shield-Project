# Student Cyber Shield — Production Deployment Guide

This guide deploys **Student Cyber Shield** across **GitHub + Supabase PostgreSQL + Render (FastAPI Backend) + Vercel (React/Vite Frontend)**.

---

## 1. Open in Visual Studio Code

```powershell
cd C:\Users\PC\.gemini\antigravity\scratch\student-cyber-shield
code student-cyber-shield.code-workspace
```

Recommended extensions are listed in `.vscode/extensions.json`. Debug profiles are in `.vscode/launch.json`, and run/test tasks are in `.vscode/tasks.json`.

---

## 2. Push Source Code to GitHub (Never Commit `.env` or `.pgdata`)

Verify `.gitignore` excludes `.env`, `backend/.env`, `frontend/.env`, `.pgdata/`, `encrypted_vault/`, `.venv/`, and `node_modules/`.

```powershell
cd C:\Users\PC\.gemini\antigravity\scratch\student-cyber-shield
git init
git add .
git status   # Confirm NO .env or private files appear!
git commit -m "Initial commit: Student Cyber Shield platform"
git branch -M main
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/student-cyber-shield.git
git push -u origin main
```

---

## 3. Database Deployment (Supabase PostgreSQL)

1. Sign in to [Supabase](https://supabase.com) and create a new project (`student-cyber-shield`).
2. Under **Project Settings → Database → Connection string (URI / Session pooler)**, copy the PostgreSQL URI and format it with `+psycopg`:
   ```text
   postgresql+psycopg://postgres.<project-ref>:<DB_PASSWORD>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require
   ```
3. Enable daily automated backups in Supabase **Database → Backups** (included on Supabase Pro, or export via `pg_dump` on Free tier).
4. Migrations (`alembic upgrade head`) and seeding the 50 reference companies run automatically when the Render backend starts.

---

## 4. Backend Deployment (Render Web Service)

1. Sign in to [Render](https://render.com) → **New + → Blueprint** (or **Web Service**) and connect your GitHub repository (`render.yaml` is already included at the repo root!).
2. Confirm settings:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3 (`backend/runtime.txt` pins `3.11.9`)
   - **Build Command:** `pip install -r requirements.txt && python -m app.ml.train_models`
   - **Start Command:** `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
3. Set these **Environment Variables** in Render:
   - `DATABASE_URL`: Your Supabase PostgreSQL URI (`postgresql+psycopg://...?sslmode=require`)
   - `JWT_SECRET_KEY`: Strong 48+ char random secret
   - `FILE_ENCRYPTION_MASTER_KEY`: 32-byte URL-safe base64 key (`python -c "import os, base64; print(base64.urlsafe_b64encode(os.urandom(32)).decode())"`)
   - `STORAGE_BACKEND`: `database` (ensures encrypted documents persist in PostgreSQL across Render restarts!)
   - `COOKIE_SECURE`: `true`
   - `CORS_ORIGINS`: `https://<your-vercel-app>.vercel.app`
   - `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD`: Your production admin credentials
   - *(Optional)* `EMAIL_PROVIDER=smtp` or `resend` + credentials for live Email OTP; `SMS_PROVIDER=twilio` + credentials for SMS OTP.
4. Deploy and verify `https://<your-backend>.onrender.com/api/health` returns `{"status":"ok","service":"Student Cyber Shield"}`.

---

## 5. Frontend Deployment (Vercel)

1. Sign in to [Vercel](https://vercel.com) → **Add New → Project** → Import your GitHub repository.
2. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** `Vite`
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
   - *(SPA routing rewrites for React Router are pre-configured in `frontend/vercel.json`.)*
3. Add **Environment Variable** in Vercel:
   - `VITE_API_BASE_URL` = `https://<your-backend>.onrender.com/api`
4. Deploy Vercel, copy your live `https://<your-vercel-app>.vercel.app` URL, and ensure `CORS_ORIGINS` on Render matches that exact origin (no trailing slash).

---

## 6. Post-Deployment Checklist

- Open `https://<your-vercel-app>.vercel.app` in a fresh browser and on mobile.
- Refresh nested routes (e.g. `/login`, `/dashboard`, `/impact`) to verify `vercel.json` SPA fallback.
- Register a new student account, run Company Search (`TCS` + unknown startup), Offer Letter Scanner (Mode A & Mode B), Job Detector, UPI Detector, QR Scanner, URL Scanner, PDF report download, and verify another user cannot access those documents/reports.
