import {
  AlertTriangle,
  ArrowRight,
  Briefcase,
  CreditCard,
  Globe,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../services/api";
import type { DashboardStats, ScanHistoryItem } from "../types";

export function DashboardOverviewPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [activity, setActivity] = useState<ScanHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      api.get<DashboardStats>("/dashboard/stats"),
      api.get<ScanHistoryItem[]>("/dashboard/activity?limit=8"),
    ])
      .then(([s, a]) => {
        setStats(s);
        setActivity(a);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load dashboard.");
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="card-surface p-8 text-center text-sm text-slate-500">
        Loading your security dashboard...
      </div>
    );
  }

  if (error || !stats) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        {error || "Unable to load dashboard data."}
      </div>
    );
  }

  const statCards = [
    {
      label: "Total Scans",
      value: stats.total_scans,
      icon: ShieldCheck,
      tone: "text-brand-blue bg-brand-soft",
    },
    {
      label: "Company Verification",
      value: stats.company_verification_scans ?? 0,
      icon: ShieldCheck,
      tone: "text-indigo-700 bg-indigo-50",
    },
    {
      label: "Job Offer Scans",
      value: stats.job_offer_scans ?? stats.suspicious_job_offers,
      icon: Briefcase,
      tone: "text-orange-700 bg-orange-50",
    },
    {
      label: "UPI Scans",
      value: stats.upi_scans ?? stats.payment_scam_warnings,
      icon: CreditCard,
      tone: "text-amber-700 bg-amber-50",
    },
    {
      label: "Suspicious Results",
      value: stats.suspicious_results ?? 0,
      icon: AlertTriangle,
      tone: "text-amber-800 bg-amber-50",
    },
    {
      label: "High-Risk Results",
      value: stats.high_risk_results ?? stats.recent_alerts_count,
      icon: ShieldAlert,
      tone: "text-red-700 bg-red-50",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-brand-navy">Security Overview</h1>
          <p className="text-sm text-slate-600">
            Real-time metrics derived directly from your personal scan database.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/dashboard/job-detector"
            className="rounded-lg bg-brand-blue px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            + Scan Job Offer
          </Link>
          <Link
            to="/dashboard/upi-detector"
            className="rounded-lg border border-brand-border bg-white px-4 py-2 text-xs font-semibold text-brand-navy hover:bg-slate-50"
          >
            + Scan UPI / Payment
          </Link>
        </div>
      </div>

      {stats.is_empty_account && (
        <div className="rounded-xl border border-blue-200 bg-brand-soft/60 p-5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <AlertTriangle className="h-5 w-5 text-brand-blue shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-brand-navy">
                Your account has 0 scans recorded yet
              </p>
              <p className="text-xs text-slate-700 mt-0.5">
                All counters reflect your real scan history. Submit a job offer, UPI payment
                request, QR code, URL, or screenshot to generate your first security report.
              </p>
            </div>
          </div>
          <Link
            to="/dashboard/unified-risk"
            className="inline-flex items-center gap-1.5 rounded-lg bg-brand-navy px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Run Unified Scan <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      )}

      {/* Stat Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {statCards.map((card) => {
          const Icon = card.icon;
          return (
            <div key={card.label} className="card-surface p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500">{card.label}</span>
                <div className={`flex h-8 w-8 items-center justify-center rounded-lg ${card.tone}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <p className="mt-3 text-2xl font-extrabold text-brand-navy">{card.value}</p>
            </div>
          );
        })}
      </div>

      {/* Charts Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card-surface p-5">
          <h2 className="text-sm font-bold text-brand-navy">Weekly Scan Activity (Last 7 Days)</h2>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.weekly_activity}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="scans" name="Total Scans" fill="#2563EB" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-bold text-brand-navy">Risk Distribution</h2>
          <div className="mt-4 h-64">
            {stats.total_scans === 0 ? (
              <div className="flex h-full items-center justify-center text-xs text-slate-400">
                No scan data yet — run a scan to view risk distribution.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={stats.risk_distribution.filter((d) => d.value > 0)}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label
                  >
                    {stats.risk_distribution
                      .filter((d) => d.value > 0)
                      .map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-bold text-brand-navy">Job Fraud Detection Trend</h2>
          <div className="mt-4 h-60">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={stats.job_fraud_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="flagged" name="High/Critical" stroke="#DC2626" strokeWidth={2} />
                <Line type="monotone" dataKey="low_risk" name="Low/Medium" stroke="#16A34A" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-5">
          <h2 className="text-sm font-bold text-brand-navy">UPI Scam Detection Trend</h2>
          <div className="mt-4 h-60">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={stats.upi_scam_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="flagged" name="High/Critical" stroke="#F59E0B" strokeWidth={2} />
                <Line type="monotone" dataKey="low_risk" name="Low/Medium" stroke="#2563EB" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recent Activity Table */}
      <div className="card-surface overflow-hidden">
        <div className="flex items-center justify-between border-b border-brand-border px-6 py-4">
          <h2 className="text-sm font-bold text-brand-navy">Recent Scan Activity</h2>
          <Link to="/dashboard/history" className="text-xs font-semibold text-brand-blue hover:underline">
            View Full History →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-brand-bg text-xs uppercase text-slate-500">
              <tr>
                <th className="px-6 py-3">Date</th>
                <th className="px-6 py-3">Scan Type</th>
                <th className="px-6 py-3">Submitted Item</th>
                <th className="px-6 py-3">Risk Score</th>
                <th className="px-6 py-3">Status</th>
                <th className="px-6 py-3">View Report</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-brand-border">
              {activity.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-8 text-center text-xs text-slate-500">
                    No scans recorded yet. Submit a job offer, UPI request, URL, or QR code to get started.
                  </td>
                </tr>
              ) : (
                activity.map((row) => (
                  <tr key={row.id} className="hover:bg-slate-50">
                    <td className="px-6 py-3.5 text-xs text-slate-600 whitespace-nowrap">
                      {new Date(row.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-3.5 text-xs font-semibold uppercase text-brand-navy">
                      {row.scan_type}
                    </td>
                    <td className="px-6 py-3.5 text-xs text-slate-700 max-w-xs truncate">
                      {row.submitted_summary}
                    </td>
                    <td className="px-6 py-3.5 font-mono text-xs font-bold text-brand-navy">
                      {row.combined_risk_score}/100
                    </td>
                    <td className="px-6 py-3.5 text-xs">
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
                    <td className="px-6 py-3.5 text-xs">
                      <Link
                        to={`/dashboard/history?selected=${row.id}`}
                        className="font-semibold text-brand-blue hover:underline"
                      >
                        View Report
                      </Link>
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
