import type { Metadata } from "next";
import Link from "next/link";
import { EvidenceTag, PageTitle, SectionHead, type EvidenceKind } from "@/components/gil/ui";
import { formatDate, pct } from "@/lib/gil/data";
import {
  RISK,
  safeUrl,
  validatedTarget,
  type Election,
  type RiskCountry,
  type RiskMonitor,
  type Validation,
} from "@/lib/gil/risk";

export const metadata: Metadata = {
  title: "Risk monitor: five categories",
  description:
    "GIL's monitoring of political instability, interstate tensions, political violence, economic crises and democratic backsliding, with each model's validation record.",
};

const MODEL_NAMES: Record<string, string> = {
  climatology: "Base rate",
  rule: "Simple rule",
  history: "Persistence",
  logit: "Logistic model",
  xgb: "Boosted trees",
  xgb_cal: "Boosted trees, recalibrated",
};

function evidenceOf(source: string, evidence: string): EvidenceKind {
  if (evidence === "model-forecast") return "model";
  if (evidence === "gil-judgement") return "judgement";
  if (evidence === "external-data") return "external";
  if (evidence === "reported") return "reported";
  // UCDP counts for the last 12 months include Candidate (preliminary) events.
  return source === "ucdp-ged" ? "reported" : "verified";
}

const num = (v: number | null | undefined, d = 0) =>
  v == null ? "n/a" : v.toLocaleString("en-GB", { maximumFractionDigits: d, minimumFractionDigits: d });
const f3 = (v: number | null | undefined) => (v == null ? "n/a" : v.toFixed(3));
const signed = (v: number | null | undefined, d = 2) =>
  v == null ? "n/a" : (v > 0 ? "+" : "") + v.toFixed(d);

function Result({ v }: { v: Validation | undefined }) {
  if (!v || v.status !== "run")
    return <span className="text-dim">Not run{v?.reason ? ` (${v.reason})` : ""}</span>;
  if (v.passed) return <span className="text-ok font-semibold">Passed</span>;
  const failed = Object.entries(v.checks)
    .filter(([, ok]) => !ok)
    .map(([k]) => CHECK_NAMES[k] ?? k);
  return (
    <span>
      <span className="text-warn font-semibold">Not passed</span>
      <span className="text-dim block text-[11.5px]">Failed: {failed.join("; ")}</span>
    </span>
  );
}

const CHECK_NAMES: Record<string, string> = {
  skill_above_zero: "skill above zero",
  beats_history: "beats persistence",
  calibrated_in_large: "calibration",
  beats_rule: "beats simple rule",
  stable_in_both_halves: "stable over time",
};

