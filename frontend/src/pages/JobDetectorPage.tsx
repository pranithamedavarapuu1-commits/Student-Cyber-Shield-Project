import { Briefcase, Upload } from "lucide-react";
import { useState } from "react";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { JobAnalyzeResult, UploadOCRResult } from "../types";

export function JobDetectorPage() {
  const [form, setForm] = useState({
    job_description: "",
    company_name: "",
    recruiter_email: "",
    recruiter_phone: "",
    application_url: "",
    salary_stipend: "",
    registration_fee: "",
  });

  const [loading, setLoading] = useState(false);
  const [ocrLoading, setOcrLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<JobAnalyzeResult | null>(null);

  async function handleScreenshotUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setOcrLoading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("run_analysis", "false");
      const res = await api.upload<UploadOCRResult>("/upload/analyze", fd);
      setForm((prev) => ({
        ...prev,
        job_description: res.extracted_text || prev.job_description,
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Screenshot OCR failed.");
    } finally {
      setOcrLoading(false);
    }
  }

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const payload = {
        job_description: form.job_description,
        company_name: form.company_name || undefined,
        recruiter_email: form.recruiter_email || undefined,
        recruiter_phone: form.recruiter_phone || undefined,
        application_url: form.application_url || undefined,
        salary_stipend: form.salary_stipend || undefined,
        registration_fee: form.registration_fee ? Number(form.registration_fee) : undefined,
      };
      const res = await api.post<JobAnalyzeResult>("/job/analyze", payload);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Job offer analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
            <Briefcase className="h-6 w-6 text-brand-blue" />
            AI Fake Job &amp; Internship Detector
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Analyse job descriptions, recruiter emails, stipends, and registration fee demands.
          </p>
        </div>
      </div>

      <form onSubmit={handleAnalyze} className="card-surface p-6 space-y-5">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-dashed border-blue-300 bg-brand-soft/30 p-4">
          <div>
            <p className="text-xs font-semibold text-brand-navy">
              Optional: Upload Job Advertisement Screenshot or Offer PDF
            </p>
            <p className="text-xs text-slate-600">
              OCR extracts the text directly into the Job Description box so you can review before scanning.
            </p>
          </div>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-white border border-brand-border px-3.5 py-2 text-xs font-semibold text-brand-navy hover:bg-slate-50">
            <Upload className="h-4 w-4 text-brand-blue" />
            <span>{ocrLoading ? "Extracting Text..." : "Upload Screenshot / PDF"}</span>
            <input
              type="file"
              accept=".jpg,.jpeg,.png,.pdf"
              onChange={handleScreenshotUpload}
              className="hidden"
            />
          </label>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Company Name</label>
            <input
              type="text"
              value={form.company_name}
              onChange={(e) => setForm({ ...form, company_name: e.target.value })}
              placeholder="e.g. Acme Systems"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Recruiter Email</label>
            <input
              type="email"
              value={form.recruiter_email}
              onChange={(e) => setForm({ ...form, recruiter_email: e.target.value })}
              placeholder="hr@company.com"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Recruiter Phone Number
            </label>
            <input
              type="text"
              value={form.recruiter_phone}
              onChange={(e) => setForm({ ...form, recruiter_phone: e.target.value })}
              placeholder="+919876543210"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Job Application URL
            </label>
            <input
              type="text"
              value={form.application_url}
              onChange={(e) => setForm({ ...form, application_url: e.target.value })}
              placeholder="https://careers.company.com"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Salary or Stipend</label>
            <input
              type="text"
              value={form.salary_stipend}
              onChange={(e) => setForm({ ...form, salary_stipend: e.target.value })}
              placeholder="e.g. INR 20,000/month"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Registration Fee Requested (INR)
            </label>
            <input
              type="number"
              min="0"
              step="1"
              value={form.registration_fee}
              onChange={(e) => setForm({ ...form, registration_fee: e.target.value })}
              placeholder="0 if none"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700">
            Job Description / Offer Message *
          </label>
          <textarea
            required
            minLength={15}
            rows={6}
            value={form.job_description}
            onChange={(e) => setForm({ ...form, job_description: e.target.value })}
            placeholder="Paste the full job advertisement, internship offer letter, or WhatsApp message here..."
            className="mt-1 w-full rounded-lg border border-brand-border p-3.5 text-sm focus:border-brand-blue focus:outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-blue px-6 py-3 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Analysing Job Offer..." : "ANALYSE JOB OFFER"}
        </button>
      </form>

      {result && (
        <RiskResultPanel
          reportId={result.report_id}
          title="Job & Internship Fraud Assessment"
          score={result.risk_score}
          category={result.risk_category}
          modelUsed={result.model_used}
          indicators={result.detected_warning_signs}
          explanation={result.explanation}
          recommendations={result.recommended_actions}
          disclaimer={result.disclaimer}
        />
      )}
    </div>
  );
}
