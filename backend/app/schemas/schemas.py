from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ==================================================
# Authentication & OTP Schemas
# ==================================================

class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    mobile_number: str = Field(..., min_length=10, max_length=24)
    college_name: str = Field(..., min_length=2, max_length=180)
    password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)
    accepted_terms: bool = Field(...)

    @field_validator("accepted_terms")
    @classmethod
    def must_accept_terms(cls, v: bool) -> bool:
        if not v:
            raise ValueError("You must accept the Terms and Conditions.")
        return v


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=255)  # Email or mobile
    password: str = Field(..., min_length=1, max_length=128)
    remember_me: bool = False
    require_email_otp: bool = False


class SendOTPRequest(BaseModel):
    target: str = Field(..., min_length=3, max_length=255)
    channel: Literal["email", "sms"] = "email"
    purpose: Literal["register_email", "register_sms", "login", "password_reset"] = "register_email"


class VerifyOTPRequest(BaseModel):
    target: str = Field(..., min_length=3, max_length=255)
    otp: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")
    purpose: Literal["register_email", "register_sms", "login", "password_reset"] = "register_email"
    remember_me: bool = False


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email: EmailStr
    otp: str = Field(..., min_length=6, max_length=6, pattern=r"^\d{6}$")
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)


class UserProfileResponse(BaseModel):
    id: int
    full_name: str
    email: str
    mobile_number: str
    college_name: str
    role: str
    is_active: bool
    is_email_verified: bool
    is_mobile_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    college_name: Optional[str] = Field(None, min_length=2, max_length=180)
    mobile_number: Optional[str] = Field(None, min_length=10, max_length=24)


class OTPDeliveryStatus(BaseModel):
    sent: bool
    configured: bool
    provider: str
    channel: str
    message: str
    expires_in_seconds: Optional[int] = None
    resend_cooldown_seconds: Optional[int] = None


class AuthResponse(BaseModel):
    access_token: Optional[str] = None
    token_type: str = "bearer"
    expires_in: Optional[int] = None
    requires_otp: bool = False
    otp_status: Optional[OTPDeliveryStatus] = None
    user: Optional[UserProfileResponse] = None
    message: str


# ==================================================
# Detection & Unified Risk Schemas
# ==================================================

RiskCategoryLiteral = Literal["Low Risk", "Medium Risk", "High Risk", "Critical Risk"]


class JobAnalyzeRequest(BaseModel):
    job_description: str = Field(..., min_length=15, max_length=15000)
    company_name: Optional[str] = Field(None, max_length=180)
    recruiter_email: Optional[str] = Field(None, max_length=255)
    recruiter_phone: Optional[str] = Field(None, max_length=40)
    application_url: Optional[str] = Field(None, max_length=1024)
    salary_stipend: Optional[str] = Field(None, max_length=120)
    registration_fee: Optional[float] = Field(None, ge=0, le=1000000)
    is_demo: bool = False


class JobAnalyzeResponse(BaseModel):
    report_id: int
    job_scan_id: int
    risk_score: int
    risk_category: RiskCategoryLiteral
    model_used: str
    ml_probability: Optional[float] = None
    detected_warning_signs: List[str]
    explanation: str
    recommended_actions: List[str]
    disclaimer: str
    is_demo: bool = False
    created_at: datetime


class UPIAnalyzeRequest(BaseModel):
    upi_id: Optional[str] = Field(None, max_length=160)
    message_text: Optional[str] = Field(None, max_length=10000)
    amount: Optional[float] = Field(None, ge=0, le=10000000)
    purpose: Optional[str] = Field(None, max_length=255)
    counterparty_name: Optional[str] = Field(None, max_length=180)
    qr_payload: Optional[str] = Field(None, max_length=2048)
    is_demo: bool = False


class UPIAnalyzeResponse(BaseModel):
    report_id: int
    upi_scan_id: int
    risk_score: int
    risk_category: RiskCategoryLiteral
    model_used: str
    ml_probability: Optional[float] = None
    suspicious_indicators: List[str]
    qr_destination_info: Optional[Dict[str, Any]] = None
    explanation: str
    recommended_actions: List[str]
    security_notice: str
    disclaimer: str
    is_demo: bool = False
    created_at: datetime


class URLAnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=1024)
    context_note: Optional[str] = Field(None, max_length=500)
    is_demo: bool = False


