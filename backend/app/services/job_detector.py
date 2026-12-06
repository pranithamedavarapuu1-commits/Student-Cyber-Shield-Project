import re
from typing import Any, Dict, List, Optional

from app.ml.model_loader import load_job_model
from app.services.url_detector import analyze_url, extract_urls_from_text, risk_category_from_score

FREE_EMAIL_DOMAINS = {
    "gmail.com", "yahoo.com", "yahoo.in", "hotmail.com", "outlook.com",
    "live.com", "protonmail.com", "proton.me", "rediffmail.com", "ymail.com",
}

FEE_PATTERNS = [
    r"(?:registration|processing|security|caution|onboarding|kit|training|portal|verification|id card|stamp|laptop|certificate|evaluation|seat)\s*(?:fee|charge|deposit|amount|bond)",
    r"(?:pay|transfer|send|deposit)\s*(?:rs\.?|inr|₹)\s*\d+",
    r"(?:rs\.?|inr|₹)\s*\d+\s*(?:refundable|registration|deposit|fee|charge)",
]

URGENCY_PATTERNS = [
    r"direct\s*(?:selection|joining|offer|appointment)",
    r"no\s*(?:interview|test|coding|exam)",
    r"without\s*(?:interview|test|screening)",
    r"within\s*\d+\s*(?:minutes?|hours?)",
    r"limited\s*(?:seats?|slots?)",
    r"offer\s*valid\s*only",
    r"guaranteed\s*(?:job|placement|internship|salary|income)",
]

SENSITIVE_PII_PATTERNS = [
    r"\baadhaar\b", r"\bpan\s*card\b", r"\bupi\s*pin\b", r"\batm\b",
    r"\bcvv\b", r"\botp\b", r"bank\s*(?:login|password|account\s*number)",
]

UNREALISTIC_EARNING_PATTERNS = [
    r"(?:rs\.?|inr|₹)\s*(?:3000|4000|5000|8000|10000)\s*(?:daily|per\s*day|per\s*hour)",
    r"(?:typing|copy\s*paste|like\s*videos|subscribe|captcha|form\s*filling)\s*(?:job|work)",
    r"earn\s*(?:rs\.?|inr|₹)?\s*\d{4,6}\s*(?:weekly|daily)",
]


def _extract_email_domain(email: Optional[str]) -> str:
    if not email or "@" not in email:
        return ""
    return email.strip().lower().split("@")[-1]