function ValidationTable({ risk }: { risk: RiskMonitor }) {
  const rows = risk.categories.flatMap((c) => c.targets.map((t) => ({ c, t, v: risk.validation[t.id] })));
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[980px] text-[14px] [&_td]:px-2 [&_th]:px-2">
        <thead className="text-mut text-left text-[12px]">
          <tr>
            <th className="py-1 font-normal">Category and target</th>
            <th className="py-1 text-right font-normal">Cases / events</th>
            <th className="py-1 text-right font-normal">Brier, best model</th>
            <th className="py-1 text-right font-normal">Brier, persistence</th>
            <th className="py-1 text-right font-normal">Brier, simple rule</th>
            <th className="py-1 text-right font-normal">Skill vs base rate (95% interval)</th>
            <th className="py-1 pl-4 text-right font-normal">AUC</th>
            <th className="py-1 pl-5 font-normal">Protocol result</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ c, t, v }) => {
            const b = v?.best_model && v.pooled ? v.pooled[v.best_model] : undefined;
            const h = v?.pooled?.history;
            const s = b?.skill_vs_climatology;
            return (
              <tr key={t.id} className="border-line border-t align-top">
                <td className="py-1.5">
                  <b>{c.title}</b> <span className="text-dim font-mono text-[12px]">{t.id}</span>
                  <span className="text-mut block text-[12.5px]">{t.definition}</span>
                </td>
                <td className="py-1.5 text-right tabular-nums">
                  {b ? `${num(b.n)} / ${num(b.events)}` : "n/a"}
                </td>
                <td className="py-1.5 text-right font-mono tabular-nums">
                  {b ? b.brier.toFixed(4) : "n/a"}
                  {v?.best_model && (
                    <span className="text-dim block text-[11.5px]">{MODEL_NAMES[v.best_model]}</span>
                  )}
                </td>
                <td className="py-1.5 text-right font-mono tabular-nums">{h ? h.brier.toFixed(4) : "n/a"}</td>
                <td className="py-1.5 text-right font-mono tabular-nums">
                  {v?.pooled?.rule ? v.pooled.rule.brier.toFixed(4) : "n/a"}
                </td>
                <td className="py-1.5 text-right font-mono tabular-nums">
                  {s ? `${signed(s.point)} (${signed(s.low)} to ${signed(s.high)})` : "n/a"}
                </td>
                <td className="py-1.5 pl-4 text-right font-mono tabular-nums">{f3(b?.auc)}</td>
                <td className="py-1.5 pl-5">
                  <Result v={v} />
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function leadText(v: Validation): string {
  const l = v.lead_time;
  if (!l) return "Issued 1 January for the next year; the source dates events by year only";
  if (l.onsets != null)
    return `${l.onsets} new outbreaks: ${l.warned_1_3_months ?? 0} warned 1-3 months ahead, ${l.warned_4_6_months ?? 0} warned 4-6 months ahead, ${l.not_warned ?? 0} not warned`;
  if (l.events != null)
    return `${l.warned_events ?? 0} of ${l.events} events had a forecast at or above ${pct(v.pooled?.[v.best_model ?? ""]?.threshold ?? null)} on 1 January${l.median_lead_months != null ? `; median ${num(l.median_lead_months, 1)} months before the event` : ""}`;
  return "Issued 1 January for the next year; the source dates events by year only";
}

function EarlyWarningTable({ risk }: { risk: RiskMonitor }) {
  const rows = risk.categories.flatMap((c) =>
    c.targets
      .map((t) => ({ c, t, v: risk.validation[t.id] }))
      .filter(({ v }) => v?.status === "run" && v.best_model),
  );
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[980px] text-[14px] [&_td]:px-2 [&_th]:px-2">
        <thead className="text-mut text-left text-[12px]">
          <tr>
            <th className="py-1 font-normal">Target</th>
            <th className="py-1 text-right font-normal">Top 10% alerts: hits / false alarms / missed</th>
            <th className="py-1 text-right font-normal">New cases only: AUC, model vs persistence</th>
            <th className="py-1 pl-5 font-normal">Better than persistence on new cases?</th>
            <th className="py-1 font-normal">Lead time</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ t, v }) => {
            const b = v.pooled![v.best_model!];
            const t10 = b.top10;
            const ob = v.onset?.[v.best_model!];
            const oh = v.onset?.history;
            return (
              <tr key={t.id} className="border-line border-t align-top">
                <td className="py-1.5 font-mono text-[12.5px] whitespace-nowrap">{t.id}</td>
                <td className="py-1.5 text-right font-mono tabular-nums">
                  {t10 ? `${num(t10.hits)} / ${num(t10.false_alarms)} / ${num(t10.missed)}` : "n/a"}
                </td>
                <td className="py-1.5 text-right font-mono tabular-nums">
                  {f3(ob?.auc)} vs {f3(oh?.auc)}
                  <span className="text-dim block text-[11.5px]">{num(ob?.events)} new cases</span>
                </td>
                <td className="py-1.5 pl-5">
                  {v.early_warning_value ? (
                    <span className={v.passed ? "text-ok font-semibold" : "text-mut"}>
                      Yes{v.passed ? "" : " (model failed the protocol)"}
                    </span>
                  ) : (
                    <span className="text-mut">No: tracks continuing situations</span>
                  )}
                </td>
                <td className="text-mut py-1.5 text-[13px]">{leadText(v)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function ElectionsTable({ rows }: { rows: Election[] }) {
  if (!rows.length) return <p className="text-mut m-0 text-[14px]">No elections listed for this period.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[620px] text-[14px] [&_td]:px-2 [&_th]:px-2">
        <thead className="text-mut text-left text-[12px]">
          <tr>
            <th className="py-1 font-normal">Date</th>
            <th className="py-1 font-normal">Country</th>
            <th className="py-1 font-normal">Vote</th>
            <th className="py-1 font-normal">Cited source</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((e) => {
            const u = safeUrl(e.source_url);
            return (
              <tr key={`${e.iso3}-${e.date}-${e.office}`} className="border-line border-t">
                <td className="py-1.5 font-mono tabular-nums">{e.date}</td>
                <td className="py-1.5">
                  <Link href={`/countries/${e.iso3}`}>{e.country}</Link>
                </td>
                <td className="py-1.5">{e.office}</td>
                <td className="py-1.5">
                  {u ? (
                    <a href={u} rel="nofollow noopener noreferrer" className="underline">
                      {new URL(u).hostname.replace(/^www\./, "")}
                    </a>
                  ) : (
                    <span className="text-dim">none cited</span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

type Col = { head: string; cell: (c: RiskCountry) => React.ReactNode; right?: boolean };

function WatchTable({ rows, cols }: { rows: RiskCountry[]; cols: Col[] }) {
  if (!rows.length) return <p className="text-mut m-0 text-[14px]">No country meets the listing rule.</p>;
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[620px] text-[14px]">
        <thead className="text-mut text-left text-[12px]">
          <tr>
            <th className="py-1 font-normal">Country</th>
            {cols.map((c) => (
              <th key={c.head} className={`py-1 font-normal ${c.right ? "text-right" : ""}`}>
                {c.head}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.iso3} className="border-line border-t">
              <td className="py-1.5">
                <Link href={`/countries/${r.iso3}`}>{r.name}</Link>
              </td>
              {cols.map((c) => (
                <td key={c.head} className={`py-1.5 ${c.right ? "text-right font-mono tabular-nums" : ""}`}>
                  {c.cell(r)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Sanctions({ risk }: { risk: RiskMonitor }) {
  const rows = risk.countries.filter(
    (c) => c["economic-crises"].sanctions_un || c["economic-crises"].sanctions_ofac,
  );
  const m = risk.sanctions_meta;
  return (
    <div>
      <h3 className="font-display mt-0 mb-1 text-[16px] font-bold">Country sanctions regimes</h3>
      <p className="text-mut mt-0 mb-2 flex flex-wrap items-center gap-2 text-[13px]">
        <EvidenceTag kind="verified" />
        UN Security Council consolidated list
        {m?.un_generated ? ` (generated ${m.un_generated.slice(0, 10)})` : ""} and US Treasury OFAC SDN list.
        Only regimes and programmes tied to one country are counted; terrorism, cyber and narcotics lists are
        not. Monitoring only: not used in any model.
      </p>
      <WatchTable
        rows={rows}
        cols={[
          {
            head: "UN regime (designations)",
            cell: (c) => {
              const u = c["economic-crises"].sanctions_un;
              return u ? `${u.regime} (${u.designations})` : "None";
            },
          },
          {
            head: "OFAC programmes (designations)",
            cell: (c) => {
              const o = c["economic-crises"].sanctions_ofac;
              return o ? `${o.programs.join(", ")} (${o.designations})` : "None";
            },
          },
        ]}
      />
    </div>
  );
}

function probCol(get: (c: RiskCountry) => { probability: number | null } | null, head: string): Col {
  return { head, right: true, cell: (c) => pct(get(c)?.probability ?? null) };
}

function watchlist(risk: RiskMonitor, id: string): { rule: string; rows: RiskCountry[]; cols: Col[] } {
  const C = risk.countries;
  const passed = (t: string) => !!risk.validation[t]?.passed;
  switch (id) {
    case "political-instability": {
      const rows = C.filter((c) => c["political-instability"].coups_5y > 0).sort(
        (a, b) =>
          b["political-instability"].coups_5y - a["political-instability"].coups_5y ||
          (b["political-instability"].last_coup?.date ?? "").localeCompare(
            a["political-instability"].last_coup?.date ?? "",
          ),
      );
      const cols: Col[] = [
        { head: "Coup attempts, 5 years", right: true, cell: (c) => c["political-instability"].coups_5y },
        {
          head: "Most recent",
          cell: (c) => {
            const l = c["political-instability"].last_coup;
            return l ? `${formatDate(l.date)} (${l.outcome})` : "n/a";
          },
        },
        {
          head: "Democracy index",
          right: true,
          cell: (c) => f3(c["political-instability"].polyarchy?.value),
        },
      ];
      if (validatedTarget(risk, "PI-COUP"))
        cols.push(probCol((c) => c["political-instability"].model, "Coup attempt next year"));
      return { rule: "Countries with at least one coup attempt in the last five years.", rows, cols };
    }
    case "interstate-tensions": {
      const rows = C.filter((c) => c["interstate-tensions"].interstate_10y > 0).sort(
        (a, b) =>
          Number(b["interstate-tensions"].interstate_now) - Number(a["interstate-tensions"].interstate_now) ||
          b["interstate-tensions"].interstate_10y - a["interstate-tensions"].interstate_10y,
      );
      return {
        rule: `Countries that were party to an interstate armed conflict in the last ten years (UCDP/PRIO, to ${rows[0]?.["interstate-tensions"].interstate_year ?? "latest year"}).`,
        rows,
        cols: [
          {
            head: "In interstate conflict, latest year",
            cell: (c) => {
              const t = c["interstate-tensions"];
              if (!t.interstate_now) return "No";
              if (t.interstate_primary == null) return "Yes";
              return t.interstate_primary ? "Yes, primary party" : "Yes, supporting (secondary) party";
            },
          },
          {
            head: "Years of the last ten",
            right: true,
            cell: (c) => c["interstate-tensions"].interstate_10y,
          },
          {
            head: "Military spending, % GDP",
            right: true,
            cell: (c) => num(c["interstate-tensions"].milex?.value, 1),
          },
        ],
      };
    }
    case "political-violence": {
      const tot = (c: RiskCountry) =>
        (c["political-violence"].ns_events_12m ?? 0) + (c["political-violence"].os_events_12m ?? 0);
      const rows = C.filter((c) => tot(c) > 0)
        .sort((a, b) => tot(b) - tot(a))
        .slice(0, 20);
      const cols: Col[] = [
        {
          head: "Non-state events, 12 months",
          right: true,
          cell: (c) => num(c["political-violence"].ns_events_12m),
        },
        {
          head: "Attacks on civilians, 12 months",
          right: true,
          cell: (c) => num(c["political-violence"].os_events_12m),
        },
        {
          head: "Civilian deaths, 12 months",
          right: true,
          cell: (c) => num(c["political-violence"].os_fat_12m),
        },
      ];
      if (passed("PV-NS"))
        cols.push(probCol((c) => c["political-violence"].model_ns, "Non-state, next 3 months"));
      if (passed("PV-OS"))
        cols.push(probCol((c) => c["political-violence"].model_os, "Civilians, next 3 months"));
      return {
        rule: "The 20 countries with the most UCDP non-state and one-sided events in the last 12 months.",
        rows,
        cols,
      };
    }
    case "economic-crises": {
      const d = (c: RiskCountry) =>
        (c["economic-crises"].gdp_growth?.value ?? 0) < -2 ||
        (c["economic-crises"].inflation?.value ?? 0) > 20;
      const rows = C.filter(d).sort(
        (a, b) => (b["economic-crises"].inflation?.value ?? 0) - (a["economic-crises"].inflation?.value ?? 0),
      );
      const cols: Col[] = [
        {
          head: "Inflation, %",
          right: true,
          cell: (c) =>
            `${num(c["economic-crises"].inflation?.value, 1)} (${c["economic-crises"].inflation?.year ?? "n/a"})`,
        },
        {
          head: "GDP growth, %",
          right: true,
          cell: (c) =>
            `${num(c["economic-crises"].gdp_growth?.value, 1)} (${c["economic-crises"].gdp_growth?.year ?? "n/a"})`,
        },
        {
          head: "Reserves, months of imports",
          right: true,
          cell: (c) => num(c["economic-crises"].reserves?.value, 1),
        },
      ];
      if (passed("EC-DIST"))
        cols.push(probCol((c) => c["economic-crises"].model, "Distress, two years ahead"));
      return {
        rule: "Countries whose latest World Bank figures show inflation above 20% or growth below -2%.",
        rows,
        cols,
      };
    }
    default: {
      const rows = C.filter((c) => (c["elections-democracy"].polyarchy_change_3y ?? 0) <= -0.05).sort(
        (a, b) =>
          (a["elections-democracy"].polyarchy_change_3y ?? 0) -
          (b["elections-democracy"].polyarchy_change_3y ?? 0),
      );
      const cols: Col[] = [
        { head: "Democracy index", right: true, cell: (c) => f3(c["elections-democracy"].polyarchy?.value) },
        {
          head: "Change over 3 years",
          right: true,
          cell: (c) => signed(c["elections-democracy"].polyarchy_change_3y, 3),
        },
      ];
      if (validatedTarget(risk, "EL-BACK"))
        cols.push(probCol((c) => c["elections-democracy"].model, "Decline of 0.05+ by 2027 (experimental)"));
      return {
        rule: "Countries whose V-Dem electoral democracy index fell by 0.05 or more over the last three published years.",
        rows,
        cols,
      };
    }
  }
}

export default function RiskMonitorPage() {
  if (!RISK)
    return (
      <PageTitle
        title="Risk monitor"
        lead="The five-category risk monitor is being built. No results are available in this version of the site."
      />
    );
  const risk = RISK;
  return (
    <>
      <PageTitle
        kicker={<span>In development · lab results of {formatDate(risk.generated_at.slice(0, 10))}</span>}
        title="Risk monitor: five categories"
        lead="What GIL tracks for political instability, interstate tensions, political violence, economic crises and democratic backsliding. Each category has its own indicators and its own model. A model's probabilities are shown only after it passes a validation protocol that was fixed before testing."
      />
      <div className="border-watchfill bg-watchbg text-mut border-l-[3px] px-4 py-3 text-[14px]">
        <p className="m-0">
          <b className="text-ink">Lab results, not analyst-reviewed.</b> The country lists follow fixed rules
          on published data; they are not GIL judgements. Probabilities appear only for models that passed the
          protocol, and they are experimental model forecasts. The armed-conflict forecasts on{" "}
          <Link href="/early-warning">Early warning</Link> are unchanged and come from a separate model.
        </p>
      </div>

      <section>
        <SectionHead title="How each category model performed" id="validation">
          Rolling-origin backtests: each test year is predicted only with data available before it. Skill
          above zero means better than predicting the base rate for everyone. Persistence predicts from a
          country&apos;s own recent history only. Protocol: {risk.protocol}.
        </SectionHead>
        <ValidationTable risk={risk} />
      </section>

      <section>
        <SectionHead
          title="Early warning: false alarms, missed events and lead time"
          id="early-warning-measures"
        >
          Passing the protocol can mean a model mostly recognises situations that are already under way. These
          measures ask whether it also warns of new cases (no event in the previous year or 12 months). Top
          10% alerts: the riskiest tenth of all forecasts treated as warnings.
        </SectionHead>
        <EarlyWarningTable risk={risk} />
      </section>

      {risk.categories.map((c) => {
        const w = watchlist(risk, c.id);
        return (
          <section key={c.id} id={c.id} className="flex flex-col gap-4">
            <SectionHead title={c.title}>{c.question}</SectionHead>
            <p className="m-0 max-w-[80ch] text-[15px]">{c.method}</p>
            <div>
              <h3 className="font-display mt-0 mb-2 text-[16px] font-bold">Indicators</h3>
              <ul className="m-0 flex list-none flex-col gap-1.5 p-0 text-[14px]">
                {c.indicators.map((i) => (
                  <li key={i.id} className="flex flex-wrap items-center gap-2">
                    <EvidenceTag kind={evidenceOf(i.source, i.evidence)} />
                    <span>{i.label}</span>
                    <span className="text-dim text-[12.5px]">
                      {i.cadence}; {i.direction}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <h3 className="font-display mt-0 mb-1 text-[16px] font-bold">
                Countries meeting the listing rule
              </h3>
              <p className="text-mut mt-0 mb-2 text-[13px]">{w.rule}</p>
              <WatchTable rows={w.rows} cols={w.cols} />
            </div>
            {c.id === "economic-crises" && <Sanctions risk={risk} />}
            {c.id === "elections-democracy" && (
              <div>
                <h3 className="font-display mt-0 mb-1 text-[16px] font-bold">Upcoming national votes</h3>
                <p className="text-mut mt-0 mb-2 flex flex-wrap items-center gap-2 text-[13px]">
                  <EvidenceTag kind="reported" />
                  From Wikipedia&apos;s national electoral calendar (CC BY-SA 4.0), with the source each entry
                  cites. Dates are reported, not yet checked by GIL against electoral authorities.
                </p>
                <ElectionsTable rows={(risk.elections ?? []).slice(0, 40)} />
              </div>
            )}
            {c.limits.length > 0 && (
              <div className="text-mut text-[13.5px]">
                <b className="text-ink">Limits.</b> {c.limits.join(" ")}
              </div>
            )}
          </section>
        );
      })}
    </>
  );
}
