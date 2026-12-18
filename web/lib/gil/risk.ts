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
    model: ModelP | null;
  };
  "elections-democracy": { polyarchy: Val | null; polyarchy_change_3y: number | null; model: ModelP | null };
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
}

const data = raw as unknown as RiskMonitor | { available: false };
export const RISK: RiskMonitor | null = "categories" in data ? (data as RiskMonitor) : null;

export function riskFor(iso3: string): RiskCountry | undefined {
  return RISK?.countries.find((c) => c.iso3 === iso3);
}
