import { FileCheck2, Lock, Upload } from "lucide-react";
import { useState } from "react";
import { PrivacyModeSelector } from "../components/PrivacyModeSelector";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import { encryptFileStrictE2EE, runLocalDeviceOfferAnalysis } from "../services/e2eeCrypto";
import type { PrivacyMode, UnifiedRiskResult } from "../types";

interface OfferUploadResponse {
  document_id: number;
  filename: string;
  file_type: string;
  privacy_mode: PrivacyMode;
  privacy_disclosure: string;
  encryption_algo: string;
  ocr_engine?: string;
  extracted_text?: string;
  qr_decoded_payloads?: string[];
  extracted_fields?: Record<string, unknown>;
}

export function OfferLetterScannerPage() {
  const [privacyMode, setPrivacyMode] = useState<PrivacyMode>("secure_ai");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [uploadRes, setUploadRes] = useState<OfferUploadResponse | null>(null);
  const [editableText, setEditableText] = useState("");
  const [localE2eeText, setLocalE2eeText] = useState("");
  const [uploading, setUploading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");
  const [analysisRes, setAnalysisRes] = useState<
    (UnifiedRiskResult & { extracted_fields?: Record<string, unknown> }) | null
  >(null);

  function handleFileChange(nextFile: File | null) {
    setFile(nextFile);
    setUploadRes(null);
    setAnalysisRes(null);
    setError("");
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      setPreviewUrl(null);
    }
    if (nextFile && (nextFile.type.startsWith("image/") || nextFile.type === "application/pdf")) {
      setPreviewUrl(URL.createObjectURL(nextFile));
    }
  }

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setError("Please select a PDF, JPG, JPEG, or PNG offer letter.");
      return;
    }
    setError("");
    setUploading(true);
    try {
      if (privacyMode === "secure_ai") {
        const fd = new FormData();
        fd.append("file", file);
        fd.append("privacy_mode", "secure_ai");
        const res = await api.upload<OfferUploadResponse>("/offer-letter/upload", fd);
        setUploadRes(res);
        setEditableText(res.extracted_text || "");
      } else {
        // Mode B: Strict End-to-End Encryption on client device BEFORE upload
        const buf = new Uint8Array(await file.arrayBuffer());
        const encrypted = await encryptFileStrictE2EE(buf);
        const res = await api.post<OfferUploadResponse>("/offer-letter/upload-e2ee", {
          original_filename: file.name,
          content_type: file.type || "application/octet-stream",
          file_size: file.size,
          ciphertext_b64: encrypted.ciphertextB64,
          iv_nonce_b64: encrypted.ivNonceB64,
          client_e2ee_metadata: encrypted.metadata,
        });
        setUploadRes(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleAnalyze() {
    setError("");
    setAnalyzing(true);
    try {
      if (privacyMode === "strict_e2ee") {
        const textToInspect = localE2eeText.trim();
        if (!textToInspect) {
          setError(
            "In Strict E2EE Mode, paste the offer text locally in your browser so it can be analyzed without transmitting plaintext to the server."
          );
          setAnalyzing(false);
          return;
        }
        const localRes = runLocalDeviceOfferAnalysis(textToInspect);
        const saved = await api.post<UnifiedRiskResult>("/offer-letter/analyze", {
          document_id: uploadRes?.document_id,
          privacy_mode: "strict_e2ee",
          local_e2ee_summary: localRes,
        });
        setAnalysisRes({
          ...saved,
          module_scores: { offer_letter: localRes.risk_score },
          overlap_amplification_applied: false,
          scoring_methodology_summary: "Local device Strict E2EE browser analysis.",
          disclaimer:
            "Analyzed strictly on your device; server stored ciphertext only and never received plaintext.",
          is_demo: false,
        });
      } else {
        const res = await api.post<
          UnifiedRiskResult & { extracted_fields?: Record<string, unknown> }
        >("/offer-letter/analyze", {
          document_id: uploadRes?.document_id,
          extracted_text: editableText,
          privacy_mode: "secure_ai",
        });
        setAnalysisRes(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Offer letter analysis failed.");
    } finally {
      setAnalyzing(false);
    }
  }

  const fieldsToDisplay = analysisRes?.extracted_fields || uploadRes?.extracted_fields;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          <FileCheck2 className="h-6 w-6 text-brand-blue" />
          Offer Letter &amp; Document Scanner
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Upload PDF, JPG, JPEG, or PNG offer letters with selectable AES-256-GCM Secure AI Analysis
          or Strict End-to-End Encryption.
        </p>
      </div>

      <div className="card-surface p-6 space-y-5">
        <PrivacyModeSelector mode={privacyMode} onChange={setPrivacyMode} />

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleUpload} className="space-y-4">
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-brand-border bg-brand-bg p-6 hover:border-brand-blue">
            <Upload className="h-7 w-7 text-brand-blue" />
            <span className="mt-2 text-sm font-semibold text-brand-navy">
              {file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : "Choose Offer Letter (PDF, JPG, PNG)"}
            </span>
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
              className="hidden"
            />
          </label>

          <button
            type="submit"
            disabled={uploading || !file}
            className="rounded-xl bg-brand-blue px-6 py-2.5 text-sm font-bold text-white hover:bg-blue-700 disabled:opacity-60"
          >
            {uploading
              ? privacyMode === "strict_e2ee"
                ? "Encrypting on Device & Uploading Ciphertext..."
                : "Encrypting at Rest & Running OCR..."
              : privacyMode === "strict_e2ee"
              ? "1. Encrypt Locally (X25519 + AES-256-GCM) & Upload"
              : "1. Upload & Extract Offer Details"}
          </button>
        </form>
      </div>

      {previewUrl && (
        <div className="card-surface p-5 space-y-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Local Document Preview
          </h2>
          {file?.type === "application/pdf" ? (
            <iframe
              src={previewUrl}
              title="Offer Letter PDF Preview"
              className="w-full h-80 rounded-lg border border-brand-border"
            />
          ) : (
            <img
              src={previewUrl}
              alt="Offer Letter Preview"
              className="max-h-80 rounded-lg border border-brand-border object-contain"
            />
          )}
        </div>
      )}

      {uploadRes && (
        <div className="card-surface p-6 space-y-4">
          <div className="rounded-lg border border-blue-200 bg-brand-soft/40 p-3 text-xs text-brand-navy">
            <p className="font-bold flex items-center gap-1.5">
              <Lock className="h-3.5 w-3.5 text-brand-blue" />
              Document #{uploadRes.document_id} Stored ({uploadRes.encryption_algo})
            </p>
            <p className="mt-1">{uploadRes.privacy_disclosure}</p>
          </div>

          {privacyMode === "secure_ai" ? (
            <>
              <div>
                <label className="block text-xs font-bold text-brand-navy">
                  Extracted Offer Letter Text (Editable)
                </label>
                <textarea
                  rows={6}
                  value={editableText}
                  onChange={(e) => setEditableText(e.target.value)}
                  className="mt-1.5 w-full rounded-lg border border-brand-border p-3 text-sm"
                />
              </div>
            </>
          ) : (
            <div>
              <label className="block text-xs font-bold text-brand-navy">
                Local Browser Offer Text (Never Sent to Server)
              </label>
              <textarea
                rows={5}
                value={localE2eeText}
                onChange={(e) => setLocalE2eeText(e.target.value)}
                placeholder="Paste offer text here for 100% local in-browser inspection under Strict E2EE..."
                className="mt-1.5 w-full rounded-lg border border-brand-border p-3 text-sm"
              />
            </div>
          )}

          <button
            type="button"
            onClick={handleAnalyze}
            disabled={analyzing}
            className="rounded-xl bg-brand-navy px-6 py-3 text-sm font-bold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            {analyzing ? "Running Verification..." : "2. Run Offer Letter Risk Verification"}
          </button>
        </div>
      )}

      {fieldsToDisplay && (
        <div className="card-surface p-6 space-y-3">
          <h2 className="text-sm font-bold text-brand-navy">
            Extracted Structured Offer Letter Fields
          </h2>
          <p className="text-xs text-slate-500">
            Logos and signatures are noted for inspection only and never prove authenticity.
          </p>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {Object.entries(fieldsToDisplay).map(([key, val]) => (
              <div key={key} className="rounded-lg border border-brand-border bg-brand-bg p-3">
                <p className="font-bold uppercase text-[10px] text-slate-500">
                  {key.replace(/_/g, " ")}
                </p>
                <p className="mt-1 text-brand-navy break-words">
                  {val === null || val === undefined || val === ""
                    ? "Not detected"
                    : typeof val === "object"
                    ? JSON.stringify(val)
                    : String(val)}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {analysisRes && (
        <RiskResultPanel
          reportId={analysisRes.report_id}
          title="Offer Letter & Integrated Verification Report"
          score={analysisRes.combined_risk_score}
          category={analysisRes.risk_category}
          verificationStatus={analysisRes.verification_status}
          evidenceQuality={analysisRes.evidence_quality}
          modelConfidence={analysisRes.model_confidence}
          moduleScores={analysisRes.module_scores}
          independentChecks={analysisRes.independent_checks}
          positiveIndicators={analysisRes.positive_indicators}
          indicators={analysisRes.detected_indicators}
          missingInformation={analysisRes.missing_information}
          verificationSources={analysisRes.verification_sources}
          explanation={analysisRes.explanation}
          recommendations={analysisRes.recommended_actions}
          disclaimer={analysisRes.disclaimer}
        />
      )}
    </div>
  );
}
