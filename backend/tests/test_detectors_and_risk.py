from app.services.risk_engine import compute_unified_risk


def _auth_headers(client, email="detector@college.edu", mobile="+919811112222"):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Detector Tester",
            "email": email,
            "mobile_number": mobile,
            "college_name": "Delhi Technological University",
            "password": "StrongPassword!2026",
            "confirm_password": "StrongPassword!2026",
            "accepted_terms": True,
        },
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_job_detector_distinguishes_scam_from_legitimate(client):
    headers = _auth_headers(client, email="jobtest@college.edu", mobile="+919811112223")

    scam_res = client.post(
        "/api/job/analyze",
        headers=headers,
        json={
            "company_name": "TechGiant HR Desk",
            "recruiter_email": "hr.direct.selection@gmail.com",
            "application_url": "http://tcs-direct-offer.xyz/pay",
            "registration_fee": 1499,
            "job_description": (
                "CONGRATULATIONS! Direct selection without interview! Pay Rs 1499 refundable "
                "registration fee and laptop deposit within 2 hours on WhatsApp to confirm."
            ),
        },
    )
    assert scam_res.status_code == 200
    scam_data = scam_res.json()
    assert scam_data["risk_score"] >= 70
    assert scam_data["risk_category"] in {"High Risk", "Critical Risk"}
    assert "estimate" in scam_data["disclaimer"].lower()

    legit_res = client.post(
        "/api/job/analyze",
        headers=headers,
        json={
            "company_name": "BrightGrid Analytics",
            "recruiter_email": "careers@brightgrid.io",
            "application_url": "https://brightgrid.io/careers",
            "registration_fee": 0,
            "salary_stipend": "INR 20,000/month",
            "job_description": (
                "Software Engineering Intern. Apply on our official portal. Selection includes a "
                "coding round and two technical interviews with engineering leads. Zero fees at any stage."
            ),
        },
    )
    assert legit_res.status_code == 200
    assert legit_res.json()["risk_score"] < 35


def test_upi_detector_flags_pin_trap_and_never_trusts_syntax_alone(client):
    headers = _auth_headers(client, email="upitest@college.edu", mobile="+919811112224")

    trap_res = client.post(
        "/api/upi/analyze",
        headers=headers,
        json={
            "upi_id": "hr.refund99@okaxis",
            "amount": 2500,
            "purpose": "Stipend Refund",
            "message_text": "Scan QR and enter your 6-digit UPI PIN to receive Rs 15000 stipend refund.",
        },
    )
    assert trap_res.status_code == 200
    data = trap_res.json()
    assert data["risk_score"] >= 80
    assert data["risk_category"] == "Critical Risk"
    assert "never enter your upi pin" in data["security_notice"].lower()

    # Valid-looking UPI ID alone should explicitly state syntax does not prove legitimacy
    syntax_res = client.post(
        "/api/upi/analyze",
        headers=headers,
        json={"upi_id": "merchant.demo@oksbi"},
    )
    assert syntax_res.status_code == 200
    joined = " ".join(syntax_res.json()["suspicious_indicators"]).lower()
    assert "does not verify" in joined or "not prove" in joined


def test_unified_risk_engine_synergy_and_endpoint(client):
    # Direct unit test on documented non-naive overlap amplification
    res = compute_unified_risk(
        job_result={"risk_score": 85, "detected_warning_signs": ["Upfront fee"], "recommended_actions": ["Stop"]},
        upi_result={"risk_score": 95, "suspicious_indicators": ["PIN trap"], "recommended_actions": ["Block"]},
        url_result={"risk_score": 80, "indicators": ["Suspicious TLD"], "recommendations": ["Do not click"]},
    )
    assert res["combined_risk_score"] >= 90
    assert res["risk_category"] == "Critical Risk"
    assert res["overlap_amplification_applied"] is True

    headers = _auth_headers(client, email="unified@college.edu", mobile="+919811112225")
    api_res = client.post(
        "/api/risk/analyze",
        headers=headers,
        json={
            "job_input": {
                "job_description": "Direct selection without interview. Pay Rs 1499 registration fee today.",
                "registration_fee": 1499,
            },
            "upi_input": {
                "upi_id": "hr.verify@okaxis",
                "message_text": "Enter UPI PIN to receive stipend after fee.",
                "amount": 1499,
            },
            "url_input": {"url": "http://amazon-hr-verify.xyz/pay"},
        },
    )
    assert api_res.status_code == 200
    body = api_res.json()
    assert body["combined_risk_score"] >= 85
    assert body["risk_category"] == "Critical Risk"


def test_demo_mode_endpoints_work_publicly_with_demo_flag(client):
    samples = client.get("/api/demo/samples")
    assert samples.status_code == 200
    assert samples.json()["demo_mode"] is True
    assert len(samples.json()["samples"]) == 4

    run_demo = client.post("/api/demo/analyze", json={"sample_id": "fake_internship"})
    assert run_demo.status_code == 200
    assert run_demo.json()["is_demo"] is True
    assert run_demo.json()["unified_result"]["combined_risk_score"] >= 75
