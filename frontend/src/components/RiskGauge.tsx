import type { RiskCategory } from "../types";

interface RiskGaugeProps {
  score: number;
  category: RiskCategory;
  size?: "sm" | "md" | "lg";
}

export function getRiskColors(score: number) {
  if (score >= 80) {
    return {
      stroke: "#DC2626",
      bg: "bg-red-50",
      text: "text-red-700",
      border: "border-red-200",
    };
  }
  if (score >= 60) {
    return {
      stroke: "#EA580C",
      bg: "bg-orange-50",
      text: "text-orange-700",
      border: "border-orange-200",
    };
  }
  if (score >= 30) {
    return {
      stroke: "#F59E0B",
      bg: "bg-amber-50",
      text: "text-amber-700",
      border: "border-amber-200",
    };
  }
  return {
    stroke: "#16A34A",
    bg: "bg-green-50",
    text: "text-green-700",
    border: "border-green-200",
  };
}

export function RiskGauge({ score, category, size = "md" }: RiskGaugeProps) {
  const clamped = Math.max(0, Math.min(100, score));
  const palette = getRiskColors(clamped);

  const dims = size === "sm" ? 130 : size === "lg" ? 210 : 170;
  const radius = size === "sm" ? 48 : size === "lg" ? 80 : 64;
  const strokeWidth = size === "sm" ? 10 : 14;
  const cx = dims / 2;
  const cy = dims / 2 + 10;

  const circumference = Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="flex flex-col items-center justify-center">
      <svg
        width={dims}
        height={dims * 0.65}
        viewBox={`0 0 ${dims} ${dims * 0.65}`}
        aria-label={`Risk gauge ${clamped} out of 100`}
      >
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
          fill="none"
          stroke="#E2E8F0"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        <path
          d={`M ${cx - radius} ${cy} A ${radius} ${radius} 0 0 1 ${cx + radius} ${cy}`}
          fill="none"
          stroke={palette.stroke}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: "stroke-dashoffset 500ms ease-out" }}
        />
        <text
          x={cx}
          y={cy - 14}
          textAnchor="middle"
          className="fill-[#0F172A] font-bold"
          style={{ fontSize: size === "sm" ? 22 : size === "lg" ? 34 : 28 }}
        >
          {clamped}
        </text>
        <text
          x={cx}
          y={cy + 6}
          textAnchor="middle"
          className="fill-slate-500 font-medium"
          style={{ fontSize: 11 }}
        >
          / 100 RISK SCORE
        </text>
      </svg>
      <span
        className={`mt-1 inline-flex items-center rounded-full border px-3 py-1 text-xs font-semibold ${palette.bg} ${palette.text} ${palette.border}`}
      >
        {category}
      </span>
    </div>
  );
}
