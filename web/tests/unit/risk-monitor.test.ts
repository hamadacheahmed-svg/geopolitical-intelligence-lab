import { describe, expect, it } from "vitest";
import { RISK } from "@/lib/gil/risk";

describe("risk monitor data", () => {
  it("is lab output and covers the five categories", () => {
    if (!RISK) return; // the page shows a "not available" notice without the file
    expect(RISK.categories.map((c) => c.id)).toEqual([
      "political-instability",
      "interstate-tensions",
      "political-violence",
      "economic-crises",
      "elections-democracy",
    ]);
  });

  it("carries no probability for a target that did not pass the validation protocol", () => {
    if (!RISK) return;
    const failed = new Set(
      Object.entries(RISK.validation)
        .filter(([, v]) => !v.passed)
        .map(([k]) => k),
    );
    for (const c of RISK.countries)
      for (const sec of Object.values(c))
        if (sec && typeof sec === "object")
          for (const m of Object.values(sec as Record<string, unknown>))
            if (m && typeof m === "object" && "target" in m && failed.has((m as { target: string }).target))
              expect((m as unknown as { probability: number | null }).probability).toBeNull();
  });
});
