import Link from "next/link";
import { EvidenceTag, SectionHead } from "@/components/gil/ui";
import { formatDate, pct } from "@/lib/gil/data";
import { RISK, riskFor, safeUrl, type ModelP } from "@/lib/gil/risk";

const n = (v: number | null | undefined, d = 0) =>
  v == null ? "n/a" : v.toLocaleString("en-GB", { maximumFractionDigits: d, minimumFractionDigits: d });

function Model({ m, label }: { m: ModelP | null; label: string }) {
  if (!m || m.probability == null) return null;
  return (
    <li className="flex flex-wrap items-center gap-2">
      <EvidenceTag kind="model" />
      <span>
        {label}: <b className="font-mono tabular-nums">{pct(m.probability)}</b>{" "}
        <span className="text-dim text-[12.5px]">(experimental, passed the Phase 3 protocol)</span>
      </span>
    </li>
  );
}

/** The five GIL risk categories for one country (Phase 3, in development). Renders nothing without data. */
export function CountryRisk({ iso3, name }: { iso3: string; name: string }) {
  const r = riskFor(iso3);
  if (!RISK || !r) return null;
  const pi = r["political-instability"];
  const it = r["interstate-tensions"];
  const pv = r["political-violence"];
  const ec = r["economic-crises"];
  const el = r["elections-democracy"];
  const rows: { title: string; id: string; items: React.ReactNode }[] = [
    {
      title: "Political instability",
      id: "political-instability",
      items: (
        <>
          <li className="flex flex-wrap items-center gap-2">
            <EvidenceTag kind="verified" />
            {pi.coups_5y} coup attempt{pi.coups_5y === 1 ? "" : "s"} in the last five years
            {pi.last_coup && ` (most recent ${formatDate(pi.last_coup.date)}, ${pi.last_coup.outcome})`}
          </li>
          <Model m={pi.model} label="Coup attempt next year" />
        </>
      ),
    },
    {
      title: "Interstate tensions",
      id: "interstate-tensions",
      items: (
        <li className="flex flex-wrap items-center gap-2">
          <EvidenceTag kind="verified" />
          {it.interstate_now
            ? `Party to an interstate armed conflict in ${it.interstate_year}${it.interstate_primary === false ? " (supporting party)" : ""}`
            : `Not party to an interstate armed conflict in ${it.interstate_year}`}
          ; {it.interstate_10y} of the last ten years
        </li>
      ),
    },
    {
      title: "Terrorism and political violence",
      id: "political-violence",
      items: (
        <>
          <li className="flex flex-wrap items-center gap-2">
            <EvidenceTag kind="reported" />
            Last 12 months: {n(pv.ns_events_12m)} non-state conflict events, {n(pv.os_events_12m)} attacks on
            civilians ({n(pv.os_fat_12m)} deaths, best estimate)
          </li>
          <Model m={pv.model_ns} label="Non-state violence in the next 3 months" />
          <Model m={pv.model_os} label="Violence against civilians in the next 3 months" />
        </>
      ),
    },
    {
      title: "Economic and geopolitical crises",
      id: "economic-crises",
      items: (
        <>
          <li className="flex flex-wrap items-center gap-2">
            <EvidenceTag kind="external" />
            Inflation {n(ec.inflation?.value, 1)}% ({ec.inflation?.year ?? "n/a"}); GDP growth{" "}
            {n(ec.gdp_growth?.value, 1)}% ({ec.gdp_growth?.year ?? "n/a"})
          </li>
          {(ec.sanctions_un || ec.sanctions_ofac) && (
            <li className="flex flex-wrap items-center gap-2">
              <EvidenceTag kind="verified" />
              Sanctions:{" "}
              {[
                ec.sanctions_un &&
                  `UN Security Council regime (${ec.sanctions_un.designations} designations)`,
                ec.sanctions_ofac &&
                  `US OFAC ${ec.sanctions_ofac.programs.join(", ")} (${ec.sanctions_ofac.designations} designations)`,
              ]
                .filter(Boolean)
                .join("; ")}
            </li>
          )}
          <Model m={ec.model} label="Macroeconomic distress two years ahead" />
        </>
      ),
    },
    {
      title: "Elections and democracy",
      id: "elections-democracy",
      items: (
        <>
          <li className="flex flex-wrap items-center gap-2">
            <EvidenceTag kind="external" />
            Electoral democracy index {n(el.polyarchy?.value, 3)} ({el.polyarchy?.year ?? "n/a"})
            {el.polyarchy_change_3y != null &&
              `, ${el.polyarchy_change_3y > 0 ? "+" : ""}${el.polyarchy_change_3y.toFixed(3)} over three years`}
          </li>
          {(el.elections ?? []).map((e) => {
            const u = safeUrl(e.source_url);
            return (
              <li key={`${e.date}-${e.office}`} className="flex flex-wrap items-center gap-2">
                <EvidenceTag kind="reported" />
                <span>
                  {e.office}: {e.date}{" "}
                  <span className="text-dim text-[12.5px]">
                    (Wikipedia national electoral calendar, CC BY-SA 4.0
                    {u && (
                      <>
                        {"; "}
                        <a href={u} rel="nofollow noopener noreferrer" className="underline">
                          cited source
                        </a>
                      </>
                    )}
                    )
                  </span>
                </span>
              </li>
            );
          })}
          <Model m={el.model} label="Democracy index decline of 0.05 or more" />
        </>
      ),
    },
  ];
  return (
    <section>
      <SectionHead title="Five risk categories (in development)">
        Lab monitoring of {name} across GIL&apos;s five categories, from the{" "}
        <Link href="/risk-monitor" className="underline">
          risk monitor
        </Link>
        . Data, not analyst judgement.
      </SectionHead>
      <dl className="grid gap-x-6 gap-y-3 text-[14px] min-[800px]:grid-cols-[240px_1fr]">
        {rows.map((x) => (
          <div key={x.id} className="contents">
            <dt className="font-semibold">
              <Link href={`/risk-monitor#${x.id}`}>{x.title}</Link>
            </dt>
            <dd className="m-0">
              <ul className="m-0 flex list-none flex-col gap-1.5 p-0">{x.items}</ul>
            </dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
