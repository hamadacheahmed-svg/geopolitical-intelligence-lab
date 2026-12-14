import { SUPABASE_PUBLISHABLE_KEY, SUPABASE_URL, isSupabaseConfigured } from "@/lib/supabase/env";

/**
 * Read-only access to the public early-warning tables, for the /api/v1 routes.
 * Uses the publishable key, so row-level security applies: these tables can be read by anyone and
 * written by no one except the data pipeline (which uses its own secret key, never this code).
 */
export const HORIZONS = ["30", "90", "180"] as const;
export const ISO3 = /^[A-Z]{3}$/;

export class NotConfigured extends Error {}

export async function readTable(table: string, query: Record<string, string>): Promise<unknown[]> {
  if (!isSupabaseConfigured) throw new NotConfigured("The database is not configured for this deployment.");
  const url = new URL(`/rest/v1/${table}`, SUPABASE_URL);
  for (const [k, v] of Object.entries(query)) url.searchParams.set(k, v);
  const res = await fetch(url, {
    headers: { apikey: SUPABASE_PUBLISHABLE_KEY, Accept: "application/json" },
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Database request failed (HTTP ${res.status}).`);
  return (await res.json()) as unknown[];
}

export function errorResponse(e: unknown): Response {
  if (e instanceof NotConfigured) {
    return Response.json({ error: e.message }, { status: 503 });
  }
  return Response.json({ error: "The early-warning database could not be reached." }, { status: 502 });
}

export const CACHE_HEADERS = { "Cache-Control": "public, s-maxage=600, stale-while-revalidate=3600" };
