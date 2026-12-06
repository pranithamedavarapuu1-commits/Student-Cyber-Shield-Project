import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  CreditCard,
  FileSearch,
  Globe,
  Lock,
  Mail,
  QrCode,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Footer } from "../components/Footer";
import { HeroIllustration } from "../components/HeroIllustration";
import { Navbar } from "../components/Navbar";

export function LandingPage() {
  const [contactSent, setContactSent] = useState(false);

  const features = [
    {
      icon: Briefcase,
      title: "AI Job Scam Detection",
      desc: "Classifies job descriptions, recruiter emails, and stipend claims using TF-IDF NLP models and domain heuristics.",
    },
    {
      icon: CreditCard,
      title: "UPI Fraud Detection",
      desc: "Detects fake registration fees, collect traps, PIN/OTP phishing requests, and impersonated bank alerts.",
    },
    {
      icon: Globe,
      title: "Fake Website Detection",
      desc: "Inspects application URLs for missing HTTPS, shorteners, high-risk TLDs, and brand lookalike domains.",
    },
    {
      icon: QrCode,
      title: "QR Code Security Scanner",
      desc: "Decodes QR images locally with OpenCV and inspects payment URIs or URLs safely without initiating transactions.",
    },
    {
      icon: FileSearch,
      title: "Screenshot & Message Analysis",
      desc: "Extracts text from JPG, PNG, and PDF files via OCR so students can edit and scan WhatsApp or email offers.",
    },
    {
      icon: ShieldCheck,
      title: "Real-Time Risk Assessment",
      desc: "Combines Job, UPI, URL, and QR signals in a Unified Risk Engine with explainable indicators and PDF reports.",
    },
  ];

  const steps = [
    "Upload a job offer, message, screenshot, URL, or QR code.",
    "AI analyses the submitted information.",
    "Fraud detection modules identify suspicious patterns.",
    "Risk engine generates a risk score.",
    "User receives an explanation and safety recommendations.",
  ];

  return (
    <div className="min-h-screen flex flex-col bg-brand-bg text-brand-text">
      <Navbar />

      {/* HERO SECTION */}
      <section className="border-b border-brand-border bg-white">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:px-8 lg:py-24">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-brand-soft px-3.5 py-1 text-xs font-semibold text-brand-blue">
              <Sparkles className="h-3.5 w-3.5" />
              Your Digital Guardian Against Job Scams and Payment Fraud
            </span>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-brand-navy sm:text-5xl leading-tight">
              Stay Ahead of Digital Scams. Protect Your Future.
            </h1>
            <p className="mt-5 text-lg text-slate-600 leading-relaxed">
              An AI-powered cybersecurity platform protecting students from fake job offers,
              fraudulent internships, phishing links, and UPI payment scams.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link
                to="/dashboard/job-detector"
                className="inline-flex items-center gap-2 rounded-xl bg-brand-blue px-6 py-3.5 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 transition-colors"
              >
                Scan a Suspicious Offer
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#features"
                className="inline-flex items-center gap-2 rounded-xl border border-brand-border bg-white px-6 py-3.5 text-sm font-semibold text-brand-navy hover:bg-slate-50 transition-colors"
              >
                Explore Protection
              </a>
            </div>
          </div>

          <HeroIllustration />
        </div>
      </section>

      {/* FEATURE SECTION */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <p className="text-xs font-bold uppercase tracking-wider text-brand-blue">
            Protection Modules
          </p>
          <h2 className="mt-2 text-3xl font-bold text-brand-navy">
            Comprehensive Defence Built for Students &amp; Job Seekers
          </h2>
          <p className="mt-3 text-slate-600">
            Independent AI and heuristic modules work together to detect employment fraud and
            financial traps before you send money or personal documents.
          </p>
        </div>

        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="card-surface p-6 hover:border-blue-300 transition-all"
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-soft text-brand-blue">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-lg font-bold text-brand-navy">{feat.title}</h3>
                <p className="mt-2 text-sm text-slate-600 leading-relaxed">{feat.desc}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section id="how-it-works" className="border-y border-brand-border bg-white">
        <div className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <p className="text-xs font-bold uppercase tracking-wider text-brand-blue">
              How It Works
            </p>
            <h2 className="mt-2 text-3xl font-bold text-brand-navy">
              From Suspicious Message to Explainable Verdict in 5 Steps
            </h2>
          </div>

          <div className="mt-12 grid gap-4 md:grid-cols-5">
            {steps.map((text, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-brand-border bg-brand-bg p-5 flex flex-col justify-between"
              >
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-brand-blue text-xs font-bold text-white">
                  {idx + 1}
                </span>
                <p className="mt-4 text-sm font-medium text-brand-navy leading-relaxed">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* TRUST SECTION */}
      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="rounded-2xl bg-brand-navy p-8 sm:p-12 text-white">
          <div className="grid gap-8 lg:grid-cols-2 lg:items-center">
            <div>
              <p className="text-xs font-bold uppercase tracking-wider text-brand-soft">
                Built on Trust &amp; Transparency
              </p>
              <h2 className="mt-2 text-3xl font-bold">
                Responsible AI That Never Guesses With Certainty
              </h2>
              <p className="mt-3 text-slate-300 text-sm leading-relaxed">
                We clearly separate verified technical signals, unverified claims, and suspicious
                patterns—so emerging startups are never falsely accused and students always know
                why a warning was raised.
              </p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              {[
                {
                  title: "Student-focused protection",
                  desc: "Tailored for campus placements, remote internships, and UPI payments.",
                },
                {
                  title: "AI-powered threat analysis",
                  desc: "Reproducible TF-IDF + Logistic Regression models paired with domain rules.",
                },
                {
                  title: "Explainable risk assessments",
                  desc: "Clear 0–100 risk gauges with human-readable red flags and actions.",
                },
                {
                  title: "Privacy-conscious processing",
                  desc: "Never asks for or stores UPI PINs, OTPs, CVVs, or banking passwords.",
                },
              ].map((item) => (
                <div key={item.title} className="rounded-xl bg-slate-800/80 p-4 border border-slate-700">
                  <div className="flex items-center gap-2 text-sm font-semibold text-white">
                    <CheckCircle2 className="h-4 w-4 text-brand-soft shrink-0" />
                    <span>{item.title}</span>
                  </div>
                  <p className="mt-1.5 text-xs text-slate-300 leading-relaxed">{item.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* ABOUT & CONTACT */}
      <section id="about" className="border-t border-brand-border bg-white">
        <div className="mx-auto grid max-w-7xl gap-12 px-4 py-20 sm:px-6 lg:grid-cols-2 lg:px-8">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-brand-blue">About Us</p>
            <h2 className="mt-2 text-3xl font-bold text-brand-navy">
              Empowering Every Campus With Pre-Payment Scam Intelligence
            </h2>
            <p className="mt-4 text-sm text-slate-600 leading-relaxed">
              College students and recent graduates face an escalating wave of fake offer letters,
              prepaid task scams, and QR collect traps. Student Cyber Shield bridges the gap between
              raw cybersecurity telemetry and everyday student decisions.
            </p>
            <div className="mt-6 flex items-center gap-3 text-sm text-slate-700">
              <Lock className="h-4 w-4 text-brand-blue" />
              <span>Argon2id Password Security • JWT Sessions • Isolated User Reports</span>
            </div>
          </div>

          <div id="contact" className="card-surface p-6">
            <h3 className="flex items-center gap-2 text-lg font-bold text-brand-navy">
              <Mail className="h-5 w-5 text-brand-blue" />
              Contact &amp; Campus Partnerships
            </h3>
            {contactSent ? (
              <div className="mt-4 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-800">
                Thank you for reaching out. Your inquiry has been noted for our campus security team.
              </div>
            ) : (
              <form
                className="mt-4 space-y-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  setContactSent(true);
                }}
              >
                <input
                  type="text"
                  required
                  placeholder="Your Name / College Placement Cell"
                  className="w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
                <input
                  type="email"
                  required
                  placeholder="Official Email Address"
                  className="w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
                <textarea
                  required
                  rows={3}
                  placeholder="How can we collaborate to protect students?"
                  className="w-full rounded-lg border border-brand-border px-3.5 py-2.5 text-sm focus:border-brand-blue focus:outline-none"
                />
                <button
                  type="submit"
                  className="w-full rounded-lg bg-brand-blue px-4 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
                >
                  Send Message
                </button>
              </form>
            )}
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}
