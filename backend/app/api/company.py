from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.audit import record_audit_log
from app.core.rate_limit import get_client_ip, rate_limit_dependency
from app.core.security import sanitize_text
from app.database.session import get_db
from app.models.tables import (
    Company,
    CompanyDomain,
    CompanyVerificationSource,
    Recruiter,
    UnifiedRiskReport,
    User,
)
from app.schemas.schemas import (
    CompanyCreateRequest,
    CompanySearchRequest,
    CompanyVerifyRequest,
    CompanyVerifyResponse,
)
from app.services.company_seed import normalize_company_name
from app.services.company_verifier import search_companies_in_db, verify_company_comprehensive
from app.services.url_detector import risk_category_from_score

router = APIRouter(prefix="/company", tags=["Company Verification"])


@router.get("/list")
def list_reference_companies(
    q: str = Query("", max_length=120),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Company)
    if q.strip():
        pattern = f"%{q.strip()}%"
        query = query.filter(
            Company.name.ilike(pattern) | Company.official_domain.ilike(pattern)
        )
    rows = query.order_by(Company.is_reference_company.desc(), Company.name.asc()).limit(limit).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "official_domain": c.official_domain,
            "official_website": c.official_website,
            "industry": c.industry,
            "country": c.country,
            "careers_page": c.careers_page,
            "classification": c.classification,
            "is_reference_company": c.is_reference_company,
            "last_checked_at": c.last_checked_at,
        }
        for c in rows
    ]


@router.post(
    "/search",
    dependencies=[Depends(rate_limit_dependency("company_search", limit=60, window_seconds=60))],
)
def search_company_endpoint(
    payload: CompanySearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return search_companies_in_db(db, sanitize_text(payload.query, 180))


@router.post("/add", status_code=201)
def add_company_for_verification(
    payload: CompanyCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    clean_name = sanitize_text(payload.name, 180)
    existing = db.query(Company).filter(Company.name.ilike(clean_name)).first()
    if existing is not None:
        raise HTTPException(status_code=409, detail="A company with this name already exists.")

    raw_site = payload.official_website.strip()
    if "://" not in raw_site:
        raw_site = f"https://{raw_site}"
    parsed = urlparse(raw_site)
    domain = (parsed.netloc or "").split(":")[0].lower()
    if domain.startswith("www."):
        domain = domain[4:]
    if not domain or "." not in domain:
        raise HTTPException(status_code=400, detail="Provide a valid company website URL.")

    now = datetime.now(timezone.utc)
    company = Company(
        name=clean_name,
        normalized_name=normalize_company_name(clean_name),
        official_domain=domain,
        official_website=raw_site,
        industry=sanitize_text(payload.industry, 120),
        country=sanitize_text(payload.country, 100),
        careers_page=sanitize_text(payload.careers_page, 512) or None,
        classification="Unverified",
        is_reference_company=False,
        last_checked_at=now,
        created_by_user_id=current_user.id,
    )
    db.add(company)
    db.flush()
    db.add(CompanyDomain(company_id=company.id, domain=domain, is_primary=True, is_verified=False))
    db.add(
        CompanyVerificationSource(
            company_id=company.id,
            source_name="User Submitted Website (Pending Verification)",
            source_url=raw_site,
            source_type="user_submitted",
            verified_at=now,
        )
    )
    record_audit_log(
        db,
        action="company_submitted",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"company_id": company.id, "name": clean_name},
    )
    db.commit()
    db.refresh(company)
    return {
        "id": company.id,
        "name": company.name,
        "official_domain": company.official_domain,
        "official_website": company.official_website,
        "classification": company.classification,
        "is_reference_company": company.is_reference_company,
        "message": "Company added as Unverified for tracking and verification.",
    }


@router.get("/{company_id}")
def get_company_detail(
    company_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    company = db.query(Company).filter(Company.id == company_id).first()
    if company is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    return {
        "id": company.id,
        "name": company.name,
        "official_domain": company.official_domain,
        "official_website": company.official_website,
        "industry": company.industry,
        "country": company.country,
        "careers_page": company.careers_page,
        "classification": company.classification,
        "is_reference_company": company.is_reference_company,
        "last_checked_at": company.last_checked_at,
        "domains": [
            {"domain": d.domain, "is_primary": d.is_primary, "is_verified": d.is_verified}
            for d in company.domains
        ],
        "verification_sources": [
            {
                "source_name": s.source_name,
                "source_url": s.source_url,
                "source_type": s.source_type,
                "verified_at": s.verified_at,
            }
            for s in company.verification_sources
        ],
    }


@router.post(
    "/verify",
    response_model=CompanyVerifyResponse,
    dependencies=[Depends(rate_limit_dependency("company_verify", limit=30, window_seconds=60))],
)
def verify_company_endpoint(
    payload: CompanyVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = verify_company_comprehensive(
        db=db,
        company_name=payload.company_name,
        website_url=payload.website_url,
        recruiter_email=payload.recruiter_email,
        recruiter_name=payload.recruiter_name,
        contact_number=payload.contact_number,
        job_role=payload.job_role,
        job_posting_url=payload.job_posting_url,
        company_location=payload.company_location,
        legal_name=payload.legal_name,
        company_address=payload.company_address,
        cin_or_mca_number=payload.cin_or_mca_number,
        job_description=payload.job_description,
        registration_fee=payload.registration_fee,
    )

    # Persist recruiter record if email/name supplied
    if payload.recruiter_email or payload.recruiter_name:
        email_clean = (payload.recruiter_email or "").strip().lower() or None
        domain = email_clean.split("@")[-1] if email_clean and "@" in email_clean else None
        db.add(
            Recruiter(
                name=sanitize_text(payload.recruiter_name, 150) or None,
                email=email_clean,
                phone=sanitize_text(payload.contact_number, 40) or None,
                domain=domain,
                verification_status=res["independent_checks"]["recruiter_identity"]["status"],
                notes=res["independent_checks"]["recruiter_identity"]["detail"],
            )
        )

    # Persist report in unified_risk_reports so Dashboard reflects company verification scans
    score = res["risk_score"]
    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="company",
        submitted_summary=sanitize_text(payload.company_name, 240),
        module_scores={"company": score, "job": None, "upi": None, "url": None, "qr": None},
        combined_risk_score=score,
        risk_category=risk_category_from_score(score),
        verification_status=res["verification_status"],
        evidence_quality=res["evidence_quality"],
        model_confidence=res["model_confidence"],
        positive_indicators=res["positive_indicators"],
        detected_indicators=res["suspicious_indicators"] or ["No overt suspicious indicators flagged."],
        missing_information=res["missing_information"],
        verification_sources=res["sources"],
        independent_checks=res["independent_checks"],
        explanation=res["independent_checks"]["company_identity"]["detail"],
        recommended_actions=res["recommended_actions"],
        raw_metadata={
            "company_name": payload.company_name,
            "website_url": payload.website_url,
            "recruiter_email": payload.recruiter_email,
            "classification": res["company_classification"],
        },
    )
    db.add(report)
    record_audit_log(
        db,
        action="company_verified",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={
            "company_name": payload.company_name,
            "verification_status": res["verification_status"],
            "risk_score": score,
        },
    )
    db.commit()
    db.refresh(report)

    res["report_id"] = report.id
    return CompanyVerifyResponse(**res)
