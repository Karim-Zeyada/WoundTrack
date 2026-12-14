import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Trend } from "../api/types";
import { fmtDate } from "../lib/format";

export function HealingChart({ trend }: { trend: Trend }) {
  if (trend.points.length < 2) {
    return (
      <div className="grid h-56 place-items-center rounded-xl bg-sunken text-sm text-muted">
        The healing curve appears after the second photo.
      </div>
    );
  }
  const unit = trend.unit === "cm2" ? "cm²" : "px";
  const data = trend.points.map((p) => ({ date: fmtDate(p.captured_at), area: p.area }));

  return (
    <div className="h-56 w-full" role="img" aria-label={`Wound area over time in ${unit}`}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--color-line)" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 12, fill: "var(--color-muted)" }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            tick={{ fontSize: 12, fill: "var(--color-muted)" }}
            tickLine={false}
            axisLine={false}
            width={48}
            unit={trend.unit === "cm2" ? "" : ""}
          />
          <Tooltip
            formatter={(v) => [`${Number(v).toFixed(2)} ${unit}`, "Area"]}
            contentStyle={{
              borderRadius: 8,
              border: "1px solid var(--color-line)",
              fontSize: 12,
            }}
          />
          <Line
            type="monotone"
            dataKey="area"
            stroke="var(--color-accent)"
            strokeWidth={2.5}
            dot={{ r: 4, fill: "var(--color-surface)", strokeWidth: 2 }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
