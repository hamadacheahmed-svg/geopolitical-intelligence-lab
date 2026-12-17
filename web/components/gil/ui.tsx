import Link from "next/link";
import type { ReactNode } from "react";
import { DATA, formatDate, pct } from "@/lib/gil/data";
import { ProbBar as ProbBarBase } from "@/components/gil/marks";

export { LevelBadge, Sparkline } from "@/components/gil/marks";

/**
 * Evidence classes. Every statement on the site belongs to one of these, and the tag says which.
 * The wording is defined once here and explained on /standards.
 */
export const EVIDENCE = {
  verified: {
    label: "Verified data",
    title: "Coded and released by the data provider after its own verification (e.g. annual UCDP GED).",
    cls: "border-ok/70 text-ok",
  },
  reported: {
    label: "Preliminary / reported",
    title:
      "Coded from media and NGO reporting but not yet verified by the provider (e.g. UCDP Candidate Events). May be revised.",
    cls: "border-watchfill text-warn",
  },
  external: {
    label: "External source",
    title:
      "Data or forecasts produced by another organisation and shown for comparison. Not GIL's assessment.",
    cls: "border-line2 text-mut",
  },
  model: {
    label: "GIL model forecast",
    title: "Generated automatically by GIL's statistical model. Not reviewed by an analyst.",
    cls: "border-acc/70 text-acc",
  },
  judgement: {
    label: "GIL analytical judgement",
    title: "Written and reviewed by GIL. Signed, dated and archived with sources.",
    cls: "border-vio/70 text-vio",
  },
} as const;
export type EvidenceKind = keyof typeof EVIDENCE;

export function EvidenceTag({ kind }: { kind: EvidenceKind }) {
  const e = EVIDENCE[kind];
  return (
    <span
      data-evidence={kind}
      title={e.title}
      className={`inline-flex w-fit items-center gap-1.5 rounded-[2px] border px-1.5 py-px align-middle font-sans text-[12px] font-medium whitespace-nowrap ${e.cls}`}
    >
      <span aria-hidden="true" className="h-1.5 w-1.5 shrink-0 rounded-full bg-current" />
      {e.label}
    </span>
  );
}

/** Section heading with the thick top rule used across the public site. */
export function SectionHead({
  title,
  id,
  aside,
  children,
  as: H = "h2",
}: {
  title: ReactNode;
  id?: string;
  aside?: ReactNode;
  children?: ReactNode;
  as?: "h2" | "h3";
}) {
  return (
    <div className="border-ink mb-4 flex flex-col gap-1.5 border-t-[3px] pt-3">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <H id={id} className="font-display m-0 text-[21px] leading-tight font-bold">
          {title}
        </H>
        {aside && <div className="flex flex-wrap items-center gap-3 text-[14px]">{aside}</div>}
      </div>
      {children && <div className="text-mut max-w-[80ch] text-[14px]">{children}</div>}
    </div>
  );
}

export function PageTitle({
  title,
  lead,
  kicker,
  children,
}: {
  title: ReactNode;
  lead?: ReactNode;
  kicker?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <header className="flex flex-col gap-3 pt-2">
      {kicker && <div className="text-mut flex flex-wrap items-center gap-2 text-[13.5px]">{kicker}</div>}
      <h1 className="font-display m-0 max-w-[24ch] text-[clamp(32px,4.2vw,50px)] leading-[1.05] font-bold tracking-[-0.01em]">
        {title}
      </h1>
      {lead && <p className="text-mut m-0 max-w-[72ch] text-[17px] leading-relaxed">{lead}</p>}
      {children}
    </header>
  );
}

/**
 * A titled section. Public pages are open and ruled rather than boxed: a thick top rule, no background.
 * Pass `boxed` for content that should sit on a tinted panel (notes, side boxes).
 */
export function Panel({
  title,
  children,
  className = "",
  id,
  boxed = false,
}: {
  title?: ReactNode;
  children: ReactNode;
  className?: string;
  id?: string;
  boxed?: boolean;
}) {
  if (boxed) {
    return (
      <section id={id} className={`bg-panel p-5 ${className}`}>
        {title && <h2 className="font-display mt-0 mb-3 text-[18px] font-bold">{title}</h2>}
        {children}
      </section>
    );
  }
  return (
    <section id={id} className={`border-ink border-t-[3px] pt-3 ${className}`}>
      {title && <h2 className="font-display mt-0 mb-4 text-[21px] leading-tight font-bold">{title}</h2>}
      {children}
    </section>
  );
}

/** Shown wherever model forecasts appear. The wording follows the strict calibration decision. */
export function ModelNotice({ compact = false }: { compact?: boolean }) {
  return (
    <aside
      role="note"
      aria-label="Model status"
      className="border-watchfill bg-watchbg text-mut border-l-[3px] px-4 py-3 text-[14px]"
    >
      <p className="m-0">
        <b className="text-ink">Provisional model.</b> Forecasts come from model {DATA.meta.modelVersion},
        tested out of sample on 2012–2026 data. It mostly predicts that conflict continues where it already
        exists and rarely anticipates new conflicts.{" "}
        {!compact && (
          <>
            It has not yet built a live track record, and it does not meet GIL&apos;s calibration criterion
            for operational use.{" "}
          </>
        )}
        <Link href="/performance">See the evaluation</Link>.
      </p>
    </aside>
  );
}

export function Freshness() {
  const cutoff = DATA.meta.dataCutoff;
  return (
    <p className="text-mut m-0 text-[13px]">
      Data up to <b className="text-ink">{formatDate(cutoff)}</b> · model run{" "}
      {formatDate(DATA.meta.generatedAt)} · <Link href="/sources">source status</Link>
    </p>
  );
}

export function Prob({ p, p10, p90 }: { p: number; p10?: number; p90?: number }) {
  return (
    <span className="font-mono tabular-nums">
      {pct(p)}
      {p10 != null && p90 != null && pct(p10) !== pct(p90) && (
        <span className="text-dim text-[12px]">
          {" "}
          ({pct(p10)}–{pct(p90)})
        </span>
      )}
    </span>
  );
}

export function Stat({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="border-ink flex flex-col gap-1.5 border-t-[3px] pt-3 pb-1">
      <span className="font-display text-[clamp(32px,3.4vw,42px)] leading-none font-bold tabular-nums">
        {value}
      </span>
      <span className="text-ink text-[14px] font-semibold">{label}</span>
      {note && <span className="text-dim text-[13px]">{note}</span>}
    </div>
  );
}

/** ProbBar with GIL's published thresholds. */
export function ProbBar(props: { p: number; p10?: number | null; p90?: number | null; className?: string }) {
  return <ProbBarBase {...props} thresholds={DATA.meta.thresholds} />;
}

/** Scale labels under a ProbBar: 0, watch, warning, 100%. */
export function ProbScale() {
  const w = Math.round(DATA.meta.thresholds.watch * 100);
  const wa = Math.round(DATA.meta.thresholds.warning * 100);
  return (
    <div aria-hidden="true" className="text-dim relative mt-1 h-4 text-[11.5px]">
      <span className="absolute left-0">0</span>
      <span className="absolute -translate-x-1/2" style={{ left: `${w}%` }}>
        {w} watch
      </span>
      <span className="absolute -translate-x-1/2" style={{ left: `${wa}%` }}>
        {wa} warning
      </span>
      <span className="absolute right-0">100%</span>
    </div>
  );
}
