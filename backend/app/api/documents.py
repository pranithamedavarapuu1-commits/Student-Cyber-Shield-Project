import base64
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.audit import record_audit_log
from app.core.rate_limit import get_client_ip, rate_limit_dependency
from app.core.security import sanitize_text
from app.database.session import get_db
from app.models.tables import (
    EncryptedReport,
    ExtractedOfferDetail,
    UnifiedRiskReport,
    UploadedDocument,
    User,
)
from app.schemas.schemas import OfferLetterAnalyzeRequest, StrictE2EEUploadRequest
from app.services.company_verifier import verify_company_comprehensive
from app.services.encryption_service import (
    decrypt_secure_ai_file,
    encrypt_and_store_secure_ai_file,
    encrypt_report_json,
    read_encrypted_blob_raw,
    secure_delete_file,
    store_strict_e2ee_ciphertext,
)
from app.services.job_detector import analyze_job_offer
from app.services.ocr_service import extract_text_and_qr_from_upload, validate_upload_file
from app.services.offer_letter_scanner import extract_offer_letter_fields
from app.services.qr_scanner import analyze_qr_payload
from app.services.risk_engine import compute_unified_risk
from app.services.upi_detector import analyze_upi_payment
from app.services.url_detector import analyze_url

router = APIRouter(tags=["Offer Letter & Encrypted Documents"])


