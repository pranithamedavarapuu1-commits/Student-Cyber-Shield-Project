import { Footer } from "../components/Footer";
import { Navbar } from "../components/Navbar";

interface LegalInfoPageProps {
  section: "privacy" | "terms" | "help";
}

export function LegalInfoPage({ section }: LegalInfoPageProps) {
  const content = {
    privacy: {
      title: "Privacy Policy",
      items: [
        "Student Cyber Shield stores only the account details and scan records needed to provide personal scan history and PDF exports.",
        "We NEVER ask for, collect, or store your UPI PIN, ATM PIN, banking password, card CVV, or payment OTP.",
        "Scan history is isolated per authenticated user; other users cannot view or download your reports.",
        "Uploaded screenshots and PDFs are validated strictly by file type, size, and magic headers, and never executed.",
      ],
    },
    terms: {
      title: "Terms and Conditions",
      items: [
        "Risk scores (0–100) are AI-assisted threat estimates derived from text classification and security heuristics, not legal proof of fraud.",
        "An unverified or newly founded company lacking public records should not be presumed fraudulent without corroborating warning signs.",
        "Students remain responsible for independently confirming employer offers and recipient names inside official banking/UPI apps before transacting.",
      ],
    },
    help: {
      title: "Help & Cyber Safety Guide",
      items: [
        "Never pay registration, security, laptop, or certificate fees for a job or internship offer.",
        "Never enter your UPI PIN to receive a refund, scholarship, or stipend—UPI PIN is strictly for outgoing debits.",
        "If you already transferred money to a scammer, call India's National Cyber Crime Helpline 1930 immediately and file a report at cybercrime.gov.in.",
      ],
    },
  }[section];

  return (
    <div className="min-h-screen flex flex-col bg-brand-bg">
      <Navbar />
      <main className="flex-1 mx-auto max-w-4xl w-full px-4 py-12">
        <div className="card-surface p-8 space-y-5">
          <h1 className="text-2xl font-bold text-brand-navy">{content.title}</h1>
          <ul className="space-y-3 text-sm text-slate-700 leading-relaxed">
            {content.items.map((line, i) => (
              <li key={i} className="flex items-start gap-2.5">
                <span className="mt-1.5 h-2 w-2 rounded-full bg-brand-blue shrink-0" />
                <span>{line}</span>
              </li>
            ))}
          </ul>
        </div>
      </main>
      <Footer />
    </div>
  );
}
