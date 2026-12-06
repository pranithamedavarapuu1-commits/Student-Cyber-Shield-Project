export type RiskCategory = "Low Risk" | "Medium Risk" | "High Risk" | "Critical Risk";
export type VerificationStatus =
  | "VERIFIED"
  | "SUSPICIOUS"
  | "HIGH RISK"
  | "INSUFFICIENT INFORMATION";
export type PrivacyMode = "secure_ai" | "strict_e2ee";

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  mobile_number: string;
  college_name: string;
  role: "student" | "admin";
  is_active: boolean;
  is_email_verified: boolean;
  is_mobile_verified: boolean;
  created_at: string;
}

export interface OTPDeliveryStatus {
  sent: boolean;
  configured: boolean;
  provider: string;
  channel: string;
  message: string;
  expires_in_seconds?: number;
  resend_cooldown_seconds?: number;
}

export interface AuthResponse {
  access_token?: string;
  token_type: string;
  expires_in?: number;
  requires_otp: boolean;
  otp_status?: OTPDeliveryStatus;
  user?: UserProfile;
  message: string;
}

export interface OTPConfig {
  email_otp_configured: boolean;
  email_provider: string;
  sms_otp_configured: boolean;
  sms_provider: string;
  otp_expiry_seconds: number;
  otp_max_attempts: number;
  resend_cooldown_seconds: number;
}

export interface JobAnalyzeResult {
  report_id: number;
  job_scan_id: number;
  risk_score: number;
  risk_category: RiskCategory;
  model_used: string;
  ml_probability?: number;
  detected_warning_signs: string[];
  explanation: string;
  recommended_actions: string[];
  disclaimer: string;
  is_demo: boolean;
  created_at: string;
}

export interface UPIAnalyzeResult {
  report_id: number;
  upi_scan_id: number;
  risk_score: number;
  risk_category: RiskCategory;
  model_used: string;
  ml_probability?: number;
  suspicious_indicators: string[];
  qr_destination_info?: Record<string, string>;
  explanation: string;
  recommended_actions: string[];
  security_notice: string;
  disclaimer: string;
  is_demo: boolean;
  created_at: string;
}

export interface URLAnalyzeResult {
  report_id: number;
  url_scan_id: number;
  url: string;
  domain: string;
  uses_https: boolean;
  risk_score: number;
  risk_category: RiskCategory;
  indicators: string[];
  explanation: string;
  recommended_actions: string[];
  disclaimer: string;
  is_demo: boolean;
  created_at: string;
}

export interface QRAnalyzeResult {
  report_id: number;
  qr_scan_id: number;
  decoded_payload: string;
  payload_type: string;
  destination_info: Record<string, unknown>;
  risk_score: number;
  risk_category: RiskCategory;
  indicators: string[];
  explanation: string;
  recommended_actions: string[];
  security_notice: string;
  disclaimer: string;
  is_demo: boolean;
  created_at: string;
}

export interface UnifiedRiskResult {
  report_id: number;
  scan_type: string;
  module_scores: Record<string, number | null>;
  combined_risk_score: number;
  risk_category: RiskCategory;
  verification_status?: VerificationStatus;
  evidence_quality?: string;
  model_confidence?: number | null;
  overlap_amplification_applied: boolean;
  scoring_methodology_summary: string;
  positive_indicators?: string[];
  detected_indicators: string[];
  missing_information?: string[];
  verification_sources?: Array<{ source_name: string; source_url: string; source_type?: string }>;
  independent_checks?: Record<string, { status: VerificationStatus; detail: string; classification?: string }>;
  explanation: string;
  recommended_actions: string[];
  disclaimer: string;
  is_demo: boolean;
  created_at: string;
}

export interface UploadOCRResult {
  report_id?: number;
  filename: string;
  file_type: string;
  ocr_engine: string;
  extracted_text: string;
  qr_decoded_payloads: string[];
  analysis_completed: boolean;
  unified_result?: UnifiedRiskResult;
}

export interface VerificationCheckItem {
  label: string;
  status: "verified" | "unverified" | "suspicious";
  detail: string;
}

export interface CompanyRecord {
  id: number;
  name: string;
  official_domain: string;
  official_website: string;
  industry: string;
  country: string;
  careers_page?: string | null;
  classification: string;
  is_reference_company: boolean;
  last_checked_at: string;
  match_score?: number;
  domains?: string[];
  sources?: Array<{ source_name: string; source_url: string; source_type: string }>;
}

export interface CompanySearchResult {
  query: string;
  found_in_reference_database: boolean;
  not_found_notice?: string | null;
  matches: CompanyRecord[];
  possible_spelling_variations: CompanyRecord[];
}

export interface CompanyVerifyResult {
  report_id?: number;
  company_name: string;
  found_in_reference_database: boolean;
  not_found_notice?: string | null;
  company_classification: string;
  verification_status: VerificationStatus;
  risk_score: number;
  evidence_quality: string;
  model_confidence?: number | null;
  independent_checks: Record<string, { status: VerificationStatus; detail: string; classification?: string }>;
  positive_indicators: string[];
  suspicious_indicators: string[];
  missing_information: string[];
  sources: Array<{ source_name: string; source_url: string; source_type?: string }>;
  recommended_actions: string[];
  verified_items: VerificationCheckItem[];
  unverified_items: VerificationCheckItem[];
  suspicious_items: VerificationCheckItem[];
  website_reachable?: boolean;
  https_enabled?: boolean;
  email_domain_matches_website?: boolean;
  disclaimer: string;
}

export interface ScanHistoryItem {
  id: number;
  scan_type: string;
  submitted_summary: string;
  combined_risk_score: number;
  risk_category: RiskCategory;
  verification_status?: VerificationStatus;
  evidence_quality?: string;
  module_scores: Record<string, number | null>;
  is_demo: boolean;
  created_at: string;
}

export interface ScanHistoryDetail extends ScanHistoryItem {
  model_confidence?: number | null;
  positive_indicators?: string[];
  detected_indicators: string[];
  missing_information?: string[];
  verification_sources?: Array<{ source_name: string; source_url: string; source_type?: string }>;
  independent_checks?: Record<string, { status: VerificationStatus; detail: string; classification?: string }>;
  document_id?: number | null;
  explanation: string;
  recommended_actions: ListOrArray<string>;
  raw_metadata: Record<string, unknown>;
}

type ListOrArray<T> = T[];

export interface DashboardStats {
  total_scans: number;
  company_verification_scans?: number;
  job_offer_scans?: number;
  upi_scans?: number;
  suspicious_results?: number;
  high_risk_results?: number;
  suspicious_job_offers: number;
  payment_scam_warnings: number;
  high_risk_urls: number;
  recent_alerts_count: number;
  average_risk_score: number;
  is_empty_account: boolean;
  weekly_activity: Array<{ date: string; scans: number }>;
  job_fraud_series: Array<{ date: string; flagged: number; low_risk: number }>;
  upi_scam_series: Array<{ date: string; flagged: number; low_risk: number }>;
  risk_distribution: Array<{ name: string; value: number; color: string }>;
}

export interface VaultDocument {
  id: number;
  original_filename: string;
  content_type: string;
  file_size: number;
  privacy_mode: PrivacyMode;
  encryption_algo: string;
  server_can_decrypt: boolean;
  created_at: string;
}

export interface DemoSample {
  id: "fake_internship" | "upi_scam" | "suspicious_qr" | "phishing_url";
  title: string;
  badge: string;
  [key: string]: unknown;
}
