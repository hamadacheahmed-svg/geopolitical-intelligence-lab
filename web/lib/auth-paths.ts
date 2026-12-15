/**
 * Pages that anyone may open without signing in. Everything else requires a signed-in user.
 * /lab is the public Research OS with the Early Warning Centre; /api/v1 is the public read-only
 * early-warning API. Neither can change any record.
 */
export const PUBLIC_PATHS = ["/login", "/auth/callback", "/auth/signout", "/lab", "/api/v1"];

export function isPublicPath(pathname: string): boolean {
  return PUBLIC_PATHS.some((p) => pathname === p || pathname.startsWith(p + "/"));
}

/**
 * Only allow redirects to pages of this app, never to another website ("open redirect" protection).
 * Accepts "/research" or "/research?x=1"; rejects "https://evil.example", "//evil.example" and "/\evil".
 */
export function safeNextPath(next: string | null | undefined): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\")) return "/";
  if (isPublicPath(next.split("?")[0])) return "/";
  return next;
}