class URLAnalyzeResponse(BaseModel):
    report_id: int
    url_scan_id: int
    url: str
    domain: str
    uses_https: bool
    risk_score: int
    risk_category: RiskCategoryLiteral
    indicators: List[str]
    explanation: str
    recommended_actions: List[str]
    disclaimer: str
    is_demo: bool = False
    created_at: datetime


class QRAnalyzeResponse(BaseModel):
    report_id: int
    qr_scan_id: int
    decoded_payload: str
    payload_type: str
    destination_info: Dict[str, Any]
    risk_score: int
    risk_category: RiskCategoryLiteral
    indicators: List[str]
    explanation: str
    recommended_actions: List[str]
    security_notice: str
    disclaimer: str
    is_demo: bool = False
    created_at: datetime


class UploadOCRResponse(BaseModel):
    report_id: Optional[int] = None
    filename: str
    file_type: str
    ocr_engine: str
    extracted_text: str
    qr_decoded_payloads: List[str] = Field(default_factory=list)
    analysis_completed: bool
    unified_result: Optional["UnifiedRiskResponse"] = None


VerificationStatusLiteral = Literal[
    "VERIFIED", "SUSPICIOUS", "HIGH RISK", "INSUFFICIENT INFORMATION"
]


class UnifiedRiskRequest(BaseModel):
    job_input: Optional[JobAnalyzeRequest] = None
    upi_input: Optional[UPIAnalyzeRequest] = None
    url_input: Optional[URLAnalyzeRequest] = None
    company_input: Optional["CompanyVerifyRequest"] = None
    qr_payload: Optional[str] = Field(None, max_length=2048)
    raw_message_text: Optional[str] = Field(None, max_length=15000)
    is_demo: bool = False


class UnifiedRiskResponse(BaseModel):
    report_id: int
    scan_type: str
    module_scores: Dict[str, Optional[int]]
    combined_risk_score: int
    risk_category: RiskCategoryLiteral
    verification_status: VerificationStatusLiteral = "INSUFFICIENT INFORMATION"
    evidence_quality: str = "Moderate"
    model_confidence: Optional[float] = None
    overlap_amplification_applied: bool
    scoring_methodology_summary: str
    positive_indicators: List[str] = Field(default_factory=list)
    detected_indicators: List[str]
    missing_information: List[str] = Field(default_factory=list)
    verification_sources: List[Dict[str, str]] = Field(default_factory=list)
    independent_checks: Dict[str, Any] = Field(default_factory=dict)
    explanation: str
    recommended_actions: List[str]
    disclaimer: str
    is_demo: bool = False
    created_at: datetime


# ==================================================
# Company Search, Verification & Reference DB Schemas
# ==================================================

class CompanySearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=180)


class CompanyCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=180)
    official_website: str = Field(..., min_length=4, max_length=512)
    industry: str = Field("Technology / Other", min_length=2, max_length=120)
    country: str = Field("India", min_length=2, max_length=100)
    careers_page: Optional[str] = Field(None, max_length=512)


class CompanyVerifyRequest(BaseModel):
    company_name: str = Field(..., min_length=2, max_length=180)
    website_url: Optional[str] = Field(None, max_length=512)
    recruiter_email: Optional[str] = Field(None, max_length=255)
    recruiter_name: Optional[str] = Field(None, max_length=150)
    contact_number: Optional[str] = Field(None, max_length=40)
    job_role: Optional[str] = Field(None, max_length=150)
    job_posting_url: Optional[str] = Field(None, max_length=1024)
    company_location: Optional[str] = Field(None, max_length=180)
    legal_name: Optional[str] = Field(None, max_length=180)
    company_address: Optional[str] = Field(None, max_length=255)
    cin_or_mca_number: Optional[str] = Field(None, max_length=40)
    job_description: Optional[str] = Field(None, max_length=15000)
    registration_fee: Optional[float] = Field(None, ge=0, le=1000000)


class VerificationCheckItem(BaseModel):
    label: str
    status: Literal["verified", "unverified", "suspicious"]
    detail: str


