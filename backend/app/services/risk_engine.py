from typing import Any, Dict, List, Optional

from app.services.url_detector import risk_category_from_score


def _canonical_indicator_key(text: str) -> str:
    """Canonicalize warning indicators so the same scam cue is never double-counted."""
    low = text.lower()
    if any(k in low for k in ("registration", "deposit", "training fee", "upfront fee", "caution")):
        return "upfront_fee"
    if any(k in low for k in ("upi pin", "otp", "cvv", "atm", "banking password", "receive money")):
        return "credential_or_pin_theft"
    if any(k in low for k in ("free webmail", "gmail.com", "yahoo.com", "outlook.com")):
        return "free_webmail_recruiter"
    if any(k in low for k in ("lookalike", "impersonat", "domain mismatch", "spelling")):
        return "domain_impersonation"
    if any(k in low for k in ("no interview", "direct selection", "urgency", "within")):
        return "urgency_no_interview"
    if any(k in low for k in ("https", "unencrypted http")):
        return "missing_https"
    if any(k in low for k in ("kyc", "anydesk", "teamviewer", "collect request")):
        return "kyc_or_collect_scam"
    return low[:64]


def compute_unified_risk(
    job_result: Optional[Dict[str, Any]] = None,
    upi_result: Optional[Dict[str, Any]] = None,
    url_result: Optional[Dict[str, Any]] = None,
    qr_result: Optional[Dict[str, Any]] = None,
    company_result: Optional[Dict[str, Any]] = None,
    offer_letter_result: Optional[Dict[str, Any]] = None,
    extra_indicators: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Unified AI Risk Classification Engine with cross-module indicator deduplication
    and Mandatory 4-Status Classification (VERIFIED / SUSPICIOUS / HIGH RISK / INSUFFICIENT INFORMATION).
    """
    module_scores: Dict[str, Optional[int]] = {
        "job": job_result["risk_score"] if job_result else None,
        "upi": upi_result["risk_score"] if upi_result else None,
        "url": url_result["risk_score"] if url_result else None,
        "qr": qr_result["risk_score"] if qr_result else None,
        "company": company_result["risk_score"] if company_result else None,
        "offer_letter": offer_letter_result["risk_score"] if offer_letter_result else None,
    }

    active_weights = {
        "job": 1.0,
        "upi": 1.15,
        "url": 0.95,
        "qr": 1.05,
        "company": 1.0,
        "offer_letter": 1.1,
    }

    active = [(k, v) for k, v in module_scores.items() if v is not None]
    if not active:
        return {
            "module_scores": module_scores,
            "combined_risk_score": 0,
            "risk_category": "Low Risk",
            "verification_status": "INSUFFICIENT INFORMATION",
            "evidence_quality": "Limited",
            "model_confidence": None,
            "overlap_amplification_applied": False,
            "scoring_methodology_summary": "No active detection modules were supplied.",
            "positive_indicators": [],
            "detected_indicators": extra_indicators or [],
            "missing_information": ["No job, company, URL, UPI, or document inputs supplied."],
            "verification_sources": [],
            "independent_checks": {},
            "explanation": "No inputs were provided for unified risk evaluation.",
            "recommended_actions": ["Submit a job offer, company, payment request, URL, or QR code."],
            "disclaimer": "Risk score is an automated estimate, not a guaranteed probability or 100% accuracy claim.",
        }

    # Deduplicate warning indicators semantically across modules (never double-count!)
    raw_indicators: List[str] = []
    for src, key in (
        (job_result, "detected_warning_signs"),
        (upi_result, "suspicious_indicators"),
        (url_result, "indicators"),
        (qr_result, "indicators"),
        (company_result, "suspicious_indicators"),
        (offer_letter_result, "suspicious_indicators"),
    ):
        if src:
            raw_indicators.extend(src.get(key, []))
    if extra_indicators:
        raw_indicators.extend(extra_indicators)

    seen_canonical: Dict[str, str] = {}
    deduped_indicators: List[str] = []
    for item in raw_indicators:
        if not item:
            continue
        ckey = _canonical_indicator_key(item)
        if ckey not in seen_canonical:
            seen_canonical[ckey] = item
            deduped_indicators.append(item)

    if len(active) == 1:
        combined_score = int(active[0][1])
        overlap_applied = False
    else:
        max_module, max_score = max(active, key=lambda item: item[1])
        others = [(k, v) for k, v in active if k != max_module]
        weight_sum = sum(active_weights[k] for k, _ in others)
        weighted_other_avg = sum(v * active_weights[k] for k, v in others) / weight_sum
        base_score = 0.55 * max_score + 0.45 * weighted_other_avg

        # Count distinct active modules flagging elevated risk, avoiding double-counting
        # identical single-concept cues when only 1 unique canonical risk key exists.
        unique_risk_concepts = len(seen_canonical)
        elevated_modules = [k for k, v in active if v >= 50]
        caution_modules = [k for k, v in active if v >= 30]
        high_modules = [k for k, v in active if v >= 75]

        synergy_boost = 0
        if unique_risk_concepts >= 2:
            if len(high_modules) >= 3:
                synergy_boost = 6
            elif len(elevated_modules) >= 3:
                synergy_boost = 5
            elif len(elevated_modules) == 2:
                synergy_boost = 4
            elif max_score >= 60 and len(caution_modules) >= 2:
                synergy_boost = 4

        overlap_applied = synergy_boost > 0
        floor_score = max_score + synergy_boost if max_score >= 60 else 0
        combined_score = int(round(min(100.0, max(base_score + synergy_boost, float(floor_score)))))

    category = risk_category_from_score(combined_score)

    # Positive, missing info, sources, and model confidence
    positive_indicators: List[str] = []
    missing_information: List[str] = []
    verification_sources: List[Dict[str, str]] = []
    independent_checks: Dict[str, Any] = {}

    if company_result:
        positive_indicators.extend(company_result.get("positive_indicators", []))
        missing_information.extend(company_result.get("missing_information", []))
        verification_sources.extend(company_result.get("sources", []))
        independent_checks = company_result.get("independent_checks", {})
    if url_result:
        positive_indicators.extend(url_result.get("positive_indicators", []))

    positive_indicators = list(dict.fromkeys(positive_indicators))
    missing_information = list(dict.fromkeys(missing_information))

    # Calibrated ML probability only when available
    model_confidence: Optional[float] = None
    for src in (job_result, upi_result):
        if src and src.get("ml_probability") is not None:
            model_confidence = max(model_confidence or 0.0, float(src["ml_probability"]))

    # Mandatory 4-Status Risk Classifier (never forced from score alone)
    if combined_score >= 60 or (company_result and company_result.get("verification_status") == "HIGH RISK"):
        verification_status = "HIGH RISK"
    elif combined_score >= 30 or (company_result and company_result.get("verification_status") == "SUSPICIOUS"):
        verification_status = "SUSPICIOUS"
    elif company_result and company_result.get("verification_status") == "VERIFIED" and combined_score < 30:
        verification_status = "VERIFIED"
    elif len(active) >= 2 and len(missing_information) <= 1 and combined_score < 25 and positive_indicators:
        verification_status = "VERIFIED"
    else:
        verification_status = "INSUFFICIENT INFORMATION"

    if len(missing_information) >= 3 and len(active) <= 1:
        evidence_quality = "Limited"
    elif deduped_indicators and positive_indicators:
        evidence_quality = "Conflicting"
    elif len(active) >= 2:
        evidence_quality = "Strong"
    else:
        evidence_quality = "Moderate"

    high_parts: List[str] = []
    if company_result and company_result.get("verification_status") in {"HIGH RISK", "SUSPICIOUS"}:
        high_parts.append("company or recruiter verification inconsistencies")
    if job_result and job_result["risk_score"] >= 50:
        high_parts.append("suspicious recruitment or upfront job fee patterns")
    if offer_letter_result and offer_letter_result["risk_score"] >= 50:
        high_parts.append("offer letter anomalies or payment demands")
    if upi_result and upi_result["risk_score"] >= 50:
        high_parts.append("high-risk UPI payment or PIN/collect request patterns")
    if url_result and url_result["risk_score"] >= 50:
        high_parts.append("unverified or lookalike phishing URL indicators")
    if qr_result and qr_result["risk_score"] >= 50:
        high_parts.append("a suspicious QR payment or redirect destination")

    if high_parts:
        joined = ", ".join(high_parts[:-1]) + (f", and {high_parts[-1]}" if len(high_parts) > 1 else high_parts[0])
        explanation = f"Status {verification_status} (Risk indicator {combined_score}/100): the submission combines {joined}."
    else:
        explanation = (
            f"Status {verification_status} (Risk indicator {combined_score}/100): evaluated modules found limited "
            "or no severe scam patterns; independent employer verification is still advised."
        )

    actions: List[str] = []
    for src in (upi_result, offer_letter_result, job_result, company_result, qr_result, url_result):
        if src:
            for act in src.get("recommended_actions", src.get("recommendations", [])):
                if act not in actions:
                    actions.append(act)

    return {
        "module_scores": module_scores,
        "combined_risk_score": combined_score,
        "risk_category": category,
        "verification_status": verification_status,
        "evidence_quality": evidence_quality,
        "model_confidence": model_confidence,
        "overlap_amplification_applied": overlap_applied,
        "scoring_methodology_summary": (
            "Severity-weighted fusion with cross-module indicator deduplication (no double-counting) "
            "and 4-status evidence classification."
        ),
        "positive_indicators": positive_indicators[:8],
        "detected_indicators": deduped_indicators[:12],
        "missing_information": missing_information[:8],
        "verification_sources": verification_sources[:8],
        "independent_checks": independent_checks,
        "explanation": explanation,
        "recommended_actions": actions[:8],
        "disclaimer": (
            "This unified risk score is an estimated risk indicator, not a guaranteed probability "
            "of fraud or a 100% accuracy claim."
        ),
    }
