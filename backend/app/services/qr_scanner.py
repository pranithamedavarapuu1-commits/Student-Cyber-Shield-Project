from typing import Any, Dict, List

import cv2
import numpy as np

from app.services.upi_detector import SECURITY_NOTICE, analyze_upi_payment, parse_upi_uri
from app.services.url_detector import analyze_url, risk_category_from_score


def decode_qr_from_bytes(image_bytes: bytes) -> List[str]:
    """Safely decode QR code payloads from image bytes using OpenCV without executing anything."""
    np_arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Unable to decode image file. Ensure it is a valid PNG or JPG image.")

    detector = cv2.QRCodeDetector()
    payloads: List[str] = []

    def _try_decode(mat: np.ndarray) -> None:
        ok, decoded_info, _, _ = detector.detectAndDecodeMulti(mat)
        if ok and decoded_info:
            for item in decoded_info:
                val = (item or "").strip()
                if val and val not in payloads:
                    payloads.append(val)
        if not payloads:
            single, _, _ = detector.detectAndDecode(mat)
            if single and single.strip() and single.strip() not in payloads:
                payloads.append(single.strip())

    # Pass 1: original color
    _try_decode(img)

    # Pass 2: upscaled grayscale (helps small/low-res screenshots)
    if not payloads:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        _try_decode(gray)
        if not payloads:
            h, w = gray.shape
            if max(h, w) < 900:
                scale = 2
                resized = cv2.resize(gray, (w * scale, h * scale), interpolation=cv2.INTER_CUBIC)
                _try_decode(resized)
            if not payloads:
                _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                _try_decode(thresh)

    return payloads


def analyze_qr_payload(payload: str) -> Dict[str, Any]:
    """Analyze a decoded QR payload (UPI URI, HTTP/HTTPS URL, or raw text) safely."""
    clean_payload = payload.strip()
    lower_payload = clean_payload.lower()

    if lower_payload.startswith("upi://"):
        parsed_upi = parse_upi_uri(clean_payload)
        upi_res = analyze_upi_payment(
            upi_id=parsed_upi.get("payee_vpa"),
            message_text=parsed_upi.get("transaction_note"),
            counterparty_name=parsed_upi.get("payee_name"),
            qr_payload=clean_payload,
        )
        # QR payment codes pose inherent outflow caution when untrusted
        score = max(upi_res["risk_score"], 28)
        indicators = list(upi_res["suspicious_indicators"])
        indicators.insert(
            0,
            f"QR decodes to a UPI payment request targeting '{parsed_upi.get('payee_vpa') or 'unknown VPA'}' — scanning sends money, never receives.",
        )
        return {
            "decoded_payload": clean_payload,
            "payload_type": "upi",
            "destination_info": parsed_upi,
            "risk_score": score,
            "risk_category": risk_category_from_score(score),
            "indicators": indicators,
            "explanation": upi_res["explanation"],
            "recommended_actions": upi_res["recommended_actions"],
            "security_notice": SECURITY_NOTICE,
            "disclaimer": (
                "Student Cyber Shield only inspects the QR payload offline and never initiates any payment."
            ),
        }

    if lower_payload.startswith(("http://", "https://", "www.")):
        url_res = analyze_url(clean_payload, context_note="qr_code_destination")
        return {
            "decoded_payload": clean_payload,
            "payload_type": "url",
            "destination_info": {
                "url": url_res["url"],
                "domain": url_res["domain"],
                "uses_https": url_res["uses_https"],
            },
            "risk_score": url_res["risk_score"],
            "risk_category": url_res["risk_category"],
            "indicators": url_res["indicators"],
            "explanation": url_res["explanation"],
            "recommended_actions": url_res["recommendations"],
            "security_notice": SECURITY_NOTICE,
            "disclaimer": url_res["disclaimer"],
        }

    # Plain text or unknown URI scheme
    upi_res = analyze_upi_payment(message_text=clean_payload)
    score = upi_res["risk_score"]
    return {
        "decoded_payload": clean_payload,
        "payload_type": "text",
        "destination_info": {"raw_length": len(clean_payload)},
        "risk_score": score,
        "risk_category": risk_category_from_score(score),
        "indicators": upi_res["suspicious_indicators"],
        "explanation": upi_res["explanation"],
        "recommended_actions": upi_res["recommended_actions"],
        "security_notice": SECURITY_NOTICE,
        "disclaimer": upi_res["disclaimer"],
    }
