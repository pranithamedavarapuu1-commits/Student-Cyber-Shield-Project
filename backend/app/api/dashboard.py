from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.tables import UnifiedRiskReport, User
from app.schemas.schemas import DashboardStatsResponse, ScanHistoryItem

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return actual database-derived statistics for the logged-in user (zeros if empty)."""
    reports = (
        db.query(UnifiedRiskReport)
        .filter(UnifiedRiskReport.user_id == current_user.id)
        .order_by(UnifiedRiskReport.created_at.asc())
        .all()
    )

    total_scans = len(reports)
    company_verification_scans = sum(
        1 for r in reports if r.scan_type == "company" or (r.module_scores or {}).get("company") is not None
    )
    job_offer_scans = sum(
        1 for r in reports if r.scan_type in {"job", "offer_letter"} or (r.module_scores or {}).get("job") is not None
    )
    upi_scans = sum(
        1 for r in reports if r.scan_type in {"upi", "qr"} or (r.module_scores or {}).get("upi") is not None
    )
    suspicious_results = sum(
        1 for r in reports if r.verification_status == "SUSPICIOUS" or (30 <= r.combined_risk_score < 60)
    )
    high_risk_results = sum(
        1 for r in reports if r.verification_status == "HIGH RISK" or r.combined_risk_score >= 60
    )
    suspicious_job_offers = sum(
        1
        for r in reports
        if (r.scan_type == "job" or (r.module_scores or {}).get("job") is not None)
        and r.combined_risk_score >= 60
    )
    payment_scam_warnings = sum(
        1
        for r in reports
        if (r.scan_type in {"upi", "qr"} or (r.module_scores or {}).get("upi") is not None)
        and r.combined_risk_score >= 60
    )
    high_risk_urls = sum(
        1
        for r in reports
        if (r.scan_type == "url" or (r.module_scores or {}).get("url") is not None)
        and r.combined_risk_score >= 60
    )
    recent_alerts_count = sum(1 for r in reports if r.combined_risk_score >= 60)
    avg_score = round(
        sum(r.combined_risk_score for r in reports) / total_scans, 1
    ) if total_scans > 0 else 0.0

    # Last 7 days series (actual counts from DB, 0 when no scans)
    today = datetime.now(timezone.utc).date()
    day_buckets = {
        (today - timedelta(days=offset)).isoformat(): {
            "total": 0,
            "job_flagged": 0,
            "job_safe": 0,
            "upi_flagged": 0,
            "upi_safe": 0,
        }
        for offset in range(6, -1, -1)
    }

    dist_counts = defaultdict(int)
    for r in reports:
        dist_counts[r.risk_category] += 1
        created_date = r.created_at.date().isoformat()
        if created_date in day_buckets:
            day_buckets[created_date]["total"] += 1
            if r.scan_type == "job" or (r.module_scores or {}).get("job") is not None:
                if r.combined_risk_score >= 60:
                    day_buckets[created_date]["job_flagged"] += 1
                else:
                    day_buckets[created_date]["job_safe"] += 1
            if r.scan_type in {"upi", "qr"} or (r.module_scores or {}).get("upi") is not None:
                if r.combined_risk_score >= 60:
                    day_buckets[created_date]["upi_flagged"] += 1
                else:
                    day_buckets[created_date]["upi_safe"] += 1

    weekly_activity = [
        {"date": d[5:], "scans": vals["total"]} for d, vals in day_buckets.items()
    ]
    job_fraud_series = [
        {"date": d[5:], "flagged": vals["job_flagged"], "low_risk": vals["job_safe"]}
        for d, vals in day_buckets.items()
    ]
    upi_scam_series = [
        {"date": d[5:], "flagged": vals["upi_flagged"], "low_risk": vals["upi_safe"]}
        for d, vals in day_buckets.items()
    ]

    risk_distribution = [
        {"name": "Low Risk", "value": dist_counts["Low Risk"], "color": "#16A34A"},
        {"name": "Medium Risk", "value": dist_counts["Medium Risk"], "color": "#F59E0B"},
        {"name": "High Risk", "value": dist_counts["High Risk"], "color": "#EA580C"},
        {"name": "Critical Risk", "value": dist_counts["Critical Risk"], "color": "#DC2626"},
    ]

    return DashboardStatsResponse(
        total_scans=total_scans,
        company_verification_scans=company_verification_scans,
        job_offer_scans=job_offer_scans,
        upi_scans=upi_scans,
        suspicious_results=suspicious_results,
        high_risk_results=high_risk_results,
        suspicious_job_offers=suspicious_job_offers,
        payment_scam_warnings=payment_scam_warnings,
        high_risk_urls=high_risk_urls,
        recent_alerts_count=recent_alerts_count,
        average_risk_score=avg_score,
        is_empty_account=total_scans == 0,
        weekly_activity=weekly_activity,
        job_fraud_series=job_fraud_series,
        upi_scam_series=upi_scam_series,
        risk_distribution=risk_distribution,
    )


@router.get("/activity", response_model=List[ScanHistoryItem])
def get_recent_activity(
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(UnifiedRiskReport)
        .filter(UnifiedRiskReport.user_id == current_user.id)
        .order_by(UnifiedRiskReport.created_at.desc())
        .limit(limit)
        .all()
    )
    return [ScanHistoryItem.model_validate(r) for r in rows]
