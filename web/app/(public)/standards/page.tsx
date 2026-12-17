import type { Metadata } from "next";
import Link from "next/link";
import { EVIDENCE, EvidenceTag, PageTitle, Panel } from "@/components/gil/ui";

export const metadata: Metadata = { title: "Editorial and evidence standards" };

const PROBABILITY_WORDS = [
  ["Almost certain", "95–100%"],
  ["Highly likely", "80–90%"],
  ["Likely or probable", "55–75%"],
  ["Realistic possibility", "40–50%"],
  ["Unlikely", "25–35%"],
  ["Highly unlikely", "10–20%"],
  ["Remote chance", "0–5%"],
];

export default function Standards() {
  return (
    <>
      <PageTitle
        title="Editorial and evidence standards"
        lead="The rules GIL follows for sources, analysis, publication and corrections. They apply to every page and publication."
      />
      <Panel title="1. Kinds of evidence">
        <p className="mt-0 text-[14px]">
          Every statement on the site is labelled with the kind of evidence behind it.
        </p>
        <dl className="flex flex-col gap-2 text-[14px]">
          {(Object.keys(EVIDENCE) as (keyof typeof EVIDENCE)[]).map((k) => (
            <div key={k} className="grid gap-1 min-[800px]:grid-cols-[230px_1fr]">
              <dt>
                <EvidenceTag kind={k} />
              </dt>
              <dd className="text-mut m-0">{EVIDENCE[k].title}</dd>
            </div>
          ))}
        </dl>
      </Panel>
      <Panel title="2. Sources">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            Only sources that are reliable, documented and legally usable are integrated; licences are
            recorded.
          </li>
          <li>
            Every data point shows its source and collection date, with a direct link wherever the source
            allows.
          </li>
          <li>
            External reporting is attributed to its source and never presented as GIL&apos;s own finding.
          </li>
          <li>
            Data that cannot be verified are labelled preliminary; missing data are shown as missing, never
            filled in.
          </li>
          <li>GIL never invents events, sources, figures, quotations or probabilities.</li>
        </ul>
      </Panel>
      <Panel title="3. Analytical standards">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            Each assessment separates verified facts, external reporting, GIL judgements and model forecasts.
          </li>
          <li>Key judgements state a confidence level (high, moderate, low) and the evidence behind it.</li>
          <li>
            Each assessment considers at least one alternative explanation and the evidence that would change
            it.
          </li>
          <li>
            Model output is never presented as analyst judgement, and an unvalidated model is never called
            reliable.
          </li>
        </ul>
        <h3 className="mt-4 mb-2 text-[15px] font-semibold">Probability language</h3>
        <table className="text-[14px]">
          <tbody>
            {PROBABILITY_WORDS.map(([w, r]) => (
              <tr key={w} className="border-line border-t">
                <th scope="row" className="py-1 pr-6 text-left font-normal">
                  {w}
                </th>
                <td className="text-mut py-1">{r}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="text-dim mt-2 mb-0 text-[12px]">
          Based on the UK Professional Head of Intelligence Assessment (PHIA) probability yardstick. The gaps
          between ranges are deliberate: a judgement that falls in a gap should be stated as a number.
        </p>
      </Panel>
      <Panel title="4. Publication">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            Every publication is attributed to GIL, dated, given a type and reference, and lists its sources.
          </li>
          <li>
            Drafts are reviewed and approved by the editor before publication; drafts never appear on the
            public site.
          </li>
          <li>Published work is archived permanently at a stable address.</li>
          <li>
            AI tools may assist with drafting, coding and data processing. A person reviews and takes
            responsibility for everything GIL publishes.
          </li>
        </ul>
      </Panel>
      <Panel title="5. Corrections" id="corrections">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            Errors are corrected openly: the correction, its date and what changed are added to the
            publication.
          </li>
          <li>
            Publications are never silently edited. A publication that cannot stand is marked withdrawn, not
            deleted.
          </li>
          <li>
            Alerts and forecasts are never edited after issue; their outcomes are recorded in the alert
            archive.
          </li>
        </ul>
      </Panel>
      <Panel title="6. Independence and conflicts of interest">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            All funding, partnerships and relevant personal interests will be disclosed in a public register.
          </li>
          <li>A publication with a relevant interest states it at the top.</li>
          <li>GIL&apos;s intelligence is free to all; no one can pay to change, delay or see it early.</li>
        </ul>
        <p className="mt-2 mb-0 text-[14px]">
          See the <Link href="/transparency">funding and interests register</Link>.
        </p>
      </Panel>
    </>
  );
}
