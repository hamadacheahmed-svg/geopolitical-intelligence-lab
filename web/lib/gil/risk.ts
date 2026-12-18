import raw from "@/generated/risk-monitor.json";

/**
 * Phase 3 risk monitor: indicators and lab validation for GIL's five risk categories. Built from
 * data/risk-monitor/monitor.json (lab output, see docs/gil/phase3). Probabilities are blanked at
 * build time for any target that did not pass the frozen validation protocol.
 */
export interface Val {
  value: number | null;
  year: number;
}
export interface ModelP {
  target: string;
  probability: number | null;
  validated: boolean;
}
export interface RiskCountry {
  iso3: string;
  name: string;
  "political-instability": {
    coups_5y: number;
    last_coup: { date: string; outcome: string } | null;
    polyarchy: Val | null;
    sb_events_12m: number | null;
    gdp_growth: Val | null;
    model: ModelP | null;
  };
  "interstate-tensions": {
    interstate_now: boolean | null;
    interstate_primary?: boolean | null;
    interstate_year: number;
    interstate_10y: number;
    milex: Val | null;
    sb_events_12m: number | null;
  };
  "political-violence": {
    ns_events_12m: number | null;
    os_events_12m: number | null;
    os_fat_12m: number | null;
    model_ns: ModelP | null;
    model_os: ModelP | null;
  };
  "economic-crises": {
    inflation: Val | null;
    gdp_growth: Val | null;
    reserves: Val | null;
    current_account: Val | null;
    sanctions_un?: { regime: string; designations: number } | null;
    sanctions_ofac?: { programs: string[]; designations: number } | null;
    model: ModelP | null;
  };
  "elections-democracy": {
    polyarchy: Val | null;
    polyarchy_change_3y: number | null;
    model: ModelP | null;
    elections?: Election[];
  };
}
/** A national vote from Wikipedia's national electoral calendar (reported, CC BY-SA 4.0). */
export interface Election {
  year: number;
  month: number;
  day: number | null;
  date: string;
  country: string;
  office: string;
  source_url: string | null;
  iso3: string;
}
export interface Skill {
  point: number;
  low: number;
  high: number;
}
export interface Pooled {
  n: number;
  events: number;
  brier: number;
  auc: number | null;
  skill_vs_climatology?: Skill;
  alerts?: number;
  hits?: number;
  false_alarms?: number;
  missed?: number;
  precision?: number | null;
  recall?: number | null;
  threshold?: number;
  top10?: { alerts: number; hits: number; false_alarms: number; missed: number };
}
export interface LeadTime {
  onsets?: number;
  warned_1_3_months?: number;
  warned_4_6_months?: number;
  not_warned?: number;
  warned_events?: number;
  events?: number;
  median_lead_months: number | null;
  window_months?: number;
  note?: string;
}
export interface Validation {
  status: "run" | "not run";
  reason?: string | null;
  passed: boolean;
  checks: Record<string, boolean>;
  best_model: string | null;
  relative_calibration_error: number | null;
  pooled?: Record<string, Pooled>;
  onset?: Record<string, Pooled>;
  early_warning?: Record<string, boolean> | null;
  early_warning_value?: boolean | null;
  lead_time?: LeadTime | null;
  split_half_skill?: { early: number | null; late: number | null } | null;
}
export interface RiskCategory {
  id: string;
  domain_id: string;
  title: string;
  question: string;
  method: string;
  limits: string[];
  indicators: {
    id: string;
    label: string;
    source: string;
    evidence: string;
    cadence: string;
    direction: string;
  }[];
  targets: { id: string; definition: string; unit: string; validated: boolean }[];
}
export interface RiskMonitor {
  available?: false;
  generated_at: string;
  data_cutoff: string;
  protocol: string;
  completeness: Record<string, number>;
  categories: RiskCategory[];
  validation: Record<string, Validation>;
  countries: RiskCountry[];
  elections?: Election[];
  sanctions_meta?: { un_generated?: string | null; ofac_last_modified?: string | null } | null;
}

const data = raw as unknown as RiskMonitor | { available: false };
export const RISK: RiskMonitor | null = "categories" in data ? (data as RiskMonitor) : null;

/** Only plain web links from the calendar's citations are rendered. */
export function safeUrl(u: string | null | undefined): string | null {
  return u && /^https?:\/\/[^\s"'<>]+$/.test(u) ? u : null;
}

/** The validated target for an outcome: a v1.1 version ("PI-COUP2") replaces v1.0 once it passes. */
export function validatedTarget(risk: RiskMonitor, id: string): string | null {
  if (risk.validation[`${id}2`]?.passed) return `${id}2`;
  return risk.validation[id]?.passed ? id : null;
}

export function riskFor(iso3: string): RiskCountry | undefined {
  return RISK?.countries.find((c) => c.iso3 === iso3);
}
