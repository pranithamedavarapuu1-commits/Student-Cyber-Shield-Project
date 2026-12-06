from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.audit import record_audit_log
from app.core.rate_limit import get_client_ip, rate_limit_dependency
from app.core.security import sanitize_text
from app.database.session import get_db
from app.models.tables import EncryptedReport, JobScan, QRScan, UnifiedRiskReport, UPIScan, URLScan, User
from app.services.company_verifier import verify_company_comprehensive
from app.services.encryption_service import encrypt_report_json
from app.schemas.schemas import (
    JobAnalyzeRequest,
    JobAnalyzeResponse,
    QRAnalyzeResponse,
    UnifiedRiskRequest,
    UnifiedRiskResponse,
    UPIAnalyzeRequest,
    UPIAnalyzeResponse,
    UploadOCRResponse,
    URLAnalyzeRequest,
    URLAnalyzeResponse,
)
from app.services.job_detector import analyze_job_offer
from app.services.ocr_service import extract_text_and_qr_from_upload
from app.services.qr_scanner import analyze_qr_payload, decode_qr_from_bytes
from app.services.risk_engine import compute_unified_risk
from app.services.upi_detector import analyze_upi_payment
from app.services.url_detector import analyze_url, extract_urls_from_text

router = APIRouter(tags=["Threat Detectors"])


def _persist_job_scan(db: Session, user_id: int, req: JobAnalyzeRequest, res: Dict[str, Any]) -> JobScan:
    scan = JobScan(
        user_id=user_id,
        company_name=sanitize_text(req.company_name, 180) or None,
        recruiter_email=sanitize_text(req.recruiter_email, 255) or None,
        recruiter_phone=sanitize_text(req.recruiter_phone, 40) or None,
        application_url=sanitize_text(req.application_url, 1024) or None,
        salary_stipend=sanitize_text(req.salary_stipend, 120) or None,
        registration_fee=req.registration_fee,
        job_description=sanitize_text(req.job_description, 15000),
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        model_used=res["model_used"],
        warning_signs=res["detected_warning_signs"],
        explanation=res["explanation"],
        recommendations=res["recommended_actions"],
    )
    db.add(scan)
    db.flush()
    return scan


def _persist_upi_scan(db: Session, user_id: int, req: UPIAnalyzeRequest, res: Dict[str, Any]) -> UPIScan:
    scan = UPIScan(
        user_id=user_id,
        upi_id=sanitize_text(req.upi_id, 160) or None,
        message_text=sanitize_text(req.message_text, 10000) or None,
        amount=req.amount,
        purpose=sanitize_text(req.purpose, 255) or None,
        counterparty_name=sanitize_text(req.counterparty_name, 180) or None,
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        model_used=res["model_used"],
        suspicious_indicators=res["suspicious_indicators"],
        explanation=res["explanation"],
        recommendations=res["recommended_actions"],
    )
    db.add(scan)
    db.flush()
    return scan


def _persist_url_scan(db: Session, user_id: int, res: Dict[str, Any]) -> URLScan:
    scan = URLScan(
        user_id=user_id,
        url=res["url"][:1024],
        domain=res["domain"][:255],
        uses_https=res["uses_https"],
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        indicators=res["indicators"],
        explanation=res["explanation"],
        recommendations=res["recommendations"],
    )
    db.add(scan)
    db.flush()
    return scan


def _persist_qr_scan(db: Session, user_id: int, res: Dict[str, Any]) -> QRScan:
    scan = QRScan(
        user_id=user_id,
        decoded_payload=res["decoded_payload"],
        payload_type=res["payload_type"],
        destination_info=res["destination_info"],
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        indicators=res["indicators"],
        explanation=res["explanation"],
        recommendations=res["recommended_actions"],
    )
    db.add(scan)
    db.flush()
    return scan


