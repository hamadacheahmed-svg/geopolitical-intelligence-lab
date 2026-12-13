import { getModule } from "@/lib/modules";
import { StatusBadge } from "./StatusBadge";

/** Placeholder page for a module that a later migration phase will build. */
export function ModulePage({ slug }: { slug: string }) {
  const m = getModule(slug);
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
          This module is not built in version 2 yet. It arrives in <b>{m.phase}</b> of the migration plan.
        </p>
        <p className="text-mut mt-2 mb-0 text-[14px]">
          Your research stays in version 1, which keeps working unchanged until you decide to switch.
        </p>
      </div>
    </section>
  );
}
