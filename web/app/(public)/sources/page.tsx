import type { Metadata } from "next";
import { EvidenceTag, PageTitle, Panel } from "@/components/gil/ui";
import { DATA, daysSince, formatDate } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Data sources and freshness" };

const STATUS_CLS: Record<string, string> = {
  success: "text-ok",
  failed: "text-bad",
  needs_credentials: "text-warn",
};

export default function Sources() {
  const runs = DATA.sources.runs;
  return (
    <>
      <PageTitle
        title="Data sources and freshness"
        lead="Where every number comes from, under what licence, and when it was last collected."
      />
      <Panel title="Latest pipeline run">
        <p className="mt-0 text-[14px]">
          Run {DATA.meta.runId?.slice(0, 8)} finished {formatDate(DATA.meta.generatedAt)}. Data cutoff{" "}
          {formatDate(DATA.meta.dataCutoff)} ({daysSince(DATA.meta.dataCutoff)} days ago). The pipeline runs
          every Monday on GitHub Actions; if a source fails, the previous data are kept and the failure is
          shown here.
        </p>
        <div
          className="overflow-x-auto"
          tabIndex={0}
          role="region"
          aria-label="Table (scrolls sideways on small screens)"
        >
          <table className="w-full min-w-[620px] text-[14px]">
            <thead className="text-mut text-left text-[12px]">
              <tr>
                <th className="py-1 font-normal">Source</th>
                <th className="py-1 font-normal">Status</th>
                <th className="py-1 font-normal">Collected (UTC)</th>
                <th className="py-1 text-right font-normal">Valid rows</th>
                <th className="py-1 pl-3 font-normal">Note</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((r) => (
                <tr key={r.source_id} className="border-line border-t align-top">
                  <td className="py-1.5 font-mono text-[13px]">{r.source_id}</td>
                  <td className={`py-1.5 ${STATUS_CLS[r.status] ?? ""}`}>{r.status.replace("_", " ")}</td>
                  <td className="py-1.5 whitespace-nowrap">
                    {r.finished_at?.replace("T", " ").slice(0, 16)}
                  </td>
                  <td className="py-1.5 text-right tabular-nums">{r.rows_valid?.toLocaleString("en-GB")}</td>
                  <td className="text-mut py-1.5 pl-3 text-[13px]">{r.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <section className="grid gap-3 min-[900px]:grid-cols-2">
        {DATA.sources.catalog.map((s) => (
          <Panel key={s.id} title={s.name}>
            <dl className="grid grid-cols-[110px_1fr] gap-x-3 gap-y-1.5 text-[14px]">
              <dt className="text-mut">Provider</dt>
              <dd className="m-0">{s.provider}</dd>
              <dt className="text-mut">Link</dt>
              <dd className="m-0 break-all">
                <a href={s.url} rel="noopener noreferrer">
                  {s.url}
                </a>
              </dd>
              <dt className="text-mut">Licence</dt>
              <dd className="m-0">{s.licence}</dd>
              <dt className="text-mut">Access</dt>
              <dd className="m-0">{s.access}</dd>
              <dt className="text-mut">Used for</dt>
              <dd className="m-0">{s.role}</dd>
              <dt className="text-mut">Cite as</dt>
              <dd className="text-mut m-0 text-[13px]">{s.citation}</dd>
            </dl>
          </Panel>
        ))}
      </section>
      <Panel title="Open data">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            <a href="/api/v1/forecasts?horizon=90">/api/v1/forecasts?horizon=90</a>: latest forecasts as JSON{" "}
            <EvidenceTag kind="model" />
          </li>
          <li>
            <a href="/api/v1/sources">/api/v1/sources</a>: source status as JSON
          </li>
          <li>
            <a href="/feed.xml">/feed.xml</a>: RSS feed of alerts and publications
          </li>
        </ul>
        <p className="text-dim mt-2 mb-0 text-[12px]">
          Reuse is free. Please cite GIL and the original data providers; their licences apply to their data.
        </p>
      </Panel>
    </>
  );
}
