/** Pages that anyone may open without signing in. Everything else requires a signed-in user. */
export const PUBLIC_PATHS = ["/login", "/auth/callback", "/auth/signout"];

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
