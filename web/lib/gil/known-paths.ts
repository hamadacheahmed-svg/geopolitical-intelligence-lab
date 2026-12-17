import { NextResponse, type NextRequest } from "next/server";
import known from "@/generated/known-paths.json";

const COUNTRIES = new Set(known.countries);
const PUBLICATIONS = new Set(known.publications);

/**
 * Public pages are prerendered and stream their content, so a page cannot change the HTTP status once it has
 * started. This check runs first: unknown country or publication addresses get a real 404, and lower-case
 * country codes are redirected to the canonical upper-case address. Returns null when the request should go on.
 */
export function checkPublicPath(request: NextRequest): NextResponse | null {
  const path = request.nextUrl.pathname;
  const decode = (s: string) => {
    try {
      return decodeURIComponent(s);
    } catch {
      return "";
    }
  };
  const country = /^\/countries\/([^/]+)\/?$/.exec(path);
  if (country) {
    const code = decode(country[1]);
    if (COUNTRIES.has(code)) return null;
    if (COUNTRIES.has(code.toUpperCase())) {
      const url = request.nextUrl.clone();
      url.pathname = `/countries/${code.toUpperCase()}`;
      return NextResponse.redirect(url, 308);
    }
    return notFound(request);
  }
  const pub = /^\/publications\/([^/]+)\/?$/.exec(path);
  if (pub && !PUBLICATIONS.has(decode(pub[1]))) return notFound(request);
  return null;
}

function notFound(request: NextRequest) {
  return NextResponse.rewrite(new URL("/_not-found", request.url), { status: 404 });
}
