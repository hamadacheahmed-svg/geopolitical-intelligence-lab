import { StatusBadge } from "@/components/StatusBadge";
import { MODULES, STATUS_LABELS, type FeatureStatus } from "@/lib/modules";

const MEANINGS: Record<FeatureStatus, string> = {
  functional: "Works now, with your own data.",
  demonstration: "Shows how a feature will work, using clearly labelled illustrative data.",
  "needs-integration": "Built, but needs an account or key (for example an AI provider) before it can run.",
  planned: "Not built yet. The migration phase that builds it is shown.",
};

const PLATFORM: { name: string; status: FeatureStatus; note: string }[] = [
  {
    name: "Sign-in",
    status: "functional",
    note: "One-time email link (no password). Only email addresses added in Supabase can sign in.",
  },
  {
    name: "Database",
    status: "functional",
    note: "Supabase tables for every record type, with row-level security: each person sees only their own records. See Account.",
  },
  {
    name: "Import from version 1",
    status: "planned",
    note: "Phase 3.",
  },
];

export default function StatusPage() {
  return (
    <section aria-labelledby="status-title" className="flex flex-col gap-6">
      <header className="flex flex-wrap items-center gap-3">
        <h1 id="status-title" className="text-[clamp(26px,3vw,34px)] leading-tight font-semibold">
          Feature status
        </h1>
        <StatusBadge status="functional" />
      </header>
      <p className="text-mut max-w-[70ch]">
        Version 2 is being built in phases (see docs/MIGRATION_PLAN.md). Version 1 remains your working
        application until every phase passes its checks.
      </p>

      <dl className="grid max-w-[70ch] gap-2">
        {(Object.keys(STATUS_LABELS) as FeatureStatus[]).map((s) => (
          <div key={s} className="flex flex-wrap items-baseline gap-3">
            <dt>
              <StatusBadge status={s} />
            </dt>
            <dd className="text-mut m-0 text-[14px]">{MEANINGS[s]}</dd>
          </div>
        ))}
      </dl>

      <h2 className="mt-2 text-[22px] font-semibold">Platform</h2>
      <ul className="m-0 flex max-w-[70ch] list-none flex-col gap-2 p-0">
        {PLATFORM.map((f) => (
          <li key={f.name} className="flex flex-wrap items-baseline gap-3">
            <StatusBadge status={f.status} />
            <span>
              <b className="font-medium">{f.name}.</b> <span className="text-mut">{f.note}</span>
            </span>
          </li>
        ))}
      </ul>

      <h2 className="mt-2 text-[22px] font-semibold">Modules</h2>
      <div className="border-line overflow-x-auto rounded-lg border">
        <table className="w-full border-collapse text-left text-[15px]">
          <thead className="bg-panel2 text-mut">
            <tr>
              <th scope="col" className="px-4 py-2.5 font-medium">
                Module
              </th>
              <th scope="col" className="px-4 py-2.5 font-medium">
                Status
              </th>
              <th scope="col" className="px-4 py-2.5 font-medium">
                Built in
              </th>
            </tr>
          </thead>
          <tbody>
            {MODULES.map((m) => (
              <tr key={m.slug} className="border-line bg-panel border-t">
                <th scope="row" className="px-4 py-2.5 font-medium">
                  {m.label}
                </th>
                <td className="px-4 py-2.5">
                  <StatusBadge status={m.status} />
                </td>
                <td className="text-mut px-4 py-2.5">{m.phase}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
