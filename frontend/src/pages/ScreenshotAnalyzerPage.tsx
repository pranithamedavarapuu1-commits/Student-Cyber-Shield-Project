import { FileSearch, ShieldAlert, Upload } from "lucide-react";
import { useState } from "react";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { UnifiedRiskResult, UploadOCRResult } from "../types";

export function ScreenshotAnalyzerPage() {
  const [file, setFile] = useState<File | null>(null);
  const [ocrInfo, setOcrInfo] = useState<{
    filename: string;
    fileType: string;
    engine: string;
    qrPayloads: string[];
  } | null>(null);
  const [editableText, setEditableText] = useState("");
  const [extracting, setExtracting] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<UnifiedRiskResult | null>(null);

  async function handleExtract(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setError("Please choose a JPG, JPEG, PNG, or PDF file.");
      return;
    }
    setError("");
    setResult(null);
    setExtracting(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("run_analysis", "false");
      const res = await api.upload<UploadOCRResult>("/upload/analyze", fd);
      setOcrInfo({
        filename: res.filename,
        fileType: res.file_type,
        engine: res.ocr_engine,
        qrPayloads: res.qr_decoded_payloads || [],
      });
      setEditableText(res.extracted_text || "");
    } catch (err) {
      setError(err instanceof Error ? err.message : "OCR extraction failed.");
    } finally {
      setExtracting(false);
    }
  }

  async function handleRunUnifiedAnalysis() {
    if (!editableText.trim() && !(ocrInfo?.qrPayloads?.length)) {
      setError("No text or QR payload available to analyze.");
      return;
    }
    setError("");
    setAnalyzing(true);
    try {
      const res = await api.post<UnifiedRiskResult>("/risk/analyze", {
        raw_message_text: editableText.trim() || undefined,
        qr_payload: ocrInfo?.qrPayloads?.[0] || undefined,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unified analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          <FileSearch className="h-6 w-6 text-brand-blue" />
          Screenshot &amp; Document Analyzer (OCR)
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Upload JPG, JPEG, PNG, or PDF files. Review and edit the extracted text before running
          Job, UPI, and Phishing URL AI models.
        </p>
      </div>

      <form onSubmit={handleExtract} className="card-surface p-6 space-y-5">
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-brand-border bg-brand-bg p-8 hover:border-brand-blue">
          <Upload className="h-8 w-8 text-brand-blue" />
          <span className="mt-2 text-sm font-semibold text-brand-navy">
            {file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : "Select JPG, PNG, or PDF (Max 5 MB)"}
          </span>
          <span className="mt-1 text-xs text-slate-500">
            Files are validated by magic header and never executed.
          </span>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,.pdf"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="hidden"
          />
        </label>

        <button
          type="submit"
          disabled={extracting || !file}
          className="rounded-xl bg-brand-blue px-6 py-2.5 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
        >
          {extracting ? "Extracting Text via OCR..." : "1. Extract Text & QR Payloads"}
        </button>
      </form>

      {ocrInfo && (
        <div className="card-surface p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-brand-navy">
                Extracted Text (Editable Before Analysis)
              </h2>
              <p className="text-xs text-slate-500">
                Engine: {ocrInfo.engine} • File Type: {ocrInfo.fileType.toUpperCase()}
              </p>
            </div>
          </div>

          {ocrInfo.qrPayloads.length > 0 && (
            <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              <strong className="flex items-center gap-1.5">
                <ShieldAlert className="h-4 w-4 text-amber-600" />
                QR Code Detected Inside Upload:
              </strong>
              <p className="mt-1 font-mono break-all">{ocrInfo.qrPayloads[0]}</p>
            </div>
          )}

          <textarea
            rows={7}
            value={editableText}
            onChange={(e) => setEditableText(e.target.value)}
            placeholder="No text was detected automatically; you may paste or edit text here..."
            className="w-full rounded-lg border border-brand-border p-3.5 text-sm focus:border-brand-blue focus:outline-none"
          />

          <button
            type="button"
            onClick={handleRunUnifiedAnalysis}
            disabled={analyzing}
            className="rounded-xl bg-brand-navy px-6 py-3 text-sm font-bold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            {analyzing ? "Running Unified AI Analysis..." : "2. Analyse Extracted Content"}
          </button>
        </div>
      )}

      {result && (
        <RiskResultPanel
          reportId={result.report_id}
          title="Screenshot & OCR Unified Risk Assessment"
          score={result.combined_risk_score}
          category={result.risk_category}
          moduleScores={result.module_scores}
          indicators={result.detected_indicators}
          explanation={result.explanation}
          recommendations={result.recommended_actions}
          disclaimer={result.disclaimer}
        />
      )}
    </div>
  );
}
