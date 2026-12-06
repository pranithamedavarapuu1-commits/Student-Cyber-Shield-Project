# Student Cyber Shield

> **"Your Digital Guardian Against Job Scams and Payment Fraud."**

- **GitHub Repository:** https://github.com/pranithamedavarapuu1-commits/Student-Cyber-Shield-Project
- **Live Public Website (Production URL):** *Pending cloud link — deploy from this GitHub repo using the 3 steps below (Supabase + Render + Vercel) and replace this line with your `https://<your-app>.vercel.app` link.*

---

## Go Live in 3 Steps (Permanent 24/7 Link for Investors & Team)

`http://127.0.0.1:5173` only works on one PC while it is powered on. To open **Student Cyber Shield** anytime from anywhere (phone, partner laptop, investor browser):

1. **Database (Supabase PostgreSQL — Free Tier):**
   - Create a project at https://supabase.com → copy the **Connection String (URI)** (`postgresql+psycopg://postgres.<ref>:<PASSWORD>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require`).
2. **Backend API (Render — Free Tier via `render.yaml`):**
   - Sign in with GitHub at https://dashboard.render.com → **New + → Blueprint** → select `pranithamedavarapuu1-commits/Student-Cyber-Shield-Project`.
   - Paste `DATABASE_URL` (from Step 1) and `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD`. Copy your generated `https://<your-api>.onrender.com` URL.
3. **Frontend Website (Vercel — Free Tier via `frontend/vercel.json`):**
   - Sign in with GitHub at https://vercel.com/new → import `pranithamedavarapuu1-commits/Student-Cyber-Shield-Project`.
   - Set **Root Directory** to `frontend`, Framework to `Vite`, and add Env Var `VITE_API_BASE_URL` = `https://<your-api>.onrender.com/api`.
   - Deploy to get your permanent public link `https://<your-app>.vercel.app`, then set `CORS_ORIGINS` = `https://<your-app>.vercel.app` in Render.

---

Student Cyber Shield is a full-stack AI-powered cybersecurity SaaS platform built to protect college students, fresh graduates, and job seekers from fake job advertisements, fraudulent internships, suspicious QR codes, phishing URLs, and UPI payment scams.

---

## Key Capabilities

- **Module A — AI Fake Job & Internship Detector**: TF-IDF + Logistic Regression NLP classifier combined with registration-fee, urgency, free-webmail, and domain-mismatch heuristics.
- **Module B — AI UPI & Digital Payment Fraud Detector**: Detects fake registration fees, UPI collect/PIN traps, fake KYC/bank impersonation, and suspicious payment handles.
- **Unified AI Risk Classification Engine**: Severity-weighted multi-module fusion with cross-module overlap amplification (`0–100` estimated risk score + explainable indicators + recommended actions).
- **QR Code Security Scanner**: Offline OpenCV QR decoding (`cv2.QRCodeDetector`) and safe payload inspection without initiating any transaction.
- **Screenshot & Document Analyzer (OCR)**: Validates JPG, JPEG, PNG, and PDF uploads (extension + magic header + size limit), extracts text via Tesseract (or RapidOCR fallback) and PyPDF/PyMuPDF, and lets users edit extracted text before running unified analysis.
- **Company & Recruiter Verification**: Separates verified technical signals (HTTPS, reachability, email-to-website domain match), unverified records, and suspicious mismatches without falsely condemning new startups.
- **Authentication, OTP & RBAC**: Argon2id password hashing, JWT sessions with logout JTI revocation, rate limiting, role-based Admin Console, and configurable Email (SMTP/Resend) & SMS (Twilio) OTP workflows.
- **History, PDF Reports & Investor Demo Mode**: User-isolated scan history, ReportLab PDF downloads, and a public **Our Impact & Demo Mode** showcase page.

---

## Project Structure

```
student-cyber-shield/
├── backend/
│   ├── alembic/                 # PostgreSQL schema migrations
│   ├── app/
│   │   ├── api/                 # FastAPI routers (auth, detectors, history, dashboard, company, admin, demo)
│   │   ├── core/                # Config, Argon2/JWT security, rate limiting, audit logging
│   │   ├── database/            # SQLAlchemy 2.0 engine & session
│   │   ├── ml/                  # Reproducible TF-IDF training script & joblib model artifacts
│   │   ├── models/              # SQLAlchemy ORM tables
│   │   ├── schemas/             # Pydantic validation schemas
│   │   └── services/            # Job, UPI, URL, QR, OCR, Unified Risk, Company Verifier, OTP, PDF
│   ├── tests/                   # Automated pytest test suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Navbar, Footer, RiskGauge, RiskResultPanel, HeroIllustration
│   │   ├── context/             # AuthContext
│   │   ├── layouts/             # Responsive DashboardLayout
│   │   ├── pages/               # Landing, Impact/Demo, Auth, Dashboard, Detectors, History, Admin
│   │   ├── services/            # Typed API client
│   │   └── types/               # TypeScript definitions
│   └── package.json
├── ml-datasets/                 # Labelled training CSVs & evaluation JSON report
├── documentation/               # Architecture, Risk Scoring Methodology, Setup Guide
├── docker-compose.yml
└── .env.example
```

---

## Installation & Startup

### 1. Database (PostgreSQL)
Start the included local PostgreSQL 18 cluster (port `5433`) or point `DATABASE_URL` in `backend/.env` to your PostgreSQL instance:
```powershell
.\start-postgres.ps1
```

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python.exe -m app.ml.train_models
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser. Backend API docs are available at **http://127.0.0.1:8000/docs**.

---

## Running Automated Tests

- **Backend**:
  ```powershell
  cd backend
  .\.venv\Scripts\python.exe -m pytest -v
  ```
- **Frontend**:
  ```powershell
  cd frontend
  npm test
  npm run build
  ```

---

## VS Code & Cloud Deployment

- **Open in Visual Studio Code:**
  ```powershell
  code student-cyber-shield.code-workspace
  ```
  Pre-configured `.vscode/settings.json`, `.vscode/launch.json`, `.vscode/tasks.json`, and `.vscode/extensions.json` are included.
- **Cloud Deployment (Vercel + Render + Supabase PostgreSQL):**
  - Frontend config: `frontend/vercel.json` and `frontend/.env.example`
  - Backend Blueprint: `render.yaml` and `backend/runtime.txt`
  - CI pipeline: `.github/workflows/ci.yml`
  - Full step-by-step instructions: [DEPLOYMENT_GUIDE.md](documentation/DEPLOYMENT_GUIDE.md)

---

## External API Credentials (Optional)

By default (`EMAIL_PROVIDER=none`, `SMS_PROVIDER=none`), OTP delivery honestly reports that external credentials are not configured. To enable live OTP delivery:
- **Email OTP**: Set `EMAIL_PROVIDER=smtp` (with `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`) or `EMAIL_PROVIDER=resend` (with `RESEND_API_KEY`).
- **Mobile SMS OTP**: Set `SMS_PROVIDER=twilio` (with `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`).
- **Tesseract OCR**: Optionally install Tesseract OCR and set `TESSERACT_CMD`; otherwise RapidOCR fallback handles image OCR automatically.
