from difflib import SequenceMatcher
import ipaddress
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings

SUSPICIOUS_TLDS = {
    ".xyz", ".top", ".club", ".tk", ".ml", ".ga", ".cf", ".gq",
    ".click", ".buzz", ".work", ".loan", ".info", ".icu", ".vip",
}

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "rb.gy", "cutt.ly", "goo.gl",
    "is.gd", "ow.ly", "shorturl.at", "tiny.cc",
}

PHISHING_KEYWORDS = [
    "kyc", "verify", "update-pan", "pan-link", "refund", "claim",
    "bonus", "cashback", "reward", "offer-letter", "registration-fee",
    "urgent", "wallet", "upi-pin", "netbanking", "secure-login", "yono",
    "salary-verify", "job-confirm", "careers-apply", "hiring-portal",
]

IMPERSONATED_BRANDS = {
    "tcs": "tcs.com",
    "infosys": "infosys.com",
    "wipro": "wipro.com",
    "hcltech": "hcltech.com",
    "techmahindra": "techmahindra.com",
    "ltimindtree": "ltimindtree.com",
    "accenture": "accenture.com",
    "ibm": "ibm.com",
    "microsoft": "microsoft.com",
    "google": "google.com",
    "amazon": "amazon.com",
    "apple": "apple.com",
    "adobe": "adobe.com",
    "oracle": "oracle.com",
    "sap": "sap.com",
    "cisco": "cisco.com",
    "intel": "intel.com",
    "nvidia": "nvidia.com",
    "qualcomm": "qualcomm.com",
    "deloitte": "deloitte.com",
    "pwc": "pwc.com",
    "kpmg": "kpmg.com",
    "capgemini": "capgemini.com",
    "cognizant": "cognizant.com",
    "zoho": "zoho.com",
    "freshworks": "freshworks.com",
    "flipkart": "flipkart.com",
    "walmart": "walmart.com",
    "icici": "icicibank.com",
    "hdfc": "hdfcbank.com",
    "sbi": "sbi.co.in",
    "paytm": "paytm.com",
    "phonepe": "phonepe.com",
    "gpay": "pay.google.com",
    "rbi": "rbi.org.in",
    "irctc": "irctc.co.in",
    "aicte": "aicte-india.org",
}

TRUSTED_EXACT_DOMAINS = set(IMPERSONATED_BRANDS.values()) | {
    "linkedin.com", "naukri.com", "internshala.com", "indeed.com",
    "unstop.com", "github.com", "amazon.jobs", "npci.org.in",
    "dell.com", "hp.com", "samsung.com", "sony.com", "siemens.com",
    "bosch.com", "honeywell.com", "ge.com", "ey.com", "genpact.com",
    "cgi.com", "dxc.com", "nttdata.com", "mphasis.com", "persistent.com",
    "ril.com", "tatamotors.com", "mahindra.com", "asianpaints.com",
    "hul.co.in",
}


def risk_category_from_score(score: int) -> str:
    if score >= 80:
        return "Critical Risk"
    if score >= 60:
        return "High Risk"
    if score >= 30:
        return "Medium Risk"
    return "Low Risk"


def extract_urls_from_text(text: str) -> List[str]:
    if not text:
        return []
    pattern = re.compile(r"(https?://[^\s<>'\"()]+|(?:www\.)[^\s<>'\"()]+)", re.IGNORECASE)
    found = pattern.findall(text)
    cleaned: List[str] = []
    for item in found:
        u = item.rstrip(".,;:!?")
        if u.lower().startswith("www."):
            u = f"https://{u}"
        if u not in cleaned:
            cleaned.append(u)
    return cleaned


def _normalize_host(netloc: str) -> str:
    host = (netloc or "").split("@")[-1].split(":")[0].lower().strip()
    if host.startswith("www."):
        host = host[4:]
    return host


def _has_unicode_homoglyph(domain: str) -> bool:
    if "xn--" in domain:
        return True
    return any(ord(ch) > 127 for ch in domain)


def _check_optional_safe_browsing(url: str) -> Optional[str]:
    settings = get_settings()
    if not settings.GOOGLE_SAFE_BROWSING_API_KEY:
        return None
    try:
        resp = httpx.post(
            f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={settings.GOOGLE_SAFE_BROWSING_API_KEY}",
            json={
                "client": {"clientId": "student-cyber-shield", "clientVersion": "1.0"},
                "threatInfo": {
                    "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
                    "platformTypes": ["ANY_PLATFORM"],
                    "threatEntryTypes": ["URL"],
                    "threatEntries": [{"url": url}],
                },
            },
            timeout=4.0,
        )
        if resp.status_code == 200 and resp.json().get("matches"):
            return "Flagged by Google Safe Browsing Threat Intelligence."
    except Exception:
        return None
    return None


