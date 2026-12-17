import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { HistoryChart } from "@/components/gil/HistoryChart";
import { EvidenceTag, Freshness, LevelBadge, ModelNotice, PageTitle, Panel } from "@/components/gil/ui";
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
      <nav aria-label="Breadcrumb" className="text-mut text-[13px]">
        <Link href="/countries">Countries</Link> / {c.name}
      </nav>
      <PageTitle title={c.name} lead={`${c.region}${c.income ? ` · ${c.income} (World Bank)` : ""}`}>
        <div className="flex flex-wrap items-center gap-3">
          <LevelBadge level={level} />
          <Freshness />
        </div>
      </PageTitle>
      {reviews.map((n) => (
        <div
          key={n.added + n.status}
          role="note"
          aria-label={n.status === "under-review" ? "Under editorial review" : "Editorial review note"}
          className="border-warn/50 rounded-md border px-3 py-2 text-[14px]"
        >
          <p className="text-warn m-0 font-semibold">
            {n.status === "under-review" ? "Under editorial review" : "Review completed"} ·{" "}
            {formatDate(n.added)}
          </p>
          <p className="mt-1 mb-0">{n.note}</p>
        </div>
      ))}

      <Panel
        title={
          <>
            Armed-conflict risk assessment <EvidenceTag kind="model" />
          </>
        }
      >
        <p className="text-mut mt-0 text-[14px]">
          Probability that UCDP records at least one state-based armed-conflict event in {c.name} between{" "}
          {formatDate(nextDay(DATA.meta.dataCutoff))} and the end of each window. The range is an 80% interval
          for estimation uncertainty only; it does not cover errors in the data or the model&apos;s
          assumptions.
        </p>
        <div className="grid gap-3 min-[700px]:grid-cols-3">
          {(["30", "90", "180"] as const).map((h) => {
            const f = c.forecasts[h];
            return (
              <div key={h} className="border-line bg-panel2 rounded-md border p-3">
                <div className="text-mut text-[13px]">
                  Next {h} days (to {formatDate(f.window_end)})
                </div>
                <div className="font-mono text-[28px] font-semibold">{pct(f.p)}</div>
                <div className="text-dim text-[12px]">80% interval {interval(f.p10, f.p90)}</div>
              </div>
            );
          })}
        </div>
        {c.horizonInconsistency != null && c.horizonInconsistency >= 0.005 && (
          <p
            role="note"
            className="border-warn/40 text-warn mt-3 mb-0 rounded-md border px-3 py-2 text-[13px]"
          >
            Known model issue: the 180-day probability is lower than the 90-day probability (
            {pct(c.forecasts["180"].p)} vs {pct(c.forecasts["90"].p)}), which cannot both be right because the
            longer window contains the shorter one. GIL&apos;s investigation links this mainly to a missing
            World Bank indicator in the latest data. Read the 90-day figure as the more reliable one until the
            fix is approved.
          </p>
        )}
        <h3 className="mt-4 mb-1 text-[15px] font-semibold">Why the model gives this figure</h3>
        <ul className="text-mut m-0 list-disc pl-5 text-[14px]">
          {explain(c).map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
        <div className="mt-3">
          <ModelNotice compact />
        </div>
      </Panel>

      {c.alerts.length > 0 && (
        <Panel title="Alerts for this country">
          <ul className="flex flex-col gap-2 text-[14px]">
            {c.alerts.map((a) => (
              <li key={a.alert_id} className="flex flex-wrap items-center gap-2">
                <EvidenceTag kind={a.kind === "observed_onset" ? "reported" : "model"} />
                <span className="text-dim text-[12px]">Data to {formatDate(a.data_cutoff)}</span>
                <span>{a.message}</span>
              </li>
            ))}
          </ul>
        </Panel>
      )}

      <Panel title={<>Conflict and security developments</>}>
        <h3 className="mt-0 mb-1 text-[15px] font-semibold">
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

        <h3 className="mt-5 mb-1 flex flex-wrap items-center gap-2 text-[15px] font-semibold">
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
            <table className="w-full min-w-[640px] text-[13px]">
              <thead className="text-mut text-left text-[12px]">
                <tr>
                  <th className="py-1 font-normal">Date</th>
                  <th className="py-1 font-normal">Type</th>
                  <th className="py-1 font-normal">Parties</th>
                  <th className="py-1 text-right font-normal">Deaths (best)</th>
                  <th className="py-1 pl-3 font-normal">Location and source report</th>
                </tr>
              </thead>
              <tbody>
                {c.recent.events.map((e) => (
                  <tr key={e.id} className="border-line border-t align-top">
                    <td className="py-1.5 pr-3 whitespace-nowrap">{e.date}</td>
                    <td className="py-1.5 pr-3 whitespace-nowrap">{e.type}</td>
                    <td className="py-1.5 pr-3">
                      {e.sideA} – {e.sideB}
                    </td>
                    <td className="py-1.5 text-right tabular-nums">{e.best}</td>
                    <td className="text-mut py-1.5 pl-3">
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

      <div className="grid gap-4 min-[1000px]:grid-cols-2">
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
                <tr key={s.key} className="border-line border-t">
                  <th scope="row" className="py-1.5 pr-3 text-left font-normal">
                    {s.label}
                    <span className="text-dim block text-[12px]">{s.source}</span>
                  </th>
                  <td className={`py-1.5 text-right tabular-nums ${i[s.key] == null ? "text-dim" : ""}`}>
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
          <dl className="flex flex-col gap-3 text-[14px]">
            <div>
              <dt className="font-semibold">VIEWS forecast (Uppsala University and PRIO)</dt>
              <dd className="text-mut m-0">
                {c.views
                  ? `Expected state-based fatalities for ${c.views.year}-${String(c.views.month).padStart(2, "0")}: ${c.views.mean.toFixed(2)} (run ${c.views.run}). A separate model with a different target; shown for comparison only.`
                  : "No VIEWS forecast in this snapshot."}
              </dd>
            </div>
            <div>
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
            model output, not analyst judgement. Coups, elections, sanctions and economic crises are not yet
            monitored (<Link href="/coverage">coverage</Link>).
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
