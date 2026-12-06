import {
  AlertTriangle,
  CheckCircle2,
  Download,
  ExternalLink,
  Flag,
  HelpCircle,
  Info,
  ShieldAlert,
} from "lucide-react";
import { useState } from "react";
import { api } from "../services/api";
import type { RiskCategory, VerificationStatus } from "../types";
import { RiskGauge } from "./RiskGauge";

interface RiskResultPanelProps {
  reportId?: number;
  title: string;
  score: number;
  category: RiskCategory;
  verificationStatus?: VerificationStatus;
  evidenceQuality?: string;
  modelConfidence?: number | null;
  modelUsed?: string;
  moduleScores?: Record<string, number | null>;
  positiveIndicators?: string[];
  indicators: string[];
  missingInformation?: string[];
  verificationSources?: Array<{ source_name: string; source_url: string }>;
  independentChecks?: Record<
    string,
    { status: VerificationStatus; detail: string; classification?: string }
  >;
  explanation: string;
  recommendations: string[];
  disclaimer: string;
  securityNotice?: string;
  isDemo?: boolean;
  onReportFraud?: () => void;
}

export function statusBadgeStyle(status?: VerificationStatus) {
  switch (status) {
    case "VERIFIED":
      return "bg-green-50 text-green-700 border-green-200";
    case "SUSPICIOUS":
      return "bg-amber-50 text-amber-800 border-amber-200";
    case "HIGH RISK":
      return "bg-red-50 text-red-700 border-red-200";
    default:
      return "bg-slate-100 text-slate-700 border-slate-300";
  }
}

