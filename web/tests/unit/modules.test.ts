import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { getModule, MODULES, STATUS_LABELS } from "@/lib/modules";

const WEB = join(__dirname, "..", "..");
const REPO = join(WEB, "..");

describe("module list", () => {
  it("has unique slugs", () => {
    const slugs = MODULES.map((m) => m.slug);
    expect(new Set(slugs).size).toBe(slugs.length);
  });

  it("gives every module a page", () => {
    for (const m of MODULES) {
      expect(existsSync(join(WEB, "app", "(app)", m.slug, "page.tsx")), `app/(app)/${m.slug}/page.tsx`).toBe(
        true,
      );
    }
  });

  it("uses only the four honesty labels", () => {
    for (const m of MODULES) expect(Object.keys(STATUS_LABELS)).toContain(m.status);
  });

  it("covers every module of version 1, in the same order", () => {
    // Read the navigation ids straight from version 1, so the two versions cannot drift apart.
    const v1 = readFileSync(join(REPO, "js", "app.js"), "utf8");
    const nav = v1.slice(v1.indexOf("const NAV"), v1.indexOf("];", v1.indexOf("const NAV")));
    const v1Slugs = [...nav.matchAll(/^\s*\['([a-z]+)'/gm)].map((m) => m[1]).filter((s) => s !== "sep");
    expect(v1Slugs.length).toBeGreaterThan(10);
    expect(MODULES.map((m) => m.slug)).toEqual(v1Slugs);
  });

  it("throws on an unknown module", () => {
    expect(() => getModule("nope")).toThrow();
  });
});
