import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { DB_TABLES } from "@/lib/db-tables";

const MIGRATIONS = join(__dirname, "..", "..", "..", "supabase", "migrations");
const sql = readdirSync(MIGRATIONS)
  .filter((f) => f.endsWith(".sql"))
  .sort()
  .map((f) => readFileSync(join(MIGRATIONS, f), "utf8"))
  .join("\n");

describe("database tables", () => {
  const created = [...sql.matchAll(/create table public\.([a-z_]+)/g)].map((m) => m[1]);

  it("lists exactly the tables the migrations create", () => {
    expect([...DB_TABLES.map((t) => t.table)].sort()).toEqual([...created].sort());
  });

  it("switches on row-level security for every table", () => {
    for (const t of created) expect(sql, t).toContain(`alter table public.${t} enable row level security;`);
  });

  it("gives every table an owner column", () => {
    for (const t of created) {
      const body = sql.slice(sql.indexOf(`create table public.${t} (`));
      expect(body.slice(0, body.indexOf(");")), t).toContain("owner_id uuid not null default auth.uid()");
    }
  });

  it("never grants anything to visitors who are not signed in", () => {
    expect(sql).not.toMatch(/grant [^;]* to anon/i);
    expect(sql).not.toMatch(/to public\b/i);
  });
});
