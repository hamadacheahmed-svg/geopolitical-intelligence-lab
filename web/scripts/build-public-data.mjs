// Builds the data file behind the public GIL website (web/generated/gil-data.json).
//
// It reads only files that are already public in this repository:
//   data/early-warning/*.json and *.csv   the snapshot written by the weekly pipeline
//   data/early-warning/archive/           earlier forecast and alert snapshots
//   js/geo-data.js                        world map shapes (Natural Earth, public domain)
//   content/publications/*.md             GIL publications, written by people
//
// It never contacts the database or any external service, so a build is reproducible:
// the same repository commit always gives the same website. Nothing here creates data.
// Run automatically before `next build`, `npm test` and `npm run typecheck`.
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { marked } from "marked";

const web = join(dirname(fileURLToPath(import.meta.url)), "..");
const repo = join(web, "..");
// Overridable so tests can build from a fixture snapshot into a temporary folder.
const snap = process.env.GIL_SNAPSHOT_DIR || join(repo, "data", "early-warning");
const outDir = process.env.GIL_OUT_DIR || join(web, "generated");

const readJson = (p, fallback = null) => (existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : fallback);

/** Minimal CSV reader for the pipeline's own files (no quoted commas in numeric columns we use). */
function readCsv(p) {
  if (!existsSync(p)) return [];
  const lines = readFileSync(p, "utf8").trim().split(/\r?\n/);
  const head = splitCsvLine(lines[0]);
  return lines.slice(1).map((l) => {
    const cells = splitCsvLine(l);
    return Object.fromEntries(head.map((h, i) => [h, cells[i] ?? ""]));
  });
}
function splitCsvLine(line) {
  const out = [];
  let cur = "";
  let q = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (q) {
      if (c === '"' && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else if (c === '"') q = false;
      else cur += c;
    } else if (c === '"') q = true;
    else if (c === ",") {
      out.push(cur);
      cur = "";
    } else cur += c;
  }
  out.push(cur);
  return out;
}

const round = (x, d = 4) => (x == null || Number.isNaN(x) ? null : Math.round(x * 10 ** d) / 10 ** d);

// ---------------------------------------------------------------- snapshot
const meta = readJson(join(snap, "meta.json"), {});
const fc = readJson(join(snap, "forecasts.json"), { countries: [] });
const alertsNow = readJson(join(snap, "alerts.json"), []);
const evaluation = readJson(join(snap, "evaluation.json"), { rolling_origin: {} });
const history = readJson(join(snap, "history.json"), { months: [], countries: {} });
const events = readJson(join(snap, "events-recent.json"), []);
const monitoring = readJson(join(snap, "monitoring.json"), {});
const sources = readJson(join(snap, "sources.json"), { catalog: [], runs: [] });

const thresholds = meta.alert_thresholds ?? { watch: 0.3, warning: 0.6 };

// ---------------------------------------------------------------- alert archive
// Earlier alert snapshots are kept as archive/alerts-<cutoff>.json. The current file is added on top.
const archiveDir = join(snap, "archive");
const archivedAlerts = [];
if (existsSync(archiveDir)) {
  for (const f of readdirSync(archiveDir).sort()) {
    if (/^alerts-.*\.json$/.test(f)) archivedAlerts.push(...readJson(join(archiveDir, f), []));
  }
}
const alertById = new Map();
for (const a of [...archivedAlerts, ...alertsNow]) alertById.set(a.alert_id, a);

const forecastArchives = existsSync(archiveDir)
  ? readdirSync(archiveDir)
      .filter((f) => /^forecasts-.*\.csv$/.test(f))
      .sort()
      .map((f) => {
        const rows = readCsv(join(archiveDir, f));
        const status = {};
        for (const r of rows)
          status[r.evaluation_status || "unknown"] = (status[r.evaluation_status || "unknown"] ?? 0) + 1;
        const cutoffs = [...new Set(rows.map((r) => r.data_cutoff))];
        return { file: f, rows: rows.length, cutoffs, status };
      })
  : [];

