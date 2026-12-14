import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { DB_TABLES } from "@/lib/db-tables";

const MIGRATIONS = join(__dirname, "..", "..", "..", "supabase", "migrations");
const files = readdirSync(MIGRATIONS)
  .filter((f) => f.endsWith(".sql"))
  .sort();
// Private research tables (owner-only). The public early-warning tables (ew_*) have their own
// migration and their own rules, tested below and in supabase/tests/20_early_warning_test.sql.
const EW_FILE = "20261214000000_early_warning.sql";
const sql = files
  .filter((f) => f !== EW_FILE)
  .map((f) => readFileSync(join(MIGRATIONS, f), "utf8"))
  .join("\n");
const ewSql = readFileSync(join(MIGRATIONS, EW_FILE), "utf8");

describe("public early-warning tables", () => {
  const ewTables = [...ewSql.matchAll(/create table public\.([a-z_]+)/g)].map((m) => m[1]);

  it("all start with ew_ and are listed in the row-level-security loop", () => {
    expect(ewTables.length).toBe(14);
    for (const t of ewTables) {
      expect(t.startsWith("ew_"), t).toBe(true);
      expect(ewSql, t).toContain(`'${t}'`);
    }
  });

  it("grants visitors read access only", () => {
    expect(ewSql).not.toMatch(/grant [^;]*(insert|update|delete|all)[^;]* to (anon|authenticated)/i);
    expect(ewSql).not.toMatch(/for (insert|update|delete|all) to/i);
    expect(ewSql).not.toMatch(/to public\b/i);
  });
});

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
