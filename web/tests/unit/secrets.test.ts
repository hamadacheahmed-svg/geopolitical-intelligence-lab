import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

const WEB = join(__dirname, "..", "..");
const SOURCE_DIRS = ["app", "components", "lib"];
const SOURCE_FILES = ["proxy.ts", "next.config.ts"];

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    return statSync(p).isDirectory() ? files(p) : /\.(tsx?|jsx?|css)$/.test(name) ? [p] : [];
  });
}

const sources = [
  ...SOURCE_DIRS.flatMap((d) => files(join(WEB, d))),
  ...SOURCE_FILES.map((f) => join(WEB, f)),
].map((p) => ({
  path: relative(WEB, p),
  text: readFileSync(p, "utf8"),
}));

// Server-only secrets. Code that reads them must live in server-only modules (added in later phases)
// and must never be prefixed NEXT_PUBLIC_, which would send them to the browser.
const SERVER_ONLY = [
  "SUPABASE_SERVICE_ROLE_KEY",
  "SUPABASE_SECRET_KEY",
  "ANTHROPIC_API_KEY",
  "OPENAI_API_KEY",
  "ACLED_API_KEY",
  "ACLED_PASSWORD",
];
const PUBLIC_ALLOWED = [
  "NEXT_PUBLIC_SUPABASE_URL",
  "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY",
  // The public address of the website (not a secret).
  "NEXT_PUBLIC_SITE_URL",
];

describe("no secrets in browser code", () => {
  it("finds source files to scan", () => {
    expect(sources.length).toBeGreaterThan(5);
  });

  it("does not reference server-only keys in app, components or lib", () => {
    for (const { path, text } of sources) {
      for (const name of SERVER_ONLY) expect(text.includes(name), `${name} in ${path}`).toBe(false);
    }
  });

  it("exposes only the allowed public variables", () => {
    for (const { path, text } of sources) {
      for (const [name] of text.matchAll(/NEXT_PUBLIC_[A-Z0-9_]+/g)) {
        expect(PUBLIC_ALLOWED, `${name} in ${path}`).toContain(name);
      }
    }
  });

  it("contains nothing that looks like a real key", () => {
    const patterns = [
      /sk-[A-Za-z0-9_-]{20,}/,
      /sk-ant-[A-Za-z0-9_-]{10,}/,
      /eyJ[A-Za-z0-9_-]{30,}\.[A-Za-z0-9_-]{30,}/,
    ];
    for (const { path, text } of sources) {
      for (const re of patterns) expect(re.test(text), `${re} in ${path}`).toBe(false);
    }
  });

  it("never uses Supabase's secret or service-role key in the app", () => {
    for (const { path, text } of sources) {
      expect(/sb_secret_|service_role/i.test(text), `secret key reference in ${path}`).toBe(false);
    }
  });

  it("keeps .env files out of Git", () => {
    const ignore = readFileSync(join(WEB, ".gitignore"), "utf8");
    expect(ignore).toMatch(/^\.env\*$/m);
  });
});

// The Research OS at the repository root is served publicly at /lab, so it must hold no secrets either.
describe("no secrets in the public Research OS", () => {
  const REPO = join(WEB, "..");
  const publicFiles = [
    join(REPO, "index.html"),
    ...files(join(REPO, "js")),
    ...readdirSync(join(REPO, "data", "early-warning"), { withFileTypes: true })
      .filter((d) => d.isFile() && d.name.endsWith(".json"))
      .map((d) => join(REPO, "data", "early-warning", d.name)),
  ];

  it("finds the Research OS files", () => {
    expect(publicFiles.length).toBeGreaterThan(5);
  });

  it("contains no keys, tokens or server-only variable names", () => {
    for (const p of publicFiles) {
      const text = readFileSync(p, "utf8");
      for (const bad of [...SERVER_ONLY, "sb_secret_", "service_role", "Bearer ey"]) {
        expect(text.includes(bad), `${bad} in ${relative(REPO, p)}`).toBe(false);
      }
    }
  });
});
