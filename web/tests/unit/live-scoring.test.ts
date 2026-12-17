import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const WEB = join(__dirname, "..", "..");
const SNAPSHOT = join(WEB, "..", "data", "early-warning");

/** Builds the site data from a copy of the real snapshot plus a hand-made outcomes file. */
function buildWithOutcomes(csv: string) {
  const dir = mkdtempSync(join(tmpdir(), "gil-"));
  const snap = join(dir, "snap");
  cpSync(SNAPSHOT, snap, { recursive: true });
  writeFileSync(join(snap, "archive", "outcomes.csv"), csv);
  const out = join(dir, "out");
  execFileSync("node", [join(WEB, "scripts", "build-public-data.mjs")], {
    env: { ...process.env, GIL_SNAPSHOT_DIR: snap, GIL_OUT_DIR: out },
  });
  return JSON.parse(readFileSync(join(out, "gil-data.json"), "utf8"));
}

const HEAD =
  "forecast_id,iso3,data_cutoff,horizon_days,window_start,window_end,probability,outcome,persistence,resolved_at,model_version";

describe("live scoring on the website", () => {
  it("computes Brier scores, persistence reference and threshold counts from outcomes.csv", () => {
    const d = buildWithOutcomes(
      [
        HEAD,
        "a,AFG,2026-10-31,90,2026-11-01,2027-01-31,0.9,1,1,2027-01-31,v",
        "b,SRB,2026-10-31,90,2026-11-01,2027-01-31,0.2,1,0,2027-01-31,v",
        "c,ABW,2026-10-31,90,2026-11-01,2027-01-31,0.7,0,0,2027-01-31,v",
      ].join("\n"),
    );
    const l = d.live["90"];
    expect(l.n).toBe(3);
    expect(l.events).toBe(2);
    expect(l.brier).toBeCloseTo((0.01 + 0.64 + 0.49) / 3, 5);
    expect(l.brierPersistence).toBeCloseTo((0 + 1 + 0) / 3, 5);
    expect(l.atThreshold.warning).toEqual({ tp: 1, fp: 1, fn: 1 });
    // The Afghanistan alert for the same cutoff is marked with its outcome.
    const afg = d.alerts.find((a: { alert_id: string }) => a.alert_id === "level|AFG|2026-10-31");
    expect(afg.outcome).toEqual({ occurred: true, resolvedAt: "2027-01-31" });
    expect(d.outcomesCount).toBe(3);
  });

  it("shows no live record when nothing has been scored", () => {
    const d = buildWithOutcomes(HEAD + "\n");
    expect(d.live).toEqual({});
    expect(d.outcomesCount).toBe(0);
  });
});
