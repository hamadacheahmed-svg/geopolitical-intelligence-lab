import type { Metadata } from "next";
import Link from "next/link";
import { PageTitle, Panel } from "@/components/gil/ui";
import { DATA } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Contact" };

const PURPOSES: { key: string; label: string; note: string; include: string }[] = [
  {
    key: "general",
    label: "General enquiries",
    note: "Questions about GIL, its data, methods or publications.",
    include: "The page or publication your question is about.",
  },
  {
    key: "corrections",
    label: "Corrections",
    note: "Report a factual error in a page, alert or publication.",
    include: "The address of the page, what is wrong, and the evidence (with a link to the source).",
  },
  {
    key: "press",
    label: "Press",
    note: "Requests from journalists and researchers.",
    include: "Your publication or institution and your deadline.",
  },
  {
    key: "security",
    label: "Security",
    note: "Report a security problem with this website.",
    include: "What you found and how to reproduce it. Please do not test against other users' data.",
  },
];

/** Address for a purpose: its own, or the general address when only that one is set. */
function addressFor(key: string): { email: string | null; shared: boolean } {
  const c = DATA.contact;
  if (c[key]) return { email: c[key], shared: false };
  if (key !== "general" && c.general) return { email: c.general, shared: true };
  return { email: null, shared: false };
}

export default function Contact() {
  const any = PURPOSES.some((p) => addressFor(p.key).email);
  return (
    <>
      <PageTitle
        title="Contact"
        lead="How to reach the Geopolitical Intelligence Lab by email. GIL publishes no postal address or telephone number."
      />
      {!any && (
        <p
          role="note"
          className="border-watchfill bg-watchbg text-ink m-0 border-l-[3px] px-4 py-2.5 text-[14px]"
        >
          GIL&apos;s contact addresses have not been published yet. They will appear here once the editor has
          set them up.
        </p>
      )}
      <div className="grid gap-3 min-[800px]:grid-cols-2">
        {PURPOSES.map((p) => {
          const a = addressFor(p.key);
          return (
            <Panel key={p.key} title={p.label}>
              <p className="text-mut mt-0 text-[14px]">{p.note}</p>
              <p className="m-0 text-[15px]">
                {a.email ? (
                  <>
                    <a href={`mailto:${a.email}`}>{a.email}</a>
                    {a.shared && <span className="text-dim text-[13px]"> (general address)</span>}
                  </>
                ) : (
                  <span className="text-dim">Not yet published</span>
                )}
              </p>
              <p className="text-dim mb-0 text-[13px]">Please include: {p.include}</p>
            </Panel>
          );
        })}
      </div>
      <Panel title="How messages are handled">
        <ul className="text-mut m-0 pl-5 text-[14px]">
          <li>
            Corrections are handled under the <Link href="/standards#corrections">corrections policy</Link>.
            Every correction is dated on the page it changes.
          </li>
          <li>
            GIL does not accept requests to change or withhold an assessment, forecast or alert, and does not
            produce paid or private assessments.
          </li>
          <li>
            GIL is an independent project. It is not endorsed by any university, government or other
            institution. Its funding, affiliations and interests are listed in the{" "}
            <Link href="/transparency">funding and interests register</Link>.
          </li>
          <li>Please do not send confidential or personal information about other people.</li>
        </ul>
      </Panel>
    </>
  );
}
