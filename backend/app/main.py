from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import admin, auth, company, dashboard, demo, detectors, documents, history
from app.services.company_seed import seed_reference_companies
from app.core.config import get_settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models.tables import User

logger = logging.getLogger("student_cyber_shield")


def _bootstrap_admin_if_configured() -> None:
    settings = get_settings()
    if not settings.BOOTSTRAP_ADMIN_EMAIL or not settings.BOOTSTRAP_ADMIN_PASSWORD:
        return
    db = SessionLocal()
    try:
        email = settings.BOOTSTRAP_ADMIN_EMAIL.lower().strip()
        existing = db.query(User).filter(User.email == email).first()
        if existing is None:
            admin_user = User(
                full_name="Platform Administrator",
                email=email,
                mobile_number="+919999999999",
                college_name="Student Cyber Shield Security Team",
                password_hash=hash_password(settings.BOOTSTRAP_ADMIN_PASSWORD),
                role="admin",
                is_active=True,
                is_email_verified=True,
                is_mobile_verified=False,
                accepted_terms=True,
            )
            db.add(admin_user)
            db.commit()
    finally:
        db.close()


import os

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure tables exist when starting directly without running alembic first
    if os.environ.get("SCS_TESTING") != "1":
        Base.metadata.create_all(bind=engine)
        _bootstrap_admin_if_configured()
        db = SessionLocal()
        try:
            seed_reference_companies(db)
        finally:
            db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "AI-powered cybersecurity platform protecting students from fake job offers, "
            "fraudulent internships, phishing links, suspicious QR codes, and UPI payment scams."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
    )

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        if request.url.path.startswith("/api/auth"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Exception)
    async def safe_global_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled server error on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal security processing error occurred."},
        )

    prefix = settings.API_PREFIX
    app.include_router(auth.router, prefix=prefix)
    app.include_router(detectors.router, prefix=prefix)
    app.include_router(history.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)
    app.include_router(company.router, prefix=prefix)
    app.include_router(documents.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix)
    app.include_router(demo.router, prefix=prefix)

    @app.get(f"{prefix}/health", tags=["System"])
    def health_check():
        return {"status": "ok", "service": settings.APP_NAME}

    return app


app = create_app()
