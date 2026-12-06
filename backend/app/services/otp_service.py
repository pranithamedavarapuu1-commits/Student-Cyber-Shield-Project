from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import smtplib
from typing import Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    generate_otp_code,
    hash_otp_code,
    verify_otp_hash,
)
from app.models.tables import OTPRecord, User
from app.schemas.schemas import OTPDeliveryStatus


def _send_via_smtp(to_email: str, otp: str, purpose: str) -> Tuple[bool, str]:
    settings = get_settings()
    msg = EmailMessage()
    msg["Subject"] = f"Student Cyber Shield - Verification Code ({purpose.replace('_', ' ').title()})"
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to_email
    msg.set_content(
        f"Your Student Cyber Shield verification code is: {otp}\n\n"
        f"This code expires in {settings.OTP_EXPIRY_SECONDS // 60} minutes.\n"
        "Never share this OTP with anyone. Student Cyber Shield staff will never ask for your code."
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True, "Verification code sent via SMTP email."
    except Exception as exc:
        return False, f"SMTP delivery failed: {type(exc).__name__}"


def _send_via_resend(to_email: str, otp: str, purpose: str) -> Tuple[bool, str]:
    settings = get_settings()
    try:
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "from": settings.EMAIL_FROM,
                "to": [to_email],
                "subject": f"Student Cyber Shield Verification Code ({purpose.replace('_', ' ').title()})",
                "text": (
                    f"Your Student Cyber Shield verification code is: {otp}. "
                    f"It expires in {settings.OTP_EXPIRY_SECONDS // 60} minutes."
                ),
            },
            timeout=15.0,
        )
        if 200 <= resp.status_code < 300:
            return True, "Verification code sent via Resend email."
        return False, f"Resend API returned status {resp.status_code}."
    except Exception as exc:
        return False, f"Resend delivery failed: {type(exc).__name__}"


def _send_via_twilio(to_mobile: str, otp: str) -> Tuple[bool, str]:
    settings = get_settings()
    url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
    try:
        resp = httpx.post(
            url,
            auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
            data={
                "From": settings.TWILIO_FROM_NUMBER,
                "To": to_mobile,
                "Body": (
                    f"Student Cyber Shield code: {otp}. "
                    f"Valid for {settings.OTP_EXPIRY_SECONDS // 60} min. Do not share."
                ),
            },
            timeout=15.0,
        )
        if 200 <= resp.status_code < 300:
            return True, "Verification code sent via Twilio SMS."
        return False, f"Twilio API returned status {resp.status_code}."
    except Exception as exc:
        return False, f"Twilio SMS delivery failed: {type(exc).__name__}"


