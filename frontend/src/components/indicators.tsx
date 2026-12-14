import type { RiskLevel, Tissue, TrendStatus } from "../api/types";
import { Badge } from "./ui";

const TISSUE: { key: keyof Tissue; label: string; color: string }[] = [
  { key: "granulation", label: "Granulation", color: "bg-granulation" },
  { key: "slough", label: "Slough", color: "bg-slough" },
  { key: "necrotic", label: "Necrotic", color: "bg-necrotic" },
  { key: "other", label: "Other", color: "bg-other" },
];

export function TissueBar({ tissue }: { tissue: Tissue }) {
  return (
    <div className="flex flex-col gap-3">
      <div
        className="flex h-3 overflow-hidden rounded-full bg-sunken"
        role="img"
        aria-label={TISSUE.map((t) => `${t.label} ${tissue[t.key] ?? 0}%`).join(", ")}
      >
        {TISSUE.map((t) => (
          <div key={t.key} className={t.color} style={{ width: `${tissue[t.key] ?? 0}%` }} />
        ))}
      </div>
      <dl className="grid grid-cols-2 gap-x-6 gap-y-1.5 text-sm sm:grid-cols-4">
        {TISSUE.map((t) => (
          <div key={t.key} className="flex items-center gap-2">
            <span className={`size-2.5 rounded-sm ${t.color}`} aria-hidden />
            <dt className="text-muted">{t.label}</dt>
            <dd className="ml-auto font-medium tabular-nums">{(tissue[t.key] ?? 0).toFixed(0)}%</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

export function RiskBadge({ level }: { level: RiskLevel }) {
  const tone = level === "high" ? "danger" : level === "medium" ? "warn" : "ok";
  return <Badge tone={tone}>{level} infection risk</Badge>;
}

export function TrendBadge({ status }: { status: TrendStatus }) {
  const map = {
    healing: ["ok", "Healing"],
    stalled: ["warn", "Stalled"],
    worsening: ["danger", "Worsening"],
    insufficient_data: ["neutral", "Needs more photos"],
  } as const;
  const [tone, text] = map[status];
  return <Badge tone={tone}>{text}</Badge>;
}
