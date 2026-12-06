from difflib import SequenceMatcher
import ipaddress
import re
import socket
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import httpx
from sqlalchemy.orm import Session

from app.core.security import is_valid_mobile
from app.models.tables import Company, CompanyDomain, CompanyVerificationSource
from app.services.company_seed import normalize_company_name
from app.services.job_detector import FREE_EMAIL_DOMAINS, analyze_job_offer
from app.services.url_detector import analyze_url

MCA_CIN_REGEX = re.compile(r"^[LU]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}$", re.IGNORECASE)


def _is_public_hostname(hostname: str) -> bool:
    if not hostname or hostname in {"localhost", "127.0.0.1", "::1"}:
        return False
    try:
        ip_obj = ipaddress.ip_address(hostname)
        return not (
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_reserved
            or ip_obj.is_multicast
        )
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(hostname, None, proto=socket.IPPROTO_TCP)
        for info in infos:
            ip_obj = ipaddress.ip_address(info[4][0])
            if (
                ip_obj.is_private
                or ip_obj.is_loopback
                or ip_obj.is_link_local
                or ip_obj.is_reserved
                or ip_obj.is_multicast
            ):
                return False
        return len(infos) > 0
    except Exception:
        return False


def _normalize_domain(url_or_domain: str) -> str:
    raw = url_or_domain.strip().lower()
    if "://" not in raw:
        raw = f"https://{raw}"
    parsed = urlparse(raw)
    host = (parsed.netloc or "").split(":")[0].lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def search_companies_in_db(db: Session, query: str) -> Dict[str, Any]:
    """Search 50-company reference DB & user-added companies with spelling variation detection."""
    clean_query = query.strip()
    norm_q = normalize_company_name(clean_query)
    all_companies = db.query(Company).all()

    exact_or_partial: List[Tuple[float, Company]] = []
    spelling_variations: List[Tuple[float, Company]] = []

    for c in all_companies:
        c_norm = c.normalized_name
        dom_match = norm_q and norm_q in c.official_domain.lower()
        if c_norm == norm_q or (norm_q and norm_q in c_norm) or (c_norm and c_norm in norm_q) or dom_match:
            score = 1.0 if c_norm == norm_q else 0.92
            exact_or_partial.append((score, c))
        else:
            ratio = SequenceMatcher(None, norm_q, c_norm).ratio()
            dom_base = c.official_domain.split(".")[0].lower()
            dom_ratio = SequenceMatcher(None, norm_q, dom_base).ratio()
            best = max(ratio, dom_ratio)
            if best >= 0.65:
                spelling_variations.append((round(best, 3), c))

    exact_or_partial.sort(key=lambda x: x[0], reverse=True)
    spelling_variations.sort(key=lambda x: x[0], reverse=True)

    found_in_reference = any(c.is_reference_company for _, c in exact_or_partial)
    not_found_notice = None
    if not exact_or_partial:
        not_found_notice = (
            "Company not found in our initial reference database. This does not mean the company "
            "is fraudulent. Additional verification is required."
        )

    def _serialize(score: float, comp: Company) -> Dict[str, Any]:
        return {
            "id": comp.id,
            "name": comp.name,
            "official_domain": comp.official_domain,
            "official_website": comp.official_website,
            "industry": comp.industry,
            "country": comp.country,
            "careers_page": comp.careers_page,
            "classification": comp.classification,
            "is_reference_company": comp.is_reference_company,
            "last_checked_at": comp.last_checked_at,
            "match_score": score,
            "domains": [d.domain for d in comp.domains],
            "sources": [
                {"source_name": s.source_name, "source_url": s.source_url, "source_type": s.source_type}
                for s in comp.verification_sources
            ],
        }

    return {
        "query": clean_query,
        "found_in_reference_database": found_in_reference,
        "not_found_notice": not_found_notice,
        "matches": [_serialize(s, c) for s, c in exact_or_partial[:10]],
        "possible_spelling_variations": [_serialize(s, c) for s, c in spelling_variations[:5]],
    }