def issue_and_send_otp(
    db: Session,
    target: str,
    channel: str,
    purpose: str,
    user: Optional[User] = None,
) -> OTPDeliveryStatus:
    """Create a hashed OTP record (with cooldown check) and send via configured provider.

    Never stores or logs plaintext OTPs and never claims an OTP was sent if
    provider credentials are missing.
    """
    settings = get_settings()
    normalized_target = target.lower().strip() if channel == "email" else target.strip()
    now = datetime.now(timezone.utc)

    # Check configured provider first so we do not pretend OTP delivery works without credentials
    if channel == "email":
        provider_name = settings.EMAIL_PROVIDER.lower().strip()
        if not settings.is_email_otp_configured:
            return OTPDeliveryStatus(
                sent=False,
                configured=False,
                provider=provider_name or "none",
                channel="email",
                message=(
                    "Email OTP delivery is not configured. Set EMAIL_PROVIDER "
                    "(smtp or resend) and provider credentials in backend/.env."
                ),
            )
    else:
        provider_name = settings.SMS_PROVIDER.lower().strip()
        if not settings.is_sms_otp_configured:
            return OTPDeliveryStatus(
                sent=False,
                configured=False,
                provider=provider_name or "none",
                channel="sms",
                message=(
                    "Mobile SMS OTP delivery is not configured. Set SMS_PROVIDER=twilio "
                    "and Twilio credentials in backend/.env."
                ),
            )

    # Check resend cooldown
    latest = (
        db.query(OTPRecord)
        .filter(
            OTPRecord.target == normalized_target,
            OTPRecord.purpose == purpose,
            OTPRecord.is_used.is_(False),
        )
        .order_by(OTPRecord.created_at.desc())
        .first()
    )
    if latest is not None:
        last_sent = latest.last_sent_at
        if last_sent.tzinfo is None:
            last_sent = last_sent.replace(tzinfo=timezone.utc)
        elapsed = (now - last_sent).total_seconds()
        if elapsed < settings.OTP_RESEND_COOLDOWN_SECONDS:
            wait_sec = int(settings.OTP_RESEND_COOLDOWN_SECONDS - elapsed)
            return OTPDeliveryStatus(
                sent=False,
                configured=True,
                provider=provider_name,
                channel=channel,
                message=f"Please wait {wait_sec} seconds before requesting a new OTP.",
                resend_cooldown_seconds=wait_sec,
            )

    # Invalidate prior active OTPs for same target & purpose
    db.query(OTPRecord).filter(
        OTPRecord.target == normalized_target,
        OTPRecord.purpose == purpose,
        OTPRecord.is_used.is_(False),
    ).update({"is_used": True})

    otp_code = generate_otp_code()
    otp_hash = hash_otp_code(otp_code, normalized_target, purpose)

    record = OTPRecord(
        user_id=user.id if user else None,
        channel=channel,
        target=normalized_target,
        purpose=purpose,
        otp_hash=otp_hash,
        attempts=0,
        max_attempts=settings.OTP_MAX_ATTEMPTS,
        is_used=False,
        expires_at=now + timedelta(seconds=settings.OTP_EXPIRY_SECONDS),
        last_sent_at=now,
    )
    db.add(record)
    db.flush()

    if channel == "email":
        if provider_name == "smtp":
            ok, msg = _send_via_smtp(normalized_target, otp_code, purpose)
        else:
            ok, msg = _send_via_resend(normalized_target, otp_code, purpose)
    else:
        ok, msg = _send_via_twilio(normalized_target, otp_code)

    if not ok:
        record.is_used = True
        db.commit()
        return OTPDeliveryStatus(
            sent=False,
            configured=True,
            provider=provider_name,
            channel=channel,
            message=msg,
        )

    db.commit()
    return OTPDeliveryStatus(
        sent=True,
        configured=True,
        provider=provider_name,
        channel=channel,
        message=msg,
        expires_in_seconds=settings.OTP_EXPIRY_SECONDS,
        resend_cooldown_seconds=settings.OTP_RESEND_COOLDOWN_SECONDS,
    )


def verify_otp_code(
    db: Session,
    target: str,
    purpose: str,
    otp_code: str,
) -> Tuple[bool, str, Optional[OTPRecord]]:
    """Validate an OTP against stored hash, expiry, and max attempt limits."""
    normalized_target = target.lower().strip() if "@" in target else target.strip()
    now = datetime.now(timezone.utc)

    record = (
        db.query(OTPRecord)
        .filter(
            OTPRecord.target == normalized_target,
            OTPRecord.purpose == purpose,
            OTPRecord.is_used.is_(False),
        )
        .order_by(OTPRecord.created_at.desc())
        .first()
    )

    if record is None:
        return False, "No active verification code found. Please request a new OTP.", None

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if now > expires_at:
        record.is_used = True
        db.commit()
        return False, "Verification code has expired. Please request a new OTP.", None

    if record.attempts >= record.max_attempts:
        record.is_used = True
        db.commit()
        return False, "Maximum verification attempts exceeded. Request a new OTP.", None

    if not verify_otp_hash(otp_code, normalized_target, purpose, record.otp_hash):
        record.attempts += 1
        remaining = max(0, record.max_attempts - record.attempts)
        if remaining == 0:
            record.is_used = True
        db.commit()
        return False, f"Invalid verification code. {remaining} attempts remaining.", None

    record.is_used = True
    db.commit()
    return True, "Verification code verified successfully.", record
