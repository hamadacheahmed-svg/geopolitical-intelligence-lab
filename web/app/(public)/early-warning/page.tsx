import type { Metadata } from "next";
import Link from "next/link";
import {
  EvidenceTag,
  Freshness,
  LevelBadge,
  ModelNotice,
  PageTitle,
  Panel,
  Prob,
  ProbBar,
  SectionHead,
} from "@/components/gil/ui";
import { DATA, explain, formatDate, getCountry, levelFor, monthLabel, pct } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Early warning" };

export default function EarlyWarning() {
  const cutoff = DATA.meta.dataCutoff;
  const current = DATA.alerts.filter((a) => a.data_cutoff === cutoff);
  const onsets = current.filter((a) => a.kind === "observed_onset");
  const forecasts = current
    .filter((a) => a.kind === "forecast_level")
    .sort((a, b) => (b.evidence.probability ?? 0) - (a.evidence.probability ?? 0));
  const t = DATA.meta.thresholds;

  return (
    <>
      <PageTitle
        title="Early warning"
        lead="Current alerts, why each was generated, and how sure we are. Observed developments and model forecasts are listed separately."
      >
        <Freshness />
      </PageTitle>
      <ModelNotice />

      <Panel title="How alerts are generated">
        <dl className="grid gap-x-8 gap-y-5 text-[14px] min-[900px]:grid-cols-3">
          <div>
            <dt className="flex items-center gap-2 font-semibold">
              <LevelBadge level="warning" /> Forecast warning
            </dt>
            <dd className="text-mut m-0 mt-1">
              The model gives a probability of {pct(t.warning)} or more that UCDP will record at least one
              state-based armed-conflict event in the country within 90 days of the data cutoff.
            </dd>
          </div>
          <div>
            <dt className="flex items-center gap-2 font-semibold">
              <LevelBadge level="watch" /> Forecast watch
            </dt>
            <dd className="text-mut m-0 mt-1">
              The 90-day probability is between {pct(t.watch)} and {pct(t.warning)}.
            </dd>
          </div>
          <div>
            <dt className="flex items-center gap-2 font-semibold">
              <EvidenceTag kind="reported" /> Observed onset
            </dt>
            <dd className="text-mut m-0 mt-1">
              UCDP recorded state-based armed conflict in the latest month after 12 months with none. This is
              an observation from preliminary data, not a forecast.
            </dd>
          </div>
        </dl>
        <p className="text-dim mt-3 mb-0 text-[13px]">
          Thresholds are fixed in the pipeline configuration and documented on the{" "}
          <Link href="/methodology">methodology</Link> page. Every alert is archived with its data cutoff in
          the <Link href="/alerts">alert archive</Link>, where its outcome will be recorded once the forecast
          window closes.
        </p>
      </Panel>

      <section aria-labelledby="dev">
        <SectionHead id="dev" title={`Developing situations (${onsets.length})`}>
          Observed events from preliminary data, not forecasts.
        </SectionHead>
        <div className="grid gap-4 min-[900px]:grid-cols-2">
          {onsets.map((a) => {
            const c = getCountry(a.iso3);
            return (
              <article key={a.alert_id} className="border-watchfill bg-panel border-l-[3px] p-4">
                <header className="flex flex-wrap items-center gap-2">
                  <h3 className="font-display m-0 text-[19px] font-bold">
                    <Link href={`/countries/${a.iso3}`} className="text-ink no-underline hover:underline">
                      {a.name}
                    </Link>
                  </h3>
                  <EvidenceTag kind="reported" />
                  <span className="text-dim text-[12px]">Data to {formatDate(a.data_cutoff)}</span>
                </header>
                <p className="mb-1">{a.message}</p>
                {c && (
                  <p className="text-mut m-0 text-[14px]">
                    The model&apos;s 90-day probability for {c.name} is <Prob p={c.forecasts["90"].p} />.
                    Because the model leans heavily on past conflict, it usually gives low probabilities to
                    new conflicts like this one. Analysts should treat this as a signal to examine, not a
                    forecast.
                  </p>
                )}
              </article>
            );
          })}
        </div>
      </section>

      <section aria-labelledby="fc">
        <SectionHead
          id="fc"
          title={`Forecast alerts (${forecasts.length})`}
          aside={<EvidenceTag kind="model" />}
        >
          Data to {formatDate(cutoff)}; forecasts issued {formatDate(DATA.meta.forecastDate)}. The 90-day
          window runs from {monthLabel(nextMonth(cutoff))} to the end of the third month, so part of it has
          already passed when the forecast is published. Bars show each probability against the watch and
          warning zones, with the 80% interval in grey.
        </SectionHead>
        <div className="text-dim border-ink hidden grid-cols-[minmax(180px,1.2fr)_repeat(3,minmax(0,1fr))] gap-6 border-b pb-2 text-[12.5px] font-medium min-[900px]:grid">
          <span>Country</span>
          <span>30 days</span>
          <span>90 days</span>
          <span>180 days</span>
        </div>
        <div className="flex flex-col">
          {forecasts.map((a) => {
            const c = getCountry(a.iso3);
            if (!c) return null;
            return (
              <article
                key={a.alert_id}
                className="border-line grid gap-x-6 gap-y-3 border-b py-3.5 min-[900px]:grid-cols-[minmax(180px,1.2fr)_repeat(3,minmax(0,1fr))]"
              >
                <header className="flex flex-wrap items-center gap-2">
                  <h3 className="m-0 text-[16px] font-semibold">
                    <Link href={`/countries/${a.iso3}`} className="text-ink no-underline hover:underline">
                      {c.name}
                    </Link>
                  </h3>
                  <LevelBadge level={levelFor(c.forecasts["90"].p)} />
                </header>
                {(["30", "90", "180"] as const).map((h) => (
                  <div key={h} className="flex flex-col gap-1 text-[14px]">
                    <span className="flex items-baseline justify-between gap-2">
                      <span className="text-dim text-[12.5px] min-[900px]:sr-only">{h} days</span>
                      <Prob p={c.forecasts[h].p} p10={c.forecasts[h].p10} p90={c.forecasts[h].p90} />
                    </span>
                    <ProbBar p={c.forecasts[h].p} p10={c.forecasts[h].p10} p90={c.forecasts[h].p90} />
                  </div>
                ))}
                <details className="text-[14px] min-[900px]:col-span-4">
                  <summary className="text-acc cursor-pointer">Why this alert?</summary>
                  <ul className="text-mut mt-2 list-disc pl-5">
                    {explain(c).map((r) => (
                      <li key={r}>{r}</li>
                    ))}
                  </ul>
                </details>
              </article>
            );
          })}
        </div>
      </section>
    </>
  );
}

function nextMonth(iso: string | null): string | undefined {
  if (!iso) return undefined;
  const d = new Date(iso + "T00:00:00Z");
  d.setUTCDate(1);
  d.setUTCMonth(d.getUTCMonth() + 1);
  return d.toISOString().slice(0, 7);
}
