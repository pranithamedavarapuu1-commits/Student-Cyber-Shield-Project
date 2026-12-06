import re
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse

from app.ml.model_loader import load_upi_model
from app.services.url_detector import analyze_url, extract_urls_from_text, risk_category_from_score

UPI_ID_REGEX = re.compile(r"^[a-zA-Z0-9.\-_]{2,64}@[a-zA-Z0-9]{2,32}$")

KNOWN_PSP_HANDLES = {
    "okaxis", "okhdfcbank", "okicici", "oksbi", "ybl", "ibl", "axl",
    "paytm", "upi", "apl", "waicici", "wahdfcbank", "payzapp", "fbl",
}

PIN_OR_OTP_PATTERNS = [
    r"(?:enter|share|send|type|confirm)\s*(?:your\s*)?(?:\d-digit\s*)?(?:upi\s*pin|mpin|atm\s*pin|pin)",
    r"\b(?:otp|cvv|netbanking\s*password|card\s*pin)\b",
    r"(?:enter|scan).{0,40}(?:pin|qr).{0,40}(?:receive|credit|claim|refund|cashback|stipend)",
    r"(?:receive|claim|credit)\s*(?:rs\.?|inr|₹)?\s*\d*.{0,30}(?:upi\s*pin|qr\s*code)",
]

KYC_IMPERSONATION_PATTERNS = [
    r"\bkyc\b.{0,30}(?:suspend|expire|block|update|freeze|pending)",
    r"(?:account|card|wallet|electricity)\s*(?:will\s*be\s*)?(?:blocked|suspended|disconnected|frozen)",
    r"\b(?:anydesk|teamviewer|quicksupport|rustdesk)\b",
    r"(?:income\s*tax|customs|rbi|npci)\s*(?:refund|notice|penalty|clearance)",
]

JOB_FEE_PAYMENT_PATTERNS = [
    r"(?:registration|internship|offer\s*letter|training|laptop|certificate|caution|security|seat|onboarding|verification)\s*(?:fee|charge|deposit|payment)",
    r"approve.{0,30}collect\s*request",
    r"prepaid\s*task",
]

SECURITY_NOTICE = (
    "Security Rule: Never enter your UPI PIN, ATM PIN, banking password, card CVV, or OTP "
    "into any third-party app or link. Remember: you NEVER need to enter a UPI PIN to receive money."
)


def parse_upi_uri(uri: str) -> Dict[str, Any]:
    parsed = urlparse(uri.strip())
    qs = parse_qs(parsed.query)
    return {
        "scheme": parsed.scheme.lower(),
        "payee_vpa": (qs.get("pa", [""])[0] or "").strip(),
        "payee_name": (qs.get("pn", [""])[0] or "").strip(),
        "amount": (qs.get("am", [""])[0] or "").strip(),
        "currency": (qs.get("cu", ["INR"])[0] or "INR").strip(),
        "transaction_note": (qs.get("tn", [""])[0] or "").strip(),
        "merchant_code": (qs.get("mc", [""])[0] or "").strip(),
        "transaction_ref": (qs.get("tr", [""])[0] or "").strip(),
        "mode": (qs.get("mode", [""])[0] or "").strip(),
    }


