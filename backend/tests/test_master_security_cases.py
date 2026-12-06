import base64
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.security import hash_otp_code
from app.models.tables import OTPRecord, UploadedDocument, User


def _auth_headers(client, email, mobile):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Security Tester",
            "email": email,
            "mobile_number": mobile,
            "college_name": "NIT Surathkal",
            "password": "StrongPassword!2026",
            "confirm_password": "StrongPassword!2026",
            "accepted_terms": True,
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_cases_1_to_7_company_and_job_verification(client):
    hdr = _auth_headers(client, "cases17@college.edu", "+919844000001")

    # 1. Genuine TCS job offer
    r1 = client.post(
        "/api/company/verify",
        headers=hdr,
        json={
            "company_name": "TCS",
            "website_url": "https://www.tcs.com",
            "recruiter_email": "careers@tcs.com",
            "recruiter_name": "Ananya Rao",
            "job_role": "Software Engineer Trainee",
            "job_description": "Campus recruitment for Software Engineer Trainee. Coding assessment and 2 technical interviews. Zero fee.",
        },
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["found_in_reference_database"] is True
    assert d1["independent_checks"]["company_identity"]["status"] == "VERIFIED"
    assert d1["verification_status"] == "VERIFIED"
    assert d1["risk_score"] < 30

    # 2. Fake TCS impersonation offer (Company exists in DB, Recruiter is fake!)
    r2 = client.post(
        "/api/company/verify",
        headers=hdr,
        json={
            "company_name": "TCS",
            "website_url": "https://tcs-direct-hiring.xyz",
            "recruiter_email": "tcs.hr.joining2026@gmail.com",
            "registration_fee": 1999,
            "job_description": "Direct selection at TCS without interview! Pay Rs 1999 refundable security deposit today.",
        },
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["independent_checks"]["company_identity"]["status"] == "VERIFIED"
    assert d2["independent_checks"]["recruiter_identity"]["status"] == "HIGH RISK"
    assert d2["verification_status"] == "HIGH RISK"
    assert d2["risk_score"] >= 60

    # 3. Genuine Google job offer
    r3 = client.post(
        "/api/company/verify",
        headers=hdr,
        json={
            "company_name": "Google",
            "website_url": "https://www.google.com",
            "recruiter_email": "recruiting@google.com",
            "recruiter_name": "Rahul Verma",
            "job_description": "SWE Intern 2026. Interviews via Google Meet and technical coding rounds.",
        },
    )
    assert r3.status_code == 200
    assert r3.json()["verification_status"] == "VERIFIED"

    # 4. Fake Google recruiter email
    r4 = client.post(
        "/api/company/verify",
        headers=hdr,
        json={
            "company_name": "Google",
            "website_url": "https://www.google.com",
            "recruiter_email": "google.hr.india@yahoo.com",
        },
    )
    assert r4.status_code == 200
    assert r4.json()["independent_checks"]["recruiter_identity"]["status"] == "HIGH RISK"
    assert r4.json()["verification_status"] == "HIGH RISK"

    # 5 & 6. Genuine small / unknown company with insufficient info -> MUST NOT be marked fraudulent!
    r5 = client.post(
        "/api/company/verify",
        headers=hdr,
        json={
            "company_name": "NavaTech Micro Labs",
            "job_description": "Junior Frontend Developer. Two coding interviews and portfolio discussion. Zero fee.",
        },
    )
    assert r5.status_code == 200
    d5 = r5.json()
    assert d5["found_in_reference_database"] is False
    assert "not found in our initial reference database" in d5["not_found_notice"].lower()
    assert d5["verification_status"] == "INSUFFICIENT INFORMATION"

    # 7. Fake company requesting registration fees
    r7 = client.post(
        "/api/company/verify",
        headers=hdr,
        json={
            "company_name": "QuickCash Careers Pvt",
            "recruiter_email": "jobs@gmail.com",
            "registration_fee": 1499,
            "job_description": "Pay Rs 1499 registration fee to confirm your direct job offer.",
        },
    )
    assert r7.status_code == 200
    assert r7.json()["verification_status"] == "HIGH RISK"
    assert r7.json()["risk_score"] >= 60


def test_cases_8_to_12_urls_internships_upi_qr(client):
    hdr = _auth_headers(client, "cases812@college.edu", "+919844000002")

    # 8. Suspicious job website lookalike (microsoft-careers-example.com)
    r8 = client.post(
        "/api/url/analyze",
        headers=hdr,
        json={"url": "https://microsoft-careers-example.com/apply"},
    )
    assert r8.status_code == 200
    assert r8.json()["risk_score"] >= 45
    assert "microsoft.com" in " ".join(r8.json()["indicators"]).lower()

    # 9. Fake internship selection message
    r9 = client.post(
        "/api/job/analyze",
        headers=hdr,
        json={
            "job_description": "Instant internship selection letter! Pay Rs 799 certificate & portal fee within 1 hour."
        },
    )
    assert r9.status_code == 200
    assert r9.json()["risk_score"] >= 70

    # 10. UPI refund scam
    r10 = client.post(
        "/api/upi/analyze",
        headers=hdr,
        json={
            "upi_id": "refund.desk@okaxis",
            "message_text": "Your ticket refund Rs 2400 is pending. Enter UPI PIN to receive refund.",
        },
    )
    assert r10.status_code == 200
    assert r10.json()["risk_score"] >= 80

    # 11. Suspicious QR code
    r11 = client.post(
        "/api/qr/analyze",
        headers=hdr,
        data={"payload_text": "upi://pay?pa=hr.deposit@ybl&pn=HRDesk&am=1499&tn=RegistrationFee"},
    )
    assert r11.status_code == 200
    assert r11.json()["risk_score"] >= 60

    # 12. Phishing URL
    r12 = client.post(
        "/api/url/analyze",
        headers=hdr,
        json={"url": "http://sbi-kyc-update-alert.xyz/verify-pan"},
    )
    assert r12.status_code == 200
    assert r12.json()["risk_score"] >= 80


def test_cases_13_to_18_encryption_access_control_and_deletion(client, db_session):
    hdr_a = _auth_headers(client, "owner@college.edu", "+919844000003")
    hdr_b = _auth_headers(client, "intruder@college.edu", "+919844000004")

    # 15. Encrypted document upload (Mode A: Secure AI Analysis)
    import io
    from reportlab.pdfgen import canvas

    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf)
    c.drawString(72, 720, "Offer Letter from TCS. Registration fee Rs 1499. Email hr.tcs@gmail.com")
    c.save()
    sample_pdf = pdf_buf.getvalue()
    up_res = client.post(
        "/api/offer-letter/upload",
        headers=hdr_a,
        files={"file": ("offer_secret.pdf", sample_pdf, "application/pdf")},
        data={"privacy_mode": "secure_ai"},
    )
    assert up_res.status_code == 200
    doc_id = up_res.json()["document_id"]
    assert up_res.json()["encryption_algo"] == "AES-256-GCM"

    # Verify stored encrypted blob (DB or disk) is ciphertext, NOT plaintext PDF
    doc_row = db_session.query(UploadedDocument).filter(UploadedDocument.id == doc_id).first()
    assert doc_row is not None
    stored_bytes = (
        doc_row.encrypted_ciphertext
        if doc_row.encrypted_ciphertext is not None
        else Path(doc_row.storage_path).read_bytes()
    )
    assert not stored_bytes.startswith(b"%PDF-")

    # 16. Authorized encrypted document retrieval decrypts back to original bytes
    dl_ok = client.get(f"/api/document/{doc_id}/download", headers=hdr_a)
    assert dl_ok.status_code == 200
    assert dl_ok.content == sample_pdf

    # Analyze offer letter & verify EncryptedReport is saved and accessible only to owner
    an_res = client.post(
        "/api/offer-letter/analyze",
        headers=hdr_a,
        json={
            "document_id": doc_id,
            "extracted_text": "Offer from TCS. Role: Intern. Pay Rs 1499 registration fee to hr.tcs@gmail.com.",
            "privacy_mode": "secure_ai",
        },
    )
    assert an_res.status_code == 200
    report_id = an_res.json()["report_id"]
    assert an_res.json()["verification_status"] == "HIGH RISK"

    # 13 & 14. Unauthorized user B CANNOT access user A's document or report
    assert client.get(f"/api/document/{doc_id}", headers=hdr_b).status_code == 404
    assert client.get(f"/api/document/{doc_id}/download", headers=hdr_b).status_code == 404
    assert client.get(f"/api/report/{report_id}", headers=hdr_b).status_code == 404
    assert client.get(f"/api/report/{report_id}/encrypted", headers=hdr_b).status_code == 404

    # 17. Strict E2EE upload (Mode B): server has ZERO keys and CANNOT decrypt
    fake_ciphertext = base64.b64encode(b"CLIENT_AES256GCM_CIPHERTEXT_BYTES").decode()
    fake_iv = base64.b64encode(b"123456789012").decode()
    e2ee_up = client.post(
        "/api/offer-letter/upload-e2ee",
        headers=hdr_a,
        json={
            "original_filename": "private_offer.pdf",
            "content_type": "application/pdf",
            "file_size": 128,
            "ciphertext_b64": fake_ciphertext,
            "iv_nonce_b64": fake_iv,
            "client_e2ee_metadata": {"kdf": "X25519+HKDF-SHA256"},
        },
    )
    assert e2ee_up.status_code == 200
    assert e2ee_up.json()["server_can_decrypt"] is False
    e2ee_doc_id = e2ee_up.json()["document_id"]
    e2ee_dl = client.get(f"/api/document/{e2ee_doc_id}/download", headers=hdr_a)
    assert e2ee_dl.status_code == 200
    assert e2ee_dl.content == b"CLIENT_AES256GCM_CIPHERTEXT_BYTES"

    # 18. Secure deletion of uploaded documents
    del_res = client.delete(f"/api/document/{doc_id}", headers=hdr_a)
    assert del_res.status_code == 200
    db_session.refresh(doc_row)
    assert doc_row.encrypted_ciphertext is None
    assert not Path(doc_row.storage_path).exists()
    assert client.get(f"/api/document/{doc_id}", headers=hdr_a).status_code == 404
    # Cleanup e2ee file too
    client.delete(f"/api/document/{e2ee_doc_id}", headers=hdr_a)


def test_cases_19_and_20_otp_expiration_and_rate_limiting(client, db_session):
    _auth_headers(client, "ratelimit@college.edu", "+919844000005")
    user = db_session.query(User).filter(User.email == "ratelimit@college.edu").first()

    # 19. Expired OTP rejected
    otp_code = "654321"
    expired_rec = OTPRecord(
        user_id=user.id,
        channel="email",
        target="ratelimit@college.edu",
        purpose="register_email",
        otp_hash=hash_otp_code(otp_code, "ratelimit@college.edu", "register_email"),
        attempts=0,
        max_attempts=5,
        is_used=False,
        expires_at=datetime.now(timezone.utc) - timedelta(seconds=10),
    )
    db_session.add(expired_rec)
    db_session.commit()

    otp_res = client.post(
        "/api/auth/verify-otp",
        json={"target": "ratelimit@college.edu", "otp": otp_code, "purpose": "register_email"},
    )
    assert otp_res.status_code == 400
    assert "expired" in otp_res.json()["detail"].lower()

    # 20. Rate limiting enforced on /api/auth/login (limit=15)
    got_429 = False
    for _ in range(18):
        r = client.post(
            "/api/auth/login",
            json={"identifier": "ratelimit@college.edu", "password": "WrongPassword!1"},
        )
        if r.status_code == 429:
            got_429 = True
            break
    assert got_429 is True
