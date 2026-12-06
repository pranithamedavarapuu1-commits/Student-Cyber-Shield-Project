from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.audit import record_audit_log
from app.core.security import sanitize_text
from app.database.session import get_db
from app.ml.model_loader import clear_model_cache, load_evaluation_report
from app.ml.train_models import train_all
from app.models.tables import (
    AuditLog,
    Company,
    CompanyDomain,
    CompanyVerificationSource,
    FraudReport,
    JobScan,
    UnifiedRiskReport,
    UPIScan,
    User,
    UserFeedback,
)
from app.services.company_seed import normalize_company_name
from app.schemas.schemas import (
    AdminFraudStatusRequest,
    AdminUserActionRequest,
    UserProfileResponse,
)

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats")
def admin_stats(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_scans = db.query(func.count(UnifiedRiskReport.id)).scalar() or 0
    total_job_scans = db.query(func.count(JobScan.id)).scalar() or 0
    flagged_job_scans = db.query(func.count(JobScan.id)).filter(JobScan.risk_score >= 60).scalar() or 0
    total_upi_scans = db.query(func.count(UPIScan.id)).scalar() or 0
    flagged_upi_scans = db.query(func.count(UPIScan.id)).filter(UPIScan.risk_score >= 60).scalar() or 0
    pending_fraud_reports = (
        db.query(func.count(FraudReport.id)).filter(FraudReport.status == "pending").scalar() or 0
    )
    total_feedback = db.query(func.count(UserFeedback.id)).scalar() or 0

    return {
        "total_users": total_users,
        "total_scans": total_scans,
        "job_detection": {
            "total": total_job_scans,
            "flagged_high_or_critical": flagged_job_scans,
        },
        "upi_detection": {
            "total": total_upi_scans,
            "flagged_high_or_critical": flagged_upi_scans,
        },
        "pending_fraud_reports": pending_fraud_reports,
        "total_feedback": total_feedback,
        "ml_evaluation": load_evaluation_report(),
    }


@router.get("/users", response_model=List[UserProfileResponse])
def list_users(
    limit: int = Query(100, ge=1, le=500),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).limit(limit).all()
    return [UserProfileResponse.model_validate(u) for u in users]


@router.patch("/users/{user_id}", response_model=UserProfileResponse)
def update_user_admin(
    user_id: int,
    payload: AdminUserActionRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")

    if target.id == admin_user.id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own admin account.")

    if payload.is_active is not None:
        target.is_active = payload.is_active
    if payload.role is not None:
        target.role = payload.role

    record_audit_log(
        db,
        action="admin_user_updated",
        user_id=admin_user.id,
        details={"target_user_id": user_id, "role": target.role, "is_active": target.is_active},
    )
    db.commit()
    db.refresh(target)
    return UserProfileResponse.model_validate(target)


@router.get("/fraud-reports")
def list_fraud_reports(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(FraudReport).order_by(FraudReport.created_at.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "user_id": r.user_id,
            "report_id": r.report_id,
            "category": r.category,
            "title": r.title,
            "description": r.description,
            "reported_entity": r.reported_entity,
            "status": r.status,
            "reviewer_notes": r.reviewer_notes,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.patch("/fraud-reports/{report_id}")
def update_fraud_report(
    report_id: int,
    payload: AdminFraudStatusRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    item = db.query(FraudReport).filter(FraudReport.id == report_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Fraud report not found.")
    item.status = payload.status
    item.reviewer_notes = sanitize_text(payload.reviewer_notes, 1000) or None
    record_audit_log(
        db,
        action="admin_fraud_report_updated",
        user_id=admin_user.id,
        details={"fraud_report_id": report_id, "status": payload.status},
    )
    db.commit()
    return {"id": item.id, "status": item.status, "reviewer_notes": item.reviewer_notes}


@router.get("/feedback")
def list_feedback(
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(UserFeedback).order_by(UserFeedback.created_at.desc()).limit(100).all()
    return [
        {
            "id": f.id,
            "user_id": f.user_id,
            "report_id": f.report_id,
            "rating": f.rating,
            "category": f.category,
            "message": f.message,
            "status": f.status,
            "created_at": f.created_at,
        }
        for f in rows
    ]


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(100, ge=1, le=300),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": a.id,
            "user_id": a.user_id,
            "action": a.action,
            "ip_address": a.ip_address,
            "status": a.status,
            "details": a.details,
            "created_at": a.created_at,
        }
        for a in rows
    ]


@router.get("/ml-metrics")
def get_ml_metrics(admin_user: User = Depends(require_admin)):
    report = load_evaluation_report()
    if report is None:
        return {"trained": False, "message": "No trained model evaluation report found."}
    return {"trained": True, "evaluation": report}


@router.post("/ml-retrain")
def retrain_ml_models(admin_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    report = train_all()
    clear_model_cache()
    record_audit_log(db, action="admin_ml_retrained", user_id=admin_user.id)
    db.commit()
    return {"message": "ML models retrained successfully.", "evaluation": report}


@router.get("/companies")
def admin_list_companies(admin_user: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(Company).order_by(Company.is_reference_company.desc(), Company.name.asc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "official_domain": c.official_domain,
            "official_website": c.official_website,
            "industry": c.industry,
            "country": c.country,
            "classification": c.classification,
            "is_reference_company": c.is_reference_company,
            "last_checked_at": c.last_checked_at,
        }
        for c in rows
    ]


@router.delete("/companies/{company_id}")
def admin_delete_company(
    company_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    c = db.query(Company).filter(Company.id == company_id).first()
    if c is None:
        raise HTTPException(status_code=404, detail="Company not found.")
    db.delete(c)
    record_audit_log(db, action="admin_company_deleted", user_id=admin_user.id, details={"company_id": company_id})
    db.commit()
    return {"message": "Company deleted from database."}
