export const fmtDate = (iso: string) =>
  new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

export const fmtDateTime = (iso: string) =>
  new Date(iso).toLocaleString(undefined, {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });

export const fmtArea = (cm2: number | null, px: number) =>
  cm2 !== null ? `${cm2.toFixed(2)} cm²` : `${px.toLocaleString()} px`;

export const fmtPct = (v: number) => `${Math.round(v * 100)}%`;

export const humanize = (s: string) => s.replace(/_/g, " ");
