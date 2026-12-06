import { Building2, RefreshCw, ShieldCheck, Trash2, Users } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api";
import type { CompanyRecord, UserProfile } from "../types";

interface AdminStats {
  total_users: number;
  total_scans: number;
  job_detection: { total: number; flagged_high_or_critical: number };
  upi_detection: { total: number; flagged_high_or_critical: number };
  pending_fraud_reports: number;
  total_feedback: number;
  ml_evaluation?: {
    note: string;
    job_scam_detector: {
      selected_model: string;
      total_samples: number;
      candidate_evaluations: Record<string, { accuracy: number; macro_f1: number }>;
    };
    upi_scam_detector: {
      selected_model: string;
      total_samples: number;
      candidate_evaluations: Record<string, { accuracy: number; macro_f1: number }>;
    };
  };
}

interface FraudReportItem {
  id: number;
  user_id: number;
  category: string;
  title: string;
  description: string;
  status: string;
  created_at: string;
}

interface AuditLogItem {
  id: number;
  user_id?: number;
  action: string;
  ip_address?: string;
  status: string;
  created_at: string;
}

export function AdminDashboardPage() {
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [companies, setCompanies] = useState<CompanyRecord[]>([]);
  const [fraudReports, setFraudReports] = useState<FraudReportItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [retraining, setRetraining] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  const loadAll = useCallback(async () => {
    setError("");
    try {
      const [s, u, c, f, a] = await Promise.all([
        api.get<AdminStats>("/admin/stats"),
        api.get<UserProfile[]>("/admin/users"),
        api.get<CompanyRecord[]>("/admin/companies"),
        api.get<FraudReportItem[]>("/admin/fraud-reports"),
        api.get<AuditLogItem[]>("/admin/audit-logs?limit=25"),
      ]);
      setStats(s);
      setUsers(u);
      setCompanies(c);
      setFraudReports(f);
      setAuditLogs(a);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin console.");
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  async function toggleUserActive(u: UserProfile) {
    try {
      await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "User update failed.");
    }
  }

  async function updateFraudStatus(id: number, status: string) {
    try {
      await api.patch(`/admin/fraud-reports/${id}`, { status });
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update fraud report.");
    }
  }

  async function handleRetrain() {
    setRetraining(true);
    setMsg("");
    try {
      const res = await api.post<{ message: string }>("/admin/ml-retrain");
      setMsg(res.message);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retraining failed.");
    } finally {
      setRetraining(false);
    }
  }

  if (error && !stats) {
    async function handleDeleteCompany(id: number) {
    try {
      await api.delete(`/admin/companies/${id}`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete company.");
    }
  }

  return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        {error}
      </div>
    );
  }

  async function handleDeleteCompany(id: number) {
    try {
      await api.delete(`/admin/companies/${id}`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete company.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
            <ShieldCheck className="h-6 w-6 text-brand-blue" />
            Administrator Security Console
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Role-protected platform analytics, ML model evaluation, user access, and audit logs.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRetrain}
          disabled={retraining}
          className="inline-flex items-center gap-2 rounded-xl bg-brand-navy px-4 py-2.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${retraining ? "animate-spin" : ""}`} />
          {retraining ? "Retraining ML Models..." : "Retrain ML Models"}
        </button>
      </div>

      {msg && (
        <div className="rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">
          {msg}
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {stats && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-slate-500">Registered Users</p>
              <p className="mt-2 text-2xl font-extrabold text-brand-navy">{stats.total_users}</p>
            </div>
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-slate-500">Total Scans</p>
              <p className="mt-2 text-2xl font-extrabold text-brand-navy">{stats.total_scans}</p>
            </div>
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-slate-500">Flagged Jobs / UPI</p>
              <p className="mt-2 text-2xl font-extrabold text-brand-navy">
                {stats.job_detection.flagged_high_or_critical} /{" "}
                {stats.upi_detection.flagged_high_or_critical}
              </p>
            </div>
            <div className="card-surface p-5">
              <p className="text-xs font-semibold text-slate-500">Pending Fraud Reports</p>
              <p className="mt-2 text-2xl font-extrabold text-brand-danger">
                {stats.pending_fraud_reports}
              </p>
            </div>
          </div>

          {stats.ml_evaluation && (
            <div className="card-surface p-5 space-y-3">
              <h2 className="text-sm font-bold text-brand-navy">
                Trained Model Evaluation Metrics (Holdout Split)
              </h2>
              <p className="text-xs text-slate-600">{stats.ml_evaluation.note}</p>
              <div className="grid gap-4 md:grid-cols-2 text-xs">
                <div className="rounded-lg border border-brand-border bg-brand-bg p-4">
                  <p className="font-bold text-brand-navy">
                    Job Scam Model: {stats.ml_evaluation.job_scam_detector.selected_model}
                  </p>
                  <p className="mt-1 text-slate-600">
                    Dataset Rows: {stats.ml_evaluation.job_scam_detector.total_samples} | Test
                    Macro F1:{" "}
                    {
                      stats.ml_evaluation.job_scam_detector.candidate_evaluations[
                        stats.ml_evaluation.job_scam_detector.selected_model
                      ]?.macro_f1
                    }
                  </p>
                </div>
                <div className="rounded-lg border border-brand-border bg-brand-bg p-4">
                  <p className="font-bold text-brand-navy">
                    UPI Scam Model: {stats.ml_evaluation.upi_scam_detector.selected_model}
                  </p>
                  <p className="mt-1 text-slate-600">
                    Dataset Rows: {stats.ml_evaluation.upi_scam_detector.total_samples} | Test
                    Macro F1:{" "}
                    {
                      stats.ml_evaluation.upi_scam_detector.candidate_evaluations[
                        stats.ml_evaluation.upi_scam_detector.selected_model
                      ]?.macro_f1
                    }
                  </p>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {/* User Management */}
      <div className="card-surface overflow-hidden">
        <div className="border-b border-brand-border px-5 py-4 flex items-center gap-2">
          <Users className="h-4 w-4 text-brand-blue" />
          <h2 className="text-sm font-bold text-brand-navy">User Management</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-brand-bg uppercase text-slate-500">
              <tr>
                <th className="px-5 py-3">Name</th>
                <th className="px-5 py-3">Email</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-5 py-3 font-semibold text-brand-navy">{u.full_name}</td>
                  <td className="px-5 py-3 text-slate-600">{u.email}</td>
                  <td className="px-5 py-3 uppercase font-semibold">{u.role}</td>
                  <td className="px-5 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 font-semibold ${
                        u.is_active ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"
                      }`}
                    >
                      {u.is_active ? "Active" : "Disabled"}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => toggleUserActive(u)}
                      className="rounded border border-brand-border px-2.5 py-1 font-semibold hover:bg-slate-50"
                    >
                      {u.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Fraud Reports */}
      <div className="card-surface p-5 space-y-3">
        <h2 className="text-sm font-bold text-brand-navy">Reported Suspicious Offers</h2>
        {fraudReports.length === 0 ? (
          <p className="text-xs text-slate-500">No fraud reports submitted yet.</p>
        ) : (
          <div className="space-y-3">
            {fraudReports.map((r) => (
              <div
                key={r.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-brand-border bg-brand-bg p-3 text-xs"
              >
                <div>
                  <p className="font-bold text-brand-navy">{r.title}</p>
                  <p className="text-slate-600 mt-0.5">{r.description}</p>
                </div>
                <select
                  value={r.status}
                  onChange={(e) => updateFraudStatus(r.id, e.target.value)}
                  className="rounded border border-brand-border bg-white px-2.5 py-1 font-semibold"
                >
                  <option value="pending">pending</option>
                  <option value="reviewed">reviewed</option>
                  <option value="confirmed_pattern">confirmed_pattern</option>
                  <option value="dismissed">dismissed</option>
                </select>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Company Database Management */}
      <div className="card-surface overflow-hidden">
        <div className="border-b border-brand-border px-5 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4 text-brand-blue" />
            <h2 className="text-sm font-bold text-brand-navy">
              Company Reference Database ({companies.length})
            </h2>
          </div>
          <span className="text-xs text-slate-500">50 established reference records + user additions</span>
        </div>
        <div className="overflow-x-auto max-h-72">
          <table className="w-full text-left text-xs">
            <thead className="bg-brand-bg uppercase text-slate-500 sticky top-0">
              <tr>
                <th className="px-5 py-3">Company</th>
                <th className="px-5 py-3">Domain</th>
                <th className="px-5 py-3">Industry</th>
                <th className="px-5 py-3">Classification</th>
                <th className="px-5 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border">
              {companies.map((c) => (
                <tr key={c.id}>
                  <td className="px-5 py-2.5 font-semibold text-brand-navy">{c.name}</td>
                  <td className="px-5 py-2.5 font-mono text-brand-blue">{c.official_domain}</td>
                  <td className="px-5 py-2.5 text-slate-600">{c.industry}</td>
                  <td className="px-5 py-2.5">{c.classification}</td>
                  <td className="px-5 py-2.5 text-right">
                    {!c.is_reference_company && (
                      <button
                        type="button"
                        onClick={() => handleDeleteCompany(c.id)}
                        className="inline-flex items-center gap-1 rounded border border-red-200 bg-red-50 px-2 py-0.5 text-red-700"
                      >
                        <Trash2 className="h-3 w-3" /> Delete
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Security Audit Logs */}
      <div className="card-surface p-5 space-y-3">
        <h2 className="text-sm font-bold text-brand-navy">Recent Security Audit Logs</h2>
        <div className="max-h-64 overflow-y-auto space-y-1.5 font-mono text-xs">
          {auditLogs.map((log) => (
            <div
              key={log.id}
              className="flex flex-wrap justify-between gap-2 rounded bg-slate-50 px-3 py-1.5 border border-brand-border"
            >
              <span className="font-semibold text-brand-navy">{log.action}</span>
              <span className="text-slate-500">
                User #{log.user_id ?? "anon"} • {log.status} •{" "}
                {new Date(log.created_at).toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
