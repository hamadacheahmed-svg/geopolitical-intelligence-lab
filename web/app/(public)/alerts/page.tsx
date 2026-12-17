import type { Metadata } from "next";
import Link from "next/link";
import { EvidenceTag, LevelBadge, PageTitle, Panel } from "@/components/gil/ui";
import { DATA, alertsSorted, formatDate, levelFor } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Alert archive" };

function windowEnd(cutoff: string, months: number): string {
  const d = new Date(cutoff + "T00:00:00Z");
  d.setUTCDate(1);
  d.setUTCMonth(d.getUTCMonth() + months + 1);
  d.setUTCDate(0);
  return d.toISOString().slice(0, 10);
}

export default function AlertArchive() {
  const alerts = alertsSorted();
  const cutoffs = [...new Set(alerts.map((a) => a.data_cutoff))];
  const today = DATA.builtAt.slice(0, 10);

  return (
    <>
      <PageTitle
        title="Alert archive"
        lead="Every alert GIL has issued, kept unchanged with the data it was based on, and its outcome once known. Alerts are never deleted or edited after publication."
      />
      <Panel boxed>
        <p className="m-0 text-[14px]">
          {alerts.length} alerts from {cutoffs.length} forecast round{cutoffs.length === 1 ? "" : "s"}.
          Forecast alerts refer to the 90-day window after the data cutoff. Their outcome is recorded as{" "}
          <b>occurred</b> or <b>did not occur</b> once UCDP data for the whole window are published; until
          then it is <b>pending</b>. Observed-onset alerts report events that already happened, so they have
          no forecast outcome. Machine-readable copies: <code>data/early-warning/archive/</code> in the{" "}
          <Link href="/sources">open data</Link>.
        </p>
      </Panel>
      {cutoffs.map((cutoff) => (
        <section key={cutoff} className="flex flex-col gap-2" aria-labelledby={`r-${cutoff}`}>
          <h2
            id={`r-${cutoff}`}
            className="font-display border-ink m-0 border-t-[3px] pt-3 text-[21px] leading-tight font-bold"
          >
            Round with data to {formatDate(cutoff)}
          </h2>
          <div
            className="overflow-x-auto"
            tabIndex={0}
            role="region"
            aria-label="Table (scrolls sideways on small screens)"
          >
            <table className="w-full min-w-[760px] text-[14px]">
              <thead className="text-dim text-left text-[12.5px]">
                <tr className="border-ink border-b">
                  <th className="py-2.5 font-medium">Country</th>
                  <th className="py-2.5 font-medium">Type</th>
                  <th className="py-2.5 font-medium">Level</th>
                  <th className="py-2.5 font-medium">Alert as issued</th>
                  <th className="py-2.5 font-medium">Outcome</th>
                </tr>
              </thead>
              <tbody>
                {alerts
                  .filter((a) => a.data_cutoff === cutoff)
                  .map((a) => {
                    const end = windowEnd(cutoff, 3);
                    return (
                      <tr key={a.alert_id} id={a.alert_id} className="border-line border-b align-top">
                        <td className="py-2.5">
                          <Link href={`/countries/${a.iso3}`}>{a.name}</Link>
                        </td>
                        <td className="py-2.5">
                          <EvidenceTag kind={a.kind === "observed_onset" ? "reported" : "model"} />
                        </td>
                        <td className="py-2.5">
                          {a.kind === "observed_onset" ? (
                            <span className="text-[12px]">Observed onset</span>
                          ) : (
                            <LevelBadge level={levelFor(a.evidence.probability)} />
                          )}
                        </td>
                        <td className="py-2.5">
                          {a.message}
                          {a.issued_at && (
                            <span className="text-dim block text-[12px]">
                              Issued {formatDate(a.issued_at)}
                            </span>
                          )}
                        </td>
                        <td className="text-mut py-2.5 text-[13px]">
                          {a.kind === "observed_onset"
                            ? "Observation (no forecast to score)"
                            : a.outcome
                              ? `${a.outcome.occurred ? "Occurred" : "Did not occur"} (scored with data to ${formatDate(a.outcome.resolvedAt)}; provisional)`
                              : today > end
                                ? `Window closed ${formatDate(end)}; awaiting UCDP data`
                                : `Pending (window ends ${formatDate(end)})`}
                        </td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </div>
        </section>
      ))}
      <Panel title="Forecast archive files">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          {DATA.forecastArchives.map((f) => (
            <li key={f.file}>
              <code>{f.file}</code>: {f.rows} forecasts, data cutoff {f.cutoffs.join(", ")};{" "}
              {Object.entries(f.status)
                .map(([k, v]) => `${v} ${k}`)
                .join(", ")}
            </li>
          ))}
        </ul>
      </Panel>
    </>
  );
}
