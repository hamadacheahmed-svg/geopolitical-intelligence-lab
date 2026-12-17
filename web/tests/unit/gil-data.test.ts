import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DOMAINS } from "@/lib/gil/coverage";
import {
  CHANGE_MIN_EVENTS,
  CHANGE_MIN_RATIO,
  DATA,
  changeSignals,
  explain,
  getCountry,
  interval,
  levelFor,
  pct,
} from "@/lib/gil/data";

const snapshot = (f: string) =>
  JSON.parse(readFileSync(join(__dirname, "..", "..", "..", "data", "early-warning", f), "utf8"));

describe("public data is built only from the committed snapshot", () => {
  it("carries every country and forecast from forecasts.json unchanged", () => {
    const src = snapshot("forecasts.json");
    expect(DATA.countries).toHaveLength(src.countries.length);
    for (const c of src.countries) {
      const built = getCountry(c.iso3)!;
      for (const h of ["30", "90", "180"]) {
        expect(built.forecasts[h].p, `${c.iso3} ${h}`).toBe(c.forecasts[h].p);
        expect(built.forecasts[h].p10).toBe(c.forecasts[h].p10);
        expect(built.forecasts[h].p90).toBe(c.forecasts[h].p90);
      }
    }
  });

  it("keeps every current alert, with a country it refers to", () => {
    const src = snapshot("alerts.json");
    const ids = new Set(DATA.alerts.map((a) => a.alert_id));
    for (const a of src) expect(ids.has(a.alert_id), a.alert_id).toBe(true);
    for (const a of DATA.alerts) expect(getCountry(a.iso3), a.iso3).toBeDefined();
  });

  it("states the data cutoff and model version from the pipeline", () => {
    const meta = snapshot("meta.json");
    expect(DATA.meta.dataCutoff).toBe(meta.data_cutoff);
    expect(DATA.meta.modelVersion).toBe(meta.model_version);
    expect(DATA.meta.thresholds).toEqual(meta.alert_thresholds);
  });

  it("computes threshold statistics that add up to the backtest size", () => {
    for (const s of Object.values(DATA.thresholdStats)) {
      const c = s.all.xgb;
      expect(c.tp + c.fp + c.fn + c.tn).toBe(DATA.backtestRows);
      const o = s.onset.xgb;
      expect(o.tp + o.fn).toBe(DATA.onsetPositives);
    }
  });
});

describe("formatting and alert levels", () => {
  it("shows probabilities as whole percentages with open-ended extremes", () => {
    expect(pct(0)).toBe("<1%");
    expect(pct(0.004)).toBe("<1%");
    expect(pct(0.345)).toBe("35%");
    expect(pct(0.9995)).toBe(">99%");
    expect(pct(null)).toBe("n/a");
    expect(interval(0.1, 0.2)).toBe("10% to 20%");
  });

  it("uses the pipeline's thresholds", () => {
    const { watch, warning } = DATA.meta.thresholds;
    expect(levelFor(warning)).toBe("warning");
    expect(levelFor(watch)).toBe("watch");
    expect(levelFor(watch - 0.001)).toBe("none");
    expect(levelFor(undefined)).toBe("none");
  });

  it("explains forecasts only from the model's own inputs", () => {
    const afg = getCountry("AFG")!;
    const reasons = explain(afg).join(" ");
    expect(reasons).toContain(String(afg.indicators.sb_events_12_raw));
  });
});

describe("change signals", () => {
  it("lists only countries meeting the documented rule", () => {
    for (const s of changeSignals()) {
      expect(s.last).toBeGreaterThanOrEqual(CHANGE_MIN_EVENTS);
      expect(s.last / s.baseline).toBeGreaterThanOrEqual(CHANGE_MIN_RATIO);
    }
  });
});

describe("publications", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it("have the required fields", () => {
    for (const p of DATA.publications) {
      expect(p.title && p.type && p.date && p.summary, p.slug).toBeTruthy();
      expect(p.date).toMatch(/^\d{4}-\d{2}-\d{2}$/);
      for (const c of p.countries) expect(getCountry(c), `${p.slug}: ${c}`).toBeDefined();
    }
  });

  it("hides drafts on the production site", async () => {
    vi.stubEnv("VERCEL_ENV", "production");
    vi.resetModules();
    const mod = await import("@/lib/gil/data");
    expect(mod.SHOW_DRAFTS).toBe(false);
    expect(mod.visiblePublications().some((p) => p.status === "draft")).toBe(false);
  });
});

describe("coverage", () => {
  it("does not claim a live model for domains that have none", () => {
    for (const d of DOMAINS) if (d.status !== "live") expect(d.model, d.id).toBeNull();
  });
});

describe("institution", () => {
  it("publishes no funding, affiliation or contact detail the editor has not entered", () => {
    const dir = join(__dirname, "..", "..", "content", "institution");
    const reg = JSON.parse(readFileSync(join(dir, "register.json"), "utf8"));
    const contact = JSON.parse(readFileSync(join(dir, "contact.json"), "utf8"));
    expect(DATA.register.entries).toEqual(reg.entries);
    for (const [k, v] of Object.entries(DATA.contact)) expect(v, k).toBe(contact[k]);
  });
});
