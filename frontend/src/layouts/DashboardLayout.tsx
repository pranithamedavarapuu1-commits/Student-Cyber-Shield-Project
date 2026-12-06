import {
  Activity,
  Briefcase,
  Building2,
  CreditCard,
  FileCheck2,
  FileSearch,
  History,
  LayoutDashboard,
  Link2,
  LogOut,
  Menu,
  QrCode,
  Search,
  Settings,
  Shield,
  ShieldAlert,
  ShieldCheck,
  UserCheck,
  User as UserIcon,
  X,
} from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);

  const navItems = [
    { label: "Overview", to: "/dashboard", icon: LayoutDashboard, end: true },
    { label: "Company Search", to: "/dashboard/company-search", icon: Search },
    { label: "Company Verification", to: "/dashboard/company-verify", icon: Building2 },
    { label: "Recruiter Verification", to: "/dashboard/recruiter-verify", icon: UserCheck },
    { label: "Offer Letter Scanner", to: "/dashboard/offer-letter", icon: FileCheck2 },
    { label: "Job Scam Detector", to: "/dashboard/job-detector", icon: Briefcase },
    { label: "UPI Fraud Detector", to: "/dashboard/upi-detector", icon: CreditCard },
    { label: "QR Scanner", to: "/dashboard/qr-scanner", icon: QrCode },
    { label: "URL Scanner", to: "/dashboard/url-scanner", icon: Link2 },
    { label: "Screenshot Analyzer", to: "/dashboard/screenshot-analyzer", icon: FileSearch },
    { label: "Unified Risk Engine", to: "/dashboard/unified-risk", icon: ShieldAlert },
    { label: "Scan History", to: "/dashboard/history", icon: History },
    { label: "Security Reports", to: "/dashboard/reports", icon: Activity },
    { label: "Profile", to: "/dashboard/profile", icon: UserIcon },
    { label: "Privacy & Settings", to: "/dashboard/settings", icon: Settings },
  ];

  if (user?.role === "admin") {
    navItems.push({ label: "Admin Console", to: "/dashboard/admin", icon: ShieldCheck });
  }

  async function handleLogout() {
    await logout();
    navigate("/login");
  }

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    navigate(`/dashboard/history?search=${encodeURIComponent(searchTerm.trim())}`);
  }

  return (
    <div className="min-h-screen bg-brand-bg flex">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-900/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-64 bg-brand-navy text-slate-200 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <Link to="/" className="flex items-center gap-2.5 text-white">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-blue">
              <Shield className="h-4 w-4" />
            </div>
            <span className="text-sm font-bold tracking-tight">Student Cyber Shield</span>
          </Link>
          <button
            type="button"
            className="text-slate-400 hover:text-white lg:hidden"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-brand-blue text-white"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-800 p-3">
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
          >
            <LogOut className="h-4 w-4" />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 border-b border-brand-border bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button
                type="button"
                className="rounded-lg border border-brand-border p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open sidebar"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div>
                <p className="text-sm font-semibold text-brand-navy">
                  Welcome back, {user?.full_name || "Student"}
                </p>
                <p className="text-xs text-slate-500 hidden sm:block">{user?.college_name}</p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <form onSubmit={handleSearchSubmit} className="hidden md:flex items-center relative">
                <Search className="h-4 w-4 text-slate-400 absolute left-3" />
                <input
                  type="text"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  placeholder="Search scan history..."
                  className="w-56 rounded-lg border border-brand-border bg-brand-bg pl-9 pr-3 py-1.5 text-sm text-brand-text focus:border-brand-blue focus:outline-none"
                />
              </form>

              <div className="relative">
                <button
                  type="button"
                  onClick={() => setNotifOpen((p) => !p)}
                  className="rounded-lg border border-brand-border bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Notifications
                </button>
                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-72 rounded-xl border border-brand-border bg-white p-4 shadow-lg z-50">
                    <p className="text-xs font-semibold text-brand-navy">Security Reminders</p>
                    <p className="mt-1.5 text-xs text-slate-600">
                      Never enter your UPI PIN to receive internship stipends or refunds. Use the
                      Unified Risk Engine before paying any fee.
                    </p>
                  </div>
                )}
              </div>

              <Link
                to="/dashboard/settings"
                className="hidden sm:inline-flex rounded-lg border border-brand-border bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Settings
              </Link>

              <Link
                to="/dashboard/profile"
                className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-soft text-xs font-bold text-brand-blue"
                title={user?.email}
              >
                {(user?.full_name || "S").charAt(0).toUpperCase()}
              </Link>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
