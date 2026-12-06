from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import bearer_scheme, get_current_user, revoke_current_token
from app.core.audit import record_audit_log
from app.core.config import get_settings
from app.core.rate_limit import get_client_ip, rate_limit_dependency
from app.core.security import (
    create_jwt_token,
    hash_password,
    is_valid_mobile,
    normalize_mobile,
    sanitize_text,
    validate_password_strength,
    verify_password,
)
from app.database.session import get_db
from app.models.tables import User
from app.schemas.schemas import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    OTPDeliveryStatus,
    RegisterRequest,
    ResetPasswordRequest,
    SendOTPRequest,
    UserProfileResponse,
    UserProfileUpdateRequest,
    VerifyOTPRequest,
)
from app.services.otp_service import issue_and_send_otp, verify_otp_code

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_session(response: Response, user: User, remember_me: bool) -> tuple[str, int]:
    settings = get_settings()
    ttl_minutes = (
        settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60
        if remember_me
        else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    token = create_jwt_token(
        subject=str(user.id),
        role=user.role,
        token_type="access",
        expires_delta=timedelta(minutes=ttl_minutes),
    )
    response.set_cookie(
        key="scs_access_token",
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="none" if settings.COOKIE_SECURE else "lax",
        max_age=ttl_minutes * 60,
    )
    return token, ttl_minutes * 60


@router.get("/otp-config")
def get_otp_config():
    settings = get_settings()
    return {
        "email_otp_configured": settings.is_email_otp_configured,
        "email_provider": settings.EMAIL_PROVIDER.lower().strip() or "none",
        "sms_otp_configured": settings.is_sms_otp_configured,
        "sms_provider": settings.SMS_PROVIDER.lower().strip() or "none",
        "otp_expiry_seconds": settings.OTP_EXPIRY_SECONDS,
        "otp_max_attempts": settings.OTP_MAX_ATTEMPTS,
        "resend_cooldown_seconds": settings.OTP_RESEND_COOLDOWN_SECONDS,
    }


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit_dependency("register", limit=10, window_seconds=300))],
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    if payload.password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")

    pw_err = validate_password_strength(payload.password)
    if pw_err:
        raise HTTPException(status_code=400, detail=pw_err)

    if not is_valid_mobile(payload.mobile_number):
        raise HTTPException(status_code=400, detail="Invalid mobile number format.")

    normalized_email = payload.email.lower().strip()
    normalized_mobile = normalize_mobile(payload.mobile_number)

    existing = (
        db.query(User)
        .filter(or_(User.email == normalized_email, User.mobile_number == normalized_mobile))
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="An account with this email or mobile number already exists.",
        )

    user = User(
        full_name=sanitize_text(payload.full_name, 120),
        email=normalized_email,
        mobile_number=normalized_mobile,
        college_name=sanitize_text(payload.college_name, 180),
        password_hash=hash_password(payload.password),
        role="student",
        accepted_terms=True,
        is_email_verified=False,
        is_mobile_verified=False,
    )
    db.add(user)
    db.flush()

    record_audit_log(
        db,
        action="user_registered",
        user_id=user.id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
        details={"email": normalized_email},
    )
    db.commit()
    db.refresh(user)

    # Attempt Email OTP delivery if configured
    otp_status = issue_and_send_otp(
        db,
        target=normalized_email,
        channel="email",
        purpose="register_email",
        user=user,
    )

    if otp_status.configured and otp_status.sent:
        return AuthResponse(
            requires_otp=True,
            otp_status=otp_status,
            user=UserProfileResponse.model_validate(user),
            message="Account created. Please verify your email using the 6-digit OTP sent to your inbox.",
        )

    # If email OTP provider is not configured, clearly report it and still allow authenticated session
    token, expires_in = _issue_session(response, user, remember_me=False)
    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        requires_otp=False,
        otp_status=otp_status,
        user=UserProfileResponse.model_validate(user),
        message=(
            "Account created. Email OTP delivery is not configured on this server; "
            "configure SMTP or Resend credentials to enforce email OTP verification."
        ),
    )


