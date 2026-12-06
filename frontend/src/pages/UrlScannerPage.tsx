import { Link2 } from "lucide-react";
import { useState } from "react";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { URLAnalyzeResult } from "../types";

export function UrlScannerPage() {
  const [url, setUrl] = useState("");
  const [contextNote, setContextNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<URLAnalyzeResult | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post<URLAnalyzeResult>("/url/analyze", {
        url,
        context_note: contextNote || undefined,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "URL scan failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          <Link2 className="h-6 w-6 text-brand-blue" />
          Phishing &amp; Recruitment URL Scanner
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Inspect suspicious job portals, shortened links, and payment verification URLs.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card-surface p-6 space-y-4">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}
        <div>
          <label className="block text-xs font-semibold text-slate-700">Suspicious URL *</label>
          <input
            type="text"
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="http://sbi-kyc-update-alert.xyz/verify"
            className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm font-mono focus:border-brand-blue focus:outline-none"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-700">
            Where did you receive this link? (Optional)
          </label>
          <input
            type="text"
            value={contextNote}
            onChange={(e) => setContextNote(e.target.value)}
            placeholder="e.g. WhatsApp internship offer requesting fee"
            className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-brand-blue px-6 py-3 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {loading ? "Scanning URL..." : "Scan URL Security"}
        </button>
      </form>

      {result && (
        <RiskResultPanel
          reportId={result.report_id}
          title={`URL Inspection: ${result.domain}`}
          score={result.risk_score}
          category={result.risk_category}
          indicators={result.indicators}
          explanation={result.explanation}
          recommendations={result.recommended_actions}
          disclaimer={result.disclaimer}
        />
      )}
    </div>
  );
}
