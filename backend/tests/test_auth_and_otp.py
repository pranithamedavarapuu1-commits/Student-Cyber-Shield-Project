from datetime import datetime, timedelta, timezone

from app.core.config import get_settings
from app.core.security import hash_otp_code, hash_password
from app.models.tables import OTPRecord, User


def _register_student(client, email="student1@college.edu", mobile="+919876543210"):
    return client.post(
        "/api/auth/register",
        json={
            "full_name": "Aarav Sharma",
            "email": email,
            "mobile_number": mobile,
            "college_name": "National Institute of Technology",
            "password": "StrongPassword!2026",
            "confirm_password": "StrongPassword!2026",
            "accepted_terms": True,
        },
    )


def test_register_login_and_logout_flow(client):
    res = _register_student(client)
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["email"] == "student1@college.edu"
    assert data["user"]["role"] == "student"
    # Email OTP is not configured by default -> must honestly report configured=False
    assert data["otp_status"]["configured"] is False
    assert data["otp_status"]["sent"] is False
    token = data["access_token"]
    assert token

    # /me works with bearer token
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["college_name"] == "National Institute of Technology"

    # Logout revokes token jti
    lo = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert lo.status_code == 200

    me_after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401

    # Login with email or mobile
    login_email = client.post(
        "/api/auth/login",
        json={"identifier": "student1@college.edu", "password": "StrongPassword!2026"},
    )
    assert login_email.status_code == 200
    assert login_email.json()["access_token"]

    login_mobile = client.post(
        "/api/auth/login",
        json={"identifier": "+919876543210", "password": "StrongPassword!2026"},
    )
    assert login_mobile.status_code == 200


def test_weak_password_and_duplicate_registration_rejected(client):
    weak = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": "weak@college.edu",
            "mobile_number": "+919876543211",
            "college_name": "Test College",
            "password": "password",
            "confirm_password": "password",
            "accepted_terms": True,
        },
    )
    assert weak.status_code == 400

    assert _register_student(client, email="dup@college.edu", mobile="+919876543212").status_code == 201
    dup = _register_student(client, email="dup@college.edu", mobile="+919876543213")
    assert dup.status_code == 409


def test_otp_hashing_attempts_limit_and_password_reset(client, db_session):
    _register_student(client, email="otpuser@college.edu", mobile="+919876543219")
    user = db_session.query(User).filter(User.email == "otpuser@college.edu").first()
    assert user is not None

    otp_plain = "482913"
    record = OTPRecord(
        user_id=user.id,
        channel="email",
        target="otpuser@college.edu",
        purpose="password_reset",
        otp_hash=hash_otp_code(otp_plain, "otpuser@college.edu", "password_reset"),
        attempts=0,
        max_attempts=5,
        is_used=False,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    )
    db_session.add(record)
    db_session.commit()

    # Wrong OTP increments attempts
    bad = client.post(
        "/api/auth/reset-password",
        json={
            "email": "otpuser@college.edu",
            "otp": "000000",
            "new_password": "NewStrongPassword!99",
            "confirm_password": "NewStrongPassword!99",
        },
    )
    assert bad.status_code == 400
    assert "4 attempts remaining" in bad.json()["detail"]

    # Correct OTP succeeds
    ok = client.post(
        "/api/auth/reset-password",
        json={
            "email": "otpuser@college.edu",
            "otp": otp_plain,
            "new_password": "NewStrongPassword!99",
            "confirm_password": "NewStrongPassword!99",
        },
    )
    assert ok.status_code == 200

    # New password works
    login_res = client.post(
        "/api/auth/login",
        json={"identifier": "otpuser@college.edu", "password": "NewStrongPassword!99"},
    )
    assert login_res.status_code == 200


def test_sms_otp_honest_unconfigured_status(client):
    res = client.post(
        "/api/auth/send-otp",
        json={"target": "+919876543210", "channel": "sms", "purpose": "register_sms"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["configured"] is False
    assert data["sent"] is False
    assert "not configured" in data["message"].lower()
