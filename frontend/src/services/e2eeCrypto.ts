import { x25519 } from "@noble/curves/ed25519.js";
import { hkdf } from "@noble/hashes/hkdf.js";
import { sha256 } from "@noble/hashes/sha2.js";
import type { RiskCategory, VerificationStatus } from "../types";

const LOCAL_KEYPAIR_STORAGE = "scs_strict_e2ee_keypair_v1";

function toBase64(bytes: Uint8Array): string {
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

function fromBase64(b64: string): Uint8Array {
  const binary = atob(b64);
  const out = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    out[i] = binary.charCodeAt(i);
  }
  return out;
}

export interface E2EEKeyPair {
  privateKeyB64: string;
  publicKeyB64: string;
}

export function getOrCreateDeviceX25519KeyPair(): E2EEKeyPair {
  const saved = localStorage.getItem(LOCAL_KEYPAIR_STORAGE);
  if (saved) {
    try {
      const parsed = JSON.parse(saved) as E2EEKeyPair;
      if (parsed.privateKeyB64 && parsed.publicKeyB64) {
        return parsed;
      }
    } catch {
      // Regenerate below
    }
  }
  const { secretKey: priv, publicKey: pub } = x25519.keygen();
  const pair: E2EEKeyPair = {
    privateKeyB64: toBase64(priv),
    publicKeyB64: toBase64(pub),
  };
  localStorage.setItem(LOCAL_KEYPAIR_STORAGE, JSON.stringify(pair));
  return pair;
}

export async function encryptFileStrictE2EE(fileBytes: Uint8Array): Promise<{
  ciphertextB64: string;
  ivNonceB64: string;
  metadata: {
    ephemeralPublicKeyB64: string;
    recipientPublicKeyB64: string;
    saltB64: string;
    kdf: string;
    cipher: string;
  };
}> {
  const deviceKeys = getOrCreateDeviceX25519KeyPair();
  const { secretKey: ephPriv, publicKey: ephPub } = x25519.keygen();
  const recipientPub = fromBase64(deviceKeys.publicKeyB64);

  // ECDH shared secret via X25519 + HKDF-SHA-256 key derivation
  const sharedSecret = x25519.getSharedSecret(ephPriv, recipientPub);
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const info = new TextEncoder().encode("student-cyber-shield-strict-e2ee-aes256gcm");
  const aesRawKey = hkdf(sha256, sharedSecret, salt, info, 32);

  const keyCopy = new Uint8Array(aesRawKey.length);
  keyCopy.set(aesRawKey);
  const cryptoKey = await crypto.subtle.importKey(
    "raw",
    keyCopy,
    { name: "AES-GCM" },
    false,
    ["encrypt"]
  );
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const plainCopy = new Uint8Array(fileBytes.length);
  plainCopy.set(fileBytes);
  const cipherBuffer = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, cryptoKey, plainCopy);

  return {
    ciphertextB64: toBase64(new Uint8Array(cipherBuffer)),
    ivNonceB64: toBase64(iv),
    metadata: {
      ephemeralPublicKeyB64: toBase64(ephPub),
      recipientPublicKeyB64: deviceKeys.publicKeyB64,
      saltB64: toBase64(salt),
      kdf: "X25519+HKDF-SHA256",
      cipher: "AES-256-GCM",
    },
  };
}

export async function decryptBytesStrictE2EE(
  ciphertextBytes: Uint8Array,
  ivNonceB64: string,
  metadata: { ephemeralPublicKeyB64: string; saltB64: string }
): Promise<Uint8Array> {
  const deviceKeys = getOrCreateDeviceX25519KeyPair();
  const priv = fromBase64(deviceKeys.privateKeyB64);
  const ephPub = fromBase64(metadata.ephemeralPublicKeyB64);
  const salt = fromBase64(metadata.saltB64);

  const sharedSecret = x25519.getSharedSecret(priv, ephPub);
  const info = new TextEncoder().encode("student-cyber-shield-strict-e2ee-aes256gcm");
  const aesRawKey = hkdf(sha256, sharedSecret, salt, info, 32);

  const keyCopy = new Uint8Array(aesRawKey.length);
  keyCopy.set(aesRawKey);
  const cryptoKey = await crypto.subtle.importKey(
    "raw",
    keyCopy,
    { name: "AES-GCM" },
    false,
    ["decrypt"]
  );
  const iv = fromBase64(ivNonceB64);
  const ivCopy = new Uint8Array(iv.length);
  ivCopy.set(iv);
  const cipherCopy = new Uint8Array(ciphertextBytes.length);
  cipherCopy.set(ciphertextBytes);
  const plainBuf = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: ivCopy },
    cryptoKey,
    cipherCopy
  );
  return new Uint8Array(plainBuf);
}

/**
 * Local-only risk analysis executed completely in the browser under Mode B (Strict E2EE),
 * so plaintext document contents are never transmitted to the server.
 */
export function runLocalDeviceOfferAnalysis(localText: string): {
  risk_score: number;
  risk_category: RiskCategory;
  verification_status: VerificationStatus;
  detected_indicators: string[];
  explanation: string;
  recommended_actions: string[];
} {
  const lower = localText.toLowerCase();
  let score = 0;
  const indicators: string[] = [];

  if (/(registration|security|caution|training|laptop|portal|id card)\s*(fee|charge|deposit)/i.test(lower)) {
    score += 45;
    indicators.push("Local E2EE check: Requests upfront registration, deposit, or training fee.");
  }
  if (/(direct\s*selection|no\s*interview|without\s*interview|guaranteed\s*job)/i.test(lower)) {
    score += 25;
    indicators.push("Local E2EE check: Claims direct selection or guaranteed placement without interview.");
  }
  if (/(upi\s*pin|otp|cvv|atm\s*pin|bank\s*login)/i.test(lower)) {
    score += 50;
    indicators.push("Local E2EE check: Solicits UPI PIN, OTP, CVV, or banking credentials.");
  }
  if (/@(?:gmail|yahoo|outlook|hotmail)\.com/i.test(lower)) {
    score += 18;
    indicators.push("Local E2EE check: Uses a free webmail address rather than a corporate domain.");
  }
  if (/\.(xyz|top|tk|club|click)\b/i.test(lower) || /http:\/\//i.test(lower)) {
    score += 20;
    indicators.push("Local E2EE check: Contains unencrypted HTTP or high-risk TLD URL.");
  }

  const finalScore = Math.min(100, score);
  const risk_category: RiskCategory =
    finalScore >= 80
      ? "Critical Risk"
      : finalScore >= 60
      ? "High Risk"
      : finalScore >= 30
      ? "Medium Risk"
      : "Low Risk";

  const verification_status: VerificationStatus =
    finalScore >= 60
      ? "HIGH RISK"
      : finalScore >= 30
      ? "SUSPICIOUS"
      : "INSUFFICIENT INFORMATION";

  if (indicators.length === 0) {
    indicators.push(
      "Local E2EE check found no obvious fee/PIN scam keywords; full corporate database verification requires Mode A or manual domain check."
    );
  }

  return {
    risk_score: finalScore,
    risk_category,
    verification_status,
    detected_indicators: indicators,
    explanation:
      "Analyzed 100% locally in your browser under Strict End-to-End Encryption (plaintext never left your device).",
    recommended_actions: [
      "Verify the employer domain independently before replying.",
      "Never pay upfront fees or share UPI PINs/OTPs.",
    ],
  };
}