// ---------------------------------------------------------------- live scoring
// archive/outcomes.csv is written by the pipeline: every archived forecast whose window has closed, with the
// observed outcome and a persistence reference forecast made at the same cutoff.
const outcomes = readCsv(join(archiveDir, "outcomes.csv")).map((r) => ({
  forecastId: r.forecast_id,
  iso3: r.iso3,
  dataCutoff: r.data_cutoff,
  horizon: Number(r.horizon_days),
  windowEnd: r.window_end,
  p: Number(r.probability),
  outcome: Number(r.outcome),
  persistence: r.persistence === "" ? null : Number(r.persistence),
  resolvedAt: r.resolved_at,
  modelVersion: r.model_version,
}));
const live = {};
for (const h of ["30", "90", "180"]) {
  const rows = outcomes.filter((o) => String(o.horizon) === h);
  if (!rows.length) continue;
  const brier = (f) => rows.reduce((s, o) => s + (f(o) - o.outcome) ** 2, 0) / rows.length;
  const persisted = rows.filter((o) => o.persistence != null);
  live[h] = {
    n: rows.length,
    events: rows.filter((o) => o.outcome === 1).length,
    cutoffs: [...new Set(rows.map((o) => o.dataCutoff))].sort(),
    brier: round(
      brier((o) => o.p),
      5,
    ),
    brierPersistence:
      persisted.length === rows.length
        ? round(
            brier((o) => o.persistence),
            5,
          )
        : null,
    atThreshold: Object.fromEntries(
      Object.entries(thresholds).map(([level, t]) => {
        let tp = 0,
          fp = 0,
          fn = 0;
        for (const o of rows) {
          const hit = o.p >= t;
          if (hit && o.outcome === 1) tp++;
          else if (hit) fp++;
          else if (o.outcome === 1) fn++;
        }
        return [level, { tp, fp, fn }];
      }),
    ),
  };
}
const outcomeByKey = new Map(outcomes.map((o) => [`${o.iso3}|${o.dataCutoff}|${o.horizon}`, o]));

// ---------------------------------------------------------------- countries
const names = Object.fromEntries(fc.countries.map((c) => [c.iso3, c.name]));
const latestViews = {};
for (const v of monitoring.views ?? []) {
  const cur = latestViews[v.iso3];
  if (!cur || v.month_id < cur.month_id) latestViews[v.iso3] = v; // first forecast month = nearest
}
const gdeltLatest = {};
for (const g of monitoring.gdelt ?? []) {
  if (!gdeltLatest[g.iso3] || g.day > gdeltLatest[g.iso3].day) gdeltLatest[g.iso3] = g;
}
const eventsBy = {};
for (const e of events) (eventsBy[e.iso3] ??= []).push(e);

const VIOLENCE = { 1: "State-based", 2: "Non-state", 3: "One-sided" };

const countries = fc.countries.map((c) => {
  const f = c.forecasts;
  const ev = (eventsBy[c.iso3] ?? []).sort((a, b) => (a.date_start < b.date_start ? 1 : -1));
  const counts = { 1: 0, 2: 0, 3: 0 };
  let fatalities = 0;
  for (const e of ev) {
    counts[e.type_of_violence] += 1;
    fatalities += e.best ?? 0;
  }
  const h = history.countries[c.iso3];
  const p90 = f["90"]?.p ?? null;
  const p180 = f["180"]?.p ?? null;
  return {
    iso3: c.iso3,
    name: c.name,
    region: (c.region ?? "").trim(),
    income: c.income ?? null,
    forecasts: Object.fromEntries(
      Object.entries(f).map(([k, v]) => [
        k,
        { p: v.p, p10: v.p10, p90: v.p90, window_end: v.window_end, model: v.model },
      ]),
    ),
    indicators: c.indicators,
    horizonInconsistency: p90 != null && p180 != null && p180 < p90 ? round(p90 - p180) : null,
    alerts: [...alertById.values()].filter((a) => a.iso3 === c.iso3),
    history: h ? { sb_n: h.sb_n, sb_f: h.sb_f, ns_n: h.ns_n, os_n: h.os_n } : null,
    recent: {
      window: events.length
        ? [
            events.reduce((m, e) => (e.date_start < m ? e.date_start : m), "9999"),
            events.reduce((m, e) => (e.date_start > m ? e.date_start : m), "0000"),
          ]
        : null,
      counts: { stateBased: counts[1], nonState: counts[2], oneSided: counts[3] },
      fatalitiesBest: fatalities,
      events: ev.slice(0, 30).map((e) => ({
        id: e.id,
        date: e.date_start,
        type: VIOLENCE[e.type_of_violence] ?? String(e.type_of_violence),
        best: e.best,
        conflict: e.conflict_name,
        sideA: e.side_a,
        sideB: e.side_b,
        where: e.where_description,
        headline: e.source_headline,
        release: e.release_kind,
      })),
    },
    views: latestViews[c.iso3]
      ? {
          year: latestViews[c.iso3].year,
          month: latestViews[c.iso3].month,
          mean: latestViews[c.iso3].main_mean,
          dich: latestViews[c.iso3].main_dich,
          run: latestViews[c.iso3].run,
        }
      : null,
    gdelt: gdeltLatest[c.iso3] ?? null,
  };
});

