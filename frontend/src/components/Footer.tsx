import { Shield } from "lucide-react";
import { Link } from "react-router-dom";

export function Footer() {
  return (
    <footer className="border-t border-brand-border bg-brand-navy text-slate-300">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid gap-8 md:grid-cols-4">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5 text-white">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-blue">
                <Shield className="h-4 w-4 text-white" />
              </div>
              <span className="text-base font-bold">Student Cyber Shield</span>
            </div>
            <p className="mt-3 max-w-md text-sm text-slate-400">
              Your Digital Guardian Against Job Scams and Payment Fraud. Built to help college
              students and fresh graduates verify offers, links, and payment requests before sharing
              sensitive details or money.
            </p>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-white">Platform</h4>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <a href="/#about" className="hover:text-white">
                  About
                </a>
              </li>
              <li>
                <Link to="/impact" className="hover:text-white">
                  Our Impact
                </Link>
              </li>
              <li>
                <a href="/#contact" className="hover:text-white">
                  Contact
                </a>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-white">
              Governance &amp; Help
            </h4>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link to="/privacy" className="hover:text-white">
                  Privacy Policy
                </Link>
              </li>
              <li>
                <Link to="/terms" className="hover:text-white">
                  Terms and Conditions
                </Link>
              </li>
              <li>
                <Link to="/help" className="hover:text-white">
                  Help &amp; Cyber Safety Guide
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-center justify-between gap-4 border-t border-slate-800 pt-6 text-xs text-slate-400 sm:flex-row">
          <p>© {new Date().getFullYear()} Student Cyber Shield. All rights reserved.</p>
          <p>
            Emergency India Cyber Crime Helpline: <span className="font-semibold text-white">1930</span> |{" "}
            cybercrime.gov.in
          </p>
        </div>
      </div>
    </footer>
  );
}
