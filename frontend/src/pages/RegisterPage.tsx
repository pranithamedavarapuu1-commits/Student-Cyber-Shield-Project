import { AlertCircle, CheckCircle2, Shield } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Footer } from "../components/Footer";
import { Navbar } from "../components/Navbar";
import { useAuth } from "../context/AuthContext";
import { api } from "../services/api";
import type { AuthResponse } from "../types";

export function RegisterPage() {
  const navigate = useNavigate();
  const { setSession } = useAuth();

  const [form, setForm] = useState({
    full_name: "",
    email: "",
    mobile_number: "",
    college_name: "",
    password: "",
    confirm_password: "",
    accepted_terms: false,
  });

  const [step, setStep] = useState<"form" | "otp">("form");
  const [otpCode, setOtpCode] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setStatusMessage("");

    if (form.password !== form.confirm_password) {
      setError("Passwords do not match.");
      return;
    }
    if (!form.accepted_terms) {
      setError("You must accept the Terms and Conditions.");
      return;
    }

    setLoading(true);
    try {
      const res = await api.post<AuthResponse>("/auth/register", form);
      if (res.requires_otp) {
        setStatusMessage(res.message);
        setStep("otp");
      } else if (res.access_token && res.user) {
        setSession(res.access_token, res.user);
        navigate("/dashboard");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.post<AuthResponse>("/auth/verify-otp", {
        target: form.email,
        otp: otpCode.trim(),
        purpose: "register_email",
      });
      if (res.access_token && res.user) {
        setSession(res.access_token, res.user);
        navigate("/dashboard");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP verification failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleResendOtp() {
    setError("");
    setStatusMessage("");
    try {
      const res = await api.post<{ sent: boolean; message: string }>("/auth/send-otp", {
        target: form.email,
        channel: "email",
        purpose: "register_email",
      });
      if (res.sent) {
        setStatusMessage(res.message);
      } else {
        setError(res.message);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resend OTP.");
    }
  }

  return (
    <div className="min-h-screen flex flex-col bg-brand-bg">
      <Navbar />

      <div className="flex-1 flex items-center justify-center px-4 py-12">
        <div className="card-surface w-full max-w-lg p-8">
          <div className="flex items-center gap-2.5 text-brand-navy">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-blue text-white">
              <Shield className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold">Create Your Student Account</h1>
              <p className="text-xs text-slate-500">
                Protected by Argon2 hashing &amp; OTP verification
              </p>
            </div>
          </div>

          {error && (
            <div className="mt-5 flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {statusMessage && (
            <div className="mt-5 flex items-start gap-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">
              <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{statusMessage}</span>
            </div>
          )}

          {step === "form" ? (
            <form onSubmit={handleRegister} className="mt-6 space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Full Name</label>
                <input
                  type="text"
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  placeholder="Aarav Sharma"
                  className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Email Address
                  </label>
                  <input
                    type="email"
                    required
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    placeholder="student@college.edu"
                    className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Mobile Number
                  </label>
                  <input
                    type="tel"
                    required
                    value={form.mobile_number}
                    onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
                    placeholder="+919876543210"
                    className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">College Name</label>
                <input
                  type="text"
                  required
                  value={form.college_name}
                  onChange={(e) => setForm({ ...form, college_name: e.target.value })}
                  placeholder="National Institute of Technology"
                  className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Password</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={form.password}
                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                    placeholder="Min 8 chars + symbol"
                    className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Confirm Password
                  </label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={form.confirm_password}
                    onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
                    placeholder="Re-enter password"
                    className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                  />
                </div>
              </div>

              <p className="text-[11px] text-slate-500">
                Password must include uppercase, lowercase, a digit, and a special character.
              </p>

              <label className="flex items-start gap-2.5 text-xs text-slate-600 cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.accepted_terms}
                  onChange={(e) => setForm({ ...form, accepted_terms: e.target.checked })}
                  className="mt-0.5 rounded border-brand-border text-brand-blue"
                />
                <span>
                  I accept the{" "}
                  <Link to="/terms" className="text-brand-blue font-semibold hover:underline">
                    Terms and Conditions
                  </Link>{" "}
                  and{" "}
                  <Link to="/privacy" className="text-brand-blue font-semibold hover:underline">
                    Privacy Policy
                  </Link>
                  .
                </span>
              </label>

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-brand-blue py-3 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
              >
                {loading ? "Creating Account..." : "Create Account"}
              </button>
            </form>
          ) : (
            <form onSubmit={handleVerifyOtp} className="mt-6 space-y-4">
              <p className="text-sm text-slate-600">
                Enter the 6-digit verification code sent to <strong>{form.email}</strong>.
              </p>
              <input
                type="text"
                required
                maxLength={6}
                pattern="\d{6}"
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value)}
                placeholder="6-digit OTP"
                className="w-full rounded-lg border border-brand-border px-4 py-3 text-center font-mono text-lg tracking-widest focus:border-brand-blue focus:outline-none"
              />
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-brand-blue py-3 text-sm font-semibold text-white hover:bg-blue-700"
              >
                {loading ? "Verifying..." : "Verify Email & Continue"}
              </button>
              <button
                type="button"
                onClick={handleResendOtp}
                className="w-full text-xs font-semibold text-brand-blue hover:underline"
              >
                Resend Verification OTP
              </button>
            </form>
          )}

          <p className="mt-6 text-center text-xs text-slate-600">
            Already have an account?{" "}
            <Link to="/login" className="font-semibold text-brand-blue hover:underline">
              Log in here
            </Link>
          </p>
        </div>
      </div>

      <Footer />
    </div>
  );
}
