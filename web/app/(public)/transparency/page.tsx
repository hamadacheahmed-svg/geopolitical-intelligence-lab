import type { Metadata } from "next";
import Link from "next/link";
import { PageTitle, Panel } from "@/components/gil/ui";
import { DATA, formatDate } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Funding and interests register" };

const KIND: Record<string, string> = {
  funding: "Funding",
  "in-kind": "In-kind support",
  affiliation: "Affiliation",
  employment: "Employment",
  "personal-interest": "Personal interest",
  other: "Other",
};

export default function Transparency() {
  const { reviewed, entries } = DATA.register;
  return (
    <>
      <PageTitle
        title="Funding and interests register"
        lead="Who pays for GIL, who supports it, and any interests of the people who run it that a reader might consider relevant to GIL's work."
      />
      <Panel title="Register">
        {reviewed == null ? (
          <p
            role="note"
            className="border-watchfill bg-watchbg text-ink m-0 border-l-[3px] px-4 py-2.5 text-[14px]"
          >
            The register has not yet been completed and published by GIL&apos;s editor. Until it is, GIL makes
            no statement about its funding or affiliations.
          </p>
        ) : entries.length === 0 ? (
          <p className="m-0 text-[14px]">
            As of {formatDate(reviewed)}, the editor has declared no funding, support, affiliations or
            interests.
          </p>
        ) : (
          <>
            <p className="text-mut mt-0 text-[14px]">
              Declared by GIL&apos;s founder. Last reviewed {formatDate(reviewed)}. Entries are quoted as
              declared.
            </p>
            <div
              className="overflow-x-auto"
              tabIndex={0}
              role="region"
              aria-label="Table (scrolls sideways on small screens)"
            >
              <table className="w-full min-w-[560px] text-[14px]">
                <thead className="text-mut text-left text-[12px]">
                  <tr>
                    <th className="py-1 font-normal">Type</th>
                    <th className="py-1 font-normal">Description</th>
                    <th className="py-1 font-normal">Period</th>
                    <th className="py-1 font-normal">Amount</th>
                    <th className="py-1 font-normal">Declared</th>
                  </tr>
                </thead>
                <tbody>
                  {entries.map((e) => (
                    <tr
                      key={`${e.kind}-${e.description}-${e.from}`}
                      className="border-line border-t align-top"
                    >
                      <td className="py-1.5">{KIND[e.kind] ?? e.kind}</td>
                      <td className="py-1.5">{e.description}</td>
                      <td className="py-1.5 whitespace-nowrap">
                        {e.from
                          ? `${formatDate(e.from)} – ${e.to ? formatDate(e.to) : "present"}`
                          : "Not stated"}
                      </td>
                      <td className="py-1.5">{e.amount ?? "–"}</td>
                      <td className="py-1.5 whitespace-nowrap">{formatDate(e.declared)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </Panel>
      <Panel title="Policy">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            All funding and in-kind support is listed, with its source and period, before GIL publishes work
            funded by it.
          </li>
          <li>
            Affiliations and interests of the editor and authors are listed when a reader could think them
            relevant.
          </li>
          <li>A publication touching a declared interest says so at the top.</li>
          <li>
            No funder or partner can change, delay or see in advance GIL&apos;s assessments, forecasts or
            alerts.
          </li>
          <li>Changes to the register are dated; earlier entries are kept, not deleted.</li>
        </ul>
        <p className="text-mut mt-2 mb-0 text-[14px]">
          Part of GIL&apos;s <Link href="/standards">editorial and evidence standards</Link>.
        </p>
      </Panel>
    </>
  );
}
