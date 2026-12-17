import Link from "next/link";
import worldMap from "@/generated/world-map.json";
import { WorldMap, type MapShape, type MapValue } from "@/components/gil/WorldMap";
import {
  EvidenceTag,
  Freshness,
  LevelBadge,
  ModelNotice,
  PageTitle,
  Panel,
  Prob,
  Stat,
} from "@/components/gil/ui";
import { DOMAINS, DOMAIN_STATUS_LABEL } from "@/lib/gil/coverage";
import {
  CHANGE_MIN_EVENTS,
  CHANGE_MIN_RATIO,
  COUNTRIES,
  DATA,
  changeSignals,
  daysSince,
  formatDate,
  levelFor,
  monthLabel,
  visiblePublications,
} from "@/lib/gil/data";

export default function Overview() {
  const current = DATA.alerts.filter((a) => a.data_cutoff === DATA.meta.dataCutoff);
  const warnings = current.filter((a) => a.kind === "forecast_level" && a.level === "warning");
  const watch = current.filter((a) => a.kind === "forecast_level" && a.level === "watch");
  const onsets = current.filter((a) => a.kind === "observed_onset");
  const top = [...COUNTRIES].sort((a, b) => b.forecasts["90"].p - a.forecasts["90"].p).slice(0, 12);
  const changes = changeSignals();
  const lastMonth = DATA.meta.historyMonths.at(-1);
  const recent = DATA.countries
    .flatMap((c) => c.recent.events.map((e) => ({ ...e, iso3: c.iso3, country: c.name })))
    .sort((a, b) => b.best - a.best || b.date.localeCompare(a.date))
    .slice(0, 8);
  const pubs = visiblePublications().slice(0, 3);
  const values: Record<string, MapValue> = Object.fromEntries(
    DATA.countries.map((c) => [
      c.iso3,
      { name: c.name, p: Object.fromEntries(Object.entries(c.forecasts).map(([h, f]) => [h, f.p])) },
    ]),
  );
  const age = daysSince(DATA.meta.dataCutoff);

  return (
    <>
      <PageTitle
        title="Global situation overview"
        lead="Open, free early warning of armed conflict and political instability. Every figure states its source, its date and how certain it is."
      >
        <Freshness />
      </PageTitle>

      <ModelNotice compact />

      <div className="grid grid-cols-2 gap-3 min-[900px]:grid-cols-4">
        <Stat
          label="Countries forecast"
          value={DATA.countries.length}
          note="State-based armed conflict, 30/90/180 days"
        />
        <Stat
          label="Warning level (90 days)"
          value={warnings.length}
          note={`Model probability ≥ ${Math.round(DATA.meta.thresholds.warning * 100)}%`}
        />
        <Stat
          label="Watch level (90 days)"
          value={watch.length}
          note={`Model probability ${Math.round(DATA.meta.thresholds.watch * 100)}–${Math.round(DATA.meta.thresholds.warning * 100) - 1}%`}
        />
        <Stat
          label="New conflict activity observed"
          value={onsets.length}
          note={`First events after 12 quiet months, ${monthLabel(lastMonth)}`}
        />
      </div>

      <Panel title="Armed-conflict probability by country">
        <WorldMap
          shapes={worldMap.shapes as MapShape[]}
          values={values}
          width={worldMap.width}
          height={worldMap.height}
        />
        <p className="text-dim mt-2 mb-0 text-[12px]">
          <EvidenceTag kind="model" /> Probability of at least one UCDP-recorded state-based armed-conflict
          event in the country during the forecast window after {formatDate(DATA.meta.dataCutoff)}. Data are{" "}
          {age} days old at build time. <Link href="/countries">Full country list</Link>.
        </p>
      </Panel>

      <div className="grid gap-4 min-[1000px]:grid-cols-2">
        <Panel title="Developing situations">
          <p className="text-mut mt-0 text-[14px]">
            Countries where UCDP recorded state-based armed conflict in {monthLabel(lastMonth)} after at least
            12 months without any. These are observed events, not forecasts, and the underlying data are
            preliminary.
          </p>
          {onsets.length === 0 ? (
            <p className="text-mut">None in the latest data.</p>
          ) : (
            <ul className="flex flex-col gap-3">
              {onsets.map((a) => (
                <li key={a.alert_id} className="border-line flex flex-col gap-1 border-l-2 pl-3">
                  <span className="flex flex-wrap items-center gap-2">
                    <Link href={`/countries/${a.iso3}`} className="font-semibold">
                      {a.name}
                    </Link>
                    <EvidenceTag kind="reported" />
                  </span>
                  <span className="text-[14px]">{a.message}</span>
                </li>
              ))}
            </ul>
          )}
          <h3 className="mt-5 mb-2 text-[15px] font-semibold">
            Unusual increases in {monthLabel(lastMonth)}
          </h3>
          <p className="text-mut mt-0 text-[13px]">
            State-based events in the latest month at least {CHANGE_MIN_RATIO}× the average of the previous 12
            months and at least {CHANGE_MIN_EVENTS} events. A descriptive indicator, not an alert.
          </p>
          <table className="w-full text-[14px]">
            <thead className="text-mut text-left text-[12px]">
              <tr>
                <th className="py-1 font-normal">Country</th>
                <th className="py-1 text-right font-normal">{lastMonth}</th>
                <th className="py-1 text-right font-normal">12-month average</th>
              </tr>
            </thead>
            <tbody>
              {changes.map((s) => (
                <tr key={s.country.iso3} className="border-line border-t">
                  <td className="py-1.5">
                    <Link href={`/countries/${s.country.iso3}`}>{s.country.name}</Link>
                  </td>
                  <td className="py-1.5 text-right tabular-nums">{s.last}</td>
                  <td className="py-1.5 text-right tabular-nums">{s.baseline.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="Highest forecast probabilities, next 90 days">
          <p className="text-mut mt-0 text-[14px]">
            Nearly all of these countries already have ongoing armed conflict: the model mainly predicts that
            it continues. Ranges are 80% estimation intervals.
          </p>
          <table className="w-full text-[14px]">
            <thead className="text-mut text-left text-[12px]">
              <tr>
                <th className="py-1 font-normal">Country</th>
                <th className="py-1 font-normal">Probability</th>
                <th className="py-1 font-normal">Level</th>
              </tr>
            </thead>
            <tbody>
              {top.map((c) => (
                <tr key={c.iso3} className="border-line border-t">
                  <td className="py-1.5">
                    <Link href={`/countries/${c.iso3}`}>{c.name}</Link>
                  </td>
                  <td className="py-1.5">
                    <Prob p={c.forecasts["90"].p} p10={c.forecasts["90"].p10} p90={c.forecasts["90"].p90} />
                  </td>
                  <td className="py-1.5">
                    <LevelBadge level={levelFor(c.forecasts["90"].p)} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-3 mb-0 text-[14px]">
            <Link href="/early-warning">All warnings and how they are generated →</Link>
          </p>
        </Panel>
      </div>

      <Panel title="Recent developments: deadliest recorded events">
        <p className="text-mut mt-0 text-[14px]">
          Events from UCDP Candidate data, {DATA.meta.eventsWindow?.[0]} to {DATA.meta.eventsWindow?.[1]},
          ranked by UCDP&apos;s best fatality estimate. <EvidenceTag kind="reported" /> The headline is the
          original report UCDP coded the event from.
        </p>
        <ul className="grid gap-3 min-[900px]:grid-cols-2">
          {recent.map((e) => (
            <li key={e.id} className="border-line flex flex-col gap-0.5 rounded-md border p-3 text-[14px]">
              <span className="text-dim text-[12px]">
                {formatDate(e.date)} · <Link href={`/countries/${e.iso3}`}>{e.country}</Link> · {e.type}{" "}
                violence
              </span>
              <span>
                {e.sideA} vs {e.sideB}: <b>{e.best}</b> killed (best estimate)
              </span>
              {e.where && <span className="text-mut text-[13px]">{e.where}</span>}
              {e.headline && (
                <span className="text-dim text-[12px]">Source report: {e.headline.slice(0, 140)}</span>
              )}
            </li>
          ))}
        </ul>
      </Panel>

      <div className="grid gap-4 min-[1000px]:grid-cols-2">
        <Panel title="Latest GIL publications">
          {pubs.length === 0 ? (
            <p className="text-mut m-0">No publications yet.</p>
          ) : (
            <ul className="flex flex-col gap-3">
              {pubs.map((p) => (
                <li key={p.slug} className="flex flex-col gap-0.5">
                  <span className="text-dim text-[12px]">
                    {p.type} · {formatDate(p.date)}
                    {p.status === "draft" && <b className="text-warn"> · DRAFT, not published</b>}
                  </span>
                  <Link href={`/publications/${p.slug}`} className="font-semibold">
                    {p.title}
                  </Link>
                  <span className="text-mut text-[14px]">{p.summary}</span>
                </li>
              ))}
            </ul>
          )}
        </Panel>
        <Panel title="What GIL monitors">
          <ul className="flex flex-col gap-2 text-[14px]">
            {DOMAINS.map((d) => (
              <li key={d.id} className="flex items-start justify-between gap-3">
                <span>{d.title}</span>
                <span
                  className={`shrink-0 rounded-full border px-2 text-[12px] ${
                    d.status === "live"
                      ? "border-ok/60 text-ok"
                      : d.status === "partial"
                        ? "border-warn/60 text-warn"
                        : "border-line2 text-mut"
                  }`}
                >
                  {DOMAIN_STATUS_LABEL[d.status]}
                </span>
              </li>
            ))}
          </ul>
          <p className="mt-3 mb-0 text-[14px]">
            <Link href="/coverage">Coverage and roadmap →</Link>
          </p>
        </Panel>
      </div>
    </>
  );
}