@router.post(
    "/job/analyze",
    response_model=JobAnalyzeResponse,
    dependencies=[Depends(rate_limit_dependency("scan", limit=60, window_seconds=60))],
)
def analyze_job_endpoint(
    payload: JobAnalyzeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = analyze_job_offer(
        job_description=sanitize_text(payload.job_description, 15000),
        company_name=payload.company_name,
        recruiter_email=payload.recruiter_email,
        recruiter_phone=payload.recruiter_phone,
        application_url=payload.application_url,
        salary_stipend=payload.salary_stipend,
        registration_fee=payload.registration_fee,
    )
    job_scan = _persist_job_scan(db, current_user.id, payload, res)

    summary = payload.company_name or payload.job_description[:90]
    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="job",
        submitted_summary=sanitize_text(summary, 240),
        job_scan_id=job_scan.id,
        module_scores={"job": res["risk_score"], "upi": None, "url": None, "qr": None},
        combined_risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        detected_indicators=res["detected_warning_signs"],
        explanation=res["explanation"],
        recommended_actions=res["recommended_actions"],
        raw_metadata={
            "company_name": payload.company_name,
            "recruiter_email": payload.recruiter_email,
            "application_url": payload.application_url,
            "registration_fee": payload.registration_fee,
            "model_used": res["model_used"],
        },
        is_demo=payload.is_demo,
    )
    db.add(report)
    record_audit_log(
        db,
        action="scan_job",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"risk_score": res["risk_score"], "risk_category": res["risk_category"]},
    )
    db.commit()
    db.refresh(report)

    return JobAnalyzeResponse(
        report_id=report.id,
        job_scan_id=job_scan.id,
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        model_used=res["model_used"],
        ml_probability=res["ml_probability"],
        detected_warning_signs=res["detected_warning_signs"],
        explanation=res["explanation"],
        recommended_actions=res["recommended_actions"],
        disclaimer=res["disclaimer"],
        is_demo=report.is_demo,
        created_at=report.created_at,
    )


@router.post(
    "/upi/analyze",
    response_model=UPIAnalyzeResponse,
    dependencies=[Depends(rate_limit_dependency("scan", limit=60, window_seconds=60))],
)
def analyze_upi_endpoint(
    payload: UPIAnalyzeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not any([payload.upi_id, payload.message_text, payload.qr_payload, payload.purpose]):
        raise HTTPException(
            status_code=400,
            detail="Provide at least a UPI ID, payment message, purpose, or QR payload.",
        )

    res = analyze_upi_payment(
        upi_id=payload.upi_id,
        message_text=sanitize_text(payload.message_text, 10000) if payload.message_text else None,
        amount=payload.amount,
        purpose=payload.purpose,
        counterparty_name=payload.counterparty_name,
        qr_payload=payload.qr_payload,
    )
    upi_scan = _persist_upi_scan(db, current_user.id, payload, res)

    summary = payload.upi_id or payload.purpose or (payload.message_text or "")[:90]
    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="upi",
        submitted_summary=sanitize_text(summary, 240),
        upi_scan_id=upi_scan.id,
        module_scores={"job": None, "upi": res["risk_score"], "url": None, "qr": None},
        combined_risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        detected_indicators=res["suspicious_indicators"],
        explanation=res["explanation"],
        recommended_actions=res["recommended_actions"],
        raw_metadata={
            "upi_id": payload.upi_id,
            "amount": payload.amount,
            "counterparty_name": payload.counterparty_name,
            "qr_destination_info": res["qr_destination_info"],
            "model_used": res["model_used"],
        },
        is_demo=payload.is_demo,
    )
    db.add(report)
    record_audit_log(
        db,
        action="scan_upi",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"risk_score": res["risk_score"], "risk_category": res["risk_category"]},
    )
    db.commit()
    db.refresh(report)

    return UPIAnalyzeResponse(
        report_id=report.id,
        upi_scan_id=upi_scan.id,
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        model_used=res["model_used"],
        ml_probability=res["ml_probability"],
        suspicious_indicators=res["suspicious_indicators"],
        qr_destination_info=res["qr_destination_info"],
        explanation=res["explanation"],
        recommended_actions=res["recommended_actions"],
        security_notice=res["security_notice"],
        disclaimer=res["disclaimer"],
        is_demo=report.is_demo,
        created_at=report.created_at,
    )


@router.post(
    "/url/analyze",
    response_model=URLAnalyzeResponse,
    dependencies=[Depends(rate_limit_dependency("scan", limit=60, window_seconds=60))],
)
def analyze_url_endpoint(
    payload: URLAnalyzeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    res = analyze_url(sanitize_text(payload.url, 1024), context_note=payload.context_note)
    url_scan = _persist_url_scan(db, current_user.id, res)

    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="url",
        submitted_summary=res["url"][:240],
        url_scan_id=url_scan.id,
        module_scores={"job": None, "upi": None, "url": res["risk_score"], "qr": None},
        combined_risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        detected_indicators=res["indicators"],
        explanation=res["explanation"],
        recommended_actions=res["recommendations"],
        raw_metadata={"domain": res["domain"], "uses_https": res["uses_https"]},
        is_demo=payload.is_demo,
    )
    db.add(report)
    record_audit_log(
        db,
        action="scan_url",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"risk_score": res["risk_score"]},
    )
    db.commit()
    db.refresh(report)

    return URLAnalyzeResponse(
        report_id=report.id,
        url_scan_id=url_scan.id,
        url=res["url"],
        domain=res["domain"],
        uses_https=res["uses_https"],
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        indicators=res["indicators"],
        explanation=res["explanation"],
        recommended_actions=res["recommendations"],
        disclaimer=res["disclaimer"],
        is_demo=report.is_demo,
        created_at=report.created_at,
    )


