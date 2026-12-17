import type { Metadata } from "next";
import { PageTitle, Panel } from "@/components/gil/ui";
import { DOMAINS, DOMAIN_STATUS_LABEL } from "@/lib/gil/coverage";

export const metadata: Metadata = { title: "Coverage and roadmap" };

export default function Coverage() {
  return (
    <>
      <PageTitle
        title="Coverage and roadmap"
        lead="What GIL monitors today, what it only partly covers, and what is planned. Planned work is not presented as if it existed."
      />
      {DOMAINS.map((d) => (
        <Panel
          key={d.id}
          id={d.id}
          title={
            <span className="flex flex-wrap items-center gap-2">
              {d.title}
              <span
                className={`rounded-[2px] border px-2 text-[12px] font-medium ${
                  d.status === "live"
                    ? "border-ok/60 text-ok"
                    : d.status === "partial"
                      ? "border-warn/60 text-warn"
                      : "border-line2 text-mut"
                }`}
              >
                {DOMAIN_STATUS_LABEL[d.status]}
              </span>
            </span>
          }
        >
          <dl className="grid gap-2 text-[14px] min-[800px]:grid-cols-[200px_1fr]">
            <dt className="text-mut">Question</dt>
            <dd className="m-0">{d.question}</dd>
            <dt className="text-mut">On the site today</dt>
            <dd className="m-0">{d.today}</dd>
            <dt className="text-mut">Model</dt>
            <dd className="m-0">{d.model ?? "None"}</dd>
            <dt className="text-mut">Sources in use</dt>
            <dd className="m-0">{d.integrated.join("; ")}</dd>
            <dt className="text-mut">Candidate sources</dt>
            <dd className="m-0">
              {d.candidates.join("; ")}
              <span className="text-dim block text-[12px]">
                Not integrated. Licence, access terms and quality are checked before any source is added.
              </span>
            </dd>
          </dl>
        </Panel>
      ))}
    </>
  );
}