class CompanyVerifyResponse(BaseModel):
    report_id: Optional[int] = None
    company_name: str
    found_in_reference_database: bool = False
    not_found_notice: Optional[str] = None
    company_classification: str = "Unverified"
    verification_status: VerificationStatusLiteral = "INSUFFICIENT INFORMATION"
    risk_score: int = 0
    evidence_quality: str = "Moderate"
    model_confidence: Optional[float] = None
    independent_checks: Dict[str, Any] = Field(default_factory=dict)
    positive_indicators: List[str] = Field(default_factory=list)
    suspicious_indicators: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    sources: List[Dict[str, str]] = Field(default_factory=list)
    recommended_actions: List[str] = Field(default_factory=list)
    verified_items: List[VerificationCheckItem]
    unverified_items: List[VerificationCheckItem]
    suspicious_items: List[VerificationCheckItem]
    website_reachable: Optional[bool] = None
    https_enabled: Optional[bool] = None
    email_domain_matches_website: Optional[bool] = None
    disclaimer: str


# ==================================================
# Offer Letter & Encrypted Document Schemas
# ==================================================

class StrictE2EEUploadRequest(BaseModel):
    original_filename: str = Field(..., min_length=1, max_length=255)
    content_type: str = Field("application/octet-stream", max_length=120)
    file_size: int = Field(..., ge=1, le=10 * 1024 * 1024)
    ciphertext_b64: str = Field(..., min_length=4)
    iv_nonce_b64: str = Field(..., min_length=4, max_length=128)
    client_e2ee_metadata: Dict[str, Any] = Field(default_factory=dict)


class OfferLetterAnalyzeRequest(BaseModel):
    document_id: Optional[int] = None
    extracted_text: Optional[str] = Field(None, max_length=25000)
    privacy_mode: Literal["secure_ai", "strict_e2ee"] = "secure_ai"
    company_name: Optional[str] = Field(None, max_length=180)
    recruiter_email: Optional[str] = Field(None, max_length=255)
    registration_fee: Optional[float] = Field(None, ge=0, le=1000000)
    local_e2ee_summary: Optional[Dict[str, Any]] = None


# ==================================================
# History, Dashboard, Feedback & Fraud Reports
# ==================================================

class ScanHistoryItem(BaseModel):
    id: int
    scan_type: str
    submitted_summary: str
    combined_risk_score: int
    risk_category: str
    verification_status: str = "INSUFFICIENT INFORMATION"
    evidence_quality: str = "Moderate"
    module_scores: Dict[str, Optional[int]]
    is_demo: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ScanHistoryDetail(ScanHistoryItem):
    model_confidence: Optional[float] = None
    positive_indicators: List[str] = Field(default_factory=list)
    detected_indicators: List[str]
    missing_information: List[str] = Field(default_factory=list)
    verification_sources: List[Dict[str, str]] = Field(default_factory=list)
    independent_checks: Dict[str, Any] = Field(default_factory=dict)
    document_id: Optional[int] = None
    explanation: str
    recommended_actions: List[str]
    raw_metadata: Dict[str, Any]


class DashboardStatsResponse(BaseModel):
    total_scans: int
    company_verification_scans: int = 0
    job_offer_scans: int = 0
    upi_scans: int = 0
    suspicious_results: int = 0
    high_risk_results: int = 0
    suspicious_job_offers: int
    payment_scam_warnings: int
    high_risk_urls: int
    recent_alerts_count: int
    average_risk_score: float
    is_empty_account: bool
    weekly_activity: List[Dict[str, Any]]
    job_fraud_series: List[Dict[str, Any]]
    upi_scam_series: List[Dict[str, Any]]
    risk_distribution: List[Dict[str, Any]]


class FraudReportCreateRequest(BaseModel):
    report_id: Optional[int] = None
    category: str = Field(..., min_length=2, max_length=64)
    title: str = Field(..., min_length=3, max_length=180)
    description: str = Field(..., min_length=10, max_length=4000)
    reported_entity: Optional[str] = Field(None, max_length=255)


class FeedbackCreateRequest(BaseModel):
    report_id: Optional[int] = None
    rating: Optional[int] = Field(None, ge=1, le=5)
    category: str = Field("general", max_length=64)
    message: str = Field(..., min_length=5, max_length=2000)


# ==================================================
# Admin Schemas
# ==================================================

class AdminUserActionRequest(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[Literal["student", "admin"]] = None


class AdminFraudStatusRequest(BaseModel):
    status: Literal["pending", "reviewed", "confirmed_pattern", "dismissed"]
    reviewer_notes: Optional[str] = Field(None, max_length=1000)