@router.post(
    "/offer-letter/upload",
    dependencies=[Depends(rate_limit_dependency("upload", limit=30, window_seconds=60))],
)
async def upload_offer_letter_secure_ai(
    request: Request,
    file: UploadFile = File(...),
    privacy_mode: str = Form("secure_ai"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload offer letter / document in Mode A (Secure AI Analysis: encrypted at rest with AES-256-GCM)."""
    if privacy_mode != "secure_ai":
        raise HTTPException(
            status_code=400,
            detail="Use /api/offer-letter/upload-e2ee for Strict End-to-End Encryption (ciphertext only).",
        )

    content = await file.read()
    try:
        safe_name, ext = validate_upload_file(file.filename or "offer_letter", content)
        file_type, engine_used, qr_payloads, extracted_text = extract_text_and_qr_from_upload(
            safe_name, content
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # Encrypt uploaded bytes at rest with AES-256-GCM + wrapped DEK (key kept separate from DB)
    enc_meta = encrypt_and_store_secure_ai_file(
        user_id=current_user.id,
        filename=safe_name,
        plaintext_bytes=content,
    )

    doc = UploadedDocument(
        user_id=current_user.id,
        original_filename=safe_name,
        content_type=file.content_type or f"application/{file_type}",
        file_size=len(content),
        sha256_hash=enc_meta["sha256_hash"],
        privacy_mode="secure_ai",
        storage_path=enc_meta["storage_path"],
        encryption_algo=enc_meta["encryption_algo"],
        iv_nonce=enc_meta["iv_nonce"],
        wrapped_dek=enc_meta["wrapped_dek"],
        encrypted_ciphertext=enc_meta["encrypted_ciphertext"],
        client_e2ee_metadata={},
    )
    db.add(doc)
    db.flush()

    fields = extract_offer_letter_fields(
        text=extracted_text,
        qr_payloads=qr_payloads,
        file_bytes=content,
        file_type=file_type,
    )
    extracted_row = ExtractedOfferDetail(
        document_id=doc.id,
        user_id=current_user.id,
        extracted_fields=fields,
    )
    db.add(extracted_row)
    record_audit_log(
        db,
        action="offer_letter_uploaded_secure_ai",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"document_id": doc.id, "encryption": enc_meta["encryption_algo"]},
    )
    db.commit()
    db.refresh(doc)

    return {
        "document_id": doc.id,
        "filename": doc.original_filename,
        "file_type": file_type,
        "privacy_mode": "secure_ai",
        "privacy_disclosure": (
            "Mode A (Secure AI Analysis): File is encrypted in transit and stored encrypted at rest "
            "using AES-256-GCM. The authorized backend accessed readable content in memory for OCR & AI analysis."
        ),
        "encryption_algo": doc.encryption_algo,
        "ocr_engine": engine_used,
        "extracted_text": extracted_text,
        "qr_decoded_payloads": qr_payloads,
        "extracted_fields": fields,
    }


@router.post(
    "/offer-letter/upload-e2ee",
    dependencies=[Depends(rate_limit_dependency("upload", limit=30, window_seconds=60))],
)
def upload_offer_letter_strict_e2ee(
    payload: StrictE2EEUploadRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mode B (Strict End-to-End Encryption): Receives client-encrypted ciphertext ONLY.

    Server NEVER receives plaintext bytes, plaintext text, or the user's decryption key.
    """
    try:
        ciphertext_bytes = base64.b64decode(payload.ciphertext_b64)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid base64 ciphertext payload.") from exc

    stored = store_strict_e2ee_ciphertext(
        user_id=current_user.id,
        ciphertext_bytes=ciphertext_bytes,
        iv_nonce_b64=payload.iv_nonce_b64,
    )

    doc = UploadedDocument(
        user_id=current_user.id,
        original_filename=sanitize_text(payload.original_filename, 255),
        content_type=sanitize_text(payload.content_type, 120),
        file_size=payload.file_size,
        sha256_hash=stored["sha256_hash"],
        privacy_mode="strict_e2ee",
        storage_path=stored["storage_path"],
        encryption_algo=stored["encryption_algo"],
        iv_nonce=stored["iv_nonce"],
        wrapped_dek=None,  # Server possesses ZERO decryption keys
        encrypted_ciphertext=stored["encrypted_ciphertext"],
        client_e2ee_metadata=payload.client_e2ee_metadata,
    )
    db.add(doc)
    record_audit_log(
        db,
        action="offer_letter_uploaded_strict_e2ee",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"document_id": doc.id, "server_can_decrypt": False},
    )
    db.commit()
    db.refresh(doc)

    return {
        "document_id": doc.id,
        "filename": doc.original_filename,
        "privacy_mode": "strict_e2ee",
        "server_can_decrypt": False,
        "encryption_algo": doc.encryption_algo,
        "iv_nonce": doc.iv_nonce,
        "privacy_disclosure": (
            "Mode B (Strict E2EE): Only ciphertext was uploaded. Your browser performed local "
            "processing and holds the decryption key; the server cannot decrypt this file."
        ),
    }


@router.post(
    "/offer-letter/analyze",
    dependencies=[Depends(rate_limit_dependency("scan", limit=60, window_seconds=60))],
)
def analyze_offer_letter_endpoint(
    payload: OfferLetterAnalyzeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run integrated Offer Letter + Company + Job + URL + UPI analysis and persist encrypted report."""
    doc: Optional[UploadedDocument] = None
    if payload.document_id is not None:
        doc = (
            db.query(UploadedDocument)
            .filter(
                UploadedDocument.id == payload.document_id,
                UploadedDocument.user_id == current_user.id,
                UploadedDocument.is_deleted.is_(False),
            )
            .first()
        )
        if doc is None:
            raise HTTPException(status_code=404, detail="Document not found.")

    # Mode B (Strict E2EE) stores client-computed summary without sending plaintext document
    if payload.privacy_mode == "strict_e2ee" and payload.local_e2ee_summary is not None:
        summary = payload.local_e2ee_summary
        score = int(max(0, min(100, summary.get("risk_score", 0))))
        ver_status = summary.get("verification_status", "INSUFFICIENT INFORMATION")
        indicators = summary.get("detected_indicators", [])
        explanation = summary.get(
            "explanation",
            "Analyzed locally on your device under Strict End-to-End Encryption.",
        )
        actions = summary.get("recommended_actions", [])

        report = UnifiedRiskReport(
            user_id=current_user.id,
            scan_type="offer_letter_e2ee",
            submitted_summary=sanitize_text(doc.original_filename if doc else "Strict E2EE Offer Scan", 240),
            module_scores={"offer_letter": score, "job": score, "upi": None, "url": None, "qr": None, "company": None},
            combined_risk_score=score,
            risk_category=summary.get("risk_category", "Low Risk"),
            verification_status=ver_status,
            evidence_quality="Local Device Only",
            detected_indicators=indicators,
            explanation=explanation,
            recommended_actions=actions,
            document_id=doc.id if doc else None,
            raw_metadata={"privacy_mode": "strict_e2ee", "server_saw_plaintext": False},
        )
        db.add(report)
        db.commit()
        db.refresh(report)
        return {
            "report_id": report.id,
            "document_id": doc.id if doc else None,
            "privacy_mode": "strict_e2ee",
            "combined_risk_score": report.combined_risk_score,
            "risk_category": report.risk_category,
            "verification_status": report.verification_status,
            "detected_indicators": report.detected_indicators,
            "explanation": report.explanation,
            "recommended_actions": report.recommended_actions,
            "created_at": report.created_at,
        }

    text = sanitize_text(payload.extracted_text or "", 25000)
    if not text:
        raise HTTPException(status_code=400, detail="Provide extracted offer letter text to analyze.")

    fields = extract_offer_letter_fields(text=text)
    company_name = payload.company_name or fields.get("company_name")
    recruiter_email = payload.recruiter_email or fields.get("recruiter_email")
    first_url = fields["website_urls"][0] if fields.get("website_urls") else None

    job_res = analyze_job_offer(
        job_description=text,
        company_name=company_name,
        recruiter_email=recruiter_email,
        application_url=first_url,
        salary_stipend=fields.get("salary"),
        registration_fee=payload.registration_fee,
    )
    upi_res = analyze_upi_payment(
        upi_id=fields.get("upi_id"),
        message_text=text,
        counterparty_name=company_name,
    )
    url_res = analyze_url(first_url, context_note=text) if first_url else None
    company_res = (
        verify_company_comprehensive(
            db=db,
            company_name=company_name,
            website_url=first_url,
            recruiter_email=recruiter_email,
            recruiter_name=fields.get("recruiter_name"),
            job_role=fields.get("job_designation"),
            job_description=text,
            registration_fee=payload.registration_fee,
        )
        if company_name
        else None
    )

    extra_notes = list(fields.get("formatting_anomalies", []))
    offer_score = job_res["risk_score"]
    if fields.get("registration_fees") or fields.get("training_fees") or fields.get("security_deposit"):
        offer_score = max(offer_score, 80)
    offer_letter_res = {
        "risk_score": offer_score,
        "suspicious_indicators": extra_notes,
        "recommended_actions": job_res["recommended_actions"],
    }

    unified = compute_unified_risk(
        job_result=job_res,
        upi_result=upi_res,
        url_result=url_res,
        company_result=company_res,
        offer_letter_result=offer_letter_res,
    )

    report = UnifiedRiskReport(
        user_id=current_user.id,
        scan_type="offer_letter",
        submitted_summary=sanitize_text(
            f"{company_name or 'Offer Letter'}: {text[:160]}", 240
        ),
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
        document_id=doc.id if doc else None,
        explanation=unified["explanation"],
        recommended_actions=unified["recommended_actions"],
        raw_metadata={
            "privacy_mode": "secure_ai",
            "company_name": company_name,
            "recruiter_email": recruiter_email,
            "extracted_fields": fields,
        },
    )
    db.add(report)
    db.flush()

    enc_rep = encrypt_report_json(
        user_id=current_user.id,
        report_id=report.id,
        payload={
            "report_id": report.id,
            "extracted_fields": fields,
            "unified": unified,
        },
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
        action="offer_letter_analyzed",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={
            "report_id": report.id,
            "verification_status": unified["verification_status"],
            "risk_score": unified["combined_risk_score"],
        },
    )
    db.commit()
    db.refresh(report)

    return {
        "report_id": report.id,
        "document_id": doc.id if doc else None,
        "privacy_mode": "secure_ai",
        "extracted_fields": fields,
        **unified,
        "created_at": report.created_at,
    }


@router.get("/documents")
def list_user_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(UploadedDocument)
        .filter(
            UploadedDocument.user_id == current_user.id,
            UploadedDocument.is_deleted.is_(False),
        )
        .order_by(UploadedDocument.created_at.desc())
        .all()
    )
    return [
        {
            "id": d.id,
            "original_filename": d.original_filename,
            "content_type": d.content_type,
            "file_size": d.file_size,
            "privacy_mode": d.privacy_mode,
            "encryption_algo": d.encryption_algo,
            "server_can_decrypt": d.privacy_mode == "secure_ai",
            "created_at": d.created_at,
        }
        for d in rows
    ]


@router.get("/document/{document_id}")
def get_document_metadata(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(UploadedDocument)
        .filter(
            UploadedDocument.id == document_id,
            UploadedDocument.user_id == current_user.id,
            UploadedDocument.is_deleted.is_(False),
        )
        .first()
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    extracted = (
        db.query(ExtractedOfferDetail)
        .filter(ExtractedOfferDetail.document_id == doc.id)
        .first()
    )
    return {
        "id": doc.id,
        "original_filename": doc.original_filename,
        "content_type": doc.content_type,
        "file_size": doc.file_size,
        "sha256_hash": doc.sha256_hash,
        "privacy_mode": doc.privacy_mode,
        "encryption_algo": doc.encryption_algo,
        "iv_nonce": doc.iv_nonce,
        "server_can_decrypt": doc.privacy_mode == "secure_ai",
        "client_e2ee_metadata": doc.client_e2ee_metadata,
        "extracted_fields": extracted.extracted_fields if extracted else None,
        "created_at": doc.created_at,
    }


@router.get("/document/{document_id}/download")
def download_document(
    document_id: int,
    raw_encrypted: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(UploadedDocument)
        .filter(
            UploadedDocument.id == document_id,
            UploadedDocument.user_id == current_user.id,
            UploadedDocument.is_deleted.is_(False),
        )
        .first()
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    if raw_encrypted or doc.privacy_mode == "strict_e2ee":
        blob = read_encrypted_blob_raw(doc.storage_path, doc.encrypted_ciphertext)
        return Response(
            content=blob,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{doc.original_filename}.enc"'
            },
        )

    try:
        plaintext = decrypt_secure_ai_file(
            user_id=current_user.id,
            filename=doc.original_filename,
            storage_path=doc.storage_path,
            iv_nonce_b64=doc.iv_nonce,
            wrapped_dek_b64=doc.wrapped_dek,
            privacy_mode=doc.privacy_mode,
            encrypted_ciphertext=doc.encrypted_ciphertext,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return Response(
        content=plaintext,
        media_type=doc.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{doc.original_filename}"'
        },
    )


@router.delete("/document/{document_id}")
def delete_document_securely(
    document_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = (
        db.query(UploadedDocument)
        .filter(
            UploadedDocument.id == document_id,
            UploadedDocument.user_id == current_user.id,
            UploadedDocument.is_deleted.is_(False),
        )
        .first()
    )
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    secure_delete_file(doc.storage_path)
    doc.is_deleted = True
    doc.wrapped_dek = None
    doc.encrypted_ciphertext = None
    record_audit_log(
        db,
        action="document_secure_deleted",
        user_id=current_user.id,
        ip_address=get_client_ip(request),
        details={"document_id": doc.id},
    )
    db.commit()
    return {"message": "Document securely overwritten and deleted."}
