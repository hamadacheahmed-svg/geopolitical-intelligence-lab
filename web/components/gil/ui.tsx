import Link from "next/link";
import type { ReactNode } from "react";
import { DATA, formatDate, pct, type AlertLevel } from "@/lib/gil/data";

/**
 * Evidence classes. Every statement on the site belongs to one of these, and the tag says which.
 * The wording is defined once here and explained on /standards.
 */
export const EVIDENCE = {
  verified: {
    label: "Verified data",
    title: "Coded and released by the data provider after its own verification (e.g. annual UCDP GED).",
    cls: "border-ok/60 text-ok",
  },
  reported: {
    label: "Preliminary / reported",
    title:
      "Coded from media and NGO reporting but not yet verified by the provider (e.g. UCDP Candidate Events). May be revised.",
    cls: "border-warn/60 text-warn",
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
    cls: "border-acc/60 text-accink",
  },
  judgement: {
    label: "GIL analytical judgement",
    title: "Written and reviewed by GIL. Signed, dated and archived with sources.",
    cls: "border-vio/60 text-vio",
  },
} as const;
export type EvidenceKind = keyof typeof EVIDENCE;

export function EvidenceTag({ kind }: { kind: EvidenceKind }) {
  const e = EVIDENCE[kind];
  return (
    <span
      data-evidence={kind}
      title={e.title}
      className={`inline-flex w-fit items-center rounded-full border px-2 py-px text-[12px] font-medium whitespace-nowrap ${e.cls}`}
    >
      {e.label}
    </span>
  );
}

const LEVEL: Record<AlertLevel, { label: string; icon: string; cls: string }> = {
  warning: { label: "Warning", icon: "▲", cls: "bg-bad/15 text-bad border-bad/50" },
  watch: { label: "Watch", icon: "●", cls: "bg-warn/15 text-warn border-warn/50" },
  none: { label: "Below threshold", icon: "○", cls: "text-mut border-line2" },
};

export function LevelBadge({ level }: { level: AlertLevel }) {
  const l = LEVEL[level];
  return (
    <span
      data-level={level}
      className={`inline-flex w-fit items-center gap-1 rounded-md border px-2 py-px text-[12px] font-semibold whitespace-nowrap ${l.cls}`}
    >
      <span aria-hidden="true">{l.icon}</span>
      {l.label}
    </span>
  );
}

export function PageTitle({
  title,
  lead,
  children,
}: {
  title: string;
  lead?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <header className="flex flex-col gap-2">
      <h1 className="text-[clamp(26px,3.2vw,36px)] leading-tight font-semibold">{title}</h1>
      {lead && <p className="text-mut max-w-[78ch] text-[16px]">{lead}</p>}
      {children}
    </header>
  );
}

export function Panel({
  title,
  children,
  className = "",
  id,
}: {
  title?: ReactNode;
  children: ReactNode;
  className?: string;
  id?: string;
}) {
  return (
    <section id={id} className={`border-line bg-panel rounded-lg border p-4 ${className}`}>
      {title && <h2 className="mb-3 text-[17px] font-semibold">{title}</h2>}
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
      className="border-warn/40 bg-warn/5 rounded-lg border px-4 py-3 text-[14px]"
    >
      <p className="m-0">
        <b className="text-warn">Provisional model.</b> Forecasts come from model {DATA.meta.modelVersion},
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
    <div className="border-line bg-panel flex flex-col gap-1 rounded-lg border p-4">
      <span className="text-mut text-[13px]">{label}</span>
      <span className="text-[28px] leading-none font-semibold tabular-nums">{value}</span>
      {note && <span className="text-dim text-[12px]">{note}</span>}
    </div>
  );
}