def analyze_job_offer(
    job_description: str,
    company_name: Optional[str] = None,
    recruiter_email: Optional[str] = None,
    recruiter_phone: Optional[str] = None,
    application_url: Optional[str] = None,
    salary_stipend: Optional[str] = None,
    registration_fee: Optional[float] = None,
) -> Dict[str, Any]:
    text = job_description.strip()
    combined_text = " ".join(
        part
        for part in [
            text,
            company_name or "",
            salary_stipend or "",
            f"registration fee {registration_fee}" if registration_fee else "",
        ]
        if part
    )
    lower_text = combined_text.lower()

    warning_signs: List[str] = []
    heuristic_score = 0

    # 1. Explicit registration fee or text-based fee demand
    fee_mentioned = any(re.search(pat, lower_text) for pat in FEE_PATTERNS)
    if registration_fee is not None and registration_fee > 0:
        heuristic_score += 42
        warning_signs.append(
            f"Explicit upfront fee requested (INR {registration_fee:,.0f}). Legitimate employers do not charge candidates."
        )
    elif fee_mentioned:
        heuristic_score += 36
        warning_signs.append(
            "Job text requests a registration, deposit, training, or verification fee."
        )

    # 2. Urgency / no-interview direct selection
    urgency_hits = sum(1 for pat in URGENCY_PATTERNS if re.search(pat, lower_text))
    if urgency_hits > 0:
        heuristic_score += min(28, 14 * urgency_hits)
        warning_signs.append(
            "Uses high-pressure urgency or promises direct selection without an authentic interview."
        )

    # 3. Unrealistic earning / task scam keywords
    if any(re.search(pat, lower_text) for pat in UNREALISTIC_EARNING_PATTERNS):
        heuristic_score += 28
        warning_signs.append(
            "Promises unusually high daily/weekly payouts for trivial tasks (common task/typing scam pattern)."
        )

    # 4. Requests for sensitive identity/banking secrets
    if any(re.search(pat, lower_text) for pat in SENSITIVE_PII_PATTERNS):
        heuristic_score += 32
        warning_signs.append(
            "Requests sensitive personal or banking details (Aadhaar/PAN/OTP/ATM/bank login) prematurely."
        )

    # 5. WhatsApp / Telegram-only recruitment
    if any(w in lower_text for w in ("whatsapp", "telegram")) and any(
        w in lower_text for w in ("hr", "pay", "confirm", "offer", "slot")
    ):
        heuristic_score += 14
        warning_signs.append(
            "Relies on informal messaging apps (WhatsApp/Telegram) for official offer confirmation."
        )

    # 6. Recruiter email analysis
    email_domain = _extract_email_domain(recruiter_email)
    if email_domain:
        if email_domain in FREE_EMAIL_DOMAINS:
            heuristic_score += 18
            warning_signs.append(
                f"Recruiter uses a free webmail address ({email_domain}) instead of a verified corporate domain."
            )
    elif not recruiter_email and (registration_fee or fee_mentioned):
        heuristic_score += 8
        warning_signs.append("No official corporate recruiter email address was provided.")

    # 7. Missing company information
    if not company_name or len(company_name.strip()) < 2:
        heuristic_score += 8
        warning_signs.append("Company name is missing or incomplete, limiting independent verification.")

    # 8. URL analysis & email-domain mismatch
    urls_to_check: List[str] = []
    if application_url and application_url.strip():
        urls_to_check.append(application_url.strip())
    for found in extract_urls_from_text(text):
        if found not in urls_to_check:
            urls_to_check.append(found)

    url_risk_max = 0
    for u in urls_to_check[:3]:
        u_res = analyze_url(u, context_note=combined_text)
        if u_res["risk_score"] > url_risk_max:
            url_risk_max = u_res["risk_score"]
        if u_res["risk_score"] >= 40:
            warning_signs.append(f"Suspicious application link ({u_res['domain']}): {u_res['indicators'][0]}")
        if email_domain and email_domain not in FREE_EMAIL_DOMAINS and u_res["domain"]:
            if email_domain not in u_res["domain"] and u_res["domain"] not in email_domain:
                heuristic_score += 12
                warning_signs.append(
                    f"Recruiter email domain ({email_domain}) does not match application URL domain ({u_res['domain']})."
                )

    if url_risk_max >= 50:
        heuristic_score += 16

    # 9. ML Model Inference (if trained artifact is available)
    bundle = load_job_model()
    ml_probability: Optional[float] = None
    if bundle is not None:
        pipeline = bundle["pipeline"]
        classes = list(bundle["classes"])
        probs = pipeline.predict_proba([combined_text])[0]
        class_prob = {cls: float(p) for cls, p in zip(classes, probs)}
        scam_prob = class_prob.get("fake_job", 0.0) + class_prob.get("suspicious_internship", 0.0)
        ml_probability = round(scam_prob, 4)
        ml_score = int(round(scam_prob * 100))

        # Blend trained ML score and rule-based domain heuristics cleanly
        if heuristic_score >= 60:
            final_score = int(round(0.45 * ml_score + 0.55 * min(100, heuristic_score)))
        else:
            final_score = int(round(0.55 * ml_score + 0.45 * min(100, heuristic_score)))

        # Ensure explicit fee + urgency never gets diluted below High Risk
        if (registration_fee and registration_fee > 0) or (fee_mentioned and urgency_hits > 0):
            final_score = max(final_score, 74)

        model_used = f"AI Model ({bundle['model_name']}) + Heuristic Risk Engine"
    else:
        final_score = min(100, heuristic_score)
        model_used = "Rule-Based Baseline (ML model unavailable)"

    final_score = max(0, min(100, final_score))
    category = risk_category_from_score(final_score)

    if not warning_signs:
        warning_signs.append(
            "No overt job scam red flags detected in text or metadata; verify employer independently before sharing documents."
        )

    if final_score >= 80:
        explanation = (
            "Critical scam indicators detected: this offer combines high-risk patterns such as "
            "upfront fee demands, bypassed interviews, or unverified contact/link channels."
        )
        recommendations = [
            "Do NOT pay any registration, security, training, or ID card fee.",
            "Do NOT send Aadhaar, PAN, bank account credentials, or OTPs.",
            "Cross-check the role directly on the company's official careers page.",
            "Report the listing to your college placement cell and cybercrime.gov.in.",
        ]
    elif final_score >= 60:
        explanation = (
            "High risk indicators were flagged in this job or internship offer. Proceed only after "
            "independent verification with the employer's official HR department."
        )
        recommendations = [
            "Refuse any request for upfront deposits or paid onboarding kits.",
            "Request official communication from a verified corporate email domain.",
            "Confirm the interview process and recruiter identity via LinkedIn or official HR portals.",
        ]
    elif final_score >= 30:
        explanation = (
            "Some unverified or cautionary signals are present (such as missing corporate domain "
            "details or informal contact cues). Treat as unverified until confirmed."
        )
        recommendations = [
            "Verify the company website and recruiter domain before attending interviews.",
            "Avoid sharing sensitive government IDs until an official offer is verified.",
        ]
    else:
        explanation = (
            "The analyzed job description aligns with standard recruitment patterns and shows low "
            "scam indicators. Always verify employer identity independently."
        )
        recommendations = [
            "Confirm interview invitations arrive from the company's official domain.",
            "Never pay fees at any stage of hiring.",
        ]

    return {
        "risk_score": final_score,
        "risk_category": category,
        "model_used": model_used,
        "ml_probability": ml_probability,
        "detected_warning_signs": warning_signs,
        "explanation": explanation,
        "recommended_actions": recommendations,
        "disclaimer": (
            "This risk score is an AI-assisted estimate, not proof of fraud. An unverified or new "
            "organization should not be assumed fraudulent without corroborating evidence."
        ),
    }
