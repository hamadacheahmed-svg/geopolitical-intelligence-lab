/**
 * Public Supabase settings. Both values are designed to be public: the publishable key only allows what
 * the database's row-level security policies allow. Server-only secrets never go in NEXT_PUBLIC_ variables.
 */
export const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL ?? "";
export const SUPABASE_PUBLISHABLE_KEY = process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY ?? "";

/** False until both values are set (locally in web/.env.local, online in Vercel's settings). */
export const isSupabaseConfigured = Boolean(SUPABASE_URL && SUPABASE_PUBLISHABLE_KEY);