def verify_company_comprehensive(
    db: Session,
    company_name: str,
    website_url: Optional[str] = None,
    recruiter_email: Optional[str] = None,
    recruiter_name: Optional[str] = None,
    contact_number: Optional[str] = None,
    job_role: Optional[str] = None,
    job_posting_url: Optional[str] = None,
    company_location: Optional[str] = None,
    legal_name: Optional[str] = None,
    company_address: Optional[str] = None,
    cin_or_mca_number: Optional[str] = None,
    job_description: Optional[str] = None,
    registration_fee: Optional[float] = None,
) -> Dict[str, Any]:
    """Perform 4 independent verification checks and classify with the Mandatory 4-Status Classifier.

    Statuses:
    - VERIFIED
    - SUSPICIOUS
    - HIGH RISK
    - INSUFFICIENT INFORMATION
    """
    clean_company = company_name.strip()
    search_res = search_companies_in_db(db, clean_company)

    matched_ref: Optional[Dict[str, Any]] = (
        search_res["matches"][0] if search_res["matches"] else None
    )
    spelling_variants = search_res["possible_spelling_variations"]

    positive_indicators: List[str] = []
    suspicious_indicators: List[str] = []
    missing_information: List[str] = []
    sources: List[Dict[str, str]] = []

    verified_items: List[Dict[str, str]] = []
    unverified_items: List[Dict[str, str]] = []
    suspicious_items: List[Dict[str, str]] = []

    website_reachable: Optional[bool] = None
    https_enabled: Optional[bool] = None
    email_domain_matches_website: Optional[bool] = None

    # ==========================================================
    # CHECK 1: Company Identity (Reference DB + Small/Unknown Workflow)
    # ==========================================================
    if matched_ref:
        company_status = "VERIFIED"
        company_classification = matched_ref["classification"]
        company_reason = (
            f"'{matched_ref['name']}' matches an entry in our reference database "
            f"(Official domain: {matched_ref['official_domain']}). Reference status confirms corporate "
            "identity only—never job offer legitimacy."
        )
        positive_indicators.append(
            f"Company '{matched_ref['name']}' matched reference domain '{matched_ref['official_domain']}'."
        )
        verified_items.append(
            {
                "label": "Reference Database Match",
                "status": "verified",
                "detail": company_reason,
            }
        )
        for src in matched_ref.get("sources", []):
            sources.append(src)
    else:
        company_status = "INSUFFICIENT INFORMATION"
        company_classification = "Unverified"
        not_found_msg = (
            "Company not found in our initial reference database. This does not mean the company "
            "is fraudulent. Additional verification is required."
        )
        unverified_items.append(
            {
                "label": "Reference Database Lookup",
                "status": "unverified",
                "detail": not_found_msg,
            }
        )
        missing_information.append(
            "Company is not in the initial 50-company reference database; independent corporate verification is required."
        )
        if spelling_variants:
            top_var = spelling_variants[0]
            company_status = "SUSPICIOUS"
            company_classification = "Suspicious"
            company_reason = (
                f"Company name '{clean_company}' closely resembles established company '{top_var['name']}' "
                f"({top_var['official_domain']}), which can indicate spelling-variation impersonation."
            )
            suspicious_indicators.append(company_reason)
            suspicious_items.append(
                {
                    "label": "Possible Spelling-Variation Impersonation",
                    "status": "suspicious",
                    "detail": company_reason,
                }
            )
        else:
            company_reason = not_found_msg

        if legal_name:
            positive_indicators.append(f"Legal entity name provided: {legal_name.strip()}.")
        else:
            missing_information.append("Registered legal company name not provided.")

        if company_address or company_location:
            positive_indicators.append(
                f"Company address/location provided: {(company_address or company_location or '').strip()}."
            )
        else:
            missing_information.append("Registered office address or location not provided.")

        if cin_or_mca_number and cin_or_mca_number.strip():
            cin = cin_or_mca_number.strip().upper()
            if MCA_CIN_REGEX.match(cin):
                company_classification = "Partially verified"
                positive_indicators.append(
                    f"Provided CIN '{cin}' matches official Indian MCA 21-character syntax."
                )
                sources.append(
                    {
                        "source_name": "Ministry of Corporate Affairs (MCA) Master Data Portal",
                        "source_url": "https://www.mca.gov.in/mcafoportal/viewCompanyMasterData.do",
                        "source_type": "mca_portal",
                    }
                )
            else:
                suspicious_indicators.append(
                    f"Provided CIN '{cin}' does not match standard 21-character Indian MCA CIN format."
                )
                suspicious_items.append(
                    {
                        "label": "MCA CIN Format",
                        "status": "suspicious",
                        "detail": f"CIN '{cin}' failed 21-character MCA format check.",
                    }
                )
        else:
            missing_information.append(
                "Indian MCA CIN / business registration ID not supplied for public registry cross-check."
            )
            sources.append(
                {
                    "source_name": "MCA Corporate Registry Lookup (Manual)",
                    "source_url": "https://www.mca.gov.in/mcafoportal/viewCompanyMasterData.do",
                    "source_type": "mca_portal",
                }
            )

    # ==========================================================
    # CHECK 2: Website & Domain Verification
    # ==========================================================
    official_domain_hint = matched_ref["official_domain"] if matched_ref else None
    target_url = (website_url or job_posting_url or "").strip()
    website_domain = ""
    url_score = 0

    if target_url:
        raw_url = target_url if "://" in target_url else f"https://{target_url}"
        url_rep = analyze_url(raw_url, official_domain_hint=official_domain_hint)
        url_score = url_rep["risk_score"]
        website_domain = url_rep["domain"]
        https_enabled = url_rep["uses_https"]

        if url_score >= 60:
            website_status = "HIGH RISK"
            website_reason = url_rep["explanation"]
            suspicious_indicators.extend(url_rep["indicators"][:2])
            suspicious_items.append(
                {"label": "Website & Domain Check", "status": "suspicious", "detail": website_reason}
            )
        elif url_score >= 30:
            website_status = "SUSPICIOUS"
            website_reason = url_rep["explanation"]
            suspicious_indicators.extend(url_rep["indicators"][:2])
            suspicious_items.append(
                {"label": "Website & Domain Check", "status": "suspicious", "detail": website_reason}
            )
        else:
            website_status = "VERIFIED" if matched_ref else "INSUFFICIENT INFORMATION"
            website_reason = (
                f"Website '{website_domain}' aligns with reference domain '{official_domain_hint}'."
                if matched_ref
                else f"Website '{website_domain}' uses HTTPS with no obvious phishing syntax; ownership remains unconfirmed in reference DB."
            )
            positive_indicators.extend(url_rep["positive_indicators"])
            verified_items.append(
                {"label": "URL Syntax & HTTPS", "status": "verified", "detail": website_reason}
            )

        # Safe live availability probe for public hosts
        if _is_public_hostname(website_domain):
            try:
                with httpx.Client(timeout=4.0, follow_redirects=True) as client:
                    resp = client.head(raw_url)
                    if resp.status_code >= 400:
                        resp = client.get(raw_url)
                    website_reachable = resp.status_code < 500
                    final_host = _normalize_domain(str(resp.url))
                    https_enabled = str(resp.url).lower().startswith("https://")
                    if website_reachable:
                        verified_items.append(
                            {
                                "label": "Live Website Reachability",
                                "status": "verified",
                                "detail": f"Responded HTTP {resp.status_code} (final host: {final_host}).",
                            }
                        )
                        if official_domain_hint and official_domain_hint not in final_host:
                            website_status = "HIGH RISK"
                            msg = f"URL redirected to '{final_host}' which does not match official domain '{official_domain_hint}'."
                            suspicious_indicators.append(msg)
                            suspicious_items.append(
                                {"label": "Redirect Domain Mismatch", "status": "suspicious", "detail": msg}
                            )
            except Exception:
                website_reachable = False
                unverified_items.append(
                    {
                        "label": "Live Website Reachability",
                        "status": "unverified",
                        "detail": "Website could not be reached within timeout.",
                    }
                )
        else:
            website_reachable = False
            unverified_items.append(
                {
                    "label": "DNS Resolution",
                    "status": "unverified",
                    "detail": "Hostname could not be resolved to a public IP.",
                }
            )
    else:
        website_status = "INSUFFICIENT INFORMATION"
        website_reason = "No company website or job posting URL was provided."
        missing_information.append("Company website URL or job posting URL not provided.")
        unverified_items.append(
            {"label": "Official Website", "status": "unverified", "detail": website_reason}
        )

    # ==========================================================
    # CHECK 3: Recruiter Identity Verification
    # ==========================================================
    recruiter_score = 0
    if recruiter_email and recruiter_email.strip():
        email_clean = recruiter_email.strip().lower()
        email_domain = email_clean.split("@")[-1] if "@" in email_clean else ""
        if email_domain in FREE_EMAIL_DOMAINS:
            recruiter_score += 65 if matched_ref else 40
            recruiter_status = "HIGH RISK" if matched_ref else "SUSPICIOUS"
            detail = (
                f"Recruiter email '{email_clean}' uses free webmail ({email_domain}) instead of "
                f"an official corporate domain{f' ({official_domain_hint})' if official_domain_hint else ''}."
            )
            recruiter_reason = detail
            suspicious_indicators.append(detail)
            suspicious_items.append(
                {"label": "Recruiter Email Domain", "status": "suspicious", "detail": detail}
            )
            email_domain_matches_website = False
        elif official_domain_hint:
            matches_ref = email_domain == official_domain_hint or email_domain.endswith(
                f".{official_domain_hint}"
            )
            email_domain_matches_website = matches_ref
            if matches_ref:
                recruiter_status = "VERIFIED"
                recruiter_reason = f"Recruiter email domain '{email_domain}' matches official domain '{official_domain_hint}'."
                positive_indicators.append(recruiter_reason)
                verified_items.append(
                    {"label": "Recruiter Corporate Domain", "status": "verified", "detail": recruiter_reason}
                )
            else:
                recruiter_score += 75
                recruiter_status = "HIGH RISK"
                recruiter_reason = (
                    f"Recruiter email domain '{email_domain}' impersonates or mismatches official "
                    f"company domain '{official_domain_hint}'."
                )
                suspicious_indicators.append(recruiter_reason)
                suspicious_items.append(
                    {"label": "Recruiter Domain Impersonation", "status": "suspicious", "detail": recruiter_reason}
                )
        elif website_domain:
            matches_site = email_domain == website_domain or email_domain.endswith(f".{website_domain}")
            email_domain_matches_website = matches_site
            if matches_site:
                recruiter_status = "VERIFIED" if matched_ref else "INSUFFICIENT INFORMATION"
                recruiter_reason = f"Recruiter email domain '{email_domain}' aligns with submitted website '{website_domain}'."
                positive_indicators.append(recruiter_reason)
                verified_items.append(
                    {"label": "Email-to-Website Alignment", "status": "verified", "detail": recruiter_reason}
                )
            else:
                recruiter_score += 50
                recruiter_status = "SUSPICIOUS"
                recruiter_reason = f"Recruiter email domain '{email_domain}' differs from submitted website '{website_domain}'."
                suspicious_indicators.append(recruiter_reason)
                suspicious_items.append(
                    {"label": "Email-to-Website Mismatch", "status": "suspicious", "detail": recruiter_reason}
                )
        else:
            recruiter_status = "INSUFFICIENT INFORMATION"
            recruiter_reason = f"Corporate-looking domain '{email_domain}', but no reference or website domain was provided to verify ownership."
            unverified_items.append(
                {"label": "Recruiter Email", "status": "unverified", "detail": recruiter_reason}
            )
    else:
        recruiter_status = "INSUFFICIENT INFORMATION"
        recruiter_reason = "No recruiter email address provided."
        missing_information.append("Recruiter email address not provided.")
        unverified_items.append(
            {"label": "Recruiter Email", "status": "unverified", "detail": recruiter_reason}
        )

    if contact_number and contact_number.strip():
        if not is_valid_mobile(contact_number):
            recruiter_score += 20
            suspicious_indicators.append("Contact phone number format appears invalid.")
            suspicious_items.append(
                {"label": "Contact Number", "status": "suspicious", "detail": "Invalid phone format."}
            )
        else:
            unverified_items.append(
                {
                    "label": "Contact Number Format",
                    "status": "unverified",
                    "detail": "Phone number has valid syntax, though carrier ownership is not verified.",
                }
            )

    if not recruiter_name:
        missing_information.append("Recruiter full name not provided.")

    # ==========================================================
    # CHECK 4: Actual Job Offer / Internship Letter Check
    # ==========================================================
    job_score = 0
    model_confidence: Optional[float] = None
    if job_description and len(job_description.strip()) >= 15:
        job_res = analyze_job_offer(
            job_description=job_description,
            company_name=clean_company,
            recruiter_email=recruiter_email,
            recruiter_phone=contact_number,
            application_url=job_posting_url or website_url,
            registration_fee=registration_fee,
        )
        job_score = job_res["risk_score"]
        model_confidence = job_res.get("ml_probability")
        if job_score >= 60:
            offer_status = "HIGH RISK"
            suspicious_indicators.extend(job_res["detected_warning_signs"][:3])
        elif job_score >= 30:
            offer_status = "SUSPICIOUS"
            suspicious_indicators.extend(job_res["detected_warning_signs"][:2])
        else:
            offer_status = "VERIFIED" if matched_ref and recruiter_status == "VERIFIED" else "INSUFFICIENT INFORMATION"
            positive_indicators.append("Job description shows no upfront fee or urgency red flags.")
        offer_reason = job_res["explanation"]
    elif registration_fee and registration_fee > 0:
        job_score = 85
        offer_status = "HIGH RISK"
        offer_reason = f"Explicit registration/onboarding fee (INR {registration_fee:,.0f}) requested."
        suspicious_indicators.append(offer_reason)
    else:
        offer_status = "INSUFFICIENT INFORMATION"
        offer_reason = "No job description or offer letter text provided to verify role legitimacy."
        missing_information.append("Job description or offer letter text not provided.")

    # ==========================================================
    # OVERALL MANDATORY 4-STATUS CLASSIFIER
    # (Driven by evidence quality + missing info + independent checks, NOT score alone)
    # ==========================================================
    statuses = [company_status, website_status, recruiter_status, offer_status]
    if "HIGH RISK" in statuses:
        overall_status = "HIGH RISK"
        if not matched_ref and (registration_fee and registration_fee > 0):
            company_classification = "Suspicious"
    elif "SUSPICIOUS" in statuses:
        overall_status = "SUSPICIOUS"
    elif matched_ref and recruiter_status == "VERIFIED" and website_status == "VERIFIED":
        overall_status = "VERIFIED"
    else:
        overall_status = "INSUFFICIENT INFORMATION"

    # Separate Numerical Risk Score (0-100 risk indicator, not probability)
    component_scores = [s for s in [url_score, recruiter_score, job_score] if s > 0]
    if component_scores:
        risk_score = int(min(100, round(max(component_scores) * 0.7 + (sum(component_scores) / len(component_scores)) * 0.3)))
    else:
        risk_score = 12 if matched_ref else 20

    # Evidence quality
    if matched_ref and website_url and recruiter_email and job_description:
        evidence_quality = "Strong"
    elif len(missing_information) >= 3:
        evidence_quality = "Limited"
    elif suspicious_indicators and positive_indicators:
        evidence_quality = "Conflicting"
    else:
        evidence_quality = "Moderate"

    # Deduplicate lists preserving order
    positive_indicators = list(dict.fromkeys(positive_indicators))
    suspicious_indicators = list(dict.fromkeys(suspicious_indicators))
    missing_information = list(dict.fromkeys(missing_information))

    if overall_status == "HIGH RISK":
        recommendations = [
            "Do NOT pay any registration fee, security deposit, or training charge.",
            "Do NOT share Aadhaar, PAN, OTPs, or banking details with this recruiter.",
            "Verify any claimed opening directly via the official corporate website.",
        ]
    elif overall_status == "SUSPICIOUS":
        recommendations = [
            "Treat this offer as unconfirmed until verified directly via official HR channels.",
            "Do not transfer money or click shortened/lookalike URLs.",
        ]
    elif overall_status == "VERIFIED":
        recommendations = [
            "Supporting signals align with the official domain; still confirm the interview invitation inside your official portal and never pay any fee.",
        ]
    else:
        recommendations = [
            "Insufficient reliable evidence is available. Request an official corporate email and verify company registration (e.g., MCA portal) before sharing personal data.",
            "Absence from our initial 50-company database does not prove a small or new company is fraudulent.",
        ]

    return {
        "company_name": clean_company,
        "found_in_reference_database": bool(matched_ref),
        "not_found_notice": search_res["not_found_notice"],
        "company_classification": company_classification,
        "verification_status": overall_status,
        "risk_score": risk_score,
        "evidence_quality": evidence_quality,
        "model_confidence": model_confidence,
        "independent_checks": {
            "company_identity": {"status": company_status, "classification": company_classification, "detail": company_reason},
            "website_and_domain": {"status": website_status, "detail": website_reason},
            "recruiter_identity": {"status": recruiter_status, "detail": recruiter_reason},
            "job_offer_or_letter": {"status": offer_status, "detail": offer_reason},
        },
        "positive_indicators": positive_indicators,
        "suspicious_indicators": suspicious_indicators,
        "missing_information": missing_information,
        "sources": sources,
        "recommended_actions": recommendations,
        "verified_items": verified_items,
        "unverified_items": unverified_items,
        "suspicious_items": suspicious_items,
        "website_reachable": website_reachable,
        "https_enabled": https_enabled,
        "email_domain_matches_website": email_domain_matches_website,
        "disclaimer": (
            "Verification status and risk score are evidence-based security indicators, not guaranteed "
            "probabilities or 100% accuracy claims. A verified company does not automatically make a job "
            "offer genuine, and an unknown company is never assumed fraudulent without evidence."
        ),
    }
