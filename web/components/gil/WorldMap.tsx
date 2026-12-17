"use client";

import { useState } from "react";

export interface MapShape {
  iso3: string;
  name: string;
  d: string;
}
export interface MapValue {
  name: string;
  p: Record<string, number>;
}

/** Sequential single-hue ramp (blue), dark = near zero so it recedes into the dark surface. */
export const BINS = [
  { min: 0.6, color: "#9dc8f7", label: "60% or more (warning)" },
  { min: 0.3, color: "#519ced", label: "30–59% (watch)" },
  { min: 0.1, color: "#2370cd", label: "10–29%" },
  { min: 0.01, color: "#0f4a96", label: "1–9%" },
  { min: 0, color: "#1f2b3e", label: "Under 1%" },
];
const NO_DATA = "#141d2b";

function colour(p: number | undefined) {
  if (p == null) return NO_DATA;
  return BINS.find((b) => p >= b.min)?.color ?? NO_DATA;
}
function pct(p: number) {
  if (p < 0.01) return "<1%";
  if (p > 0.99) return ">99%";
  return `${Math.round(p * 100)}%`;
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
  const hv = hover ? values[hover] : undefined;
  const hs = hover ? shapes.find((s) => s.iso3 === hover) : undefined;

  return (
    <figure className="m-0 flex flex-col gap-3">
      <div className="flex flex-wrap items-center gap-3">
        <div
          role="group"
          aria-label="Forecast horizon"
          className="border-line2 flex overflow-hidden rounded-md border"
        >
          {(["30", "90", "180"] as const).map((x) => (
            <button
              key={x}
              type="button"
              aria-pressed={h === x}
              onClick={() => setH(x)}
              className={`px-3 py-1 text-[13px] ${h === x ? "bg-acc2 text-white" : "text-mut hover:text-ink"}`}
            >
              {x} days
            </button>
          ))}
        </div>
        <p aria-live="polite" className="text-mut m-0 min-h-[1.5em] text-[14px]">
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
      </div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="group"
        aria-label={`World map of ${h}-day armed-conflict probabilities. The country list below gives the same figures as text.`}
        className="h-auto w-full rounded-md bg-[#0a1220]"
      >
        {shapes.map((s) => {
          const v = values[s.iso3];
          const path = (
            <path
              d={s.d}
              fill={colour(v?.p[h])}
              stroke={hover === s.iso3 ? "#e6ebf2" : "#0a1220"}
              strokeWidth={hover === s.iso3 ? 1.2 : 0.5}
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
      <figcaption className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[12px]">
        {BINS.map((b) => (
          <span key={b.label} className="text-mut inline-flex items-center gap-1.5">
            <span
              aria-hidden="true"
              className="inline-block h-3 w-3 rounded-sm"
              style={{ background: b.color }}
            />
            {b.label}
          </span>
        ))}
        <span className="text-mut inline-flex items-center gap-1.5">
          <span
            aria-hidden="true"
            className="border-line2 inline-block h-3 w-3 rounded-sm border"
            style={{ background: NO_DATA }}
          />
          No forecast (territory not covered)
        </span>
      </figcaption>
    </figure>
  );
}
