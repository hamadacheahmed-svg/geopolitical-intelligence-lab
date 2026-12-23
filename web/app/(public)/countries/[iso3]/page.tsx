import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { CountryRisk } from "@/components/gil/CountryRisk";
import { HistoryChart } from "@/components/gil/HistoryChart";
import {
  EvidenceTag,
  Freshness,
  LevelBadge,
  ModelNotice,
  Panel,
  ProbBar,
  ProbScale,
  SectionHead,
} from "@/components/gil/ui";
import {
  DATA,
  explain,
  formatDate,
  getCountry,
  interval,
  levelFor,
  monthLabel,
  pct,
  visiblePublications,
} from "@/lib/gil/data";

export function generateStaticParams() {
  return DATA.countries.map((c) => ({ iso3: c.iso3 }));
}

export async function generateMetadata({ params }: PageProps<"/countries/[iso3]">): Promise<Metadata> {
  const { iso3 } = await params;
  const c = getCountry(iso3);
  return { title: c ? `${c.name}: country profile` : "Country not found" };
}

function fmtIndicator(key: string, v: number | null | undefined): string {
  if (v == null) return "Missing";
  switch (key) {
    case "wb_log_pop": {
      const n = Math.exp(v);
      return n >= 1e6 ? `${(n / 1e6).toFixed(1)} million` : `${Math.round(n).toLocaleString("en-GB")}`;
    }
    case "wb_log_gdppc":
      return `US$${Math.round(Math.exp(v)).toLocaleString("en-GB")}`;
    case "wb_gdp_growth":
      return `${v.toFixed(1)}%`;
    case "wb_infant_mort":
      return `${v.toFixed(1)}`;
    default:
      return v.toFixed(2);
  }
}

const STRUCTURAL = [
  { key: "vdem_polyarchy", label: "Electoral democracy index (0–1)", source: "V-Dem via Our World in Data" },
  { key: "vdem_libdem", label: "Liberal democracy index (0–1)", source: "V-Dem via Our World in Data" },
  { key: "wb_log_gdppc", label: "GDP per capita (constant US$)", source: "World Bank WDI" },
  { key: "wb_gdp_growth", label: "GDP growth", source: "World Bank WDI" },
  { key: "wb_infant_mort", label: "Infant mortality per 1,000 live births", source: "World Bank WDI" },
  { key: "wb_log_pop", label: "Population", source: "World Bank WDI" },
];