// ---------------------------------------------------------------- performance
// Pooled rolling-origin results written by the pipeline, plus threshold statistics computed here
// from the published 90-day backtest predictions (data/early-warning/backtest-90d.csv).
const MODELS = ["climatology", "history", "logit", "xgb"];
const performance = {};
for (const [h, r] of Object.entries(evaluation.rolling_origin ?? {})) {
  const pick = (block) =>
    Object.fromEntries(
      MODELS.filter((m) => block?.[m]).map((m) => [
        m,
        {
          n: block[m].n,
          positives: block[m].positives,
          brier: round(block[m].brier, 5),
          roc_auc: round(block[m].roc_auc, 3),
          pr_auc: round(block[m].pr_auc, 3),
          bss_climatology: round(block[m].brier_skill_vs_climatology, 3),
        },
      ]),
    );
  performance[h] = {
    selected: r.selected_model,
    testYears: r.test_years,
    pooled: pick(r.pooled),
    onset: pick(r.pooled_onset),
    ongoing: pick(r.pooled_ongoing),
    calibration: r.calibration?.[r.selected_model] ?? [],
    calibrationHistory: r.calibration?.history ?? [],
    byYear: (r.folds ?? []).map((fold) => ({
      year: fold.test_year,
      n: fold.test_rows,
      brier: Object.fromEntries(MODELS.map((m) => [m, round(fold.models?.[m]?.brier, 5)])),
    })),
  };
}

const backtest = readCsv(join(snap, "backtest-90d.csv"));
function confusion(rows, col, t) {
  let tp = 0,
    fp = 0,
    fn = 0,
    tn = 0;
  for (const r of rows) {
    const y = r.outcome === "1";
    const hit = Number(r[col]) >= t;
    if (hit && y) tp++;
    else if (hit) fp++;
    else if (y) fn++;
    else tn++;
  }
  return {
    tp,
    fp,
    fn,
    tn,
    precision: tp + fp ? round(tp / (tp + fp), 3) : null,
    recall: tp + fn ? round(tp / (tp + fn), 3) : null,
    falseAlarmRatio: tp + fp ? round(fp / (tp + fp), 3) : null,
    missRate: tp + fn ? round(fn / (tp + fn), 3) : null,
  };
}
const onsetRows = backtest.filter((r) => r.onset_subset === "True");
const thresholdStats = {};
for (const [level, t] of Object.entries(thresholds)) {
  thresholdStats[level] = {
    threshold: t,
    all: Object.fromEntries(
      ["p_history", "p_logit", "p_xgb"].map((c) => [c.slice(2), confusion(backtest, c, t)]),
    ),
    onset: Object.fromEntries(
      ["p_history", "p_logit", "p_xgb"].map((c) => [c.slice(2), confusion(onsetRows, c, t)]),
    ),
  };
}
const onsetMaxP = onsetRows
  .filter((r) => r.outcome === "1")
  .reduce((m, r) => Math.max(m, Number(r.p_xgb)), 0);

// ---------------------------------------------------------------- map
const geo = readFileSync(join(repo, "js", "geo-data.js"), "utf8");
const mapStart = geo.indexOf("RO.MAP=");
const mapJson = geo
  .slice(mapStart + 7, geo.indexOf("\n", mapStart))
  .trim()
  .replace(/;$/, "");
const map = JSON.parse(mapJson);
const worldMap = {
  width: map.W,
  height: map.H,
  shapes: map.shapes.map(([iso3, name, d]) => ({ iso3, name, d })),
};

