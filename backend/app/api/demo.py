from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.job_detector import analyze_job_offer
from app.services.qr_scanner import analyze_qr_payload
from app.services.risk_engine import compute_unified_risk
from app.services.upi_detector import analyze_upi_payment
from app.services.url_detector import analyze_url

router = APIRouter(prefix="/demo", tags=["Investor Demo Mode"])

DEMO_SAMPLES = {
    "fake_internship": {
        "id": "fake_internship",
        "title": "Fake Internship Offer (Upfront Registration Fee)",
        "badge": "DEMO SAMPLE — NOT REAL USER DATA",
        "company_name": "Apex Global Tech Solutions (Unverified Claim)",
        "recruiter_email": "hr.apexinternships2026@gmail.com",
        "application_url": "http://apex-intern-confirm.xyz/pay-fee",
        "registration_fee": 1499,
        "salary_stipend": "INR 35,000/month",
        "job_description": (
            "CONGRATULATIONS! You have been directly selected for our Summer Software Engineering "
            "Internship with INR 35,000/month stipend. No technical interview required! Pay INR 1,499 "
            "refundable registration and ID card fee within 2 hours via UPI to confirm your seat."
        ),
    },
    "upi_scam": {
        "id": "upi_scam",
        "title": "Suspicious UPI Collect / PIN Trap",
        "badge": "DEMO SAMPLE — NOT REAL USER DATA",
        "upi_id": "hr.stipend.verify99@okaxis",
        "amount": 1999,
        "purpose": "Internship Stipend Release & KYC Verification",
        "counterparty_name": "HR Stipend Desk",
        "message_text": (
            "Dear Student, your Rs 15,000 internship stipend is ready. Scan the attached QR code "
            "or approve the collect request of Rs 1,999 and enter your 6-digit UPI PIN to credit funds."
        ),
    },
    "suspicious_qr": {
        "id": "suspicious_qr",
        "title": "Suspicious Payment QR Code",
        "badge": "DEMO SAMPLE — NOT REAL USER DATA",
        "qr_payload": "upi://pay?pa=quickpay.internfee@ybl&pn=Instant%20Offer%20Desk&am=1499&cu=INR&tn=Mandatory%20Registration%20Deposit",
    },
    "phishing_url": {
        "id": "phishing_url",
        "title": "Phishing Recruitment & KYC Link",
        "badge": "DEMO SAMPLE — NOT REAL USER DATA",
        "url": "http://sbi-kyc-update-alert.xyz/verify-pan?student=true",
        "context_note": "Linked from urgent bank/scholarship KYC SMS message",
    },
}


class DemoAnalyzeRequest(BaseModel):
    sample_id: Literal["fake_internship", "upi_scam", "suspicious_qr", "phishing_url"]


@router.get("/samples")
def get_demo_samples():
    return {
        "demo_mode": True,
        "notice": (
            "DEMO MODE: These pre-populated scenarios allow investors and judges to test the live "
            "AI detection engines immediately. Results are generated live by our models and are kept "
            "separate from user database statistics."
        ),
        "samples": list(DEMO_SAMPLES.values()),
    }


@router.post("/analyze")
def analyze_demo_sample(payload: DemoAnalyzeRequest):
    sample = DEMO_SAMPLES[payload.sample_id]

    if payload.sample_id == "fake_internship":
        job_res = analyze_job_offer(
            job_description=sample["job_description"],
            company_name=sample["company_name"],
            recruiter_email=sample["recruiter_email"],
            application_url=sample["application_url"],
            salary_stipend=sample["salary_stipend"],
            registration_fee=sample["registration_fee"],
        )
        url_res = analyze_url(sample["application_url"], context_note=sample["job_description"])
        upi_res = analyze_upi_payment(message_text=sample["job_description"], amount=sample["registration_fee"])
        unified = compute_unified_risk(job_result=job_res, upi_result=upi_res, url_result=url_res)
        return {"is_demo": True, "sample": sample, "module_result": job_res, "unified_result": unified}

    if payload.sample_id == "upi_scam":
        upi_res = analyze_upi_payment(
            upi_id=sample["upi_id"],
            message_text=sample["message_text"],
            amount=sample["amount"],
            purpose=sample["purpose"],
            counterparty_name=sample["counterparty_name"],
        )
        unified = compute_unified_risk(upi_result=upi_res)
        return {"is_demo": True, "sample": sample, "module_result": upi_res, "unified_result": unified}

    if payload.sample_id == "suspicious_qr":
        qr_res = analyze_qr_payload(sample["qr_payload"])
        unified = compute_unified_risk(qr_result=qr_res)
        return {"is_demo": True, "sample": sample, "module_result": qr_res, "unified_result": unified}

    url_res = analyze_url(sample["url"], context_note=sample["context_note"])
    unified = compute_unified_risk(url_result=url_res)
    return {"is_demo": True, "sample": sample, "module_result": url_res, "unified_result": unified}