@router.post(
    "/qr/analyze",
    response_model=QRAnalyzeResponse,
    dependencies=[Depends(rate_limit_dependency("scan", limit=40, window_seconds=60))],
)
async def analyze_qr_endpoint(
    request: Request,
    file: Optional[UploadFile] = File(None),
    payload_text: Optional[str] = Form(None),
    is_demo: bool = Form(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    decoded_payload = (payload_text or "").strip()

    if file is not None:
        content = await file.read()
        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="QR image exceeds 5 MB limit.")
        try:
            payloads = decode_qr_from_bytes(content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not payloads:
            raise HTTPException(
                status_code=400,
                detail="No readable QR code found in the uploaded image.",
            )
        decoded_payload = payloads[0]

    if not decoded_payload:
        raise HTTPException(
            status_code=400,
            detail="Upload a QR image or provide a QR payload string.",
        )

    res = analyze_qr_payload(decoded_payload)
    qr_scan = _persist_qr_scan(db, current_user.id, res)

    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="qr",
        submitted_summary=res["decoded_payload"][:240],
        qr_scan_id=qr_scan.id,
        module_scores={"job": None, "upi": None, "url": None, "qr": res["risk_score"]},
        combined_risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        detected_indicators=res["indicators"],
        explanation=res["explanation"],
        recommended_actions=res["recommended_actions"],
        raw_metadata={"payload_type": res["payload_type"], "destination_info": res["destination_info"]},
        is_demo=is_demo,
    )
    db.add(report)
    record_audit_log(
        db,
        action="scan_qr",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"payload_type": res["payload_type"], "risk_score": res["risk_score"]},
    )
    db.commit()
    db.refresh(report)

    return QRAnalyzeResponse(
        report_id=report.id,
        qr_scan_id=qr_scan.id,
        decoded_payload=res["decoded_payload"],
        payload_type=res["payload_type"],
        destination_info=res["destination_info"],
        risk_score=res["risk_score"],
        risk_category=res["risk_category"],
        indicators=res["indicators"],
        explanation=res["explanation"],
        recommended_actions=res["recommended_actions"],
        security_notice=res["security_notice"],
        disclaimer=res["disclaimer"],
        is_demo=report.is_demo,
        created_at=report.created_at,
    )


@router.post(
    "/upload/analyze",
    response_model=UploadOCRResponse,
    dependencies=[Depends(rate_limit_dependency("upload", limit=30, window_seconds=60))],
)
async def upload_and_analyze_endpoint(
    request: Request,
    file: UploadFile = File(...),
    run_analysis: bool = Form(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    try:
        file_type, engine_used, qr_payloads, extracted_text = extract_text_and_qr_from_upload(
            file.filename or "upload", content
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not run_analysis:
        return UploadOCRResponse(
            filename=file.filename or "upload",
            file_type=file_type,
            ocr_engine=engine_used,
            extracted_text=extracted_text,
            qr_decoded_payloads=qr_payloads,
            analysis_completed=False,
        )

    combined_source = extracted_text or " ".join(qr_payloads)
    if not combined_source.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable text or QR code could be extracted from this file.",
        )

    job_res = analyze_job_offer(job_description=combined_source)
    upi_res = analyze_upi_payment(
        message_text=combined_source,
        qr_payload=qr_payloads[0] if qr_payloads else None,
    )
    urls = extract_urls_from_text(combined_source)
    url_res = analyze_url(urls[0], context_note=combined_source) if urls else None
    qr_res = analyze_qr_payload(qr_payloads[0]) if qr_payloads else None

    unified = compute_unified_risk(
        job_result=job_res,
        upi_result=upi_res,
        url_result=url_res,
        qr_result=qr_res,
    )

    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="screenshot",
        submitted_summary=sanitize_text(f"{file.filename}: {combined_source[:160]}", 240),
        module_scores=unified["module_scores"],
        combined_risk_score=unified["combined_risk_score"],
        risk_category=unified["risk_category"],
        detected_indicators=unified["detected_indicators"],
        explanation=unified["explanation"],
        recommended_actions=unified["recommended_actions"],
        raw_metadata={
            "filename": file.filename,
            "file_type": file_type,
            "ocr_engine": engine_used,
            "qr_payloads": qr_payloads,
        },
    )
    db.add(report)
    record_audit_log(
        db,
        action="scan_upload_ocr",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"file_type": file_type, "risk_score": unified["combined_risk_score"]},
    )
    db.commit()
    db.refresh(report)

    unified_resp = UnifiedRiskResponse(
        report_id=report.id,
        scan_type=report.scan_type,
        module_scores=unified["module_scores"],
        combined_risk_score=unified["combined_risk_score"],
        risk_category=unified["risk_category"],
        overlap_amplification_applied=unified["overlap_amplification_applied"],
        scoring_methodology_summary=unified["scoring_methodology_summary"],
        detected_indicators=unified["detected_indicators"],
        explanation=unified["explanation"],
        recommended_actions=unified["recommended_actions"],
        disclaimer=unified["disclaimer"],
        is_demo=report.is_demo,
        created_at=report.created_at,
    )

    return UploadOCRResponse(
        report_id=report.id,
        filename=file.filename or "upload",
        file_type=file_type,
        ocr_engine=engine_used,
        extracted_text=extracted_text,
        qr_decoded_payloads=qr_payloads,
        analysis_completed=True,
        unified_result=unified_resp,
    )


