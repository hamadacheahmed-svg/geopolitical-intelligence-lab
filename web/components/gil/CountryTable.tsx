"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

export interface CountryRow {
  iso3: string;
  name: string;
  region: string;
  p30: number;
  p90: number;
  p180: number;
  ev12: number;
  level: "warning" | "watch" | "none";
}

function pct(p: number) {
  if (p < 0.01) return "<1%";
  if (p > 0.99) return ">99%";
  return `${Math.round(p * 100)}%`;
}

const LEVEL_LABEL = { warning: "▲ Warning", watch: "● Watch", none: "" } as const;
type SortKey = "name" | "p90" | "ev12";

export function CountryTable({ rows, regions }: { rows: CountryRow[]; regions: string[] }) {
  const [q, setQ] = useState("");
  const [region, setRegion] = useState("");
  const [sort, setSort] = useState<SortKey>("p90");

  const shown = useMemo(() => {
    const needle = q.trim().toLowerCase();
    return rows
      .filter(
        (r) =>
          (!region || r.region === region) &&
          (!needle || r.name.toLowerCase().includes(needle) || r.iso3.toLowerCase() === needle),
      )
      .sort((a, b) =>
        sort === "name" ? a.name.localeCompare(b.name) : b[sort] - a[sort] || a.name.localeCompare(b.name),
      );
  }, [rows, q, region, sort]);

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap items-end gap-3 text-[14px]">
        <label className="flex flex-col gap-1">
          <span className="text-mut text-[12px]">Search</span>
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Country name or ISO code"
            className="border-line2 bg-panel2 rounded-md border px-3 py-1.5"
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-mut text-[12px]">Region</span>
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="border-line2 bg-panel2 rounded-md border px-3 py-1.5"
          >
            <option value="">All regions</option>
            {regions.map((r) => (
              <option key={r}>{r}</option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-mut text-[12px]">Sort by</span>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as SortKey)}
            className="border-line2 bg-panel2 rounded-md border px-3 py-1.5"
          >
            <option value="p90">90-day probability</option>
            <option value="ev12">Events, last 12 months</option>
            <option value="name">Name</option>
          </select>
        </label>
        <span className="text-mut ml-auto" aria-live="polite">
          {shown.length} of {rows.length} countries
        </span>
      </div>
      <div
        className="overflow-x-auto"
        tabIndex={0}
        role="region"
        aria-label="Table (scrolls sideways on small screens)"
      >
        <table className="w-full min-w-[640px] text-[14px]">
          <caption className="sr-only">Armed-conflict forecasts by country</caption>
          <thead className="text-mut text-left text-[12px]">
            <tr>
              <th className="py-1.5 font-normal">Country</th>
              <th className="py-1.5 font-normal">Region</th>
              <th className="py-1.5 text-right font-normal">30 days</th>
              <th className="py-1.5 text-right font-normal">90 days</th>
              <th className="py-1.5 text-right font-normal">180 days</th>
              <th className="py-1.5 text-right font-normal">Events, 12 months</th>
              <th className="py-1.5 pl-3 font-normal">Level</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.iso3} className="border-line border-t">
                <td className="py-1.5">
                  <Link href={`/countries/${r.iso3}`}>{r.name}</Link>
                </td>
                <td className="text-mut py-1.5">{r.region}</td>
                <td className="py-1.5 text-right font-mono tabular-nums">{pct(r.p30)}</td>
                <td className="py-1.5 text-right font-mono tabular-nums">{pct(r.p90)}</td>
                <td className="py-1.5 text-right font-mono tabular-nums">{pct(r.p180)}</td>
                <td className="py-1.5 text-right tabular-nums">{r.ev12}</td>
                <td
                  className={`py-1.5 pl-3 text-[12px] font-semibold ${r.level === "warning" ? "text-bad" : "text-warn"}`}
                >
                  {LEVEL_LABEL[r.level]}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
