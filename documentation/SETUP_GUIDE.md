# Student Cyber Shield — Setup & Operations Guide

## 1. Local PostgreSQL Setup

A local PostgreSQL 18 cluster is pre-initialized under `.pgdata` on port `5433` (to avoid conflicting with any existing system PostgreSQL on `5432`).

- Start PostgreSQL daemon:
  ```powershell
  .\start-postgres.ps1
  ```
- Stop PostgreSQL daemon:
  ```powershell
  .\stop-postgres.ps1
  ```
- Or use Docker Compose (`docker-compose.yml`) with PostgreSQL on port `5432`.

## 2. Environment Variables (`backend/.env`)

Copy `.env.example` to `backend/.env` and configure:
- `JWT_SECRET_KEY`: Strong random secret (48+ chars).
- `DATABASE_URL`: PostgreSQL SQLAlchemy URL (`postgresql+psycopg://...`).
- **Email OTP** (`EMAIL_PROVIDER`):
  - `none` (default): API honestly reports OTP delivery is unconfigured.
  - `smtp`: Set `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `EMAIL_FROM`.
  - `resend`: Set `RESEND_API_KEY`, `EMAIL_FROM`.
- **Mobile SMS OTP** (`SMS_PROVIDER`):
  - `none` (default): API honestly reports SMS OTP is unconfigured.
  - `twilio`: Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER`.
- **Optional OCR Binary** (`TESSERACT_CMD`):
  - Path to `tesseract.exe` if installed; otherwise RapidOCR fallback is used automatically.

## 3. Reproducible ML Training

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.ml.train_models
```
Outputs trained `.joblib` pipelines to `backend/app/ml/artifacts/` and evaluation metrics to `ml-datasets/model_evaluation_report.json`.
