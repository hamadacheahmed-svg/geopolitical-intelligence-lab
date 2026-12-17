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
        <p
          role="note"
          className="border-watchfill bg-watchbg text-ink m-0 border-l-[3px] px-4 py-2.5 text-[13px]"
        >
          Preview build: drafts are shown here for review. They never appear on the public production site.
        </p>
      )}
      {pubs.length === 0 ? (
        <Panel>
          <p className="m-0">No publications yet.</p>
        </Panel>
      ) : (
        <ul className="border-ink flex flex-col border-t-[3px]">
          {pubs.map((p) => (
            <li key={p.slug} className="border-line flex flex-col gap-2 border-b py-6">
              <span className="text-dim flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[12px]">
                {p.reference && <span>{p.reference}</span>}
                <span>{p.type}</span>
                <span>{formatDate(p.date)}</span>
                <EvidenceTag kind="judgement" />
                {p.status === "draft" && (
                  <b className="text-warn border-watchfill border border-dashed px-1.5 font-sans">
                    DRAFT, not published
                  </b>
                )}
                {p.status === "withdrawn" && <b className="text-bad font-sans">Withdrawn</b>}
              </span>
              <Link
                href={`/publications/${p.slug}`}
                className="text-ink max-w-[60ch] font-serif text-[24px] leading-snug font-semibold no-underline hover:underline"
              >
                {p.title}
              </Link>
              <span className="text-mut max-w-[72ch] font-serif text-[17px] leading-relaxed">
                {p.summary}
              </span>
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