@router.post(
    "/risk/analyze",
    response_model=UnifiedRiskResponse,
    dependencies=[Depends(rate_limit_dependency("scan", limit=60, window_seconds=60))],
)
def unified_risk_endpoint(
    payload: UnifiedRiskRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job_res: Optional[Dict[str, Any]] = None
    upi_res: Optional[Dict[str, Any]] = None
    url_res: Optional[Dict[str, Any]] = None
    qr_res: Optional[Dict[str, Any]] = None

    job_scan_id: Optional[int] = None
    upi_scan_id: Optional[int] = None
    url_scan_id: Optional[int] = None
    qr_scan_id: Optional[int] = None

    if payload.job_input:
        job_res = analyze_job_offer(
            job_description=sanitize_text(payload.job_input.job_description, 15000),
            company_name=payload.job_input.company_name,
            recruiter_email=payload.job_input.recruiter_email,
            recruiter_phone=payload.job_input.recruiter_phone,
            application_url=payload.job_input.application_url,
            salary_stipend=payload.job_input.salary_stipend,
            registration_fee=payload.job_input.registration_fee,
        )
        job_scan_id = _persist_job_scan(db, current_user.id, payload.job_input, job_res).id
    elif payload.raw_message_text:
        job_res = analyze_job_offer(job_description=sanitize_text(payload.raw_message_text, 15000))

    company_res: Optional[Dict[str, Any]] = None
    if payload.company_input:
        company_res = verify_company_comprehensive(
            db=db,
            company_name=payload.company_input.company_name,
            website_url=payload.company_input.website_url,
            recruiter_email=payload.company_input.recruiter_email,
            recruiter_name=payload.company_input.recruiter_name,
            contact_number=payload.company_input.contact_number,
            job_role=payload.company_input.job_role,
            job_posting_url=payload.company_input.job_posting_url,
            company_location=payload.company_input.company_location,
            legal_name=payload.company_input.legal_name,
            company_address=payload.company_input.company_address,
            cin_or_mca_number=payload.company_input.cin_or_mca_number,
            job_description=payload.company_input.job_description,
            registration_fee=payload.company_input.registration_fee,
        )
    elif payload.job_input and payload.job_input.company_name:
        company_res = verify_company_comprehensive(
            db=db,
            company_name=payload.job_input.company_name,
            website_url=payload.job_input.application_url,
            recruiter_email=payload.job_input.recruiter_email,
            contact_number=payload.job_input.recruiter_phone,
            job_description=payload.job_input.job_description,
            registration_fee=payload.job_input.registration_fee,
        )

    if payload.upi_input:
        upi_res = analyze_upi_payment(
            upi_id=payload.upi_input.upi_id,
            message_text=payload.upi_input.message_text or payload.raw_message_text,
            amount=payload.upi_input.amount,
            purpose=payload.upi_input.purpose,
            counterparty_name=payload.upi_input.counterparty_name,
            qr_payload=payload.upi_input.qr_payload or payload.qr_payload,
        )
        upi_scan_id = _persist_upi_scan(db, current_user.id, payload.upi_input, upi_res).id
    elif payload.raw_message_text:
        upi_res = analyze_upi_payment(
            message_text=sanitize_text(payload.raw_message_text, 10000),
            qr_payload=payload.qr_payload,
        )

    if payload.url_input:
        url_res = analyze_url(
            sanitize_text(payload.url_input.url, 1024),
            context_note=payload.url_input.context_note or payload.raw_message_text,
        )
        url_scan_id = _persist_url_scan(db, current_user.id, url_res).id
    elif payload.raw_message_text:
        urls = extract_urls_from_text(payload.raw_message_text)
        if urls:
            url_res = analyze_url(urls[0], context_note=payload.raw_message_text)
            url_scan_id = _persist_url_scan(db, current_user.id, url_res).id

    if payload.qr_payload:
        qr_res = analyze_qr_payload(payload.qr_payload)
        qr_scan_id = _persist_qr_scan(db, current_user.id, qr_res).id

    if not any([job_res, upi_res, url_res, qr_res, company_res]):
        raise HTTPException(
            status_code=400,
            detail="Provide at least one input (company details, job text, UPI details, URL, QR payload, or raw message).",
        )

    unified = compute_unified_risk(
        job_result=job_res,
        upi_result=upi_res,
        url_result=url_res,
        qr_result=qr_res,
        company_result=company_res,
    )

    summary_src = (
        (payload.company_input.company_name if payload.company_input else None)
        or (payload.job_input.company_name if payload.job_input else None)
        or (payload.upi_input.upi_id if payload.upi_input else None)
        or (payload.url_input.url if payload.url_input else None)
        or payload.qr_payload
        or payload.raw_message_text
        or "Unified Threat Assessment"
    )

    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="unified",
        submitted_summary=sanitize_text(summary_src, 240),
        job_scan_id=job_scan_id,
        upi_scan_id=upi_scan_id,
        url_scan_id=url_scan_id,
        qr_scan_id=qr_scan_id,
        module_scores=unified["module_scores"],
        combined_risk_score=unified["combined_risk_score"],
        risk_category=unified["risk_category"],
        verification_status=unified["verification_status"],
        evidence_quality=unified["evidence_quality"],
        model_confidence=unified["model_confidence"],
        positive_indicators=unified["positive_indicators"],
        detected_indicators=unified["detected_indicators"],
        missing_information=unified["missing_information"],
        verification_sources=unified["verification_sources"],
        independent_checks=unified["independent_checks"],
        explanation=unified["explanation"],
        recommended_actions=unified["recommended_actions"],
        raw_metadata={"overlap_amplification_applied": unified["overlap_amplification_applied"]},
        is_demo=payload.is_demo,
    )
    db.add(report)
    db.flush()

    enc_rep = encrypt_report_json(
        user_id=current_user.id,
        report_id=report.id,
        payload={"report_id": report.id, "unified": unified},
    )
    db.add(
        EncryptedReport(
            report_id=report.id,
            user_id=current_user.id,
            privacy_mode="secure_ai",
            encryption_algo=enc_rep["encryption_algo"],
            iv_nonce=enc_rep["iv_nonce"],
            wrapped_dek=enc_rep["wrapped_dek"],
            ciphertext_b64=enc_rep["ciphertext_b64"],
        )
    )
    record_audit_log(
        db,
        action="scan_unified_risk",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={
            "combined_risk_score": unified["combined_risk_score"],
            "verification_status": unified["verification_status"],
        },
    )
    db.commit()
    db.refresh(report)

    return UnifiedRiskResponse(
        report_id=report.id,
        scan_type=report.scan_type,
        module_scores=unified["module_scores"],
        combined_risk_score=unified["combined_risk_score"],
        risk_category=unified["risk_category"],
        verification_status=unified["verification_status"],
        evidence_quality=unified["evidence_quality"],
        model_confidence=unified["model_confidence"],
        overlap_amplification_applied=unified["overlap_amplification_applied"],
        scoring_methodology_summary=unified["scoring_methodology_summary"],
        positive_indicators=unified["positive_indicators"],
        detected_indicators=unified["detected_indicators"],
        missing_information=unified["missing_information"],
        verification_sources=unified["verification_sources"],
        independent_checks=unified["independent_checks"],
        explanation=unified["explanation"],
        recommended_actions=unified["recommended_actions"],
        disclaimer=unified["disclaimer"],
        is_demo=report.is_demo,
        created_at=report.created_at,
    )
