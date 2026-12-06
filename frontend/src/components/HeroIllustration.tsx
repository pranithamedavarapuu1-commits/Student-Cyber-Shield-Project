import { CheckCircle2, Lock, QrCode, ShieldCheck, AlertOctagon } from "lucide-react";

export function HeroIllustration() {
  return (
    <div className="relative mx-auto w-full max-w-lg">
      <div className="rounded-2xl border border-brand-border bg-white p-6 shadow-lg">
        <div className="flex items-center justify-between border-b border-brand-border pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-blue text-white">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-brand-blue">
                Unified AI Risk Engine
              </p>
              <p className="text-sm font-bold text-brand-navy">Live Threat Inspection</p>
            </div>
          </div>
          <span className="rounded-full bg-red-50 border border-red-200 px-3 py-1 text-xs font-bold text-red-700">
            94 / 100 CRITICAL
          </span>
        </div>

        <div className="mt-5 space-y-3">
          <div className="flex items-center justify-between rounded-xl border border-brand-border bg-brand-bg p-3.5">
            <div className="flex items-center gap-3">
              <AlertOctagon className="h-5 w-5 text-brand-danger" />
              <div>
                <p className="text-sm font-semibold text-brand-navy">Job Offer Module</p>
                <p className="text-xs text-slate-500">Upfront ₹1,499 registration fee flagged</p>
              </div>
            </div>
            <span className="font-mono text-sm font-bold text-brand-danger">85/100</span>
          </div>

          <div className="flex items-center justify-between rounded-xl border border-brand-border bg-brand-bg p-3.5">
            <div className="flex items-center gap-3">
              <QrCode className="h-5 w-5 text-brand-warning" />
              <div>
                <p className="text-sm font-semibold text-brand-navy">UPI & QR Module</p>
                <p className="text-xs text-slate-500">Suspicious collect/PIN request pattern</p>
              </div>
            </div>
            <span className="font-mono text-sm font-bold text-brand-danger">95/100</span>
          </div>

          <div className="flex items-center justify-between rounded-xl border border-brand-border bg-brand-bg p-3.5">
            <div className="flex items-center gap-3">
              <Lock className="h-5 w-5 text-brand-blue" />
              <div>
                <p className="text-sm font-semibold text-brand-navy">URL Phishing Check</p>
                <p className="text-xs text-slate-500">Unverified domain &amp; missing HTTPS</p>
              </div>
            </div>
            <span className="font-mono text-sm font-bold text-orange-600">80/100</span>
          </div>
        </div>

        <div className="mt-5 flex items-center justify-between rounded-xl bg-brand-navy px-4 py-3 text-white">
          <div className="flex items-center gap-2 text-xs font-medium">
            <CheckCircle2 className="h-4 w-4 text-green-400" />
            <span>Explainable AI Output &amp; Safety Guidance</span>
          </div>
          <span className="font-mono text-xs text-brand-soft">ILLUSTRATIVE</span>
        </div>
      </div>
    </div>
  );
}
