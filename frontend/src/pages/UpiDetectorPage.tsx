import { CreditCard, QrCode, ShieldAlert, Upload } from "lucide-react";
import { useState } from "react";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { QRAnalyzeResult, UPIAnalyzeResult, UploadOCRResult } from "../types";

export function UpiDetectorPage() {
  const [form, setForm] = useState({
    upi_id: "",
    message_text: "",
    amount: "",
    purpose: "",
    counterparty_name: "",
    qr_payload: "",
  });

  const [loading, setLoading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<UPIAnalyzeResult | null>(null);

  async function handleQrUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploadStatus("Decoding QR code safely...");
    try {
      const fd = new FormData();
      fd.append("file", file);
      const qrRes = await api.upload<QRAnalyzeResult>("/qr/analyze", fd);
      const info = qrRes.destination_info as Record<string, string>;
      setForm((prev) => ({
        ...prev,
        qr_payload: qrRes.decoded_payload,
        upi_id: info.payee_vpa || prev.upi_id,
        counterparty_name: info.payee_name || prev.counterparty_name,
        amount: info.amount || prev.amount,
        purpose: info.transaction_note || prev.purpose,
      }));
      setUploadStatus(`Decoded QR (${qrRes.payload_type.toUpperCase()}): ${qrRes.decoded_payload}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not decode QR code.");
      setUploadStatus("");
    }
  }

  async function handleScreenshotUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setError("");
    setUploadStatus("Extracting payment message text via OCR...");
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("run_analysis", "false");
      const res = await api.upload<UploadOCRResult>("/upload/analyze", fd);
      setForm((prev) => ({
        ...prev,
        message_text: res.extracted_text || prev.message_text,
        qr_payload: res.qr_decoded_payloads?.[0] || prev.qr_payload,
      }));
      setUploadStatus(`Extracted text using ${res.ocr_engine}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Screenshot OCR failed.");
      setUploadStatus("");
    }
  }

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post<UPIAnalyzeResult>("/upi/analyze", {
        upi_id: form.upi_id || undefined,
        message_text: form.message_text || undefined,
        amount: form.amount ? Number(form.amount) : undefined,
        purpose: form.purpose || undefined,
        counterparty_name: form.counterparty_name || undefined,
        qr_payload: form.qr_payload || undefined,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "UPI analysis failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          <CreditCard className="h-6 w-6 text-brand-blue" />
          AI UPI &amp; Payment Fraud Detector
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Inspect payment SMS/WhatsApp messages, UPI IDs, and QR codes before approving any transaction.
        </p>
      </div>

      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
        <ShieldAlert className="h-5 w-5 shrink-0 text-amber-600 mt-0.5" />
        <div>
          <p className="font-bold">Critical Security Rule</p>
          <p className="mt-0.5">
            NEVER enter your UPI PIN, banking password, card CVV, or OTP here or on any payment link.
            Valid UPI ID formatting does not prove the recipient is genuine.
          </p>
        </div>
      </div>

      <form onSubmit={handleAnalyze} className="card-surface p-6 space-y-5">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {uploadStatus && (
          <div className="rounded-lg border border-blue-200 bg-brand-soft/40 p-3 text-xs font-medium text-brand-navy">
            {uploadStatus}
          </div>
        )}

        <div className="flex flex-wrap gap-3">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-brand-border bg-white px-3.5 py-2 text-xs font-semibold text-brand-navy hover:bg-slate-50">
            <QrCode className="h-4 w-4 text-brand-blue" />
            <span>Upload QR Code Image</span>
            <input type="file" accept=".png,.jpg,.jpeg" onChange={handleQrUpload} className="hidden" />
          </label>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-brand-border bg-white px-3.5 py-2 text-xs font-semibold text-brand-navy hover:bg-slate-50">
            <Upload className="h-4 w-4 text-brand-blue" />
            <span>Upload Payment Screenshot</span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.pdf"
              onChange={handleScreenshotUpload}
              className="hidden"
            />
          </label>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700">UPI ID (VPA)</label>
            <input
              type="text"
              value={form.upi_id}
              onChange={(e) => setForm({ ...form, upi_id: e.target.value })}
              placeholder="e.g. hr.verify@okaxis"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Payment Amount (INR)</label>
            <input
              type="number"
              min="0"
              step="1"
              value={form.amount}
              onChange={(e) => setForm({ ...form, amount: e.target.value })}
              placeholder="e.g. 1499"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Payment Purpose</label>
            <input
              type="text"
              value={form.purpose}
              onChange={(e) => setForm({ ...form, purpose: e.target.value })}
              placeholder="e.g. Refund / Registration Fee"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">
              Recruiter / Company Name
            </label>
            <input
              type="text"
              value={form.counterparty_name}
              onChange={(e) => setForm({ ...form, counterparty_name: e.target.value })}
              placeholder="Claimed sender"
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm focus:border-brand-blue focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700">
            Payment SMS / WhatsApp Message
          </label>
          <textarea
            rows={4}
            value={form.message_text}
            onChange={(e) => setForm({ ...form, message_text: e.target.value })}
            placeholder="Paste the payment SMS, WhatsApp message, collect request note, or KYC warning..."
            className="mt-1 w-full rounded-lg border border-brand-border p-3.5 text-sm focus:border-brand-blue focus:outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-blue px-6 py-3 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Analysing Payment..." : "Analyse Payment Risk"}
        </button>
      </form>

      {result && (
        <div className="space-y-4">
          {result.qr_destination_info && (
            <div className="card-surface p-4">
              <h3 className="text-xs font-bold uppercase text-slate-500">
                Decoded QR Payment Destination (Safe Inspection Only)
              </h3>
              <pre className="mt-2 rounded-lg bg-slate-900 p-3 text-xs font-mono text-slate-100 overflow-x-auto">
                {JSON.stringify(result.qr_destination_info, null, 2)}
              </pre>
            </div>
          )}

          <RiskResultPanel
            reportId={result.report_id}
            title="UPI & Digital Payment Risk Assessment"
            score={result.risk_score}
            category={result.risk_category}
            modelUsed={result.model_used}
            indicators={result.suspicious_indicators}
            explanation={result.explanation}
            recommendations={result.recommended_actions}
            securityNotice={result.security_notice}
            disclaimer={result.disclaimer}
          />
        </div>
      )}
    </div>
  );
}
