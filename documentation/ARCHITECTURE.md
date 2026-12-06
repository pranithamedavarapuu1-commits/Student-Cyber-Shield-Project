# Student Cyber Shield — System Architecture

## Components

1. **Frontend (`frontend/`)**:
   - React 18 + Vite + TypeScript + Tailwind CSS + Recharts + Lucide React
   - Public pages: Landing Page, Investor Impact & Demo Mode, Login, Register, Privacy, Terms, Help
   - Protected workspace: Dashboard Overview, Job Scam Detector, UPI Fraud Detector, QR Scanner, URL Scanner, Screenshot OCR Analyzer, Unified Risk Engine, Company Verification, Scan History & PDF Exports, Profile & Settings, Admin Console

2. **Backend (`backend/`)**:
   - FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic + PostgreSQL
   - Argon2id password hashing, PyJWT bearer/cookie sessions with JTI revocation on logout
   - Sliding-window rate limiting, HMAC-SHA256 OTP hashing with 5-minute TTL and 5-attempt cap
   - OpenCV QR decoding (`cv2.QRCodeDetector`), Tesseract / RapidOCR image text extraction, PyPDF / PyMuPDF PDF inspection, ReportLab PDF report generation

3. **AI & ML (`backend/app/ml/` & `ml-datasets/`)**:
   - Curated labelled CSV datasets (`job_scam_dataset.csv`, `upi_scam_dataset.csv`)
   - TF-IDF (1–2 n-grams) + Logistic Regression / Random Forest selection pipeline
   - Unified AI Risk Classification Engine fusing module scores with cross-module overlap amplification
