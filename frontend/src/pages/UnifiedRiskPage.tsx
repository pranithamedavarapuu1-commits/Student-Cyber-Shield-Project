import { ShieldAlert } from "lucide-react";
import { useState } from "react";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { UnifiedRiskResult } from "../types";

export function UnifiedRiskPage() {
  const [jobText, setJobText] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [recruiterEmail, setRecruiterEmail] = useState("");
  const [registrationFee, setRegistrationFee] = useState("");
  const [upiId, setUpiId] = useState("");
  const [paymentMessage, setPaymentMessage] = useState("");
  const [url, setUrl] = useState("");
  const [qrPayload, setQrPayload] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<UnifiedRiskResult | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const payload: Record<string, unknown> = {};
      if (jobText.trim().length >= 15) {
        payload.job_input = {
          job_description: jobText.trim(),
          company_name: companyName || undefined,
          recruiter_email: recruiterEmail || undefined,
          registration_fee: registrationFee ? Number(registrationFee) : undefined,
        };
      }
      if (upiId.trim() || paymentMessage.trim()) {
        payload.upi_input = {
          upi_id: upiId.trim() || undefined,
          message_text: paymentMessage.trim() || undefined,
        };
      }
      if (url.trim()) {
        payload.url_input = { url: url.trim() };
      }
      if (qrPayload.trim()) {
        payload.qr_payload = qrPayload.trim();
      }

      const res = await api.post<UnifiedRiskResult>("/risk/analyze", payload);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unified risk assessment failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          <ShieldAlert className="h-6 w-6 text-brand-blue" />
          Unified AI Risk Classification Engine
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Combine Job, Payment, URL, and QR signals using severity-weighted fusion &amp; overlap amplification.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card-surface p-6 space-y-5">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-3 rounded-xl border border-brand-border bg-brand-bg p-4">
            <h2 className="text-sm font-bold text-brand-navy">1. Job / Internship Offer Module</h2>
            <div className="grid gap-3 sm:grid-cols-2">
              <input
                type="text"
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                placeholder="Company Name"
                className="rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
              />
              <input
                type="email"
                value={recruiterEmail}
                onChange={(e) => setRecruiterEmail(e.target.value)}
                placeholder="Recruiter Email"
                className="rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
              />
            </div>
            <input
              type="number"
              min="0"
              value={registrationFee}
              onChange={(e) => setRegistrationFee(e.target.value)}
              placeholder="Registration Fee (INR)"
              className="w-full rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
            />
            <textarea
              rows={3}
              value={jobText}
              onChange={(e) => setJobText(e.target.value)}
              placeholder="Job offer text (min 15 chars if included)..."
              className="w-full rounded-lg border border-brand-border bg-white p-3 text-sm"
            />
          </div>

          <div className="space-y-3 rounded-xl border border-brand-border bg-brand-bg p-4">
            <h2 className="text-sm font-bold text-brand-navy">
              2. Payment, URL &amp; QR Modules
            </h2>
            <input
              type="text"
              value={upiId}
              onChange={(e) => setUpiId(e.target.value)}
              placeholder="UPI ID (e.g. handle@okaxis)"
              className="w-full rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
            />
            <textarea
              rows={2}
              value={paymentMessage}
              onChange={(e) => setPaymentMessage(e.target.value)}
              placeholder="Payment SMS or WhatsApp request..."
              className="w-full rounded-lg border border-brand-border bg-white p-3 text-sm"
            />
            <input
              type="text"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="Application or Payment URL"
              className="w-full rounded-lg border border-brand-border bg-white px-3 py-2 text-sm font-mono"
            />
            <input
              type="text"
              value={qrPayload}
              onChange={(e) => setQrPayload(e.target.value)}
              placeholder="Decoded QR Payload (e.g. upi://pay?...)"
              className="w-full rounded-lg border border-brand-border bg-white px-3 py-2 text-sm font-mono"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-blue px-6 py-3 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Computing Unified Assessment..." : "Run Unified Risk Assessment"}
        </button>
      </form>

      {result && (
        <div className="space-y-3">
          <div className="rounded-xl border border-blue-200 bg-brand-soft/40 p-4 text-xs text-brand-navy">
            <strong>Scoring Methodology:</strong> {result.scoring_methodology_summary}{" "}
            {result.overlap_amplification_applied && (
              <span className="ml-2 inline-block rounded bg-red-100 px-2 py-0.5 font-bold text-red-700">
                Cross-Module Overlap Amplification Applied
              </span>
            )}
          </div>
          <RiskResultPanel
            reportId={result.report_id}
            title="Unified Multi-Module Risk Assessment"
            score={result.combined_risk_score}
            category={result.risk_category}
            moduleScores={result.module_scores}
            indicators={result.detected_indicators}
            explanation={result.explanation}
            recommendations={result.recommended_actions}
            disclaimer={result.disclaimer}
          />
        </div>
      )}
    </div>
  );
}
