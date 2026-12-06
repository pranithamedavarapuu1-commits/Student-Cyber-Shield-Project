import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import { PrivacyModeSelector } from "./components/PrivacyModeSelector";
import { RiskGauge } from "./components/RiskGauge";
import {
  decryptBytesStrictE2EE,
  encryptFileStrictE2EE,
  runLocalDeviceOfferAnalysis,
} from "./services/e2eeCrypto";

describe("Student Cyber Shield Frontend", () => {
  it("renders landing page hero, features, and navigation links", () => {
    window.history.pushState({}, "", "/");
    render(<App />);
    expect(
      screen.getByText(/Stay Ahead of Digital Scams\. Protect Your Future\./i)
    ).toBeInTheDocument();
    expect(screen.getByText(/AI Job Scam Detection/i)).toBeInTheDocument();
    expect(screen.getByText(/UPI Fraud Detection/i)).toBeInTheDocument();
    expect(screen.getByText(/Scan a Suspicious Offer/i)).toBeInTheDocument();
  });

  it("renders RiskGauge with score and category badge", () => {
    render(<RiskGauge score={94} category="Critical Risk" />);
    expect(screen.getByText("94")).toBeInTheDocument();
    expect(screen.getByText("Critical Risk")).toBeInTheDocument();
  });

  it("redirects unauthenticated users from /dashboard to /login", () => {
    localStorage.clear();
    vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: false,
      status: 401,
      json: async () => ({ detail: "Unauthorized" }),
    } as Response);

    window.history.pushState({}, "", "/dashboard");
    render(<App />);
    expect(screen.getByText(/Sign In to Cyber Shield/i)).toBeInTheDocument();
  });

  it("renders clearly separated PrivacyModeSelector modes", () => {
    render(<PrivacyModeSelector mode="secure_ai" onChange={() => {}} />);
    expect(screen.getByText(/Mode A: Secure AI Analysis/i)).toBeInTheDocument();
    expect(screen.getByText(/Mode B: Strict End-to-End Encryption/i)).toBeInTheDocument();
  });

  it("encrypts and decrypts locally using X25519 + HKDF-SHA-256 + AES-256-GCM", async () => {
    const sample = new TextEncoder().encode("Confidential Student Offer Letter Data");
    const encrypted = await encryptFileStrictE2EE(sample);
    expect(encrypted.metadata.kdf).toBe("X25519+HKDF-SHA256");
    expect(encrypted.metadata.cipher).toBe("AES-256-GCM");

    const cipherBytes = Uint8Array.from(atob(encrypted.ciphertextB64), (c) => c.charCodeAt(0));
    const decrypted = await decryptBytesStrictE2EE(
      cipherBytes,
      encrypted.ivNonceB64,
      encrypted.metadata
    );
    expect(new TextDecoder().decode(decrypted)).toBe("Confidential Student Offer Letter Data");

    const localAnalysis = runLocalDeviceOfferAnalysis(
      "Direct selection! Pay Rs 1499 registration fee to hr@gmail.com"
    );
    expect(localAnalysis.verification_status).toBe("HIGH RISK");
    expect(localAnalysis.risk_score).toBeGreaterThanOrEqual(60);
  });
});
