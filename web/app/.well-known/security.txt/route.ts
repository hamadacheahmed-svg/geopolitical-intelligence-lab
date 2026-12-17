import { BUILT_AT, DATA } from "@/lib/gil/data";
import { SITE_URL } from "@/lib/gil/site";

/** RFC 9116 security.txt, published only once the editor has set a security (or general) address. */
export function GET() {
  const email = DATA.contact.security ?? DATA.contact.general;
  if (!email) return new Response("Not found\n", { status: 404, headers: { "content-type": "text/plain" } });
  const expires = new Date(BUILT_AT.getTime() + 365 * 24 * 3600 * 1000).toISOString();
  const body = `Contact: mailto:${email}\nExpires: ${expires}\nPreferred-Languages: en\nCanonical: ${SITE_URL}/.well-known/security.txt\nPolicy: ${SITE_URL}/contact\n`;
  return new Response(body, { headers: { "content-type": "text/plain; charset=utf-8" } });
}