export function RiskResultPanel({
  reportId,
  title,
  score,
  category,
  verificationStatus,
  evidenceQuality,
  modelConfidence,
  modelUsed,
  moduleScores,
  positiveIndicators,
  indicators,
  missingInformation,
  verificationSources,
  independentChecks,
  explanation,
  recommendations,
  disclaimer,
  securityNotice,
  isDemo = false,
}: RiskResultPanelProps) {
  const [downloading, setDownloading] = useState(false);
  const [reported, setReported] = useState(false);
  const [reportErr, setReportErr] = useState("");

  async function handleDownloadPdf() {
    if (!reportId) return;
    setDownloading(true);
    try {
      await api.downloadReportPdf(reportId);
    } finally {
      setDownloading(false);
    }
  }

  async function handleFlagFraud() {
    if (!reportId) return;
    setReportErr("");
    try {
      await api.post("/reports/fraud", {
        report_id: reportId,
        category: "scam_report",
        title: `User flagged: ${title}`,
        description: explanation,
      });
      setReported(true);
    } catch (err) {
      setReportErr(err instanceof Error ? err.message : "Could not submit report.");
    }
  }

  return (
    <div className="card-surface p-6 space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-brand-border pb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h3 className="text-lg font-bold text-brand-navy">{title}</h3>
            {verificationStatus && (
              <span
                className={`rounded-full border px-3 py-0.5 text-xs font-bold ${statusBadgeStyle(
                  verificationStatus
                )}`}
              >
                {verificationStatus}
              </span>
            )}
          </div>
          <div className="mt-1.5 flex flex-wrap gap-3 text-xs text-slate-500">
            {modelUsed && (
              <span>
                Engine: <strong className="text-slate-700">{modelUsed}</strong>
              </span>
            )}
            {evidenceQuality && (
              <span>
                Evidence Quality: <strong className="text-slate-700">{evidenceQuality}</strong>
              </span>
            )}
            {modelConfidence !== null && modelConfidence !== undefined && (
              <span>
                Model Confidence:{" "}
                <strong className="text-slate-700">{(modelConfidence * 100).toFixed(1)}%</strong>
              </span>
            )}
          </div>
        </div>

        {reportId && !isDemo && (
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={downloading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-white px-3 py-1.5 text-xs font-semibold text-brand-navy hover:bg-slate-50 disabled:opacity-60"
            >
              <Download className="h-3.5 w-3.5 text-brand-blue" />
              {downloading ? "Generating PDF..." : "Download PDF"}
            </button>
            <button
              type="button"
              onClick={handleFlagFraud}
              disabled={reported}
              className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-60"
            >
              <Flag className="h-3.5 w-3.5" />
              {reported ? "Reported to Security Team" : "Report Suspicious Offer"}
            </button>
          </div>
        )}
      </div>

      {reportErr && <p className="text-xs text-red-600">{reportErr}</p>}

      <div className="grid gap-6 md:grid-cols-3 items-center">
        <div className="flex justify-center rounded-xl bg-brand-bg p-4 border border-brand-border">
          <RiskGauge score={score} category={category} />
        </div>

        <div className="md:col-span-2 space-y-4">
          <div className="rounded-xl bg-slate-50 p-4 border border-brand-border">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              AI &amp; Verification Explanation
            </h4>
            <p className="mt-1.5 text-sm text-brand-text leading-relaxed">{explanation}</p>
          </div>

          {moduleScores && (
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
              {Object.entries(moduleScores).map(([mod, val]) => (
                <div
                  key={mod}
                  className="rounded-lg border border-brand-border bg-white px-2.5 py-2 text-center"
                >
                  <div className="text-[10px] font-semibold uppercase text-slate-500">
                    {mod.replace("_", " ")}
                  </div>
                  <div className="mt-0.5 text-sm font-bold text-brand-navy">
                    {val !== null && val !== undefined ? `${val}/100` : "—"}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {independentChecks && Object.keys(independentChecks).length > 0 && (
        <div className="space-y-2">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Four Independent Verification Checks
          </h4>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {Object.entries(independentChecks).map(([key, chk]) => (
              <div key={key} className="rounded-xl border border-brand-border bg-brand-bg p-3.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-brand-navy capitalize">
                    {key.replace(/_/g, " ")}
                  </span>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${statusBadgeStyle(
                      chk.status
                    )}`}
                  >
                    {chk.status}
                  </span>
                </div>
                <p className="mt-2 text-xs text-slate-600 leading-relaxed">{chk.detail}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {securityNotice && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
          <p>{securityNotice}</p>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-brand-border p-4">
          <h4 className="flex items-center gap-2 text-sm font-semibold text-brand-navy">
            <AlertTriangle className="h-4 w-4 text-brand-warning" />
            Suspicious &amp; Warning Indicators
          </h4>
          <ul className="mt-3 space-y-2">
            {indicators.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2 text-sm text-slate-700">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-danger" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-xl border border-brand-border p-4">
          <h4 className="flex items-center gap-2 text-sm font-semibold text-brand-navy">
            <CheckCircle2 className="h-4 w-4 text-brand-success" />
            Recommended Actions
          </h4>
          <ul className="mt-3 space-y-2">
            {recommendations.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2 text-sm text-slate-700">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-success" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        {positiveIndicators && positiveIndicators.length > 0 && (
          <div className="rounded-xl border border-green-200 bg-green-50/40 p-4">
            <h4 className="flex items-center gap-2 text-sm font-semibold text-brand-navy">
              <CheckCircle2 className="h-4 w-4 text-brand-success" />
              Positive Indicators
            </h4>
            <ul className="mt-2.5 space-y-1.5">
              {positiveIndicators.map((item, idx) => (
                <li key={idx} className="text-xs text-slate-700">
                  • {item}
                </li>
              ))}
            </ul>
          </div>
        )}

        {missingInformation && missingInformation.length > 0 && (
          <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-4">
            <h4 className="flex items-center gap-2 text-sm font-semibold text-brand-navy">
              <HelpCircle className="h-4 w-4 text-brand-warning" />
              Missing Information
            </h4>
            <ul className="mt-2.5 space-y-1.5">
              {missingInformation.map((item, idx) => (
                <li key={idx} className="text-xs text-slate-700">
                  • {item}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {verificationSources && verificationSources.length > 0 && (
        <div className="rounded-xl border border-brand-border bg-brand-bg p-4">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Verification Sources
          </h4>
          <div className="mt-2 flex flex-wrap gap-3">
            {verificationSources.map((src, idx) => (
              <a
                key={idx}
                href={src.source_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-brand-border bg-white px-3 py-1.5 text-xs font-medium text-brand-blue hover:underline"
              >
                <span>{src.source_name}</span>
                <ExternalLink className="h-3 w-3" />
              </a>
            ))}
          </div>
        </div>
      )}

      <div className="flex items-start gap-2 rounded-lg bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600 border border-brand-border">
        <Info className="h-4 w-4 shrink-0 text-brand-blue mt-0.5" />
        <span>{disclaimer}</span>
      </div>
    </div>
  );
}
