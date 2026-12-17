/**
 * Pages that anyone may open without signing in. Everything else (the private research workspace)
 * requires a signed-in user. The public website (app/(public)) is read-only and prerendered;
 * /lab is the public Research OS; /api/v1 is the public read-only early-warning API.
 */
export const PUBLIC_PATHS = [
  "/login",
  "/auth/callback",
  "/auth/signout",
  "/lab",
  "/api/v1",
  // Public website
  "/early-warning",
  "/countries",
  "/publications",
  "/alerts",
  "/performance",
  "/methodology",
  "/standards",
  "/about",
  "/coverage",
  "/sources",
  "/transparency",
  "/contact",
  "/feed.xml",
  "/robots.txt",
  "/sitemap.xml",
  "/.well-known/security.txt",
];

/** The private workspace's home page (the public overview now lives at "/"). */
export const WORKSPACE_HOME = "/dashboard";

export function isPublicPath(pathname: string): boolean {
  if (pathname === "/") return true;
  return PUBLIC_PATHS.some((p) => pathname === p || pathname.startsWith(p + "/"));
}

/**
 * Only allow redirects to pages of this app, never to another website ("open redirect" protection).
 * Accepts "/research" or "/research?x=1"; rejects "https://evil.example", "//evil.example" and "/\evil".
 */
export function safeNextPath(next: string | null | undefined): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\"))
    return WORKSPACE_HOME;
  if (isPublicPath(next.split("?")[0])) return WORKSPACE_HOME;
  return next;
}
