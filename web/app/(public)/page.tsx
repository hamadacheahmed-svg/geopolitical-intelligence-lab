import Link from "next/link";
import worldMap from "@/generated/world-map.json";
import { RiskBoard, type BoardRow } from "@/components/gil/RiskBoard";
import { WorldMap, type MapShape, type MapValue } from "@/components/gil/WorldMap";
import { EvidenceTag, LevelBadge, ModelNotice, ProbBar, SectionHead, Stat } from "@/components/gil/ui";
import { DOMAINS, DOMAIN_STATUS_LABEL } from "@/lib/gil/coverage";
import {
  CHANGE_MIN_EVENTS,
  CHANGE_MIN_RATIO,
  DATA,
  changeSignals,
  daysSince,
  formatDate,
  levelFor,
  monthLabel,
  pct,
  visiblePublications,
} from "@/lib/gil/data";
import type { Country } from "@/lib/gil/types";

const UNDER_REVIEW = new Set(DATA.reviewNotes.map((n) => n.iso3));

function boardRow(c: Country, level: "warning" | "watch"): BoardRow {
  const f = c.forecasts["90"];
  return {
    iso3: c.iso3,
    name: c.name,
    region: c.region,
    p: f.p,
    p10: f.p10,
    p90: f.p90,
    level,
    trend: c.history?.sb_n.slice(-24) ?? [],
    ev12: c.indicators?.sb_events_12_raw ?? null,
  };
}

