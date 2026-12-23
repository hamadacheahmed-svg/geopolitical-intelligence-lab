import type { MetadataRoute } from "next";
import { DATA, visiblePublications } from "@/lib/gil/data";
import { SITE_URL } from "@/lib/gil/site";

export default function sitemap(): MetadataRoute.Sitemap {
  const updated = DATA.meta.generatedAt ?? undefined;
  const pages = [
    "",
    "/early-warning",
    "/countries",
    "/publications",
    "/alerts",
    "/performance",
    "/methodology",
    "/standards",
    "/about",
    "/coverage",
    "/risk-monitor",
    "/sources",
    "/transparency",
    "/contact",
  ].map((p) => ({ url: `${SITE_URL}${p}`, lastModified: updated }));
  const countries = DATA.countries.map((c) => ({
    url: `${SITE_URL}/countries/${c.iso3}`,
    lastModified: updated,
  }));
  const pubs = visiblePublications()
    .filter((p) => p.status === "published")
    .map((p) => ({ url: `${SITE_URL}/publications/${p.slug}`, lastModified: p.date }));
  return [...pages, ...countries, ...pubs];
}
