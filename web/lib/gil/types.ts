/** Shapes of generated/gil-data.json (see scripts/build-public-data.mjs). */

export interface HorizonForecast {
  p: number;
  p10: number;
  p90: number;
  window_end: string;
  model: string;
}

export interface CountryEvent {
  id: number;
  date: string;
  type: string;
  best: number;
  conflict: string;
  sideA: string;
  sideB: string;
  where: string;
  headline: string;
  release: string;
}

export interface Alert {
  alert_id: string;
  iso3: string;
  name?: string;
  kind: "forecast_level" | "observed_onset" | string;
  level: "warning" | "watch" | string;
  basis: string;
  data_cutoff: string;
  message: string;
  evidence: Record<string, number | null>;
  /** First issue date and pipeline run (alerts archived since the alert-snapshot change). */
  issued_at?: string;
  run_id?: string;
  /** Observed outcome of the alert's 90-day forecast, once its window has closed and been scored. */
  outcome?: { occurred: boolean; resolvedAt: string } | null;
}

export interface LiveScore {
  n: number;
  events: number;
  cutoffs: string[];
  brier: number;
  brierPersistence: number | null;
  atThreshold: Record<string, { tp: number; fp: number; fn: number }>;
}

export interface Country {
  iso3: string;
  name: string;
  region: string;
  income: string | null;
  forecasts: Record<string, HorizonForecast>;
  indicators: Record<string, number | null>;
  horizonInconsistency: number | null;
  alerts: Alert[];
  history: { sb_n: number[]; sb_f: number[]; ns_n: number[]; os_n: number[] } | null;
  recent: {
    window: [string, string] | null;
    counts: { stateBased: number; nonState: number; oneSided: number };
    fatalitiesBest: number;
    events: CountryEvent[];
  };
  views: { year: number; month: number; mean: number; dich: number; run: string } | null;
  gdelt: {
    day: string;
    events_total: number;
    material_conflict: number;
    violent_events: number;
    mean_goldstein?: number;
  } | null;
}

export interface ModelScore {
  n: number;
  positives: number;
  brier: number;
  roc_auc: number;
  pr_auc: number;
  bss_climatology: number;
}

export interface CalibrationBin {
  bin_low: number;
  bin_high: number;
  n: number;
  mean_predicted: number;
  observed_rate: number;
}

export interface HorizonPerformance {
  selected: string;
  testYears: number[];
  pooled: Record<string, ModelScore>;
  onset: Record<string, ModelScore>;
  ongoing: Record<string, ModelScore>;
  calibration: CalibrationBin[];
  calibrationHistory: CalibrationBin[];
  byYear: { year: number; n: number; brier: Record<string, number | null> }[];
}

export interface Confusion {
  tp: number;
  fp: number;
  fn: number;
  tn: number;
  precision: number | null;
  recall: number | null;
  falseAlarmRatio: number | null;
  missRate: number | null;
}

export interface Publication {
  slug: string;
  title: string;
  type: string;
  date: string;
  status: "draft" | "published" | "withdrawn";
  summary: string;
  reference: string | null;
  authors: string;
  countries: string[];
  confidence: string | null;
  dataCutoff: string | null;
  corrections: string | null;
  html: string;
}

export interface SourceInfo {
  id: string;
  name: string;
  provider: string;
  url: string;
  licence: string;
  access: string;
  role: string;
  citation: string;
}

export interface SourceRun {
  run_id: string;
  source_id: string;
  status: string;
  started_at: string;
  finished_at: string;
  rows_valid: number;
  rows_rejected: number;
  message: string;
}

export interface GilData {
  builtAt: string;
  meta: {
    runId: string | null;
    generatedAt: string | null;
    forecastDate: string | null;
    dataCutoff: string | null;
    modelVersion: string | null;
    targetDefinition: string | null;
    horizons: Record<string, { months: number; validated: boolean; selected_model: string }>;
    thresholds: { watch: number; warning: number };
    uncertaintyMethod: string | null;
    featureLabels: Record<string, string>;
    statusNote: string | null;
    eventsWindow: [string, string] | null;
    eventsRelease: string[];
    historyMonths: string[];
    historyNote: string | null;
  };
  countries: Country[];
  alerts: Alert[];
  forecastArchives: { file: string; rows: number; cutoffs: string[]; status: Record<string, number> }[];
  performance: Record<string, HorizonPerformance>;
  thresholdStats: Record<
    string,
    { threshold: number; all: Record<string, Confusion>; onset: Record<string, Confusion> }
  >;
  backtestRows: number;
  onsetRows: number;
  onsetPositives: number;
  onsetMaxP: number;
  importance: { feature: string; coefficient?: number; importance?: number }[];
  sources: { catalog: SourceInfo[]; runs: SourceRun[] };
  publications: Publication[];
  live: Record<string, LiveScore>;
  register: {
    reviewed: string | null;
    entries: {
      kind: string;
      description: string;
      from?: string | null;
      to?: string | null;
      amount?: string | null;
      declared: string;
    }[];
  };
  contact: Record<string, string | null>;
  reviewNotes: { iso3: string; status: "under-review" | "resolved"; added: string; note: string }[];
  outcomesCount: number;
}
