import type { Value } from "./types";
export const validWallet = (s: string) => /^0x[0-9a-fA-F]{40}$/.test(s);
export function number(v: Value | undefined, digits = 2): string {
  if (v === null || v === undefined || !Number.isFinite(Number(v)))
    return "N/A";
  return Number(v).toLocaleString("en-US", {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  });
}
export function money(v: Value | undefined): string {
  if (v === null || v === undefined) return "N/A";
  const n = Number(v);
  return `${n < 0 ? "−" : ""}$${number(Math.abs(n))}`;
}
export function compact(v: Value | undefined): string {
  if (v === null || v === undefined) return "N/A";
  return new Intl.NumberFormat("en-US", {
    notation: "compact",
    maximumFractionDigits: 2,
  }).format(Number(v));
}
export function date(v: number | null | undefined): string {
  return v
    ? new Date(v).toISOString().slice(0, 16).replace("T", " ") + " UTC"
    : "N/A";
}
export function duration(v: Value | undefined): string {
  if (v == null) return "N/A";
  const m = Number(v) / 60000;
  return m < 60
    ? `${number(m, 1)}m`
    : m < 1440
      ? `${number(m / 60, 1)}h`
      : `${number(m / 1440, 1)}d`;
}
export function aggregate(
  rows: { date: string; net: Value }[],
  period: string,
) {
  const values = new Map<string, number | null>();
  for (const row of rows) {
    let key = row.date;
    if (period === "Monthly") key = key.slice(0, 7);
    if (period === "Weekly") {
      const d = new Date(key + "T00:00:00Z");
      d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
      key = d.toISOString().slice(0, 10);
    }
    values.set(
      key,
      row.net === null || values.get(key) === null
        ? null
        : (values.get(key) || 0) + Number(row.net),
    );
  }
  return [...values].map(([date, net]) => ({ date, net }));
}