// ---------------------------------------------------------------- publications
function parseFrontMatter(text) {
  const m = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?([\s\S]*)$/.exec(text);
  if (!m) throw new Error("Publication is missing its --- front matter --- block.");
  const data = {};
  for (const line of m[1].split(/\r?\n/)) {
    const kv = /^([A-Za-z_]+):\s*(.*)$/.exec(line);
    if (!kv) continue;
    let v = kv[2].trim();
    if (v.startsWith("[") && v.endsWith("]"))
      v = v
        .slice(1, -1)
        .split(",")
        .map((s) => s.trim().replace(/^"|"$/g, ""))
        .filter(Boolean);
    else v = v.replace(/^"|"$/g, "");
    data[kv[1]] = v;
  }
  return { data, body: m[2] };
}
const PUB_TYPES = [
  "Intelligence briefing",
  "Global risk assessment",
  "Country risk assessment",
  "Special report",
  "Forecasting performance report",
  "Conflict and escalation assessment",
  "Early-warning report",
  "Forecasting analysis",
  "Thematic research",
  "Technical note",
];
const pubDir = join(web, "content", "publications");
const publications = existsSync(pubDir)
  ? readdirSync(pubDir)
      .filter((f) => f.endsWith(".md") && !f.startsWith("_"))
      .map((f) => {
        const { data, body } = parseFrontMatter(readFileSync(join(pubDir, f), "utf8"));
        // Publications are trusted files, but the HTML goes straight into the page, so refuse active content.
        if (/<\s*(script|iframe|object|embed|form)\b|\son[a-z]+\s*=|javascript:/i.test(body)) {
          throw new Error(
            `${f}: scripts, frames, forms and inline event handlers are not allowed in publications.`,
          );
        }
        if (!/^[a-z0-9]+(-[a-z0-9]+)*\.md$/.test(f))
          throw new Error(
            `${f}: publication file names may use only lower-case letters, digits and hyphens.`,
          );
        for (const k of ["title", "type", "date", "status", "summary"]) {
          if (!data[k]) throw new Error(`${f}: front matter needs "${k}".`);
        }
        if (!PUB_TYPES.includes(data.type))
          throw new Error(`${f}: type must be one of ${PUB_TYPES.join("; ")}.`);
        if (!["draft", "published", "withdrawn"].includes(data.status))
          throw new Error(`${f}: status must be draft, published or withdrawn.`);
        // Generated drafts mark every judgement still to be written; they must never go out unfinished.
        if (data.status !== "draft" && /\[ANALYST:/.test(readFileSync(join(pubDir, f), "utf8")))
          throw new Error(
            `${f}: still contains [ANALYST: ...] markers; it can only be published once they are replaced.`,
          );
        return {
          slug: f.replace(/\.md$/, ""),
          title: data.title,
          type: data.type,
          date: data.date,
          status: data.status,
          summary: data.summary,
          reference: data.reference ?? null,
          authors: data.authors ?? "Geopolitical Intelligence Lab",
          countries: Array.isArray(data.countries) ? data.countries : data.countries ? [data.countries] : [],
          confidence: data.confidence ?? null,
          dataCutoff: data.data_cutoff ?? null,
          corrections: data.corrections ?? null,
          html: marked.parse(body, { async: false }),
        };
      })
      .sort((a, b) => (a.date < b.date ? 1 : -1))
  : [];

// ---------------------------------------------------------------- institution
// Funding/interests register and contact details. Written only by the editor; empty values mean "not published".
const instDir = join(web, "content", "institution");
const register = readJson(join(instDir, "register.json"), { reviewed: null, entries: [] });
const REGISTER_KINDS = ["funding", "in-kind", "affiliation", "employment", "personal-interest", "other"];
for (const e of register.entries) {
  for (const k of ["kind", "description", "declared"]) {
    if (!e[k]) throw new Error(`register.json: every entry needs "${k}".`);
  }
  if (!REGISTER_KINDS.includes(e.kind))
    throw new Error(`register.json: kind must be one of ${REGISTER_KINDS.join(", ")}.`);
}
const contact = readJson(join(instDir, "contact.json"), {});
const EMAIL = /^[^\s@<>"]+@[^\s@<>"]+\.[a-z]{2,}$/i;
for (const [k, v] of Object.entries(contact)) {
  if (k.startsWith("_") || v == null) continue;
  if (!EMAIL.test(v)) throw new Error(`contact.json: "${k}" must be an email address or null.`);
}

// Editorial review notes (e.g. a forecast resting on a single preliminary event). Shown on country pages.
const review = readJson(join(web, "content", "review", "notes.json"), { notes: [] });
const known = new Set(countries.map((c) => c.iso3));
for (const n of review.notes) {
  if (!known.has(n.iso3)) throw new Error(`review/notes.json: unknown country ${n.iso3}.`);
  if (!["under-review", "resolved"].includes(n.status))
    throw new Error(`review/notes.json: status must be under-review or resolved.`);
  if (!n.note || !/^\d{4}-\d{2}-\d{2}$/.test(n.added ?? ""))
    throw new Error(`review/notes.json: every note needs text and an added date (YYYY-MM-DD).`);
}

// ---------------------------------------------------------------- write
const out = {
  builtFrom: "data/early-warning snapshot in this repository commit",
  // Pages are prerendered, so "today" on the site means the moment this file was built.
  builtAt: new Date().toISOString(),
  meta: {
    runId: meta.run_id ?? null,
    generatedAt: meta.generated_at ?? null,
    forecastDate: meta.forecast_date ?? null,
    dataCutoff: meta.data_cutoff ?? fc.data_cutoff ?? null,
    modelVersion: meta.model_version ?? fc.model_version ?? null,
    targetDefinition: meta.target_definition ?? fc.target_definition ?? null,
    horizons: meta.horizons ?? {},
    thresholds,
    uncertaintyMethod: fc.uncertainty_method ?? null,
    featureLabels: fc.feature_labels ?? {},
    statusNote: meta.status_note ?? null,
    eventsWindow: events.length
      ? [
          events.reduce((m, e) => (e.date_start < m ? e.date_start : m), "9999"),
          events.reduce((m, e) => (e.date_start > m ? e.date_start : m), "0000"),
        ]
      : null,
    eventsRelease: [...new Set(events.map((e) => e.release_kind))],
    historyMonths: history.months ?? [],
    historyNote: history.note ?? null,
  },
  countries,
  alerts: [...alertById.values()].map((a) => {
    // A forecast alert is scored by the 90-day forecast for the same country and data cutoff.
    const o =
      a.kind === "forecast_level" || a.kind === "forecast_change"
        ? outcomeByKey.get(`${a.iso3}|${a.data_cutoff}|90`)
        : undefined;
    return {
      ...a,
      name: names[a.iso3] ?? a.iso3,
      outcome: o ? { occurred: o.outcome === 1, resolvedAt: o.resolvedAt } : null,
    };
  }),
  live,
  outcomesCount: outcomes.length,
  register: { reviewed: register.reviewed ?? null, entries: register.entries },
  reviewNotes: review.notes,
  contact: Object.fromEntries(Object.entries(contact).filter(([k]) => !k.startsWith("_"))),
  forecastArchives,
  performance,
  thresholdStats,
  backtestRows: backtest.length,
  onsetRows: onsetRows.length,
  onsetPositives: onsetRows.filter((r) => r.outcome === "1").length,
  onsetMaxP: round(onsetMaxP, 3),
  importance: evaluation.importance ?? [],
  sources,
  publications,
};

mkdirSync(outDir, { recursive: true });
writeFileSync(join(outDir, "gil-data.json"), JSON.stringify(out));
writeFileSync(join(outDir, "world-map.json"), JSON.stringify(worldMap));
// Phase 3 risk monitor (lab output for the five categories). Optional: without the file the page says so.
const riskPath = join(repo, "data", "risk-monitor", "monitor.json");
const risk = readJson(riskPath, null);
if (risk) {
  if (risk.status !== "lab only - not published")
    throw new Error("risk-monitor/monitor.json: unexpected status; only lab output is accepted here.");
  for (const c of risk.categories)
    for (const t of c.targets) {
      const v = risk.validation[t.id];
      // A probability may reach the site only for a target that passed the frozen validation protocol.
      if (!v?.passed)
        for (const k of risk.countries)
          for (const sec of Object.values(k)) {
            if (sec && typeof sec === "object")
              for (const m of Object.values(sec)) if (m && m.target === t.id) m.probability = null;
          }
    }
}
writeFileSync(join(outDir, "risk-monitor.json"), JSON.stringify(risk ?? { available: false }));
// Small list for the proxy, so unknown addresses get a real 404 status (pages stream, so they cannot set it).
writeFileSync(
  join(outDir, "known-paths.json"),
  JSON.stringify({ countries: countries.map((c) => c.iso3), publications: publications.map((p) => p.slug) }),
);
console.log(
  `GIL public data: ${countries.length} countries, ${out.alerts.length} alerts, ${publications.length} publications, cutoff ${out.meta.dataCutoff}.`,
);