export default async function CountryPage({ params }: PageProps<"/countries/[iso3]">) {
  const { iso3 } = await params;
  const c = getCountry(iso3);
  if (!c) notFound();
  const level = levelFor(c.forecasts["90"].p);
  const months = DATA.meta.historyMonths;
  const pubs = visiblePublications().filter((p) => p.countries.includes(c.iso3));
  const i = c.indicators;
  const reviews = DATA.reviewNotes.filter((n) => n.iso3 === c.iso3);

  return (
    <>
      <header className="flex flex-col gap-3">
        <nav aria-label="Breadcrumb" className="text-dim text-[13.5px]">
          <Link href="/">Overview</Link> / <Link href="/countries">Countries</Link> / {c.name}
        </nav>
        <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
          <div className="flex flex-col gap-2">
            <h1 className="font-display m-0 text-[clamp(40px,5.2vw,64px)] leading-[1.02] font-bold tracking-[-0.015em]">
              {c.name}
            </h1>
            <p className="text-mut m-0 flex flex-wrap items-center gap-x-4 gap-y-1 text-[15px]">
              <span>{c.region}</span>
              {c.income && <span>{c.income} (World Bank)</span>}
              <span className="text-dim font-mono text-[13px]">{c.iso3}</span>
            </p>
          </div>
          <div className="flex flex-col items-start gap-1.5 min-[700px]:items-end">
            <span className="flex flex-wrap items-center gap-2">
              {reviews.some((n) => n.status === "under-review") && (
                <span className="bg-ink text-bg px-2 py-0.5 text-[12px] font-semibold">
                  Under editorial review
                </span>
              )}
              <LevelBadge level={level} />
            </span>
            <Freshness />
          </div>
        </div>
      </header>
      {reviews.map((n) => (
        <aside
          key={n.added + n.status}
          role="note"
          aria-label={n.status === "under-review" ? "Under editorial review" : "Editorial review note"}
          className="border-ink bg-panel grid grid-cols-[auto_minmax(0,1fr)] gap-4 border-2 px-5 py-4"
        >
          <span
            aria-hidden="true"
            className="bg-ink text-bg font-display grid h-8 w-8 place-items-center text-[17px] font-extrabold"
          >
            !
          </span>
          <div>
            <p className="font-display m-0 text-[17px] font-bold">
              {n.status === "under-review" ? "Under editorial review" : "Review completed"}
            </p>
            <p className="text-mut mt-1 mb-0 max-w-[90ch] text-[14.5px]">{n.note}</p>
            <p className="text-dim mt-1.5 mb-0 text-[12.5px]">Added {formatDate(n.added)}</p>
          </div>
        </aside>
      ))}

      <section>
        <SectionHead title="Armed-conflict risk assessment" aside={<EvidenceTag kind="model" />}>
          Probability that UCDP records at least one state-based armed-conflict event in {c.name} between{" "}
          {formatDate(nextDay(DATA.meta.dataCutoff))} and the end of each window. The range is an 80% interval
          for estimation uncertainty only; it does not cover errors in the data or the model&apos;s
          assumptions.
        </SectionHead>
        <div className="border-line grid border-b min-[800px]:grid-cols-3">
          {(["30", "90", "180"] as const).map((h) => {
            const f = c.forecasts[h];
            return (
              <div
                key={h}
                className="border-line flex flex-col gap-2 py-4 not-first:border-t min-[800px]:px-5 min-[800px]:not-first:border-t-0 min-[800px]:not-first:border-l min-[800px]:first:pl-0 min-[800px]:last:pr-0"
              >
                <span className="text-mut text-[13.5px]">
                  Next {h} days (to {formatDate(f.window_end)})
                </span>
                <span className="font-display text-[clamp(40px,4.4vw,54px)] leading-none font-bold tabular-nums">
                  {pct(f.p)}
                </span>
                <div>
                  <ProbBar p={f.p} p10={f.p10} p90={f.p90} />
                  <ProbScale />
                </div>
                <span className="text-dim text-[13px]">80% interval {interval(f.p10, f.p90)}</span>
              </div>
            );
          })}
        </div>
        {c.horizonInconsistency != null && c.horizonInconsistency >= 0.005 && (
          <p
            role="note"
            className="border-watchfill bg-watchbg text-ink mt-4 mb-0 border-l-[3px] px-4 py-2.5 text-[13.5px]"
          >
            Known model issue: the 180-day probability is lower than the 90-day probability (
            {pct(c.forecasts["180"].p)} vs {pct(c.forecasts["90"].p)}), which cannot both be right because the
            longer window contains the shorter one. GIL&apos;s investigation links this mainly to a missing
            World Bank indicator in the latest data. Read the 90-day figure as the more reliable one until the
            fix is approved.
          </p>
        )}
        <h3 className="mt-5 mb-1.5 text-[16px] font-semibold">Why the model gives this figure</h3>
        <ul className="text-mut m-0 flex max-w-[90ch] list-disc flex-col gap-1 pl-5 text-[14.5px]">
          {explain(c).map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
        <div className="mt-4">
          <ModelNotice compact />
        </div>
      </section>

      {c.alerts.length > 0 && (
        <Panel title="Alerts for this country">
          <ul className="flex flex-col gap-2 text-[14px]">
            {c.alerts.map((a) => (
              <li key={a.alert_id} className="border-line flex flex-wrap items-center gap-2 border-b pb-2">
                <EvidenceTag kind={a.kind === "observed_onset" ? "reported" : "model"} />
                <span className="text-dim text-[12px]">Data to {formatDate(a.data_cutoff)}</span>
                <span>{a.message}</span>
              </li>
            ))}
          </ul>
        </Panel>
      )}

      <Panel title={<>Conflict and security developments</>}>
        <h3 className="mt-0 mb-2 text-[16px] font-semibold">
          State-based armed-conflict events per month, {monthLabel(months[0])} to {monthLabel(months.at(-1))}
        </h3>
        {c.history ? (
          <>
            <HistoryChart
              months={months}
              counts={c.history.sb_n}
              label={`Monthly state-based armed-conflict events recorded by UCDP in ${c.name}`}
            />
            <p className="text-dim mt-1 mb-0 text-[12px]">
              Source: UCDP GED (final releases) and UCDP Candidate Events (most recent months, preliminary).
              Counted by month of event start.
            </p>
          </>
        ) : (
          <p className="text-mut text-[14px]">
            No monthly event history is stored for {c.name} in this snapshot, which normally means UCDP
            recorded no organised violence there in this period.
          </p>
        )}

        <h3 className="mt-8 mb-1.5 flex flex-wrap items-center gap-2 text-[16px] font-semibold">
          Recorded events, {DATA.meta.eventsWindow?.[0]} to {DATA.meta.eventsWindow?.[1]}{" "}
          <EvidenceTag kind="reported" />
        </h3>
        <p className="text-mut mt-0 text-[14px]">
          {c.recent.counts.stateBased} state-based, {c.recent.counts.nonState} non-state and{" "}
          {c.recent.counts.oneSided} one-sided violence events; best estimate {c.recent.fatalitiesBest}{" "}
          deaths. UCDP Candidate data are coded from news and NGO reports and may be revised before the final
          release.
        </p>
        {c.recent.events.length > 0 && (
          <div
            className="overflow-x-auto"
            tabIndex={0}
            role="region"
            aria-label="Table (scrolls sideways on small screens)"
          >
            <table className="w-full min-w-[640px] text-[13.5px]">
              <thead className="text-dim text-left text-[12.5px]">
                <tr className="border-ink border-b">
                  <th className="py-2 font-medium">Date</th>
                  <th className="py-2 font-medium">Type</th>
                  <th className="py-2 font-medium">Parties</th>
                  <th className="py-2 text-right font-medium">Deaths (best)</th>
                  <th className="py-2 pl-3 font-medium">Location and source report</th>
                </tr>
              </thead>
              <tbody>
                {c.recent.events.map((e) => (
                  <tr key={e.id} className="border-line border-b align-top">
                    <td className="py-2 pr-3 font-mono text-[12.5px] whitespace-nowrap">{e.date}</td>
                    <td className="py-2 pr-3 whitespace-nowrap">{e.type}</td>
                    <td className="py-2 pr-3">
                      {e.sideA} – {e.sideB}
                    </td>
                    <td className="font-display py-2 text-right font-bold tabular-nums">{e.best}</td>
                    <td className="text-mut py-2 pl-3">
                      {e.where}
                      {e.headline && <span className="text-dim block">{e.headline.slice(0, 160)}</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {c.recent.events.length === 30 && (
              <p className="text-dim mt-1 mb-0 text-[12px]">Showing the 30 most recent events.</p>
            )}
          </div>
        )}
      </Panel>

      <div className="grid gap-x-12 gap-y-10 min-[1000px]:grid-cols-2">
        <Panel
          title={
            <>
              Political, institutional and economic indicators <EvidenceTag kind="verified" />
            </>
          }
        >
          <table className="w-full text-[14px]">
            <tbody>
              {STRUCTURAL.map((s) => (
                <tr key={s.key} className="border-line border-b">
                  <th scope="row" className="py-2.5 pr-3 text-left font-normal">
                    {s.label}
                    <span className="text-dim block text-[12px]">{s.source}</span>
                  </th>
                  <td
                    className={`font-display py-2.5 text-right font-semibold tabular-nums ${i[s.key] == null ? "text-dim" : ""}`}
                  >
                    {fmtIndicator(s.key, i[s.key])}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="text-dim mt-2 mb-0 text-[12px]">
            Latest values available to the model at the data cutoff. The snapshot does not yet record the year
            of each value. Infant mortality is missing for every country in the latest data; this is a known
            issue.
          </p>
        </Panel>
        <Panel
          title={
            <>
              External comparisons <EvidenceTag kind="external" />
            </>
          }
        >
          <dl className="flex flex-col text-[14px]">
            <div className="border-line border-b pb-3">
              <dt className="font-semibold">VIEWS forecast (Uppsala University and PRIO)</dt>
              <dd className="text-mut m-0">
                {c.views
                  ? `Expected state-based fatalities for ${c.views.year}-${String(c.views.month).padStart(2, "0")}: ${c.views.mean.toFixed(2)} (run ${c.views.run}). A separate model with a different target; shown for comparison only.`
                  : "No VIEWS forecast in this snapshot."}
              </dd>
            </div>
            <div className="pt-3">
              <dt className="font-semibold">GDELT machine-coded events</dt>
              <dd className="text-mut m-0">
                {c.gdelt
                  ? `${c.gdelt.day}: ${c.gdelt.events_total} coded events, of which ${c.gdelt.material_conflict} material conflict and ${c.gdelt.violent_events} violent. Automated coding of news; unverified and noisy. Not used by the model.`
                  : "No GDELT data in this snapshot."}
              </dd>
            </div>
          </dl>
        </Panel>
      </div>

      <CountryRisk iso3={c.iso3} name={c.name} />

      <Panel title="GIL analysis">
        {pubs.length ? (
          <ul className="flex flex-col gap-2">
            {pubs.map((p) => (
              <li key={p.slug}>
                <Link href={`/publications/${p.slug}`}>{p.title}</Link>{" "}
                <span className="text-dim text-[12px]">
                  {p.type}, {formatDate(p.date)}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-mut m-0 text-[14px]">
            GIL has not published an analytical assessment of {c.name} yet. Figures on this page are data and
            model output, not analyst judgement. Coups, interstate conflict, economic distress and democratic
            decline are monitored in development on the <Link href="/risk-monitor">risk monitor</Link>.
          </p>
        )}
      </Panel>
    </>
  );
}

function nextDay(iso: string | null): string | null {
  if (!iso) return null;
  const d = new Date(iso + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + 1);
  return d.toISOString().slice(0, 10);
}
