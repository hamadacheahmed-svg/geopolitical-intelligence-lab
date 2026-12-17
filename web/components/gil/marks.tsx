import type { AlertLevel } from "@/lib/gil/data";

/*
 * Small visual marks shared by server and client components. This module must not import the site data
 * (lib/gil/data.ts), so that client components using it do not ship the whole dataset to the browser.
 */

function pct(p: number) {
  if (p < 0.01) return "<1%";
  if (p > 0.99) return ">99%";
  return `${Math.round(p * 100)}%`;
}

const LEVEL: Record<AlertLevel, { label: string; cls: string }> = {
  warning: { label: "Warning", cls: "bg-bad text-bg" },
  watch: { label: "Watch", cls: "bg-watchbg text-warn shadow-[inset_0_0_0_1px_var(--gil-watchfill)]" },
  none: { label: "Below threshold", cls: "text-dim shadow-[inset_0_0_0_1px_var(--gil-line2)]" },
};

/** Shape + label for each level, so the level is never carried by colour alone. */
function LevelIcon({ level }: { level: AlertLevel }) {
  return (
    <svg viewBox="0 0 12 12" aria-hidden="true" className="h-[11px] w-[11px] shrink-0">
      {level === "warning" ? (
        <path d="M6 1 11 11H1Z" fill="currentColor" />
      ) : level === "watch" ? (
        <circle cx="6" cy="6" r="4.5" fill="currentColor" />
      ) : (
        <circle cx="6" cy="6" r="4" fill="none" stroke="currentColor" strokeWidth="1.5" />
      )}
    </svg>
  );
}

export function LevelBadge({ level }: { level: AlertLevel }) {
  const l = LEVEL[level];
  return (
    <span
      data-level={level}
      className={`inline-flex w-fit shrink-0 items-center gap-1.5 px-2 py-0.5 font-sans text-[12px] leading-[1.45] font-semibold whitespace-nowrap ${l.cls}`}
    >
      <LevelIcon level={level} />
      {l.label}
    </span>
  );
}

/**
 * Probability on a 0–100% track with the watch and warning zones shaded, the 80% interval as a thin grey
 * band and the point forecast as a black tick. Text equivalent in aria-label.
 */
export function ProbBar({
  p,
  p10,
  p90,
  className = "",
  thresholds = { watch: 0.3, warning: 0.6 },
}: {
  thresholds?: { watch: number; warning: number };
  p: number;
  p10?: number | null;
  p90?: number | null;
  className?: string;
}) {
  const w = thresholds.watch * 100;
  const wa = thresholds.warning * 100;
  const label = p10 != null && p90 != null ? `${pct(p)}, 80% interval ${pct(p10)} to ${pct(p90)}` : pct(p);
  return (
    <div
      role="img"
      aria-label={label}
      className={`relative h-3.5 shadow-[inset_0_0_0_1px_var(--gil-line)] ${className}`}
      style={{
        background: `linear-gradient(90deg, transparent 0 ${w}%, var(--gil-watchbg) ${w}% ${wa}%, var(--gil-badbg) ${wa}%)`,
      }}
    >
      {p10 != null && p90 != null && (
        <span
          className="bg-dim absolute top-[5px] h-1 opacity-60"
          style={{ left: `${p10 * 100}%`, width: `${Math.max(0.6, (p90 - p10) * 100)}%` }}
        />
      )}
      <span
        className="bg-ink absolute top-px h-3 w-[3px] -translate-x-1/2"
        style={{ left: `clamp(1.5px, ${p * 100}%, calc(100% - 1.5px))` }}
      />
    </div>
  );
}

/** Tiny monthly bar chart (decorative; the figures appear as text next to it). */
export function Sparkline({
  values,
  width = 96,
  height = 22,
}: {
  values: number[];
  width?: number;
  height?: number;
}) {
  const max = Math.max(1, ...values);
  const bw = width / Math.max(1, values.length);
  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      aria-hidden="true"
      className="block"
    >
      {values.map((v, i) => {
        const h = v ? Math.max(1.5, (v / max) * height) : 0;
        return h ? (
          <rect
            key={i}
            x={i * bw}
            y={height - h}
            width={Math.max(0.8, bw - 1)}
            height={h}
            className="fill-dim"
          />
        ) : null;
      })}
    </svg>
  );
}
