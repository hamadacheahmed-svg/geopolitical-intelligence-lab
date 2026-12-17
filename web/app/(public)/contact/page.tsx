import type { Metadata } from "next";
import Link from "next/link";
import { PageTitle, Panel } from "@/components/gil/ui";
import { DATA } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Contact" };

const PURPOSES: { key: string; label: string; note: string }[] = [
  { key: "general", label: "General enquiries", note: "Questions about GIL, its data or its work." },
  {
    key: "corrections",
    label: "Corrections",
    note: "Report a factual error. Please name the page or publication and the evidence.",
  },
  { key: "press", label: "Press", note: "Requests from journalists." },
  { key: "security", label: "Security", note: "Report a security problem with this website." },
];

export default function Contact() {
  const c = DATA.contact;
  const any = PURPOSES.some((p) => c[p.key]);
  return (
    <>
      <PageTitle title="Contact" lead="How to reach the Geopolitical Intelligence Lab." />
      {!any && (
        <p role="note" className="border-warn/40 text-warn m-0 rounded-md border px-3 py-2 text-[14px]">
          GIL&apos;s contact addresses have not been published yet. They will appear here once the editor has
          set them up.
        </p>
      )}
      <div className="grid gap-3 min-[800px]:grid-cols-2">
        {PURPOSES.map((p) => (
          <Panel key={p.key} title={p.label}>
            <p className="text-mut mt-0 text-[14px]">{p.note}</p>
            <p className="m-0 text-[15px]">
              {c[p.key] ? (
                <a href={`mailto:${c[p.key]}`}>{c[p.key]}</a>
              ) : (
                <span className="text-dim">Not yet published</span>
              )}
            </p>
          </Panel>
        ))}
      </div>
      <p className="text-mut m-0 text-[14px]">
        Corrections are handled under the <Link href="/standards#corrections">corrections policy</Link>. GIL
        does not accept requests to change or withhold an assessment, forecast or alert.
      </p>
    </>
  );
}
