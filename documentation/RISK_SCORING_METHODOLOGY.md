# Unified AI Risk Classification Engine — Scoring Methodology

## Overview

Student Cyber Shield does **not** use a naive arithmetic average across detection modules, because averaging a severe threat signal (for example, an explicit UPI PIN trap at `95/100`) with a benign or neutral signal would artificially mask critical scams.

## Formula

Let active evaluated modules be a non-empty subset of `{job, upi, url, qr}` with scores $s_i \in [0, 100]$ and domain weights:

- `upi`: `1.15` (direct financial outflow risk)
- `qr`: `1.05` (payment/phishing destination risk)
- `job`: `1.00` (recruitment fraud risk)
- `url`: `0.95` (link syntax/domain risk)

1. **Single Active Module**:
   $$\text{Combined Score} = s_{\text{only}}$$

2. **Multiple Active Modules**:
   Let $s_{\max} = \max_i s_i$ be the peak module score, and let $\bar{s}_{\text{others}}$ be the weighted average of all remaining active modules:
   $$\text{Base Score} = 0.55 \cdot s_{\max} + 0.45 \cdot \bar{s}_{\text{others}}$$

3. **Cross-Module Overlap Amplification**:
   Scams frequently combine vectors (e.g., fake internship fee + UPI collect trap + phishing portal).
   - If 3+ modules score $\ge 75$: `+6` synergy boost
   - Else if 3+ modules score $\ge 50$: `+5` synergy boost
   - Else if 2 modules score $\ge 50$: `+4` synergy boost

   $$\text{Combined Score} = \min\big(100, \text{round}(\text{Base Score} + \text{Synergy Boost})\big)$$

## Risk Categories

- `0–29`: **Low Risk**
- `30–59`: **Medium Risk**
- `60–79`: **High Risk**
- `80–100`: **Critical Risk**

## Responsible Interpretation

All scores are **estimated risk indicators** derived from TF-IDF NLP models and cybersecurity heuristics. They are **not** mathematically guaranteed probabilities of fraud, and an unverified or newly formed company is never labeled fraudulent solely for lacking public records.
