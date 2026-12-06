import {
  Briefcase,
  Building2,
  Cpu,
  CreditCard,
  Globe,
  Play,
  QrCode,
  Rocket,
  ShieldAlert,
  Target,
  TrendingUp,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Footer } from "../components/Footer";
import { Navbar } from "../components/Navbar";
import { RiskResultPanel } from "../components/RiskResultPanel";
import { api } from "../services/api";
import type { DemoSample, UnifiedRiskResult } from "../types";

interface DemoAnalyzePayload {
  is_demo: boolean;
  sample: DemoSample;
  unified_result: UnifiedRiskResult;
}

export function ImpactPage() {
  const [samples, setSamples] = useState<DemoSample[]>([]);
  const [notice, setNotice] = useState("");
  const [selectedId, setSelectedId] = useState<DemoSample["id"]>("fake_internship");
  const [running, setRunning] = useState(false);
  const [demoResult, setDemoResult] = useState<DemoAnalyzePayload | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<{ demo_mode: boolean; notice: string; samples: DemoSample[] }>("/demo/samples")
      .then((res) => {
        setSamples(res.samples);
        setNotice(res.notice);
      })
      .catch(() => {
        setError("Could not load interactive demo samples from backend.");
      });
  }, []);

  async function runDemo(sampleId: DemoSample["id"]) {
    setSelectedId(sampleId);
    setRunning(true);
    setError("");
    try {
      const res = await api.post<DemoAnalyzePayload>("/demo/analyze", { sample_id: sampleId });
      setDemoResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Demo scan failed.");
    } finally {
      setRunning(false);
    }
  }

  const icons: Record<string, typeof Briefcase> = {
    fake_internship: Briefcase,
    upi_scam: CreditCard,
    suspicious_qr: QrCode,
    phishing_url: Globe,
  };

  return (
    <div className="min-h-screen flex flex-col bg-brand-bg text-brand-text">
      <Navbar />

      <main className="flex-1 mx-auto max-w-7xl w-full px-4 py-12 sm:px-6 lg:px-8 space-y-12">
        <div className="rounded-2xl bg-brand-navy p-8 sm:p-10 text-white">
          <span className="inline-block rounded-full bg-brand-blue px-3 py-1 text-xs font-semibold">
            OUR IMPACT &amp; INVESTOR PRESENTATION
          </span>
          <h1 className="mt-4 text-3xl sm:text-4xl font-extrabold tracking-tight">
            Protecting India&apos;s College Talent From Employment &amp; UPI Fraud
          </h1>
          <p className="mt-3 max-w-3xl text-sm sm:text-base text-slate-300">
            Student Cyber Shield unites AI text classification, payment pattern analysis, OpenCV QR
            inspection, and explainable risk scoring in one student-first defence platform.
          </p>
        </div>

        {/* 1-5 Narrative Sections */}
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {[
            {
              icon: ShieldAlert,
              title: "1. The Problem",
              body: "Job seekers and college interns are heavily targeted by fake offer letters requesting upfront registration fees, laptop deposits, and deceptive UPI collect/QR links.",
            },
            {
              icon: Target,
              title: "2. Why Students Are Vulnerable",
              body: "First-time applicants often lack benchmarks for corporate hiring norms, respond under urgency during placement season, and transact rapidly via mobile UPI apps.",
            },
            {
              icon: Briefcase,
              title: "3. Our Solution",
              body: "Two dedicated detection engines (Job Scam & UPI Payment Fraud) fused with URL, QR, and OCR analysis deliver instant 0–100 risk estimates before any money is sent.",
            },
            {
              icon: Cpu,
              title: "4. How AI Works",
              body: "Reproducible TF-IDF n-gram + Logistic Regression classifiers evaluate linguistic scam patterns alongside structured domain/UPI heuristics and cross-module synergy.",
            },
            {
              icon: Globe,
              title: "5. Our Technology",
              body: "React + TypeScript + Tailwind frontend, FastAPI + PostgreSQL + Alembic backend, Scikit-learn ML pipelines, OpenCV QR decoding, and Tesseract/OCR text extraction.",
            },
            {
              icon: TrendingUp,
              title: "7. Future Scope & 8. Business Model",
              body: "Campus B2B placement-cell licensing, freemium student accounts, browser/WhatsApp assistant extensions, and anonymized threat feeds for fintech & university partners.",
            },
          ].map((card) => {
            const Icon = card.icon;
            return (
              <div key={card.title} className="card-surface p-6">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-soft text-brand-blue">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="mt-4 text-lg font-bold text-brand-navy">{card.title}</h2>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{card.body}</p>
              </div>
            );
          })}
        </div>

        {/* 6. Interactive Product Showcase */}
        <section className="card-surface p-6 sm:p-8 border border-brand-border">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-brand-border pb-4">
            <div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-brand-soft px-3 py-1 text-xs font-bold text-brand-blue">
                LIVE AI THREAT ANALYSIS
              </span>
              <h2 className="mt-2 text-2xl font-bold text-brand-navy">
                6. Interactive Product Demonstration
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                Select a real-world threat scenario below to execute our live AI detection modules
                and inspect the explainable Unified Risk Engine output.
              </p>
            </div>
          </div>

          {error && (
            <div className="mt-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {samples.map((s) => {
              const Icon = icons[s.id] || ShieldAlert;
              const isSelected = selectedId === s.id;
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => runDemo(s.id)}
                  className={`text-left rounded-xl border p-4 transition-all ${
                    isSelected
                      ? "border-brand-blue bg-brand-soft/40 shadow-sm"
                      : "border-brand-border bg-white hover:border-blue-300"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <Icon className="h-5 w-5 text-brand-blue" />
                    <span className="text-[10px] font-bold uppercase tracking-wider text-brand-blue bg-brand-soft px-2 py-0.5 rounded">
                      Scenario
                    </span>
                  </div>
                  <p className="mt-3 text-sm font-bold text-brand-navy">{s.title}</p>
                  <span className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-brand-blue">
                    <Play className="h-3 w-3" /> Run Live AI Scan
                  </span>
                </button>
              );
            })}
          </div>

          {running && (
            <div className="mt-6 rounded-xl bg-slate-50 p-6 text-center text-sm text-slate-600">
              Running live AI detection modules...
            </div>
          )}

          {demoResult && !running && (
            <div className="mt-6 space-y-4">
              <RiskResultPanel
                title={`Threat Assessment: ${demoResult.sample.title}`}
                score={demoResult.unified_result.combined_risk_score}
                category={demoResult.unified_result.risk_category}
                moduleScores={demoResult.unified_result.module_scores}
                indicators={demoResult.unified_result.detected_indicators}
                explanation={demoResult.unified_result.explanation}
                recommendations={demoResult.unified_result.recommended_actions}
                disclaimer={demoResult.unified_result.disclaimer}
                isDemo={true}
              />
            </div>
          )}
        </section>

        {/* 9. Contact & Partnership */}
        <section className="card-surface p-6 sm:p-8 flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
          <div>
            <h2 className="flex items-center gap-2 text-xl font-bold text-brand-navy">
              <Building2 className="h-5 w-5 text-brand-blue" />
              9. Contact and Partnership
            </h2>
            <p className="mt-2 text-sm text-slate-600 max-w-2xl">
              Interested in piloting Student Cyber Shield for your university placement cell,
              hackathon evaluation, or seed partnership? Reach out via our contact form on the
              homepage or create an account to test full scan history &amp; PDF exports.
            </p>
          </div>
          <a
            href="/#contact"
            className="inline-flex items-center gap-2 rounded-xl bg-brand-blue px-5 py-3 text-sm font-semibold text-white hover:bg-blue-700 shrink-0"
          >
            <Rocket className="h-4 w-4" /> Partner With Us
          </a>
        </section>
      </main>

      <Footer />
    </div>
  );
}
