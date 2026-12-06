from app.core.security import hash_password
from app.models.tables import User


def _register_and_token(client, email, mobile):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Student User",
            "email": email,
            "mobile_number": mobile,
            "college_name": "NIT Trichy",
            "password": "StrongPassword!2026",
            "confirm_password": "StrongPassword!2026",
            "accepted_terms": True,
        },
    )
    return res.json()["access_token"]


def test_dashboard_empty_account_shows_zeros_and_isolates_history(client):
    token_a = _register_and_token(client, "usera@college.edu", "+919822220001")
    token_b = _register_and_token(client, "userb@college.edu", "+919822220002")

    # Empty account dashboard must report actual zeros, never invented metrics
    dash_a = client.get("/api/dashboard/stats", headers={"Authorization": f"Bearer {token_a}"})
    assert dash_a.status_code == 200
    assert dash_a.json()["total_scans"] == 0
    assert dash_a.json()["is_empty_account"] is True

    # User A performs a URL scan
    scan_res = client.post(
        "/api/url/analyze",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"url": "http://sbi-kyc-alert.xyz/login"},
    )
    assert scan_res.status_code == 200
    report_id = scan_res.json()["report_id"]

    # User A sees 1 scan and can download PDF
    hist_a = client.get("/api/history", headers={"Authorization": f"Bearer {token_a}"})
    assert len(hist_a.json()) == 1

    pdf_res = client.get(
        f"/api/history/{report_id}/pdf",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    # User B MUST NOT see or download or delete User A's report
    assert client.get(f"/api/history/{report_id}", headers={"Authorization": f"Bearer {token_b}"}).status_code == 404
    assert client.get(f"/api/history/{report_id}/pdf", headers={"Authorization": f"Bearer {token_b}"}).status_code == 404
    assert client.delete(f"/api/history/{report_id}", headers={"Authorization": f"Bearer {token_b}"}).status_code == 404


def test_company_verification_distinguishes_verified_unverified_suspicious(client):
    token = _register_and_token(client, "comp@college.edu", "+919822220003")
    res = client.post(
        "/api/company/verify",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "company_name": "NewStartup Labs",
            "website_url": "https://newstartuplabs.invalid",
            "recruiter_email": "hr.newstartup@gmail.com",
            "contact_number": "+919876543210",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert len(body["suspicious_items"]) >= 1
    assert len(body["unverified_items"]) >= 1
    assert "never assumed fraudulent" in body["disclaimer"].lower()


def test_admin_rbac_enforcement(client, db_session):
    student_token = _register_and_token(client, "norm@college.edu", "+919822220004")
    # Student cannot access admin routes
    assert client.get("/api/admin/stats", headers={"Authorization": f"Bearer {student_token}"}).status_code == 403
    assert client.get("/api/admin/users", headers={"Authorization": f"Bearer {student_token}"}).status_code == 403

    # Create admin directly in DB
    admin_user = User(
        full_name="Security Admin",
        email="admin@studentcybershield.local",
        mobile_number="+919822220009",
        college_name="HQ",
        password_hash=hash_password("AdminStrong!2026"),
        role="admin",
        is_active=True,
        is_email_verified=True,
        accepted_terms=True,
    )
    db_session.add(admin_user)
    db_session.commit()

    login_res = client.post(
        "/api/auth/login",
        json={"identifier": "admin@studentcybershield.local", "password": "AdminStrong!2026"},
    )
    admin_token = login_res.json()["access_token"]
    stats_res = client.get("/api/admin/stats", headers={"Authorization": f"Bearer {admin_token}"})
    assert stats_res.status_code == 200
    assert stats_res.json()["total_users"] >= 2
