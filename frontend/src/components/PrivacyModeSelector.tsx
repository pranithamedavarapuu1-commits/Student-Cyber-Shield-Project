import { Lock, Server } from "lucide-react";
import type { PrivacyMode } from "../types";

interface PrivacyModeSelectorProps {
  mode: PrivacyMode;
  onChange: (mode: PrivacyMode) => void;
}

export function PrivacyModeSelector({ mode, onChange }: PrivacyModeSelectorProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <p className="text-xs font-bold uppercase tracking-wider text-slate-600">
          Select Document Privacy &amp; Encryption Mode
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        <button
          type="button"
          onClick={() => onChange("secure_ai")}
          className={`text-left rounded-xl border p-4 transition-all ${
            mode === "secure_ai"
              ? "border-brand-blue bg-brand-soft/40 shadow-sm"
              : "border-brand-border bg-white hover:border-blue-300"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-2 text-sm font-bold text-brand-navy">
              <Server className="h-4 w-4 text-brand-blue" />
              Mode A: Secure AI Analysis
            </span>
            <span className="rounded bg-brand-soft px-2 py-0.5 text-[10px] font-bold text-brand-blue">
              AES-256-GCM At Rest
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-600 leading-relaxed">
            Enables full server-side OCR, QR decoding, TF-IDF AI classification, and 50-company
            verification. Uploaded files &amp; reports are encrypted at rest with AES-256-GCM
            (keys managed separately from the DB). <strong>Disclosure:</strong> The authorized
            backend processes readable content in memory during analysis—not strict E2EE against
            the server.
          </p>
        </button>

        <button
          type="button"
          onClick={() => onChange("strict_e2ee")}
          className={`text-left rounded-xl border p-4 transition-all ${
            mode === "strict_e2ee"
              ? "border-brand-blue bg-brand-soft/40 shadow-sm"
              : "border-brand-border bg-white hover:border-blue-300"
          }`}
        >
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-2 text-sm font-bold text-brand-navy">
              <Lock className="h-4 w-4 text-brand-success" />
              Mode B: Strict End-to-End Encryption
            </span>
            <span className="rounded bg-green-100 px-2 py-0.5 text-[10px] font-bold text-green-800">
              Zero-Knowledge Server
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-600 leading-relaxed">
            Your browser encrypts the document locally using{" "}
            <strong>X25519 + HKDF-SHA-256 + AES-256-GCM</strong> before upload and keeps the
            decryption key exclusively on your device. Only ciphertext is stored on the server;
            local text analysis runs in-browser (note: server-side binary OCR is disabled in this
            mode).
          </p>
        </button>
      </div>
    </div>
  );
}