def analyze_upi_payment(
    upi_id: Optional[str] = None,
    message_text: Optional[str] = None,
    amount: Optional[float] = None,
    purpose: Optional[str] = None,
    counterparty_name: Optional[str] = None,
    qr_payload: Optional[str] = None,
) -> Dict[str, Any]:
    qr_destination_info: Optional[Dict[str, Any]] = None
    effective_upi_id = (upi_id or "").strip()
    effective_amount = amount
    effective_purpose = (purpose or "").strip()
    effective_counterparty = (counterparty_name or "").strip()

    if qr_payload and qr_payload.strip().lower().startswith("upi://"):
        qr_destination_info = parse_upi_uri(qr_payload)
        if not effective_upi_id and qr_destination_info.get("payee_vpa"):
            effective_upi_id = qr_destination_info["payee_vpa"]
        if effective_amount is None and qr_destination_info.get("amount"):
            try:
                effective_amount = float(qr_destination_info["amount"])
            except ValueError:
                pass
        if not effective_purpose and qr_destination_info.get("transaction_note"):
            effective_purpose = qr_destination_info["transaction_note"]
        if not effective_counterparty and qr_destination_info.get("payee_name"):
            effective_counterparty = qr_destination_info["payee_name"]

    combined_text = " ".join(
        p
        for p in [
            message_text or "",
            effective_purpose,
            effective_counterparty,
            effective_upi_id,
            qr_payload or "",
            f"amount INR {effective_amount}" if effective_amount is not None else "",
        ]
        if p
    ).strip()
    lower_text = combined_text.lower()

    indicators: List[str] = []
    heuristic_score = 0

    # 1. PIN / OTP / Receive-money trap
    if any(re.search(pat, lower_text) for pat in PIN_OR_OTP_PATTERNS):
        heuristic_score += 55
        indicators.append(
            "CRITICAL: Mentions entering a UPI PIN, OTP, or CVV to receive money, refunds, or verification."
        )

    # 2. Fake KYC / remote access app / impersonation
    if any(re.search(pat, lower_text) for pat in KYC_IMPERSONATION_PATTERNS):
        heuristic_score += 45
        indicators.append(
            "Exhibits fake KYC, account suspension, or remote-access (AnyDesk/TeamViewer) scam indicators."
        )

    # 3. Job/internship registration fee or collect request
    if any(re.search(pat, lower_text) for pat in JOB_FEE_PAYMENT_PATTERNS):
        heuristic_score += 40
        indicators.append(
            "Requests payment for job/internship registration, confirmation, deposit, or collect approval."
        )

    # 4. UPI ID syntax & handle check (never claim valid syntax = genuine!)
    if effective_upi_id:
        if not UPI_ID_REGEX.match(effective_upi_id):
            heuristic_score += 22
            indicators.append(
                f"UPI ID '{effective_upi_id}' does not match standard VPA format (name@handle)."
            )
        else:
            handle = effective_upi_id.split("@")[-1].lower()
            if handle not in KNOWN_PSP_HANDLES:
                heuristic_score += 12
                indicators.append(
                    f"UPI handle '@{handle}' is unrecognized or uncommon. Note: valid syntax alone never proves merchant legitimacy."
                )
            else:
                indicators.append(
                    f"UPI ID '{effective_upi_id}' has valid VPA syntax, which does NOT verify identity or legitimacy — confirm recipient independently."
                )

            # Impersonation keywords inside VPA
            vpa_user = effective_upi_id.split("@")[0].lower()
            if any(
                kw in vpa_user
                for kw in ("hr", "verify", "refund", "kyc", "job", "reward", "cashback", "amazon", "tcs", "infosys", "sbi")
            ):
                heuristic_score += 24
                indicators.append(
                    f"UPI VPA username '{vpa_user}' contains brand or verification keywords commonly abused by scammers."
                )

            # Check personal VPA claiming corporate counterparty
            if effective_counterparty and len(effective_counterparty) > 3:
                corp_tokens = [t for t in re.findall(r"[a-z]{3,}", effective_counterparty.lower()) if t not in ("pvt", "ltd", "inc", "solutions", "technologies")]
                if corp_tokens and not any(tok in vpa_user for tok in corp_tokens):
                    heuristic_score += 14
                    indicators.append(
                        f"UPI ID '{effective_upi_id}' does not clearly match claimed organization '{effective_counterparty}'."
                    )

    # 5. Embedded URLs in SMS/WhatsApp/QR
    urls = extract_urls_from_text(combined_text)
    for u in urls[:3]:
        u_res = analyze_url(u, context_note=combined_text)
        if u_res["risk_score"] >= 40:
            heuristic_score += 26
            indicators.append(
                f"Embedded suspicious payment/phishing link ({u_res['domain']}): {u_res['indicators'][0]}"
            )

    # 6. QR specific flags
    if qr_destination_info:
        if not qr_destination_info.get("merchant_code"):
            heuristic_score += 10
            indicators.append(
                "QR payment URI lacks a verified merchant category code (mc); may route to an individual account."
            )
        if qr_destination_info.get("amount"):
            indicators.append(
                f"QR code pre-fills a payment outflow of INR {qr_destination_info['amount']} (scanning pays out, never receives)."
            )

    # 7. ML model inference
    bundle = load_upi_model()
    ml_probability: Optional[float] = None
    if bundle is not None and combined_text:
        pipeline = bundle["pipeline"]
        classes = list(bundle["classes"])
        probs = pipeline.predict_proba([combined_text])[0]
        class_prob = {cls: float(p) for cls, p in zip(classes, probs)}
        scam_prob = class_prob.get("scam", 0.0)
        ml_probability = round(scam_prob, 4)
        ml_score = int(round(scam_prob * 100))

        if heuristic_score >= 55:
            final_score = int(round(0.35 * ml_score + 0.65 * min(100, heuristic_score)))
        elif not message_text and effective_upi_id:
            # Pure UPI ID check without narrative text relies mainly on structured heuristics
            final_score = min(100, heuristic_score)
        else:
            final_score = int(round(0.55 * ml_score + 0.45 * min(100, heuristic_score)))

        if any(re.search(pat, lower_text) for pat in PIN_OR_OTP_PATTERNS):
            final_score = max(final_score, 88)
        elif any(re.search(pat, lower_text) for pat in KYC_IMPERSONATION_PATTERNS):
            final_score = max(final_score, 78)

        model_used = f"AI Model ({bundle['model_name']}) + Payment Risk Heuristics"
    else:
        final_score = min(100, heuristic_score)
        model_used = "Rule-Based Baseline (ML model unavailable)"

    final_score = max(0, min(100, final_score))
    category = risk_category_from_score(final_score)

    if not indicators:
        indicators.append(
            "No overt UPI scam language detected, but payee legitimacy cannot be confirmed from syntax alone."
        )

    if final_score >= 80:
        explanation = (
            "Critical payment fraud signals detected. This request exhibits high-confidence scam patterns "
            "such as PIN/OTP solicitation, collect/QR refund traps, or impersonated KYC urgency."
        )
        recommendations = [
            "STOP immediately — do not approve any UPI collect request, scan the QR, or enter your UPI PIN.",
            "Remember: receiving money or refunds on UPI NEVER requires entering your UPI PIN.",
            "Block the sender and report the UPI ID/number on NPCI / cybercrime.gov.in (1930 helpline).",
        ]
    elif final_score >= 60:
        explanation = (
            "High payment fraud risk detected. The message or payment destination shares patterns commonly "
            "seen in fake internship fee demands, refund scams, or unverified merchant handles."
        )
        recommendations = [
            "Do not transfer registration fees, deposits, or verification amounts.",
            "Verify the payee directly through official company or bank support channels.",
        ]
    elif final_score >= 30:
        explanation = (
            "Moderate caution advised. Some details remain unverified or do not clearly align with "
            "the claimed organization."
        )
        recommendations = [
            "Confirm the payee name displayed inside your official UPI app before authorizing.",
            "Never share OTPs or install screen-sharing apps for payment support.",
        ]
    else:
        explanation = (
            "No strong payment fraud signatures were detected in the provided details. Always confirm "
            "the verified recipient name in your UPI app before paying."
        )
        recommendations = [
            "Verify the recipient name on the confirmation screen before entering your PIN.",
            "Never pay upfront fees for jobs, internships, or prize claims.",
        ]

    return {
        "risk_score": final_score,
        "risk_category": category,
        "model_used": model_used,
        "ml_probability": ml_probability,
        "suspicious_indicators": indicators,
        "qr_destination_info": qr_destination_info,
        "explanation": explanation,
        "recommended_actions": recommendations,
        "security_notice": SECURITY_NOTICE,
        "disclaimer": (
            "Risk score is an automated security estimate. Valid UPI ID formatting does not prove "
            "authenticity, and absence of flags does not guarantee safety."
        ),
    }
