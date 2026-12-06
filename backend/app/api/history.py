from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import sanitize_text
from app.database.session import get_db
from app.models.tables import EncryptedReport, FraudReport, UnifiedRiskReport, User, UserFeedback
from app.schemas.schemas import (
    FeedbackCreateRequest,
    FraudReportCreateRequest,
    ScanHistoryDetail,
    ScanHistoryItem,
)
from app.services.encryption_service import decrypt_report_json
from app.services.pdf_report import generate_report_pdf

router = APIRouter(tags=["History & Reports"])


@router.get("/history", response_model=List[ScanHistoryItem])
def list_scan_history(
    search: Optional[str] = Query(None, max_length=120),
    risk_category: Optional[str] = Query(None, max_length=40),
    scan_type: Optional[str] = Query(None, max_length=40),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(UnifiedRiskReport).filter(UnifiedRiskReport.user_id == current_user.id)

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        query = query.filter(
            UnifiedRiskReport.submitted_summary.ilike(pattern)
            | UnifiedRiskReport.explanation.ilike(pattern)
        )
    if risk_category and risk_category != "ALL":
        query = query.filter(UnifiedRiskReport.risk_category == risk_category)
    if scan_type and scan_type != "ALL":
        query = query.filter(UnifiedRiskReport.scan_type == scan_type)

    rows = (
        query.order_by(UnifiedRiskReport.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [ScanHistoryItem.model_validate(row) for row in rows]


@router.get("/history/{report_id}", response_model=ScanHistoryDetail)
@router.get("/report/{report_id}", response_model=ScanHistoryDetail)
def get_scan_detail(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(UnifiedRiskReport)
        .filter(
            UnifiedRiskReport.id == report_id,
            UnifiedRiskReport.user_id == current_user.id,
        )
        .first()
    )
    if report is None:
        raise HTTPException(status_code=404, detail="Scan report not found.")
    return ScanHistoryDetail.model_validate(report)


@router.get("/report/{report_id}/encrypted")
def get_encrypted_report_copy(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    enc = (
        db.query(EncryptedReport)
        .filter(
            EncryptedReport.report_id == report_id,
            EncryptedReport.user_id == current_user.id,
        )
        .first()
    )
    if enc is None:
        raise HTTPException(status_code=404, detail="Encrypted report record not found.")

    decrypted = decrypt_report_json(
        user_id=current_user.id,
        report_id=report_id,
        iv_nonce_b64=enc.iv_nonce,
        wrapped_dek_b64=enc.wrapped_dek or "",
        ciphertext_b64=enc.ciphertext_b64,
    )
    return {
        "report_id": report_id,
        "encryption_algo": enc.encryption_algo,
        "privacy_mode": enc.privacy_mode,
        "decrypted_payload": decrypted,
    }


@router.get("/history/{report_id}/pdf")
def download_scan_pdf(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(UnifiedRiskReport)
        .filter(
            UnifiedRiskReport.id == report_id,
            UnifiedRiskReport.user_id == current_user.id,
        )
        .first()
    )
    if report is None:
        raise HTTPException(status_code=404, detail="Scan report not found.")

    pdf_bytes = generate_report_pdf(report, current_user.email)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="student-cyber-shield-report-{report.id}.pdf"'
        },
    )


@router.delete("/history/{report_id}")
def delete_scan_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(UnifiedRiskReport)
        .filter(
            UnifiedRiskReport.id == report_id,
            UnifiedRiskReport.user_id == current_user.id,
        )
        .first()
    )
    if report is None:
        raise HTTPException(status_code=404, detail="Scan report not found.")
    db.delete(report)
    db.commit()
    return {"message": "Scan report deleted."}


@router.post("/reports/fraud", status_code=201)
def submit_fraud_report(
    payload: FraudReportCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.report_id is not None:
        own = (
            db.query(UnifiedRiskReport)
            .filter(
                UnifiedRiskReport.id == payload.report_id,
                UnifiedRiskReport.user_id == current_user.id,
            )
            .first()
        )
        if own is None:
            raise HTTPException(status_code=404, detail="Referenced scan report not found.")

    item = FraudReport(
        user_id=current_user.id,
        report_id=payload.report_id,
        category=sanitize_text(payload.category, 64),
        title=sanitize_text(payload.title, 180),
        description=sanitize_text(payload.description, 4000),
        reported_entity=sanitize_text(payload.reported_entity, 255) or None,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "status": item.status, "message": "Suspicious offer reported for review."}


@router.post("/feedback", status_code=201)
def submit_feedback(
    payload: FeedbackCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    fb = UserFeedback(
        user_id=current_user.id,
        report_id=payload.report_id,
        rating=payload.rating,
        category=sanitize_text(payload.category, 64),
        message=sanitize_text(payload.message, 2000),
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "message": "Feedback submitted. Thank you!"}
