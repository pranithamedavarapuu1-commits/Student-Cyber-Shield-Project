import { Building2, UserCheck } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { CompanyVerifyResult } from "../types";
import { riskCategoryFromScore } from "../utils/riskHelpers";

export function CompanyVerifyPage({
  title = "Company & Recruiter Verification",
}: {
  title?: string;
}) {
  const [searchParams] = useSearchParams();
  const [form, setForm] = useState({
    company_name: searchParams.get("company") || "",
    website_url: "",
    recruiter_email: "",
    recruiter_name: "",
    contact_number: "",
    job_role: "",
    job_posting_url: "",
    company_location: "",
    legal_name: "",
    company_address: "",
    cin_or_mca_number: "",
    job_description: "",
    registration_fee: "",
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<CompanyVerifyResult | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post<CompanyVerifyResult>("/company/verify", {
        company_name: form.company_name,
        website_url: form.website_url || undefined,
        recruiter_email: form.recruiter_email || undefined,
        recruiter_name: form.recruiter_name || undefined,
        contact_number: form.contact_number || undefined,
        job_role: form.job_role || undefined,
        job_posting_url: form.job_posting_url || undefined,
        company_location: form.company_location || undefined,
        legal_name: form.legal_name || undefined,
        company_address: form.company_address || undefined,
        cin_or_mca_number: form.cin_or_mca_number || undefined,
        job_description: form.job_description || undefined,
        registration_fee: form.registration_fee ? Number(form.registration_fee) : undefined,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification check failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          {title.toLowerCase().includes("recruiter") ? (
            <UserCheck className="h-6 w-6 text-brand-blue" />
          ) : (
            <Building2 className="h-6 w-6 text-brand-blue" />
          )}
          {title}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Runs 4 independent verification checks (Company Identity, Website &amp; Domain, Recruiter
          Identity, and Job Offer) with the Mandatory 4-Status Classifier.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card-surface p-6 space-y-5">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Company Name *</label>
            <input
              type="text"
              required
              value={form.company_name}
              onChange={(e) => setForm({ ...form, company_name: e.target.value })}
              placeholder="e.g. TCS, Google, or Startup Name"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Company Website</label>
            <input
              type="text"
              value={form.website_url}
              onChange={(e) => setForm({ ...form, website_url: e.target.value })}
              placeholder="https://www.company.com"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Recruiter Email</label>
            <input
              type="email"
              value={form.recruiter_email}
              onChange={(e) => setForm({ ...form, recruiter_email: e.target.value })}
              placeholder="hr@company.com"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Recruiter Name</label>
            <input
              type="text"
              value={form.recruiter_name}
              onChange={(e) => setForm({ ...form, recruiter_name: e.target.value })}
              placeholder="e.g. Priya Nair"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Contact Number</label>
            <input
              type="text"
              value={form.contact_number}
              onChange={(e) => setForm({ ...form, contact_number: e.target.value })}
              placeholder="+919876543210"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Job Role</label>
            <input
              type="text"
              value={form.job_role}
              onChange={(e) => setForm({ ...form, job_role: e.target.value })}
              placeholder="e.g. Software Intern"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Job Posting URL</label>
            <input
              type="text"
              value={form.job_posting_url}
              onChange={(e) => setForm({ ...form, job_posting_url: e.target.value })}
              placeholder="https://careers.company.com/job/123"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Company Location</label>
            <input
              type="text"
              value={form.company_location}
              onChange={(e) => setForm({ ...form, company_location: e.target.value })}
              placeholder="Bengaluru, India"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Registration Fee Demanded (INR)
            </label>
            <input
              type="number"
              min="0"
              value={form.registration_fee}
              onChange={(e) => setForm({ ...form, registration_fee: e.target.value })}
              placeholder="0"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
        </div>

        <details className="rounded-xl border border-brand-border bg-brand-bg p-4">
          <summary className="cursor-pointer text-xs font-bold text-brand-navy">
            Small / Unknown Company Details (Legal Name, Registered Address, Indian MCA CIN)
          </summary>
          <div className="mt-3 grid gap-4 sm:grid-cols-3">
            <input
              type="text"
              value={form.legal_name}
              onChange={(e) => setForm({ ...form, legal_name: e.target.value })}
              placeholder="Registered Legal Name"
              className="rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={form.company_address}
              onChange={(e) => setForm({ ...form, company_address: e.target.value })}
              placeholder="Office Address"
              className="rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
            />
            <input
              type="text"
              value={form.cin_or_mca_number}
              onChange={(e) => setForm({ ...form, cin_or_mca_number: e.target.value })}
              placeholder="Indian MCA CIN (21 chars)"
              className="rounded-lg border border-brand-border bg-white px-3 py-2 text-sm font-mono"
            />
          </div>
        </details>

        <div>
          <label className="block text-xs font-semibold text-slate-700">
            Job Offer / Description Text (Optional, improves 4th independent check)
          </label>
          <textarea
            rows={3}
            value={form.job_description}
            onChange={(e) => setForm({ ...form, job_description: e.target.value })}
            placeholder="Paste job offer details if available..."
            className="mt-1 w-full rounded-lg border border-brand-border p-3 text-sm"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-blue px-6 py-3 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Running 4 Independent Checks..." : "Run Comprehensive Verification"}
        </button>
      </form>

      {result && (
        <div className="space-y-4">
          {result.not_found_notice && (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              {result.not_found_notice}
            </div>
          )}

          <RiskResultPanel
            reportId={result.report_id}
            title={`Verification Report: ${result.company_name} (${result.company_classification})`}
            score={result.risk_score}
            category={riskCategoryFromScore(result.risk_score)}
            verificationStatus={result.verification_status}
            evidenceQuality={result.evidence_quality}
            modelConfidence={result.model_confidence}
            independentChecks={result.independent_checks}
            positiveIndicators={result.positive_indicators}
            indicators={
              result.suspicious_indicators.length > 0
                ? result.suspicious_indicators
                : ["No overt suspicious indicators detected from supplied fields."]
            }
            missingInformation={result.missing_information}
            verificationSources={result.sources}
            explanation={result.independent_checks?.company_identity?.detail || ""}
            recommendations={result.recommended_actions}
            disclaimer={result.disclaimer}
          />
        </div>
      )}
    </div>
  );
}