@router.post(
    "/login",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit_dependency("login", limit=15, window_seconds=300))],
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ident = payload.identifier.strip()
    if "@" in ident:
        user = db.query(User).filter(User.email == ident.lower()).first()
    else:
        norm_mob = normalize_mobile(ident)
        user = db.query(User).filter(
            or_(User.mobile_number == norm_mob, User.mobile_number == ident)
        ).first()

    if user is None or not verify_password(payload.password, user.password_hash):
        record_audit_log(
            db,
            action="login_failed",
            ip_address=get_client_ip(request),
            user_agent=request.headers.get("User-Agent"),
            status_str="failure",
            details={"identifier_type": "email" if "@" in ident else "mobile"},
        )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid credentials.")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated. Contact administrator.")

    if payload.require_email_otp:
        otp_status = issue_and_send_otp(
            db,
            target=user.email,
            channel="email",
            purpose="login",
            user=user,
        )
        if not otp_status.configured:
            raise HTTPException(
                status_code=503,
                detail=otp_status.message,
            )
        if not otp_status.sent:
            raise HTTPException(status_code=429, detail=otp_status.message)

        return AuthResponse(
            requires_otp=True,
            otp_status=otp_status,
            message="Password verified. Enter the 6-digit login OTP sent to your email.",
        )

    token, expires_in = _issue_session(response, user, remember_me=payload.remember_me)
    record_audit_log(
        db,
        action="login_success",
        user_id=user.id,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    db.commit()

    return AuthResponse(
        access_token=token,
        expires_in=expires_in,
        requires_otp=False,
        user=UserProfileResponse.model_validate(user),
        message="Signed in successfully.",
    )


@router.post(
    "/send-otp",
    response_model=OTPDeliveryStatus,
    dependencies=[Depends(rate_limit_dependency("send_otp", limit=10, window_seconds=300))],
)
def send_otp(
    payload: SendOTPRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    target = payload.target.strip()
    if payload.channel == "email":
        target = target.lower()
        user = db.query(User).filter(User.email == target).first()
    else:
        target = normalize_mobile(target)
        user = db.query(User).filter(User.mobile_number == target).first()

    otp_status = issue_and_send_otp(
        db,
        target=target,
        channel=payload.channel,
        purpose=payload.purpose,
        user=user,
    )
    record_audit_log(
        db,
        action="otp_requested",
        user_id=user.id if user else None,
        ip_address=get_client_ip(request),
        status_str="success" if otp_status.sent else "not_sent",
        details={"channel": payload.channel, "purpose": payload.purpose, "configured": otp_status.configured},
    )
    db.commit()
    return otp_status


@router.post(
    "/verify-otp",
    response_model=AuthResponse,
    dependencies=[Depends(rate_limit_dependency("verify_otp", limit=20, window_seconds=300))],
)
def verify_otp(
    payload: VerifyOTPRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    target = payload.target.strip()
    if "@" in target:
        target = target.lower()
        user = db.query(User).filter(User.email == target).first()
    else:
        target = normalize_mobile(target)
        user = db.query(User).filter(User.mobile_number == target).first()

    ok, msg, _ = verify_otp_code(db, target=target, purpose=payload.purpose, otp_code=payload.otp)
    if not ok:
        record_audit_log(
            db,
            action="otp_verify_failed",
            user_id=user.id if user else None,
            ip_address=get_client_ip(request),
            status_str="failure",
            details={"purpose": payload.purpose},
        )
        db.commit()
        raise HTTPException(status_code=400, detail=msg)

    if user is not None:
        if payload.purpose == "register_email":
            user.is_email_verified = True
        elif payload.purpose == "register_sms":
            user.is_mobile_verified = True

    record_audit_log(
        db,
        action="otp_verified",
        user_id=user.id if user else None,
        ip_address=get_client_ip(request),
        details={"purpose": payload.purpose},
    )
    db.commit()

    if user is not None and payload.purpose in {"register_email", "login"}:
        token, expires_in = _issue_session(response, user, remember_me=payload.remember_me)
        return AuthResponse(
            access_token=token,
            expires_in=expires_in,
            requires_otp=False,
            user=UserProfileResponse.model_validate(user),
            message=msg,
        )

    return AuthResponse(
        requires_otp=False,
        user=UserProfileResponse.model_validate(user) if user else None,
        message=msg,
    )


@router.post(
    "/forgot-password",
    response_model=OTPDeliveryStatus,
    dependencies=[Depends(rate_limit_dependency("forgot_password", limit=8, window_seconds=300))],
)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    settings = get_settings()

    if not settings.is_email_otp_configured:
        return OTPDeliveryStatus(
            sent=False,
            configured=False,
            provider=settings.EMAIL_PROVIDER.lower().strip() or "none",
            channel="email",
            message=(
                "Email OTP delivery is not configured on this server. "
                "Configure SMTP or Resend credentials in backend/.env to send password reset codes."
            ),
        )

    if user is None:
        # Avoid account enumeration when provider is configured
        return OTPDeliveryStatus(
            sent=True,
            configured=True,
            provider=settings.EMAIL_PROVIDER.lower().strip(),
            channel="email",
            message="If an account matches that email, a 6-digit password reset code has been sent.",
            expires_in_seconds=settings.OTP_EXPIRY_SECONDS,
        )

    otp_status = issue_and_send_otp(
        db,
        target=email,
        channel="email",
        purpose="password_reset",
        user=user,
    )
    record_audit_log(
        db,
        action="password_reset_requested",
        user_id=user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return otp_status


@router.post(
    "/reset-password",
    dependencies=[Depends(rate_limit_dependency("reset_password", limit=10, window_seconds=300))],
)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    pw_err = validate_password_strength(payload.new_password)
    if pw_err:
        raise HTTPException(status_code=400, detail=pw_err)

    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(status_code=400, detail="Invalid email or verification code.")

    ok, msg, _ = verify_otp_code(db, target=email, purpose="password_reset", otp_code=payload.otp)
    if not ok:
        raise HTTPException(status_code=400, detail=msg)

    user.password_hash = hash_password(payload.new_password)
    record_audit_log(
        db,
        action="password_reset_completed",
        user_id=user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Password has been reset successfully. You can now log in."}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    revoke_current_token(request, credentials, db)
    response.delete_cookie("scs_access_token")
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserProfileResponse.model_validate(current_user)


@router.patch("/me", response_model=UserProfileResponse)
def update_me(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = sanitize_text(payload.full_name, 120)
    if payload.college_name is not None:
        current_user.college_name = sanitize_text(payload.college_name, 180)
    if payload.mobile_number is not None:
        if not is_valid_mobile(payload.mobile_number):
            raise HTTPException(status_code=400, detail="Invalid mobile number format.")
        norm = normalize_mobile(payload.mobile_number)
        conflict = db.query(User).filter(User.mobile_number == norm, User.id != current_user.id).first()
        if conflict is not None:
            raise HTTPException(status_code=409, detail="Mobile number is already in use.")
        if norm != current_user.mobile_number:
            current_user.mobile_number = norm
            current_user.is_mobile_verified = False
    db.commit()
    db.refresh(current_user)
    return UserProfileResponse.model_validate(current_user)
