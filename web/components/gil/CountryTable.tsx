"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { LevelBadge } from "@/components/gil/marks";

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
          <span className="text-mut text-[13px] font-medium">Search</span>
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Country name or ISO code"
            className="border-line2 bg-bg text-ink min-h-11 border px-3 text-[16px]"
          />
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-mut text-[13px] font-medium">Region</span>
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="border-line2 bg-bg text-ink min-h-11 border px-3 text-[16px]"
          >
            <option value="">All regions</option>
            {regions.map((r) => (
              <option key={r}>{r}</option>
            ))}
          </select>
        </label>
        <label className="flex flex-col gap-1">
          <span className="text-mut text-[13px] font-medium">Sort by</span>
          <select
            value={sort}
            onChange={(e) => setSort(e.target.value as SortKey)}
            className="border-line2 bg-bg text-ink min-h-11 border px-3 text-[16px]"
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
          <thead className="text-dim text-left text-[12.5px]">
            <tr className="border-ink border-b">
              <th className="py-2.5 font-medium">Country</th>
              <th className="py-2.5 font-medium">Region</th>
              <th className="py-2.5 text-right font-medium">30 days</th>
              <th className="py-2.5 text-right font-medium">90 days</th>
              <th className="py-2.5 text-right font-medium">180 days</th>
              <th className="py-2.5 text-right font-medium">Events, 12 months</th>
              <th className="py-2.5 pl-3 font-medium">Level</th>
            </tr>
          </thead>
          <tbody>
            {shown.map((r) => (
              <tr key={r.iso3} className="border-line border-b">
                <td className="py-2">
                  <Link
                    href={`/countries/${r.iso3}`}
                    className="text-ink font-semibold no-underline hover:underline"
                  >
                    {r.name}
                  </Link>
                </td>
                <td className="text-mut py-2">{r.region}</td>
                <td className="py-2 text-right font-mono tabular-nums">{pct(r.p30)}</td>
                <td className="font-display py-2 text-right font-bold tabular-nums">{pct(r.p90)}</td>
                <td className="py-2 text-right font-mono tabular-nums">{pct(r.p180)}</td>
                <td className="py-2 text-right tabular-nums">{r.ev12}</td>
                <td className="py-2 pl-3">{r.level !== "none" && <LevelBadge level={r.level} />}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
