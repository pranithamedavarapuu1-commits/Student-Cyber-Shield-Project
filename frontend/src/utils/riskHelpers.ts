import type { RiskCategory } from "../types";

export function riskCategoryFromScore(score: number): RiskCategory {
  if (score >= 80) return "Critical Risk";
  if (score >= 60) return "High Risk";
  if (score >= 30) return "Medium Risk";
  return "Low Risk";
}