export default function Overview() {
  const current = DATA.alerts.filter((a) => a.data_cutoff === DATA.meta.dataCutoff);
  const warnings = current.filter((a) => a.kind === "forecast_level" && a.level === "warning");
  const watch = current.filter((a) => a.kind === "forecast_level" && a.level === "watch");
  const onsets = current.filter((a) => a.kind === "observed_onset");
  const byP = [...DATA.countries].sort(
    (a, b) => b.forecasts["90"].p - a.forecasts["90"].p || a.name.localeCompare(b.name),
  );
  const warnRows = byP
    .filter((c) => levelFor(c.forecasts["90"].p) === "warning")
    .map((c) => boardRow(c, "warning"));
  const watchRows = byP
    .filter((c) => levelFor(c.forecasts["90"].p) === "watch")
    .map((c) => boardRow(c, "watch"));
  // Countries just below the watch threshold (descriptive; countries under editorial review are left out).
  const near = byP
    .filter(
      (c) =>
        c.forecasts["90"].p >= 0.15 && levelFor(c.forecasts["90"].p) === "none" && !UNDER_REVIEW.has(c.iso3),
    )
    .slice(0, 6);
  const changes = changeSignals().slice(0, 6);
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
  const watchPct = Math.round(DATA.meta.thresholds.watch * 100);
  const warnPct = Math.round(DATA.meta.thresholds.warning * 100);

  return (
    <>
      {/* Lead: the finding, the map and the key figures. */}
      <section className="flex flex-col gap-7">
        <div className="grid gap-x-10 gap-y-7 min-[1050px]:grid-cols-[minmax(0,4fr)_minmax(0,8fr)]">
          <div className="flex flex-col gap-4">
            <div className="text-mut flex flex-wrap items-center gap-2 text-[13.5px]">
              Global overview · state-based armed conflict <EvidenceTag kind="model" />
            </div>
            <h1 className="font-display m-0 text-[clamp(30px,3.1vw,42px)] leading-[1.06] font-bold tracking-[-0.01em]">
              {warnings.length} countries are at warning level for armed conflict in the next 90 days
            </h1>
            <p className="text-mut m-0 max-w-[48ch] text-[16.5px] leading-relaxed">
              Nearly all of them already have ongoing armed conflict: the model mainly predicts that it
              continues. New activity is reported separately, as observed events.
            </p>
            <p className="text-dim m-0 text-[13.5px]">
              Data up to <b className="text-ink">{formatDate(DATA.meta.dataCutoff)}</b> ({age} days old at
              build) · model run {formatDate(DATA.meta.generatedAt)} ·{" "}
              <Link href="/sources">source status</Link>
            </p>
            <ModelNotice compact />
          </div>
          <div className="flex flex-col gap-2">
            <WorldMap
              shapes={worldMap.shapes as MapShape[]}
              values={values}
              width={worldMap.width}
              height={worldMap.height}
            />
            <p className="text-dim m-0 text-[12.5px]">
              Probability of at least one UCDP-recorded state-based armed-conflict event in the country during
              the forecast window after {formatDate(DATA.meta.dataCutoff)}.{" "}
              <Link href="/countries">Full country list</Link>.
            </p>
          </div>
        </div>
        <div className="grid grid-cols-2 gap-x-6 gap-y-6 min-[900px]:grid-cols-4">
          <Stat
            label="Warning level"
            value={<span className="text-bad">{warnings.length}</span>}
            note={`90-day probability ≥ ${warnPct}%`}
          />
          <Stat
            label="Watch level"
            value={watch.length}
            note={`90-day probability ${watchPct}–${warnPct - 1}%`}
          />
          <Stat
            label="New conflict activity"
            value={onsets.length}
            note={`First events after 12 quiet months, ${monthLabel(lastMonth)}`}
          />
          <Stat label="Countries forecast" value={DATA.countries.length} note="At 30, 90 and 180 days" />
        </div>
      </section>

      {/* Signals: observed events and threshold proximity. */}
      <section>
        <SectionHead title={`Signals from ${monthLabel(lastMonth)}`}>
          Observed events are not forecasts. UCDP Candidate data are preliminary and may be revised.
        </SectionHead>
        <div className="grid gap-x-8 gap-y-10 min-[1000px]:grid-cols-3">
          <div>
            <h3 className="border-ink mt-0 mb-1 flex items-center justify-between gap-2 border-b pb-2 text-[16px] font-semibold">
              New conflict activity <EvidenceTag kind="reported" />
            </h3>
            {onsets.length === 0 ? (
              <p className="text-mut py-3">None in the latest data.</p>
            ) : (
              <ul>
                {onsets.map((a) => (
                  <li key={a.alert_id} className="border-line flex flex-col gap-1 border-b py-3">
                    <span className="flex items-center justify-between gap-3">
                      <Link
                        href={`/countries/${a.iso3}`}
                        className="text-ink text-[15px] font-semibold no-underline hover:underline"
                      >
                        {a.name}
                      </Link>
                      <LevelBadge level="warning" />
                    </span>
                    <span className="text-mut text-[14px]">{a.message}</span>
                  </li>
                ))}
              </ul>
            )}
            <p className="text-dim mt-2 text-[13px]">
              UCDP recorded state-based armed conflict after at least 12 months without any.
            </p>
          </div>

          <div>
            <h3 className="border-ink mt-0 mb-1 flex items-baseline justify-between gap-2 border-b pb-2 text-[16px] font-semibold">
              Unusual increases{" "}
              <span className="text-dim text-[12.5px] font-normal">events vs 12-month average</span>
            </h3>
            {changes.length === 0 ? (
              <p className="text-mut py-3">None in the latest month.</p>
            ) : (
              <ul>
                {changes.map((s) => {
                  const max = Math.max(s.last, s.baseline, 1);
                  return (
                    <li key={s.country.iso3} className="border-line flex flex-col gap-1.5 border-b py-3">
                      <span className="flex items-center justify-between gap-3">
                        <Link
                          href={`/countries/${s.country.iso3}`}
                          className="text-ink text-[15px] font-semibold no-underline hover:underline"
                        >
                          {s.country.name}
                        </Link>
                        <span className="font-mono text-[13px] tabular-nums">
                          {s.last} <span className="text-dim">vs {s.baseline.toFixed(1)}</span>
                        </span>
                      </span>
                      <span
                        role="img"
                        aria-label={`${s.last} events in ${monthLabel(lastMonth)}, against a 12-month average of ${s.baseline.toFixed(1)}`}
                        className="bg-line relative block h-2"
                      >
                        <span
                          className="bg-bar absolute inset-y-0 left-0"
                          style={{ width: `${(s.last / max) * 100}%` }}
                        />
                        <span
                          className="bg-ink absolute -inset-y-1 w-0.5"
                          style={{ left: `${(s.baseline / max) * 100}%` }}
                        />
                      </span>
                    </li>
                  );
                })}
              </ul>
            )}
            <p className="text-dim mt-2 text-[13px]">
              Bar: events in the latest month; black mark: previous 12-month average. At least{" "}
              {CHANGE_MIN_EVENTS} events and {CHANGE_MIN_RATIO}× the average. Descriptive, not an alert.
            </p>
          </div>

          <div>
            <h3 className="border-ink mt-0 mb-1 flex items-baseline justify-between gap-2 border-b pb-2 text-[16px] font-semibold">
              Closest to the watch level <span className="text-dim text-[12.5px] font-normal">90 days</span>
            </h3>
            <ul>
              {near.map((c) => (
                <li key={c.iso3} className="border-line flex flex-col gap-1.5 border-b py-3">
                  <span className="flex items-center justify-between gap-3">
                    <Link
                      href={`/countries/${c.iso3}`}
                      className="text-ink text-[15px] font-semibold no-underline hover:underline"
                    >
                      {c.name}
                    </Link>
                    <b className="font-display text-[17px] tabular-nums">{pct(c.forecasts["90"].p)}</b>
                  </span>
                  <ProbBar p={c.forecasts["90"].p} p10={c.forecasts["90"].p10} p90={c.forecasts["90"].p90} />
                </li>
              ))}
            </ul>
            <p className="text-dim mt-2 text-[13px]">
              Highest model probabilities below the {watchPct}% watch threshold. Not alerts.
            </p>
          </div>
        </div>
      </section>

      {/* Risk board on a tinted full-width band. */}
      <section className="bg-panel -mx-[max(16px,3vw)] px-[max(16px,3vw)] py-8">
        <SectionHead title="Risk board" aside={<Link href="/countries">All countries →</Link>}>
          Model probability for the next 90 days, with its 80% estimation interval. Nearly all countries at
          warning level already have ongoing armed conflict. <EvidenceTag kind="model" />
        </SectionHead>
        <RiskBoard warning={warnRows} watch={watchRows} thresholds={DATA.meta.thresholds} />
      </section>

      <section>
        <SectionHead title="Deadliest recorded events">
          UCDP Candidate events, {formatDate(DATA.meta.eventsWindow?.[0])} to{" "}
          {formatDate(DATA.meta.eventsWindow?.[1])}, ranked by UCDP&apos;s best fatality estimate. The source
          line is the original report UCDP coded the event from. <EvidenceTag kind="reported" />
        </SectionHead>
        <ul className="grid gap-x-10 min-[900px]:grid-cols-2">
          {recent.map((e) => (
            <li key={e.id} className="border-line grid grid-cols-[76px_minmax(0,1fr)] gap-4 border-b py-4">
              <span className="font-display text-[30px] leading-none font-bold tabular-nums">
                {e.best}
                <span className="text-dim mt-1 block font-sans text-[11.5px] font-normal">
                  killed (best est.)
                </span>
              </span>
              <span className="flex flex-col gap-0.5">
                <span className="text-dim text-[12.5px]">
                  {formatDate(e.date)} · <Link href={`/countries/${e.iso3}`}>{e.country}</Link> · {e.type}{" "}
                  violence
                </span>
                <span className="text-[15.5px] font-semibold">
                  {e.sideA} vs {e.sideB}
                </span>
                {e.where && <span className="text-mut text-[14px]">{e.where}</span>}
                {e.headline && (
                  <span className="text-dim mt-1 text-[13px]">Source report: {e.headline.slice(0, 140)}</span>
                )}
              </span>
            </li>
          ))}
        </ul>
      </section>

      <section className="grid gap-x-12 gap-y-10 min-[1000px]:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div>
          <SectionHead
            title="Latest GIL publications"
            aside={<Link href="/publications">All publications →</Link>}
          />
          {pubs.length === 0 ? (
            <p className="text-mut m-0">No publications yet.</p>
          ) : (
            <ul>
              {pubs.map((p) => (
                <li key={p.slug} className="border-line flex flex-col gap-1.5 border-b py-4 first:pt-0">
                  <span className="text-dim flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[12px]">
                    <span>{p.reference}</span>
                    <span>{p.type}</span>
                    <span>{formatDate(p.date)}</span>
                    {p.status === "draft" ? (
                      <b className="text-warn border-watchfill border border-dashed px-1.5 font-sans font-semibold">
                        DRAFT, not published
                      </b>
                    ) : (
                      <EvidenceTag kind="judgement" />
                    )}
                  </span>
                  <Link
                    href={`/publications/${p.slug}`}
                    className="text-ink font-serif text-[21px] leading-snug font-semibold no-underline hover:underline"
                  >
                    {p.title}
                  </Link>
                  <span className="text-mut max-w-[68ch] font-serif text-[16.5px] leading-relaxed">
                    {p.summary}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
        <div>
          <SectionHead title="What GIL monitors" />
          <ul>
            {DOMAINS.map((d) => (
              <li
                key={d.id}
                className="border-line flex items-start justify-between gap-3 border-b py-2.5 text-[14px]"
              >
                <span>{d.title}</span>
                <span
                  className={`shrink-0 px-2 text-[12px] font-medium ${
                    d.status === "live"
                      ? "bg-ink text-bg"
                      : d.status === "partial"
                        ? "shadow-[inset_0_0_0_1px_var(--gil-ink)]"
                        : "text-dim shadow-[inset_0_0_0_1px_var(--gil-line2)]"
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
        </div>
      </section>
    </>
  );
}
