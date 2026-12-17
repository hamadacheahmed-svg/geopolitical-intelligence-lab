"use client";

import { useRef, useState } from "react";

export interface MapShape {
  iso3: string;
  name: string;
  d: string;
}
export interface MapValue {
  name: string;
  p: Record<string, number>;
}

/**
 * Sequential single-hue ramp (blue). The colours are theme variables (globals.css): pale = low on the
 * "Day" theme, and the steps are re-selected for the dark surface in the "Night" theme.
 */
export const BINS = [
  { min: 0.6, color: "var(--gil-r4)", label: "60% or more (warning)" },
  { min: 0.3, color: "var(--gil-r3)", label: "30–59% (watch)" },
  { min: 0.1, color: "var(--gil-r2)", label: "10–29%" },
  { min: 0.01, color: "var(--gil-r1)", label: "1–9%" },
  { min: 0, color: "var(--gil-r0)", label: "Under 1%" },
];
const NO_DATA = "var(--gil-bg)";
const LEGEND = [...BINS].reverse();

function colour(p: number | undefined) {
  if (p == null) return NO_DATA;
  return BINS.find((b) => p >= b.min)?.color ?? NO_DATA;
}
function pct(p: number) {
  if (p < 0.01) return "<1%";
  if (p > 0.99) return ">99%";
  return `${Math.round(p * 100)}%`;
}
function level(p: number) {
  return p >= 0.6 ? "Warning" : p >= 0.3 ? "Watch" : "Below threshold";
}

export function WorldMap({
  shapes,
  values,
  width,
  height,
}: {
  shapes: MapShape[];
  values: Record<string, MapValue>;
  width: number;
  height: number;
}) {
  const [h, setH] = useState<"30" | "90" | "180">("90");
  const [hover, setHover] = useState<string | null>(null);
  const [pos, setPos] = useState<{ x: number; y: number; w: number } | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const hv = hover ? values[hover] : undefined;
  const hs = hover ? shapes.find((s) => s.iso3 === hover) : undefined;

  function track(e: React.MouseEvent) {
    const r = box.current?.getBoundingClientRect();
    if (r) setPos({ x: e.clientX - r.left, y: e.clientY - r.top, w: r.width });
  }
  // Crop the empty polar bands of the projection.
  const top = Math.round(height * 0.06);
  const vh = height - top * 2;

  return (
    <figure className="m-0 flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <h2 className="font-display m-0 text-[17px] font-bold">Probability of state-based armed conflict</h2>
        <div role="group" aria-label="Forecast horizon" className="border-line2 flex border">
          {(["30", "90", "180"] as const).map((x) => (
            <button
              key={x}
              type="button"
              aria-pressed={h === x}
              onClick={() => setH(x)}
              className={`border-line2 min-h-9 px-3.5 text-[13.5px] font-medium not-first:border-l ${
                h === x ? "bg-ink text-bg" : "text-mut hover:text-ink"
              }`}
            >
              {x} days
            </button>
          ))}
        </div>
      </div>
      <div ref={box} className="bg-panel relative" onMouseLeave={() => setPos(null)}>
        <svg
          viewBox={`0 ${top} ${width} ${vh}`}
          role="group"
          aria-label={`World map of ${h}-day armed-conflict probabilities. The country list gives the same figures as text.`}
          className="block h-auto w-full"
          onMouseMove={track}
        >
          {shapes.map((s) => {
            const v = values[s.iso3];
            const on = hover === s.iso3;
            const path = (
              <path
                d={s.d}
                fill={colour(v?.p[h])}
                stroke={on ? "var(--gil-ink)" : v ? "var(--gil-bg)" : "var(--gil-line2)"}
                strokeWidth={on ? 1.3 : 0.45}
              />
            );
            return v ? (
              <a
                key={s.iso3}
                href={`/countries/${s.iso3}`}
                aria-label={`${v.name}: ${pct(v.p[h])}`}
                onMouseEnter={() => setHover(s.iso3)}
                onMouseLeave={() => setHover(null)}
                onFocus={() => setHover(s.iso3)}
                onBlur={() => setHover(null)}
              >
                {path}
              </a>
            ) : (
              <g key={s.iso3} onMouseEnter={() => setHover(s.iso3)} onMouseLeave={() => setHover(null)}>
                {path}
              </g>
            );
          })}
        </svg>
        {hs && pos && (
          <div
            aria-hidden="true"
            className="bg-bg border-ink pointer-events-none absolute z-10 w-[220px] border px-3 py-2.5 text-[13px] shadow-[0_8px_24px_rgba(0,0,0,0.18)]"
            style={{ left: Math.min(pos.x + 14, pos.w - 228), top: Math.max(4, pos.y - 96) }}
          >
            <b className="text-[14px]">{hv?.name ?? hs.name}</b>
            {hv ? (
              <>
                <div className="font-display mt-1 text-[28px] leading-none font-bold">{pct(hv.p[h])}</div>
                <div className="text-dim mt-1">
                  {h}-day window · {level(hv.p[h])}
                </div>
              </>
            ) : (
              <div className="text-dim mt-1">Not covered by the model</div>
            )}
          </div>
        )}
      </div>
      <figcaption className="flex flex-col gap-2">
        <div className="flex flex-wrap items-start gap-x-0 gap-y-2 text-[12.5px]">
          {LEGEND.map((b) => (
            <span key={b.label} className="text-mut flex w-[92px] flex-col gap-1">
              <span aria-hidden="true" className="mr-0.5 block h-2.5" style={{ background: b.color }} />
              {b.label}
            </span>
          ))}
          <span className="text-mut flex w-[110px] flex-col gap-1 pl-2">
            <span
              aria-hidden="true"
              className="block h-2.5"
              style={{ background: NO_DATA, boxShadow: "inset 0 0 0 1px var(--gil-line2)" }}
            />
            Not covered
          </span>
        </div>
        <p aria-live="polite" className="text-mut m-0 min-h-[1.5em] text-[13.5px]">
          {hs ? (
            <>
              <b className="text-ink">{hv?.name ?? hs.name}</b>:{" "}
              {hv
                ? `${pct(hv.p[h])} probability of state-based armed conflict within ${h} days`
                : "no forecast"}
            </>
          ) : (
            "Hover over or tab to a country; select it to open its profile."
          )}
        </p>
      </figcaption>
    </figure>
  );
}
