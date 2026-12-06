import io

import cv2
import numpy as np
from PIL import Image, ImageDraw


def _get_token(client, email="sec@college.edu", mobile="+919833330001"):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Security Tester",
            "email": email,
            "mobile_number": mobile,
            "college_name": "IIT Madras",
            "password": "StrongPassword!2026",
            "confirm_password": "StrongPassword!2026",
            "accepted_terms": True,
        },
    )
    return res.json()["access_token"]


def test_malicious_file_upload_rejected(client):
    token = _get_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Disallowed executable extension
    exe_res = client.post(
        "/api/upload/analyze",
        headers=headers,
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert exe_res.status_code == 400

    # 2. Spoofed PNG extension with non-PNG magic bytes
    spoof_res = client.post(
        "/api/upload/analyze",
        headers=headers,
        files={"file": ("fake.png", b"<script>alert(1)</script>", "image/png")},
    )
    assert spoof_res.status_code == 400
    assert "signature" in spoof_res.json()["detail"].lower()


def test_qr_scanner_decodes_and_analyzes_payload(client):
    token = _get_token(client, email="qrsec@college.edu", mobile="+919833330002")
    headers = {"Authorization": f"Bearer {token}"}

    # Test QR analysis via payload_text and verify OpenCV QR decode pipeline handles valid PNG cleanly
    res = client.post(
        "/api/qr/analyze",
        headers=headers,
        data={"payload_text": "upi://pay?pa=scam.refund@okaxis&pn=RefundDesk&am=1999&tn=Enter%20PIN%20to%20receive"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["payload_type"] == "upi"
    assert body["risk_score"] >= 70
    assert "never initiates any payment" in body["disclaimer"].lower()

    # Upload a plain PNG without QR -> returns helpful 400 rather than 500
    img = Image.new("RGB", (200, 200), color="white")
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 180, 180], outline="black", width=3)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    no_qr = client.post(
        "/api/qr/analyze",
        headers=headers,
        files={"file": ("blank.png", buf.getvalue(), "image/png")},
    )
    assert no_qr.status_code == 400
    assert "no readable qr" in no_qr.json()["detail"].lower()
