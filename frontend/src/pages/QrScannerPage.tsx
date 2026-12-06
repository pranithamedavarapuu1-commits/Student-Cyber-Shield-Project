import { QrCode, Upload } from "lucide-react";
import { useState } from "react";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { QRAnalyzeResult } from "../types";

export function QrScannerPage() {
  const [payloadText, setPayloadText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<QRAnalyzeResult | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const fd = new FormData();
      if (file) fd.append("file", file);
      if (payloadText.trim()) fd.append("payload_text", payloadText.trim());
      const res = await api.upload<QRAnalyzeResult>("/qr/analyze", fd);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "QR scan failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          <QrCode className="h-6 w-6 text-brand-blue" />
          QR Code Security Scanner
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Decode QR codes offline via OpenCV and inspect UPI or phishing destinations safely—never initiates payments.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card-surface p-6 space-y-5">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-slate-700">
            Upload QR Code Image (PNG / JPG)
          </label>
          <label className="mt-2 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-brand-border bg-brand-bg p-6 hover:border-brand-blue">
            <Upload className="h-7 w-7 text-brand-blue" />
            <span className="mt-2 text-sm font-medium text-brand-navy">
              {file ? file.name : "Click to choose a QR image"}
            </span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="hidden"
            />
          </label>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700">
            Or Paste Decoded QR URI / Payload
          </label>
          <input
            type="text"
            value={payloadText}
            onChange={(e) => setPayloadText(e.target.value)}
            placeholder="upi://pay?pa=example@okaxis&pn=OfferDesk&am=1499&tn=Registration"
            className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm font-mono focus:border-brand-blue focus:outline-none"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-blue px-6 py-3 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Decoding & Analysing..." : "Inspect QR Payload Safely"}
        </button>
      </form>

      {result && (
        <div className="space-y-4">
          <div className="card-surface p-5 space-y-2">
            <p className="text-xs font-bold uppercase text-slate-500">
              Decoded Payload ({result.payload_type.toUpperCase()})
            </p>
            <p className="font-mono text-xs break-all rounded-lg bg-slate-900 p-3 text-slate-100">
              {result.decoded_payload}
            </p>
          </div>
          <RiskResultPanel
            reportId={result.report_id}
            title="QR Destination Risk Assessment"
            score={result.risk_score}
            category={result.risk_category}
            indicators={result.indicators}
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
