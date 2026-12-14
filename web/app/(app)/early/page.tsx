import { getModule } from "@/lib/modules";
import { StatusBadge } from "@/components/StatusBadge";

/** The Early Warning Centre runs in the Research OS (served at /lab); this page points to it. */
export default function Page() {
  const m = getModule("early");
  return (
    <section aria-labelledby="module-title" className="flex flex-col gap-5">
      <header className="flex flex-wrap items-center gap-3">
        <h1 id="module-title" className="text-[clamp(26px,3vw,34px)] leading-tight font-semibold">
          {m.label}
        </h1>
        <StatusBadge status={m.status} />
      </header>
      <p className="text-mut max-w-[70ch]">{m.summary}</p>
      <div className="border-line bg-panel max-w-[70ch] rounded-lg border p-4">
        <p className="m-0">
          The Early Warning Centre is part of the Research OS, which is public at{" "}
          <a href="/lab/index.html#early">/lab</a>. Anyone can read the forecasts there; nobody can change
          them.
        </p>
        <p className="text-mut mt-2 mb-0 text-[14px]">
          Developers can read the same forecasts as JSON at <code>/api/v1/forecasts?horizon=90</code> and the
          source status at <code>/api/v1/sources</code>.
        </p>
      </div>
    </section>
  );
}
