import type { Metadata } from "next";
import Link from "next/link";
import { EvidenceTag, PageTitle, Panel } from "@/components/gil/ui";
import { SHOW_DRAFTS, formatDate, visiblePublications } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Publications" };

export default function Publications() {
  const pubs = visiblePublications();
  return (
    <>
      <PageTitle
        title="Publications"
        lead="Original GIL analysis: weekly intelligence briefings, monthly global risk assessments and forecasting performance reports, country risk assessments, special reports on major crises, and research. Each is reviewed by an analyst before release, and is dated, sourced, archived and corrected in public."
      />
      {SHOW_DRAFTS && (
        <p role="note" className="border-warn/40 text-warn m-0 rounded-md border px-3 py-2 text-[13px]">
          Preview build: drafts are shown here for review. They never appear on the public production site.
        </p>
      )}
      {pubs.length === 0 ? (
        <Panel>
          <p className="m-0">No publications yet.</p>
        </Panel>
      ) : (
        <ul className="flex flex-col gap-3">
          {pubs.map((p) => (
            <li key={p.slug} className="border-line bg-panel flex flex-col gap-1 rounded-lg border p-4">
              <span className="text-dim flex flex-wrap items-center gap-2 text-[12px]">
                <EvidenceTag kind="judgement" />
                {p.type} · {formatDate(p.date)}
                {p.reference && ` · ${p.reference}`}
                {p.status === "draft" && <b className="text-warn">DRAFT, not published</b>}
                {p.status === "withdrawn" && <b className="text-bad">Withdrawn</b>}
              </span>
              <Link href={`/publications/${p.slug}`} className="text-[18px] font-semibold">
                {p.title}
              </Link>
              <span className="text-mut text-[14px]">{p.summary}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="text-mut m-0 text-[14px]">
        How GIL writes, reviews and corrects its work:{" "}
        <Link href="/standards">editorial and evidence standards</Link>.
      </p>
    </>
  );
}
