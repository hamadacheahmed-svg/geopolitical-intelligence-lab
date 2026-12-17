/** Public address of the site, used in citations and the RSS feed. Set NEXT_PUBLIC_SITE_URL on a custom domain. */
export const SITE_URL = (
  process.env.NEXT_PUBLIC_SITE_URL || "https://geopolitical-intelligence-lab.vercel.app"
).replace(/\/$/, "");
