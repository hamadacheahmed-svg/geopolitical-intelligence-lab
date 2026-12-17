import type { Metadata } from "next";
import Link from "next/link";
import { CalibrationChart, YearChart } from "@/components/gil/EvalCharts";
import { EvidenceTag, PageTitle, Panel, Stat } from "@/components/gil/ui";
import { DATA, daysSince, formatDate, pct } from "@/lib/gil/data";
import type { Confusion } from "@/lib/gil/types";

export const metadata: Metadata = { title: "Track record and model evaluation" };

const MODEL_LABEL: Record<string, string> = {
  climatology: "Base rate (same probability everywhere)",
  history: "Persistence baseline (recent-conflict history only)",
  logit: "Logistic regression",
  xgb: "GIL model (gradient boosting)",
};

const f3 = (x: number | null | undefined) => (x == null ? "n/a" : x.toFixed(3));
const f4 = (x: number | null | undefined) => (x == null ? "n/a" : x.toFixed(4));

export default function Performance() {
  const p90 = DATA.performance["90"];
  const archived = DATA.forecastArchives.reduce((n, a) => n + a.rows, 0);
  const resolved = DATA.outcomesCount;
  const liveRows = Object.entries(DATA.live);
  const lag =
    DATA.meta.forecastDate && DATA.meta.dataCutoff
      ? daysSince(DATA.meta.dataCutoff, new Date(DATA.meta.forecastDate + "T00:00:00Z"))
      : null;
  const xgb = p90?.pooled.xgb;
  const hist = p90?.pooled.history;
  const skillVsPersistence = xgb && hist ? 1 - xgb.brier / hist.brier : null;
  const watch = DATA.thresholdStats.watch;
  const warning = DATA.thresholdStats.warning;

  return (
    <>
      <PageTitle
        title="Track record and model evaluation"
        lead="How well GIL's forecasts have performed, measured against simple baselines, including false alarms, missed events and calibration. We publish weaknesses as well as strengths."
      />

      <div className="grid grid-cols-2 gap-3 min-[900px]:grid-cols-4">
        <Stat label="Forecasts archived" value={archived} note="Every published forecast is kept" />
        <Stat label="Forecasts resolved" value={resolved} note="Live track record so far" />
        <Stat
          label="Brier skill vs persistence (90 days)"
          value={skillVsPersistence == null ? "n/a" : `${Math.round(skillVsPersistence * 100)}%`}
          note="Backtest 2012–2026; 0% = no better than persistence"
        />
        <Stat
          label="New conflicts caught at watch level"
          value={`${watch?.onset.xgb.tp ?? 0} of ${DATA.onsetPositives}`}
          note="Backtest, 90-day horizon"
        />
      </div>

      <Panel title="Live track record">
        <p className="mt-0 text-[14px]">
          Every published forecast is scored automatically by the weekly pipeline once UCDP data cover its
          whole window. Scores use the UCDP data available at that time, including preliminary Candidate
          events, so they are provisional until UCDP&apos;s final annual release. The reference is
          persistence: &quot;conflict if there was any in the 12 months before the cutoff&quot;.
        </p>
        {liveRows.length === 0 ? (
          <p className="m-0 text-[14px]">
            <b>No live forecast has been scored yet.</b> The first forecasts were issued on{" "}
            {formatDate(DATA.meta.forecastDate)} with data to {formatDate(DATA.meta.dataCutoff)}; the 30-day
            ones will be scored when the pipeline first receives UCDP data for November 2026. Until then, the
            only evidence of skill is the historical backtest below, which is weaker evidence than a live
            record.
          </p>
        ) : (
          <div
            className="overflow-x-auto"
            tabIndex={0}
            role="region"
            aria-label="Table (scrolls sideways on small screens)"
          >
            <table className="w-full min-w-[640px] text-[14px]">
              <thead className="text-mut text-left text-[12px]">
                <tr>
                  <th className="py-1 font-normal">Horizon</th>
                  <th className="py-1 text-right font-normal">Forecasts scored</th>
                  <th className="py-1 text-right font-normal">Conflict occurred</th>
                  <th className="py-1 text-right font-normal">Brier, GIL model</th>
                  <th className="py-1 text-right font-normal">Brier, persistence</th>
                  <th className="py-1 text-right font-normal">Warnings correct / false / missed</th>
                </tr>
              </thead>
              <tbody>
                {liveRows.map(([h, l]) => (
                  <tr key={h} className="border-line border-t">
                    <td className="py-1.5">
                      {h} days <span className="text-dim text-[12px]">({l.cutoffs.join(", ")})</span>
                    </td>
                    <td className="py-1.5 text-right tabular-nums">{l.n}</td>
                    <td className="py-1.5 text-right tabular-nums">{l.events}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{f4(l.brier)}</td>
                    <td className="py-1.5 text-right font-mono tabular-nums">{f4(l.brierPersistence)}</td>
                    <td className="py-1.5 text-right tabular-nums">
                      {l.atThreshold.warning.tp} / {l.atThreshold.warning.fp} / {l.atThreshold.warning.fn}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="text-dim mt-2 mb-0 text-[12px]">
          Per-forecast outcomes: data/early-warning/archive/outcomes.csv in the open data. Alert outcomes:{" "}
          <Link href="/alerts">alert archive</Link>.
        </p>
      </Panel>

      <Panel title="Backtest: accuracy against baselines">
        <p className="text-mut mt-0 text-[14px]">
          Rolling-origin evaluation: for each year from {p90?.testYears[0]} to {p90?.testYears.at(-1)}, models
          are trained only on earlier data and scored on that year. Brier score: lower is better (0 is
          perfect). Country-months pooled across all test years.
        </p>
        <div
          className="overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Table (scrolls sideways on small screens)"
        >
          <table className="w-full min-w-[640px] text-[14px]">
            <thead className="text-mut text-left text-[12px]">
              <tr>
                <th className="py-1 font-normal">Model</th>
                {["30", "90", "180"].map((h) => (
                  <th key={h} className="py-1 text-right font-normal">
                    Brier, {h} days
                  </th>
                ))}
                <th className="py-1 text-right font-normal">Brier, 90 days, new conflicts only</th>
              </tr>
            </thead>
            <tbody>
              {["climatology", "history", "logit", "xgb"].map((m) => (
                <tr key={m} className={`border-line border-t ${m === "xgb" ? "font-semibold" : ""}`}>
                  <td className="py-1.5">{MODEL_LABEL[m]}</td>
                  {["30", "90", "180"].map((h) => (
                    <td key={h} className="py-1.5 text-right font-mono tabular-nums">
                      {f4(DATA.performance[h]?.pooled[m]?.brier)}
                    </td>
                  ))}
                  <td className="py-1.5 text-right font-mono tabular-nums">{f4(p90?.onset[m]?.brier)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 mb-0 text-[14px]">
          <b>Reading this honestly:</b> the GIL model beats the base rate by a wide margin, but most of that
          comes from knowing where conflict already is. Against persistence, the gain is about{" "}
          {skillVsPersistence == null ? "n/a" : `${Math.round(skillVsPersistence * 100)}%`}. For new conflicts
          (country-months with no state-based event in the previous 12 months,{" "}
          {DATA.onsetRows.toLocaleString("en-GB")} cases, {DATA.onsetPositives} onsets), the highest
          probability the model ever gave to an onset that then happened was {pct(DATA.onsetMaxP)}.
        </p>
      </Panel>

      <Panel title="False alarms and missed events (90-day backtest)">
        <p className="text-mut mt-0 text-[14px]">
          Computed from {DATA.backtestRows.toLocaleString("en-GB")} out-of-sample country-month predictions
          published in the repository (data/early-warning/backtest-90d.csv), at GIL&apos;s alert thresholds.
        </p>
        <div
          className="overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Table (scrolls sideways on small screens)"
        >
          <table className="w-full min-w-[720px] text-[14px]">
            <thead className="text-mut text-left text-[12px]">
              <tr>
                <th className="py-1 font-normal">Threshold</th>
                <th className="py-1 font-normal">Model</th>
                <th className="py-1 text-right font-normal">Alerts that came true</th>
                <th className="py-1 text-right font-normal">False alarms</th>
                <th className="py-1 text-right font-normal">Missed events</th>
                <th className="py-1 text-right font-normal">False-alarm ratio</th>
                <th className="py-1 text-right font-normal">New conflicts caught</th>
              </tr>
            </thead>
            <tbody>
              {[
                ["Watch", watch],
                ["Warning", warning],
              ].flatMap(([label, s]) =>
                (["history", "xgb"] as const).map((m) => {
                  const st = s as typeof watch;
                  const a: Confusion = st.all[m];
                  const o: Confusion = st.onset[m];
                  return (
                    <tr key={`${label}-${m}`} className="border-line border-t">
                      <td className="py-1.5">
                        {label as string} (≥ {pct(st.threshold)})
                      </td>
                      <td className="py-1.5">{m === "xgb" ? "GIL model" : "Persistence"}</td>
                      <td className="py-1.5 text-right tabular-nums">{a.tp.toLocaleString("en-GB")}</td>
                      <td className="py-1.5 text-right tabular-nums">{a.fp.toLocaleString("en-GB")}</td>
                      <td className="py-1.5 text-right tabular-nums">{a.fn.toLocaleString("en-GB")}</td>
                      <td className="py-1.5 text-right tabular-nums">{f3(a.falseAlarmRatio)}</td>
                      <td className="py-1.5 text-right tabular-nums">
                        {o.tp} of {o.tp + o.fn}
                      </td>
                    </tr>
                  );
                }),
              )}
            </tbody>
          </table>
        </div>
        <p className="text-dim mt-2 mb-0 text-[12px]">
          The persistence baseline gives each country the historical rate of conflict for countries with the
          same recent record (any state-based event last month; any in the last 12 months). It uses nothing
          else.
        </p>
      </Panel>

      <div className="grid gap-x-12 gap-y-10 min-[1000px]:grid-cols-2">
        <Panel title="Calibration (90 days, GIL model)">
          <p className="text-mut mt-0 text-[14px]">
            When the model says X%, how often did conflict follow? Well-calibrated forecasts have similar
            numbers in both columns.
          </p>
          {p90?.calibration && (
            <div className="mb-4">
              <CalibrationChart bins={p90.calibration} />
            </div>
          )}
          <table className="w-full text-[14px]">
            <thead className="text-mut text-left text-[12px]">
              <tr>
                <th className="py-1 font-normal">Forecast range</th>
                <th className="py-1 text-right font-normal">Cases</th>
                <th className="py-1 text-right font-normal">Average forecast</th>
                <th className="py-1 text-right font-normal">Observed frequency</th>
              </tr>
            </thead>
            <tbody>
              {p90?.calibration.map((b) => (
                <tr key={b.bin_low} className="border-line border-t">
                  <td className="py-1.5">
                    {Math.round(b.bin_low * 100)}–{Math.round(b.bin_high * 100)}%
                  </td>
                  <td className="py-1.5 text-right tabular-nums">{b.n.toLocaleString("en-GB")}</td>
                  <td className="py-1.5 text-right tabular-nums">{(b.mean_predicted * 100).toFixed(1)}%</td>
                  <td className="py-1.5 text-right tabular-nums">{(b.observed_rate * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
        <Panel title="Lead time and data freshness">
          <ul className="m-0 flex list-disc flex-col gap-2 pl-5 text-[14px]">
            <li>
              Forecast windows start the day after the data cutoff. The latest forecasts were issued{" "}
              {lag ?? "n/a"} days after the cutoff, so the usable lead time of a &quot;90-day&quot; forecast
              is roughly {lag == null ? "n/a" : 90 - lag} days.
            </li>
            <li>
              Today the newest data are {daysSince(DATA.meta.dataCutoff)} days old (cutoff{" "}
              {formatDate(DATA.meta.dataCutoff)}). The delay comes from UCDP&apos;s monthly release cycle.
            </li>
            <li>
              The pipeline runs every Monday. See <Link href="/sources">source status</Link> for the last run
              of each source.
            </li>
          </ul>
        </Panel>
      </div>

      <Panel title="Year by year (90 days, Brier score)">
        {p90?.byYear && (
          <div className="mb-5">
            <YearChart years={p90.byYear} />
          </div>
        )}
        <div
          className="overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Table (scrolls sideways on small screens)"
        >
          <table className="w-full min-w-[560px] text-[14px]">
            <thead className="text-mut text-left text-[12px]">
              <tr>
                <th className="py-1 font-normal">Test year</th>
                <th className="py-1 text-right font-normal">Base rate</th>
                <th className="py-1 text-right font-normal">Persistence</th>
                <th className="py-1 text-right font-normal">GIL model</th>
                <th className="py-1 text-right font-normal">GIL better than persistence?</th>
              </tr>
            </thead>
            <tbody>
              {p90?.byYear.map((y) => (
                <tr key={y.year} className="border-line border-t">
                  <td className="py-1.5">
                    {y.year}
                    {y.year === Number(DATA.builtAt.slice(0, 4)) ? " (partial)" : ""}
                  </td>
                  <td className="py-1.5 text-right font-mono tabular-nums">{f4(y.brier.climatology)}</td>
                  <td className="py-1.5 text-right font-mono tabular-nums">{f4(y.brier.history)}</td>
                  <td className="py-1.5 text-right font-mono tabular-nums">{f4(y.brier.xgb)}</td>
                  <td className="py-1.5 text-right">
                    {y.brier.xgb != null && y.brier.history != null
                      ? y.brier.xgb < y.brier.history
                        ? "Yes"
                        : "No"
                      : "n/a"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-dim mt-2 mb-0 text-[12px]">
          <EvidenceTag kind="model" /> Source: data/early-warning/evaluation.json, written by the pipeline run{" "}
          {DATA.meta.runId?.slice(0, 8)}.
        </p>
      </Panel>
    </>
  );
}