def analyze_url(
    raw_url: str,
    context_note: Optional[str] = None,
    official_domain_hint: Optional[str] = None,
) -> Dict[str, Any]:
    url = raw_url.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = f"http://{url}"

    parsed = urlparse(url)
    scheme = (parsed.scheme or "http").lower()
    netloc = (parsed.netloc or "").lower()
    domain = _normalize_host(netloc)
    path_and_query = f"{parsed.path} {parsed.query}".lower()

    uses_https = scheme == "https"
    score = 0
    indicators: List[str] = []
    positive_indicators: List[str] = []

    if not domain or "." not in domain:
        score += 45
        indicators.append("Malformed or incomplete URL hostname.")

    if not uses_https:
        score += 20
        indicators.append("Link does not use HTTPS encryption (uses unencrypted HTTP).")
    else:
        positive_indicators.append(
            "URL uses HTTPS encryption (note: HTTPS alone never proves a website is legitimate)."
        )

    # Raw IP check
    try:
        ipaddress.ip_address(domain)
        score += 45
        indicators.append("URL points directly to an IP address instead of a registered domain.")
    except ValueError:
        pass

    # Unicode / Punycode homoglyph detection
    if _has_unicode_homoglyph(domain):
        score += 38
        indicators.append(
            "Domain contains punycode (xn--) or non-ASCII Unicode characters that can spoof legitimate domains."
        )

    # URL shortener
    if domain in URL_SHORTENERS or any(domain.endswith(f".{s}") for s in URL_SHORTENERS):
        score += 28
        indicators.append(f"Uses URL shortener ({domain}), concealing the final destination.")

    # Suspicious TLDs
    for tld in SUSPICIOUS_TLDS:
        if domain.endswith(tld):
            score += 26
            indicators.append(f"Uses high-risk or frequently abused TLD ({tld}).")
            break

    # Excessive subdomains or hyphens
    if domain.count(".") >= 3:
        score += 15
        indicators.append("Contains unusually deep subdomain nesting.")
    if domain.count("-") >= 2:
        score += 18
        indicators.append(
            "Domain contains multiple hyphens often used in lookalike career/verification URLs."
        )

    # Compare against official domain hint or established brand domains
    is_official = domain in TRUSTED_EXACT_DOMAINS or any(
        domain.endswith(f".{trusted}") for trusted in TRUSTED_EXACT_DOMAINS
    )

    if official_domain_hint:
        norm_hint = _normalize_host(official_domain_hint)
        if domain == norm_hint or domain.endswith(f".{norm_hint}"):
            positive_indicators.append(f"Domain matches official reference domain '{norm_hint}'.")
        else:
            score += 36
            indicators.append(
                f"Domain mismatch: '{domain}' cannot be treated as official domain '{norm_hint}'."
            )

    if not is_official:
        matched_brand = False
        for brand, official in IMPERSONATED_BRANDS.items():
            if brand in domain:
                score += 35
                indicators.append(
                    f"Lookalike / brand impersonation: '{domain}' references '{brand}' outside its official domain '{official}'."
                )
                matched_brand = True
                break
        if not matched_brand and domain:
            sld = domain.split(".")[0]
            for brand, official in IMPERSONATED_BRANDS.items():
                if len(brand) >= 5 and SequenceMatcher(None, sld, brand).ratio() >= 0.78:
                    score += 32
                    indicators.append(
                        f"Possible misspelled lookalike domain '{domain}' closely resembles '{official}'."
                    )
                    break
    else:
        positive_indicators.append(f"Domain '{domain}' belongs to an established reference domain.")

    # Phishing keywords
    matched_kw = [kw for kw in PHISHING_KEYWORDS if kw in domain or kw in path_and_query]
    if matched_kw:
        add = min(32, 10 + 7 * len(matched_kw))
        score += add
        indicators.append(
            f"Contains high-risk phishing or recruitment lure terms in URL: {', '.join(matched_kw[:4])}."
        )

    if any(host in domain for host in ("forms.gle", "docs.google.com")) and context_note:
        if any(w in context_note.lower() for w in ("fee", "payment", "upi", "aadhaar", "pan")):
            score += 22
            indicators.append("Generic form link combined with fee or sensitive identity document context.")

    if "@" in netloc:
        score += 30
        indicators.append("URL contains '@' userinfo syntax often used to spoof destinations.")

    # Optional external threat intel (only when API key configured; never invented)
    sb_hit = _check_optional_safe_browsing(url)
    if sb_hit:
        score += 45
        indicators.append(sb_hit)

    if not indicators:
        indicators.append(
            "No overt phishing syntax detected; domain legitimacy should still be verified independently."
        )

    final_score = max(0, min(100, score))
    category = risk_category_from_score(final_score)

    if final_score >= 60:
        explanation = (
            f"The URL '{domain or raw_url}' exhibits strong phishing, impersonation, or domain-mismatch "
            f"signals ({len(indicators)} indicators flagged)."
        )
        recommendations = [
            "Do not open this link, log in, or enter personal or banking details.",
            "Navigate independently to the official company website by typing its verified domain.",
            "Report phishing domains to your college placement cell or cybercrime.gov.in.",
        ]
    elif final_score >= 30:
        explanation = (
            f"The URL '{domain or raw_url}' shows cautionary signals such as missing HTTPS, "
            "shortened links, or unverified domain traits."
        )
        recommendations = [
            "Verify domain ownership via the company's official corporate site before proceeding.",
            "Do not share Aadhaar/PAN, passwords, or payment approvals on unverified domains.",
        ]
    else:
        explanation = (
            f"No strong phishing syntax patterns were found in '{domain or raw_url}'. Automated syntax "
            "checks cannot guarantee safety on their own."
        )
        recommendations = [
            "Confirm the URL matches the organization's official domain before sharing documents.",
            "Never pay recruitment fees even on clean-looking application portals.",
        ]

    return {
        "url": url,
        "domain": domain,
        "uses_https": uses_https,
        "risk_score": final_score,
        "risk_category": category,
        "positive_indicators": positive_indicators,
        "indicators": indicators,
        "explanation": explanation,
        "recommendations": recommendations,
        "disclaimer": (
            "Risk score is an automated security estimate based on structural and threat-pattern "
            "analysis, not a guarantee of safety or proof of fraud."
        ),
    }
