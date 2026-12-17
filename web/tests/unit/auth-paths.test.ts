import { describe, expect, it } from "vitest";
import { isPublicPath, safeNextPath } from "@/lib/auth-paths";

describe("isPublicPath", () => {
  it("allows only the sign-in pages, the public website, the public Research OS and the read-only API", () => {
    expect(isPublicPath("/lab")).toBe(true);
    expect(isPublicPath("/lab/index.html")).toBe(true);
    expect(isPublicPath("/api/v1/forecasts")).toBe(true);
    expect(isPublicPath("/labx")).toBe(false);
    expect(isPublicPath("/api/private")).toBe(false);
    expect(isPublicPath("/login")).toBe(true);
    expect(isPublicPath("/auth/callback")).toBe(true);
    expect(isPublicPath("/auth/signout")).toBe(true);
    for (const p of [
      "/",
      "/early-warning",
      "/countries/SDN",
      "/publications/x",
      "/alerts",
      "/performance",
      "/feed.xml",
    ]) {
      expect(isPublicPath(p), p).toBe(true);
    }
    for (const p of [
      "/dashboard",
      "/account",
      "/research",
      "/library",
      "/early",
      "/loginx",
      "/auth",
      "/auth/other",
      "/countriesx",
    ]) {
      expect(isPublicPath(p), p).toBe(false);
    }
  });
});

describe("safeNextPath", () => {
  it("keeps pages of this app", () => {
    expect(safeNextPath("/research")).toBe("/research");
    expect(safeNextPath("/library?q=war")).toBe("/library?q=war");
  });

  it("rejects other websites and odd values (open-redirect protection)", () => {
    for (const bad of [
      null,
      undefined,
      "",
      "https://evil.example",
      "//evil.example",
      "/\\evil.example",
      "evil",
    ]) {
      expect(safeNextPath(bad), String(bad)).toBe("/dashboard");
    }
  });

  it("does not loop back to the sign-in pages", () => {
    expect(safeNextPath("/login")).toBe("/dashboard");
    expect(safeNextPath("/auth/callback?code=x")).toBe("/dashboard");
    expect(safeNextPath("/")).toBe("/dashboard");
  });
});
