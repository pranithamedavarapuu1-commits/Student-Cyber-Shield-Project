import io
import re
from typing import Any, Dict, List, Optional

import fitz  # PyMuPDF
from PIL import Image

from app.services.url_detector import extract_urls_from_text

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
PHONE_REGEX = re.compile(r"(?:\+91[\-\s]?|0)?[6-9]\d{9}|\+\d{1,3}[\-\s]?\d{8,14}")
UPI_REGEX = re.compile(r"\b[a-zA-Z0-9.\-_]{2,64}@(?:okaxis|okhdfcbank|okicici|oksbi|ybl|ibl|axl|paytm|upi|apl)\b", re.IGNORECASE)


def _match_first(patterns: List[str], text: str) -> Optional[str]:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE | re.MULTILINE)
        if m:
            return m.group(1).strip()
    return None


def _detect_visual_logo_or_images(file_bytes: bytes, file_type: str) -> bool:
    """Inspect whether PDF/image contains embedded logo/graphic objects.

    Note: Presence of a logo or signature NEVER proves authenticity.
    """
    if file_type == "pdf":
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            for page in doc[:3]:
                if page.get_images():
                    return True
        except Exception:
            return False
    elif file_type in {"jpg", "jpeg", "png"}:
        # Image uploads may contain letterheads/logos visually
        try:
            img = Image.open(io.BytesIO(file_bytes))
            return img.width >= 200 and img.height >= 200
        except Exception:
            return False
    return False


def extract_offer_letter_fields(
    text: str,
    qr_payloads: Optional[List[str]] = None,
    file_bytes: Optional[bytes] = None,
    file_type: str = "text",
) -> Dict[str, Any]:
    """Extract all 19 structured offer letter fields using NLP/regex & document inspection."""
    qr_list = qr_payloads or []
    clean_text = text or ""

    company_name = _match_first(
        [
            r"(?:company|organization|employer)\s*[:\-]\s*([^\n\r,;]{2,80})",
            r"welcome to\s+([A-Z][A-Za-z0-9 &.,\-]{2,60})",
            r"offer letter\s*(?:from|at)\s+([A-Z][A-Za-z0-9 &.,\-]{2,60})",
        ],
        clean_text,
    )

    recruiter_name = _match_first(
        [
            r"(?:recruiter|hr\s*name|regards|sincerely|signed\s*by)\s*[:\-]?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})",
        ],
        clean_text,
    )

    emails = EMAIL_REGEX.findall(clean_text)
    recruiter_email = emails[0] if emails else None

    job_designation = _match_first(
        [
            r"(?:designation|role|position|job\s*title)\s*[:\-]\s*([^\n\r]{2,80})",
            r"selected\s+(?:for|as)\s+(?:the\s+role\s+of\s+)?([A-Za-z0-9 /\-]{3,60})",
        ],
        clean_text,
    )

    salary = _match_first(
        [
            r"(?:salary|stipend|ctc|compensation|package)\s*[:\-]?\s*((?:rs\.?|inr|₹|\$)?\s*[\d,]+(?:\.\d+)?\s*(?:lpa|per\s*month|/month|pm|weekly|daily|per\s*annum)?)",
        ],
        clean_text,
    )

    joining_date = _match_first(
        [
            r"(?:joining\s*date|date\s*of\s*joining|start\s*date)\s*[:\-]\s*([^\n\r]{4,40})",
        ],
        clean_text,
    )

    internship_duration = _match_first(
        [
            r"(?:duration|internship\s*period)\s*[:\-]?\s*(\d+\s*(?:weeks?|months?|years?))",
        ],
        clean_text,
    )

    work_location = _match_first(
        [
            r"(?:location|work\s*mode|place\s*of\s*posting)\s*[:\-]\s*([^\n\r]{2,60})",
        ],
        clean_text,
    )

    registration_fees = _match_first(
        [
            r"(?:registration|processing|onboarding|portal|id\s*card)\s*(?:fee|charge|cost)s?\s*(?:of|:|\-)?\s*((?:rs\.?|inr|₹)?\s*[\d,]+)",
        ],
        clean_text,
    )

    training_fees = _match_first(
        [
            r"(?:training|kit|certification|course|mentorship)\s*(?:fee|charge|cost)s?\s*(?:of|:|\-)?\s*((?:rs\.?|inr|₹)?\s*[\d,]+)",
        ],
        clean_text,
    )

    security_deposit = _match_first(
        [
            r"(?:security|caution|laptop|refundable)\s*(?:deposit|bond|amount)\s*(?:of|:|\-)?\s*((?:rs\.?|inr|₹)?\s*[\d,]+)",
        ],
        clean_text,
    )

    upi_matches = UPI_REGEX.findall(clean_text)
    upi_id = upi_matches[0] if upi_matches else None

    bank_match = _match_first(
        [
            r"((?:account\s*(?:no|number)|ifsc|neft|imps|bank\s*transfer)[^\n\r]{0,120})",
        ],
        clean_text,
    )

    website_urls = extract_urls_from_text(clean_text)
    phones = PHONE_REGEX.findall(clean_text)

    signature_details = _match_first(
        [
            r"(?:authorized\s*signatory|digitally\s*signed\s*by|hr\s*signature)\s*[:\-]?\s*([^\n\r]{2,80})",
        ],
        clean_text,
    )
    if not signature_details and re.search(r"\b(regards|sincerely|authorized\s*signatory)\b", clean_text, re.I):
        signature_details = "Sign-off block present (cannot prove authenticity)"

    reference_number = _match_first(
        [
            r"(?:ref(?:erence)?\s*(?:no|id|number)|offer\s*id)\s*[:\-#]?\s*([A-Za-z0-9\-/]{4,40})",
        ],
        clean_text,
    )

    has_logo = _detect_visual_logo_or_images(file_bytes, file_type) if file_bytes else False

    # Formatting / typo / spelling anomaly checks
    formatting_anomalies: List[str] = []
    if re.search(r"CONGRATULATIONS!+|URGENT!+|DIRECT SELECTION", clean_text):
        formatting_anomalies.append("Contains high-pressure promotional capitalization or exclamation marks.")
    if re.search(r"\b(?:recieve|securty|registraton|wiproo|tcss|gogle|microsft|guarenteed|salry)\b", clean_text, re.I):
        formatting_anomalies.append("Contains spelling errors commonly seen in forged offer letters.")
    if has_logo or signature_details:
        formatting_anomalies.append(
            "Logo or signature elements detected — note that logos and signatures are easily copied and NEVER prove authenticity."
        )

    return {
        "company_name": company_name,
        "has_logo_detected": has_logo,
        "recruiter_name": recruiter_name,
        "recruiter_email": recruiter_email,
        "job_designation": job_designation,
        "salary": salary,
        "joining_date": joining_date,
        "internship_duration": internship_duration,
        "work_location": work_location,
        "registration_fees": registration_fees,
        "training_fees": training_fees,
        "security_deposit": security_deposit,
        "upi_id": upi_id,
        "bank_payment_instructions": bank_match,
        "website_urls": website_urls,
        "qr_codes": qr_list,
        "contact_information": {
            "emails": list(dict.fromkeys(emails)),
            "phones": list(dict.fromkeys(phones)),
        },
        "signature_details": signature_details,
        "offer_letter_reference_number": reference_number,
        "formatting_anomalies": formatting_anomalies,
    }
