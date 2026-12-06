import { CheckCircle2, Download, KeyRound, Lock, Settings, Trash2, User as UserIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { api, getStoredToken } from "../services/api";
import { getOrCreateDeviceX25519KeyPair } from "../services/e2eeCrypto";
import type { OTPConfig, VaultDocument } from "../types";

export function ProfileSettingsPage({ tab = "profile" }: { tab?: "profile" | "settings" }) {
  const { user, refreshProfile } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || "");
  const [collegeName, setCollegeName] = useState(user?.college_name || "");
  const [mobileNumber, setMobileNumber] = useState(user?.mobile_number || "");
  const [otpConfig, setOtpConfig] = useState<OTPConfig | null>(null);
  const [vaultDocs, setVaultDocs] = useState<VaultDocument[]>([]);
  const [devicePubKey, setDevicePubKey] = useState("");
  const [feedbackMsg, setFeedbackMsg] = useState("");
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [savedMsg, setSavedMsg] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.get<OTPConfig>("/auth/otp-config").then(setOtpConfig).catch(() => {});
    api.get<VaultDocument[]>("/documents").then(setVaultDocs).catch(() => {});
    const pair = getOrCreateDeviceX25519KeyPair();
    setDevicePubKey(pair.publicKeyB64);
  }, []);

  async function handleDownloadDoc(doc: VaultDocument) {
    const token = getStoredToken();
    const res = await fetch(`/api/document/${doc.id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      credentials: "include",
    });
    if (!res.ok) {
      setError("Could not download document.");
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = doc.privacy_mode === "strict_e2ee" ? `${doc.original_filename}.enc` : doc.original_filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function handleDeleteDoc(id: number) {
    try {
      await api.delete(`/document/${id}`);
      setVaultDocs((prev) => prev.filter((d) => d.id !== id));
      setSavedMsg("Encrypted document securely overwritten and deleted.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  }

  async function handleProfileSave(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSavedMsg("");
    try {
      await api.patch("/auth/me", {
        full_name: fullName,
        college_name: collegeName,
        mobile_number: mobileNumber,
      });
      await refreshProfile();
      setSavedMsg("Profile updated successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update profile.");
    }
  }

  async function handleFeedbackSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setSavedMsg("");
    try {
      await api.post("/feedback", {
        rating: feedbackRating,
        category: "product_feedback",
        message: feedbackMsg,
      });
      setFeedbackMsg("");
      setSavedMsg("Thank you! Your feedback has been submitted.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Feedback submission failed.");
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-brand-navy">
          {tab === "settings" ? (
            <Settings className="h-6 w-6 text-brand-blue" />
          ) : (
            <UserIcon className="h-6 w-6 text-brand-blue" />
          )}
          {tab === "settings" ? "Account & OTP Settings" : "Student Profile"}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Manage your account details, verification channels, and security feedback.
        </p>
      </div>

      {savedMsg && (
        <div className="flex items-center gap-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800">
          <CheckCircle2 className="h-4 w-4" />
          <span>{savedMsg}</span>
        </div>
      )}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <form onSubmit={handleProfileSave} className="card-surface p-6 space-y-4">
        <h2 className="text-sm font-bold text-brand-navy">Personal &amp; Campus Details</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Email (Read-Only)</label>
            <input
              type="email"
              disabled
              value={user?.email || ""}
              className="mt-1 w-full rounded-lg border border-brand-border bg-slate-50 px-3.5 py-2 text-sm text-slate-500"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">Mobile Number</label>
            <input
              type="text"
              value={mobileNumber}
              onChange={(e) => setMobileNumber(e.target.value)}
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700">College Name</label>
            <input
              type="text"
              value={collegeName}
              onChange={(e) => setCollegeName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-brand-border px-3.5 py-2 text-sm"
            />
          </div>
        </div>
        <button
          type="submit"
          className="rounded-xl bg-brand-blue px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
        >
          Save Profile
        </button>
      </form>

      {otpConfig && (
        <div className="card-surface p-6 space-y-3">
          <h2 className="text-sm font-bold text-brand-navy">OTP Verification Provider Status</h2>
          <div className="grid gap-3 sm:grid-cols-2 text-xs">
            <div className="rounded-lg border border-brand-border bg-brand-bg p-3">
              <p className="font-semibold text-brand-navy">Email OTP</p>
              <p className="mt-1 text-slate-600">
                Status:{" "}
                <span className="font-semibold">
                  {otpConfig.email_otp_configured
                    ? `Configured (${otpConfig.email_provider})`
                    : "Not Configured"}
                </span>
              </p>
            </div>
            <div className="rounded-lg border border-brand-border bg-brand-bg p-3">
              <p className="font-semibold text-brand-navy">Mobile SMS OTP (Twilio)</p>
              <p className="mt-1 text-slate-600">
                Status:{" "}
                <span className="font-semibold">
                  {otpConfig.sms_otp_configured
                    ? `Configured (${otpConfig.sms_provider})`
                    : "Not Configured"}
                </span>
              </p>
            </div>
          </div>
        </div>
      )}

      <div className="card-surface p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-sm font-bold text-brand-navy">
            <Lock className="h-4 w-4 text-brand-blue" />
            Encrypted Document Vault ({vaultDocs.length})
          </h2>
          {devicePubKey && (
            <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-2.5 py-1 font-mono text-[10px] text-slate-600">
              <KeyRound className="h-3 w-3 text-brand-success" />
              Device X25519 Key: {devicePubKey.slice(0, 14)}...
            </span>
          )}
        </div>
        {vaultDocs.length === 0 ? (
          <p className="text-xs text-slate-500">
            No encrypted documents stored yet. Upload an offer letter in the Offer Letter Scanner.
          </p>
        ) : (
          <div className="space-y-2.5">
            {vaultDocs.map((doc) => (
              <div
                key={doc.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-brand-border bg-brand-bg p-3 text-xs"
              >
                <div>
                  <p className="font-bold text-brand-navy">{doc.original_filename}</p>
                  <p className="text-slate-500">
                    {doc.privacy_mode === "strict_e2ee"
                      ? "Mode B: Strict E2EE (Server cannot decrypt)"
                      : "Mode A: Secure AI (AES-256-GCM at rest)"}{" "}
                    • {(doc.file_size / 1024).toFixed(1)} KB
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => handleDownloadDoc(doc)}
                    className="inline-flex items-center gap-1 rounded border border-brand-border bg-white px-2.5 py-1 font-semibold hover:bg-slate-50"
                  >
                    <Download className="h-3.5 w-3.5 text-brand-blue" />
                    {doc.privacy_mode === "strict_e2ee" ? "Ciphertext (.enc)" : "Download"}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteDoc(doc.id)}
                    className="inline-flex items-center gap-1 rounded border border-red-200 bg-red-50 px-2.5 py-1 font-semibold text-red-700 hover:bg-red-100"
                  >
                    <Trash2 className="h-3.5 w-3.5" /> Secure Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <form onSubmit={handleFeedbackSubmit} className="card-surface p-6 space-y-4">
        <h2 className="text-sm font-bold text-brand-navy">Submit Security Feedback</h2>
        <div className="flex items-center gap-3 text-xs">
          <label className="font-semibold text-slate-700">Rating:</label>
          <select
            value={feedbackRating}
            onChange={(e) => setFeedbackRating(Number(e.target.value))}
            className="rounded border border-brand-border px-2 py-1"
          >
            {[5, 4, 3, 2, 1].map((n) => (
              <option key={n} value={n}>
                {n} / 5
              </option>
            ))}
          </select>
        </div>
        <textarea
          required
          rows={3}
          value={feedbackMsg}
          onChange={(e) => setFeedbackMsg(e.target.value)}
          placeholder="Share accuracy feedback or report a new scam pattern..."
          className="w-full rounded-lg border border-brand-border p-3 text-sm"
        />
        <button
          type="submit"
          className="rounded-xl border border-brand-border bg-white px-5 py-2 text-sm font-semibold text-brand-navy hover:bg-slate-50"
        >
          Send Feedback
        </button>
      </form>
    </div>
  );
}
