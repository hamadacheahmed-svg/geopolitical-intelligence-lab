import { describe, expect, it } from "vitest";
import { isPublicPath, safeNextPath } from "@/lib/auth-paths";

describe("isPublicPath", () => {
  it("allows only the sign-in pages without signing in", () => {
    expect(isPublicPath("/login")).toBe(true);
    expect(isPublicPath("/auth/callback")).toBe(true);
    expect(isPublicPath("/auth/signout")).toBe(true);
    for (const p of ["/", "/dashboard", "/account", "/research", "/loginx", "/auth", "/auth/other"]) {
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
      expect(safeNextPath(bad), String(bad)).toBe("/");
    }
  });

  it("does not loop back to the sign-in pages", () => {
    expect(safeNextPath("/login")).toBe("/");
    expect(safeNextPath("/auth/callback?code=x")).toBe("/");
  });
});
