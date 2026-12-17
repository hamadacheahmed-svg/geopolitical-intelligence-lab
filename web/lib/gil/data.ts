import raw from "@/generated/gil-data.json";
import type { Alert, GilData, Country, Publication } from "./types";

/**
 * The public website's data. It comes from generated/gil-data.json, which
 * scripts/build-public-data.mjs builds from the pipeline snapshot committed in this repository
 * (data/early-warning/). Pages are therefore prerendered at build time and never call the database.
 */
export const DATA = raw as unknown as GilData;

export const HORIZONS = ["30", "90", "180"] as const;
export type Horizon = (typeof HORIZONS)[number];

export const COUNTRIES: readonly Country[] = [...DATA.countries].sort((a, b) => a.name.localeCompare(b.name));

export function getCountry(iso3: string): Country | undefined {
  const code = iso3.toUpperCase();
  return DATA.countries.find((c) => c.iso3 === code);
}

/** Drafts are visible in local development and Vercel previews, never on the production site. */
export const SHOW_DRAFTS = process.env.VERCEL_ENV !== "production" && process.env.GIL_HIDE_DRAFTS !== "1";

export function visiblePublications(): Publication[] {
  return DATA.publications.filter((p) => p.status !== "draft" || SHOW_DRAFTS);
}

export function getPublication(slug: string): Publication | undefined {
  return visiblePublications().find((p) => p.slug === slug);
}

export type AlertLevel = "warning" | "watch" | "none";

export function levelFor(p: number | null | undefined): AlertLevel {
  if (p == null) return "none";
  if (p >= DATA.meta.thresholds.warning) return "warning";
  if (p >= DATA.meta.thresholds.watch) return "watch";
  return "none";
}

/** Probabilities are shown as whole percentages, with <1% and >99% at the extremes. */
export function pct(p: number | null | undefined): string {
  if (p == null) return "n/a";
  if (p < 0.01) return "<1%";
  if (p > 0.99) return ">99%";
  return `${Math.round(p * 100)}%`;
}

export function interval(p10: number | null | undefined, p90: number | null | undefined): string {
  if (p10 == null || p90 == null) return "n/a";
  return `${pct(p10)} to ${pct(p90)}`;
}

/** Days between the data cutoff and a reference date (the build date by default). */
/** "Now" for prerendered pages: the time the site data were built. */
export const BUILT_AT = new Date(DATA.builtAt);

export function daysSince(isoDate: string | null, now: Date = BUILT_AT): number | null {
  if (!isoDate) return null;
  const d = new Date(isoDate + (isoDate.length === 10 ? "T00:00:00Z" : ""));
  return Math.floor((now.getTime() - d.getTime()) / 86_400_000);
}

export function formatDate(isoDate: string | null | undefined): string {
  if (!isoDate) return "unknown";
  const d = new Date(isoDate.length === 10 ? isoDate + "T00:00:00Z" : isoDate);
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
}

export function alertsSorted(): Alert[] {
  const rank = { warning: 0, watch: 1 } as Record<string, number>;
  return [...DATA.alerts].sort(
    (a, b) =>
      b.data_cutoff.localeCompare(a.data_cutoff) ||
      (a.kind === b.kind ? 0 : a.kind === "observed_onset" ? -1 : 1) ||
      (rank[a.level] ?? 9) - (rank[b.level] ?? 9) ||
      ((b.evidence.probability as number | undefined) ?? 0) -
        ((a.evidence.probability as number | undefined) ?? 0),
  );
}

/** Countries whose 180-day probability is lower than their 90-day one (a known model issue). */
export const INCONSISTENT_COUNT = DATA.countries.filter((c) => c.horizonInconsistency != null).length;
export const MATERIALLY_INCONSISTENT_COUNT = DATA.countries.filter(
  (c) => (c.horizonInconsistency ?? 0) >= 0.01,
).length;

export const REGIONS = [...new Set(DATA.countries.map((c) => c.region))].filter(Boolean).sort();

export interface ChangeSignal {
  country: Country;
  month: string;
  last: number;
  baseline: number;
  ratio: number;
}

/**
 * Descriptive change indicator (not an alert): state-based events in the latest month compared with
 * the monthly average of the 12 months before it. Listed when the latest month has at least
 * CHANGE_MIN_EVENTS events and at least CHANGE_MIN_RATIO times the baseline.
 */
export const CHANGE_MIN_EVENTS = 5;
export const CHANGE_MIN_RATIO = 2;

export function changeSignals(): ChangeSignal[] {
  const months = DATA.meta.historyMonths;
  const month = months[months.length - 1];
  const out: ChangeSignal[] = [];
  for (const c of DATA.countries) {
    const n = c.history?.sb_n;
    if (!n || n.length < 13) continue;
    const last = n[n.length - 1];
    const prev = n.slice(-13, -1);
    const baseline = prev.reduce((a, b) => a + b, 0) / prev.length;
    const ratio = baseline > 0 ? last / baseline : Infinity;
    if (last >= CHANGE_MIN_EVENTS && ratio >= CHANGE_MIN_RATIO)
      out.push({ country: c, month, last, baseline, ratio });
  }
  return out.sort((a, b) => b.last - b.baseline - (a.last - a.baseline));
}

export function monthLabel(ym: string | undefined): string {
  if (!ym) return "unknown";
  const d = new Date(ym + "-01T00:00:00Z");
  return d.toLocaleDateString("en-GB", { month: "long", year: "numeric", timeZone: "UTC" });
}

/**
 * Plain-language reasons for a country's forecast, built only from the model's own inputs.
 * These describe the inputs; they are not a causal explanation.
 */
export function explain(c: Country): string[] {
  const i = c.indicators;
  const out: string[] = [];
  const ev12 = i.sb_events_12_raw ?? null;
  const fat12 = i.sb_fat_12_raw ?? null;
  const since = i.sb_months_since ?? null;
  if (ev12 != null && ev12 > 0) {
    out.push(
      `UCDP recorded ${ev12} state-based armed-conflict event${ev12 === 1 ? "" : "s"} in the 12 months to the data cutoff` +
        (fat12 != null ? ` (best estimate ${Math.round(fat12)} deaths).` : "."),
    );
  } else {
    out.push("UCDP recorded no state-based armed-conflict events in the 12 months to the data cutoff.");
  }
  if (since != null) {
    if (since === 0) out.push("The most recent event was in the final month before the cutoff.");
    else if (since >= 240) out.push("No state-based event in the past 20 years of data.");
    else
      out.push(`The most recent event was ${since} month${since === 1 ? "" : "s"} before the cutoff month.`);
  }
  if ((i.ns_events_12 ?? 0) > 0 || (i.os_events_12 ?? 0) > 0) {
    out.push("Non-state or one-sided violence was also recorded in the past 12 months.");
  }
  out.push(
    "In the logistic-regression benchmark fitted alongside the model, conflict-history inputs have the largest standardised coefficients; population, democracy and economic indicators matter much less.",
  );
  return out;
}
