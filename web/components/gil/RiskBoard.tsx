"use client";

import Link from "next/link";
import { useState } from "react";
import { LevelBadge, ProbBar, Sparkline } from "@/components/gil/marks";

export interface BoardRow {
  iso3: string;
  name: string;
  region: string;
  p: number;
  p10: number;
  p90: number;
  level: "warning" | "watch";
  trend: number[];
  ev12: number | null;
}

function pct(p: number) {
  if (p < 0.01) return "<1%";
  if (p > 0.99) return ">99%";
  return `${Math.round(p * 100)}%`;
}

/** The 90-day warning and watch lists as one tabbed table, with probability bars and 24-month trend lines. */
export function RiskBoard({
  warning,
  watch,
  thresholds,
  limit = 12,
}: {
  warning: BoardRow[];
  watch: BoardRow[];
  thresholds: { watch: number; warning: number };
  limit?: number;
}) {
  const [tab, setTab] = useState<"warning" | "watch">("warning");
  const all = tab === "warning" ? warning : watch;
  const rows = all.slice(0, limit);
  const tabs = [
    { id: "warning", label: "Warning", n: warning.length },
    { id: "watch", label: "Watch", n: watch.length },
  ] as const;
  return (
    <div className="flex flex-col">
      <div role="tablist" aria-label="Alert level" className="border-line2 flex border-b">
        {tabs.map((t) => (
          <button
            key={t.id}
            role="tab"
            id={`tab-${t.id}`}
            aria-controls="risk-board"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className="text-mut aria-selected:border-ink aria-selected:text-ink min-h-11 border-b-[3px] border-transparent px-3.5 text-[14px] font-medium"
          >
            {t.label}
            <span className="font-display ml-1.5 font-bold">{t.n}</span>
          </button>
        ))}
      </div>
      <div
        id="risk-board"
        role="tabpanel"
        aria-labelledby={`tab-${tab}`}
        tabIndex={0}
        className="overflow-x-auto"
      >
        <table className="w-full min-w-[760px] text-[14px]">
          <caption className="sr-only">
            Countries at {tab} level: 90-day probability with 80% interval and monthly events over 24 months
          </caption>
          <thead>
            <tr className="text-dim border-ink border-b text-left text-[12.5px]">
              <th className="py-2.5 pr-3 font-medium">Country</th>
              <th className="py-2.5 pr-3 font-medium">Region</th>
              <th className="py-2.5 pr-3 font-medium">Probability, next 90 days</th>
              <th className="py-2.5 pr-3 font-medium">Level</th>
              <th className="py-2.5 pr-3 text-right font-medium">Events per month, 24 months</th>
              <th className="py-2.5 text-right font-medium">Last 12 months</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.iso3} className="border-line border-b">
                <td className="py-2.5 pr-3">
                  <Link
                    href={`/countries/${r.iso3}`}
                    className="text-ink font-semibold no-underline hover:underline"
                  >
                    {r.name}
                  </Link>
                </td>
                <td className="text-mut py-2.5 pr-3">{r.region}</td>
                <td className="py-2.5 pr-3">
                  <div className="grid grid-cols-[48px_minmax(140px,1fr)] items-center gap-2.5">
                    <b className="font-display text-right tabular-nums">{pct(r.p)}</b>
                    <ProbBar p={r.p} p10={r.p10} p90={r.p90} thresholds={thresholds} />
                  </div>
                </td>
                <td className="py-2.5 pr-3">
                  <LevelBadge level={r.level} />
                </td>
                <td className="py-2.5 pr-3">
                  <div className="flex justify-end">
                    <Sparkline values={r.trend} />
                  </div>
                </td>
                <td className="py-2.5 text-right font-mono tabular-nums">{r.ev12 ?? "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-dim mt-3 mb-0 text-[13px]">
        Showing {rows.length} of {all.length}. Shaded zones mark the watch and warning thresholds; the grey
        band is the 80% estimation interval.{" "}
        <Link href="/early-warning">All warnings and how they are generated</Link>.
      </p>
    </div>
  );
}
