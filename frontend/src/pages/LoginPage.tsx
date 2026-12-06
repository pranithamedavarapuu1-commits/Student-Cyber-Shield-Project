import { AlertCircle, CheckCircle2, Shield } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Footer } from "../components/Footer";
import { Navbar } from "../components/Navbar";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import type { AuthResponse, OTPConfig, OTPDeliveryStatus } from "../types";

export function LoginPage() {
  const navigate = useNavigate();
  const { setSession } = useAuth();

  const [mode, setMode] = useState<"login" | "login_otp" | "forgot" | "reset">("login");
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [requireOtp, setRequireOtp] = useState(false);
  const [emailOtpAvailable, setEmailOtpAvailable] = useState(false);

  useEffect(() => {
    api
      .get<OTPConfig>("/auth/otp-config")
      .then((cfg) => setEmailOtpAvailable(cfg.email_otp_configured))
      .catch(() => {});
  }, []);

  const [resetEmail, setResetEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const res = await api.post<AuthResponse>("/auth/login", {
        identifier,
        password,
        remember_me: rememberMe,
        require_email_otp: requireOtp,
      });
      if (res.requires_otp) {
        setInfo(res.message);
        setMode("login_otp");
      } else if (res.access_token && res.user) {
        setSession(res.access_token, res.user);
        navigate("/dashboard");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleVerifyLoginOtp(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post<AuthResponse>("/auth/verify-otp", {
        target: identifier,
        otp: otp.trim(),
        purpose: "login",
        remember_me: rememberMe,
      });
      if (res.access_token && res.user) {
        setSession(res.access_token, res.user);
        navigate("/dashboard");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid OTP.");
    } finally {
      setLoading(false);
    }
  }

  async function handleForgot(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const res = await api.post<OTPDeliveryStatus>("/auth/forgot-password", {
        email: resetEmail,
      });
      if (!res.configured || !res.sent) {
        setError(res.message);
      } else {
        setInfo(res.message);
        setMode("reset");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleReset(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setInfo("");
    setLoading(true);
    try {
      const res = await api.post<{ message: string }>("/auth/reset-password", {
        email: resetEmail,
        otp: otp.trim(),
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setInfo(res.message);
      setMode("login");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password reset failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-brand-bg">
      <Navbar />

      <div className="flex-1 flex items-center justify-center px-4 py-12">
        <div className="card-surface w-full max-w-md p-8">
          <div className="flex items-center gap-2.5 text-brand-navy">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-blue text-white">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold">
                {mode === "forgot" || mode === "reset"
                  ? "Reset Your Password"
                  : "Sign In to Cyber Shield"}
              </h1>
              <p className="text-xs text-slate-500">Access your protected threat scanner dashboard</p>
            </div>
          </div>

          {error && (
            <div className="mt-5 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {info && (
            <div className="mt-5 flex items-start gap-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">
              <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{info}</span>
            </div>
          )}

          {mode === "login" && (
            <form onSubmit={handleLogin} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Email or Mobile Number
                </label>
                <input
                  type="text"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="student@college.edu or +919876543210"
                  className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Password</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
              </div>

              <div className="flex items-center justify-between text-xs">
                <label className="flex items-center gap-2 text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="rounded border-brand-border text-brand-blue"
                  />
                  <span>Remember Me</span>
                </label>
                <button
                  type="button"
                  onClick={() => {
                    setError("");
                    setInfo("");
                    setMode("forgot");
                  }}
                  className="font-semibold text-brand-blue hover:underline"
                >
                  Forgot Password?
                </button>
              </div>

              {emailOtpAvailable && (
                <label className="flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={requireOtp}
                    onChange={(e) => setRequireOtp(e.target.checked)}
                    className="rounded border-brand-border text-brand-blue"
                  />
                  <span>Verify with Email OTP</span>
                </label>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-brand-blue py-3 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
              >
                {loading ? "Signing In..." : "Login"}
              </button>
            </form>
          )}

          {mode === "login_otp" && (
            <form onSubmit={handleVerifyLoginOtp} className="mt-6 space-y-4">
              <input
                type="text"
                required
                maxLength={6}
                pattern="\d{6}"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                placeholder="Enter 6-digit Email OTP"
                className="w-full rounded-lg border border-brand-border px-4 py-3 text-center font-mono text-lg tracking-widest focus:border-brand-blue focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-brand-blue py-3 text-sm font-semibold text-white hover:bg-blue-700"
              >
                {loading ? "Verifying..." : "Verify & Sign In"}
              </button>
            </form>
          )}

          {mode === "forgot" && (
            <form onSubmit={handleForgot} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Registered Email Address
                </label>
                <input
                  type="email"
                  required
                  value={resetEmail}
                  onChange={(e) => setResetEmail(e.target.value)}
                  placeholder="student@college.edu"
                  className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-brand-blue py-3 text-sm font-semibold text-white hover:bg-blue-700"
              >
                {loading ? "Sending..." : "Send Reset OTP"}
              </button>
              <button
                type="button"
                onClick={() => setMode("login")}
                className="w-full text-xs font-semibold text-slate-600 hover:underline"
              >
                Back to Login
              </button>
            </form>
          )}

          {mode === "reset" && (
            <form onSubmit={handleReset} className="mt-6 space-y-4">
              <input
                type="text"
                required
                maxLength={6}
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                placeholder="6-digit OTP"
                className="w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
              />
              <input
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="New strong password"
                className="w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
              />
              <input
                type="password"
                required
                minLength={8}
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Confirm new password"
                className="w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-brand-blue py-3 text-sm font-semibold text-white hover:bg-blue-700"
              >
                Reset Password
              </button>
            </form>
          )}

          <p className="mt-6 text-center text-xs text-slate-600">
            New to Student Cyber Shield?{" "}
            <Link to="/register" className="font-semibold text-brand-blue hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>

      <Footer />
    </div>
  );
}
