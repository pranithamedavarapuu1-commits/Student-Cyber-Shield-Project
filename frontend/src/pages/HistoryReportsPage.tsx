import { Download, Eye, History, Search, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { ScanHistoryDetail, ScanHistoryItem } from "../types";

export function HistoryReportsPage({ title = "Scan History & Security Reports" }: { title?: string }) {
  const [searchParams] = useSearchParams();
  const [items, setItems] = useState<ScanHistoryItem[]>([]);
  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [riskFilter, setRiskFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [selectedDetail, setSelectedDetail] = useState<ScanHistoryDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const qs = new URLSearchParams();
      if (search.trim()) qs.set("search", search.trim());
      if (riskFilter !== "ALL") qs.set("risk_category", riskFilter);
      if (typeFilter !== "ALL") qs.set("scan_type", typeFilter);
      const data = await api.get<ScanHistoryItem[]>(`/history?${qs.toString()}`);
      setItems(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load scan history.");
    } finally {
      setLoading(false);
    }
  }, [search, riskFilter, typeFilter]);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    const sel = searchParams.get("selected");
    if (sel) {
      api
        .get<ScanHistoryDetail>(`/history/${sel}`)
        .then(setSelectedDetail)
        .catch(() => {});
    }
  }, [searchParams]);

  async function handleView(id: number) {
    try {
      const detail = await api.get<ScanHistoryDetail>(`/history/${id}`);
      setSelectedDetail(detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load report.");
    }
  }

  async function handleDelete(id: number) {
    try {
      await api.delete(`/history/${id}`);
      setItems((prev) => prev.filter((item) => item.id !== id));
      if (selectedDetail?.id === id) setSelectedDetail(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          <History className="h-6 w-6 text-brand-blue" />
          {title}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Private, user-isolated threat reports. Search, filter, inspect details, or download PDF exports.
        </p>
      </div>

      {/* Filters */}
      <div className="card-surface p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by company, UPI, URL, or summary..."
            className="w-full rounded-lg border border-brand-border pl-9 pr-3 py-2 text-sm focus:border-brand-blue focus:outline-none"
          />
        </div>

        <select
          value={riskFilter}
          onChange={(e) => setRiskFilter(e.target.value)}
          className="rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
        >
          <option value="ALL">All Risk Levels</option>
          <option value="Critical Risk">Critical Risk</option>
          <option value="High Risk">High Risk</option>
          <option value="Medium Risk">Medium Risk</option>
          <option value="Low Risk">Low Risk</option>
        </select>

        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="rounded-lg border border-brand-border bg-white px-3 py-2 text-sm"
        >
          <option value="ALL">All Scan Types</option>
          <option value="job">Job</option>
          <option value="upi">UPI</option>
          <option value="url">URL</option>
          <option value="qr">QR</option>
          <option value="screenshot">Screenshot / OCR</option>
          <option value="unified">Unified</option>
        </select>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {selectedDetail && (
        <div className="relative">
          <button
            type="button"
            onClick={() => setSelectedDetail(null)}
            className="absolute right-4 top-4 z-10 rounded-lg border border-brand-border bg-white p-1.5 text-slate-500 hover:text-brand-navy"
            aria-label="Close detail"
          >
            <X className="h-4 w-4" />
          </button>
          <RiskResultPanel
            reportId={selectedDetail.id}
            title={`Report #SCS-${selectedDetail.id} (${selectedDetail.scan_type.toUpperCase()})`}
            score={selectedDetail.combined_risk_score}
            category={selectedDetail.risk_category}
            moduleScores={selectedDetail.module_scores}
            indicators={selectedDetail.detected_indicators}
            explanation={selectedDetail.explanation}
            recommendations={selectedDetail.recommended_actions}
            disclaimer="This report is an automated risk assessment stored privately for your account."
          />
        </div>
      )}

      <div className="card-surface overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-brand-bg text-xs uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">Timestamp</th>
                <th className="px-5 py-3">Type</th>
                <th className="px-5 py-3">Submitted Item</th>
                <th className="px-5 py-3">Score</th>
                <th className="px-5 py-3">Category</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-xs text-slate-500">
                    Loading scan history...
                  </td>
                </tr>
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-xs text-slate-500">
                    No matching reports found.
                  </td>
                </tr>
              ) : (
                items.map((row) => (
                  <tr key={row.id} className="hover:bg-slate-50">
                    <td className="px-5 py-3.5 text-xs text-slate-600 whitespace-nowrap">
                      {new Date(row.created_at).toLocaleString()}
                    </td>
                    <td className="px-5 py-3.5 text-xs font-bold uppercase text-brand-navy">
                      {row.scan_type}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-700 max-w-xs truncate">
                      {row.submitted_summary}
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs font-bold text-brand-navy">
                      {row.combined_risk_score}/100
                    </td>
                    <td className="px-5 py-3.5 text-xs">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 font-semibold ${
                          row.combined_risk_score >= 80
                            ? "bg-red-50 text-red-700"
                            : row.combined_risk_score >= 60
                            ? "bg-orange-50 text-orange-700"
                            : row.combined_risk_score >= 30
                            ? "bg-amber-50 text-amber-700"
                            : "bg-green-50 text-green-700"
                        }`}
                      >
                        {row.risk_category}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-right whitespace-nowrap space-x-2">
                      <button
                        type="button"
                        onClick={() => handleView(row.id)}
                        className="inline-flex items-center gap-1 rounded border border-brand-border bg-white px-2.5 py-1 text-xs font-semibold text-brand-navy hover:bg-slate-50"
                      >
                        <Eye className="h-3.5 w-3.5 text-brand-blue" /> View
                      </button>
                      <button
                        type="button"
                        onClick={() => api.downloadReportPdf(row.id)}
                        className="inline-flex items-center gap-1 rounded border border-brand-border bg-white px-2.5 py-1 text-xs font-semibold text-brand-navy hover:bg-slate-50"
                      >
                        <Download className="h-3.5 w-3.5 text-brand-blue" /> PDF
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(row.id)}
                        className="inline-flex items-center gap-1 rounded border border-red-200 bg-red-50 px-2.5 py-1 text-xs font-semibold text-red-700 hover:bg-red-100"
                        aria-label={`Delete report ${row.id}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
