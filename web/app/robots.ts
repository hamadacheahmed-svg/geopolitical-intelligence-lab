import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/gil/site";

/** Search engines may index the public website; the private workspace and sign-in pages are excluded. */
export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: [
        "/login",
        "/auth/",
        "/dashboard",
        "/account",
        "/assistant",
        "/centre",
        "/data",
        "/early",
        "/forecast",
        "/intel",
        "/library",
        "/map",
        "/progress",
        "/research",
        "/status",
        "/theory",
        "/writing",
      ],
    },
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
