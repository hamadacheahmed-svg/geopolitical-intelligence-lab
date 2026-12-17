import { DATA, visiblePublications } from "@/lib/gil/data";
import { SITE_URL } from "@/lib/gil/site";

/**
 * GET /feed.xml: free RSS feed of GIL alerts (current round) and publications.
 * Anyone can subscribe in a feed reader or use an RSS-to-email service; GIL stores no subscriber data.
 */
const esc = (s: string) =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

function rfc822(iso: string | null): string {
  return new Date(iso ? (iso.length === 10 ? iso + "T00:00:00Z" : iso) : 0).toUTCString();
}

export function GET() {
  const issued = DATA.meta.generatedAt ?? DATA.meta.forecastDate;
  const alertItems = DATA.alerts
    .filter((a) => a.kind === "observed_onset" || a.level === "warning")
    .map((a) => {
      const kind =
        a.kind === "observed_onset" ? "Observed onset (preliminary data)" : "Model forecast warning";
      return `<item><title>${esc(`${kind}: ${a.name}`)}</title><link>${SITE_URL}/alerts#${encodeURIComponent(a.alert_id)}</link><guid isPermaLink="false">${esc(`gil-alert-${a.alert_id}`)}</guid><pubDate>${rfc822(issued)}</pubDate><category>${esc(kind)}</category><description>${esc(`${a.message} Data to ${a.data_cutoff}. Model ${DATA.meta.modelVersion} is provisional; see ${SITE_URL}/performance.`)}</description></item>`;
    });
  const pubItems = visiblePublications()
    .filter((p) => p.status === "published")
    .map(
      (p) =>
        `<item><title>${esc(`${p.type}: ${p.title}`)}</title><link>${SITE_URL}/publications/${p.slug}</link><guid>${SITE_URL}/publications/${p.slug}</guid><pubDate>${rfc822(p.date)}</pubDate><category>${esc(p.type)}</category><description>${esc(p.summary)}</description></item>`,
    );
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Geopolitical Intelligence Lab: alerts and publications</title><link>${SITE_URL}</link><description>Free early-warning alerts and original analysis from the Geopolitical Intelligence Lab.</description><language>en-gb</language><lastBuildDate>${rfc822(issued)}</lastBuildDate>${[...pubItems, ...alertItems].join("")}</channel></rss>`;
  return new Response(xml, {
    headers: {
      "Content-Type": "application/rss+xml; charset=utf-8",
      "Cache-Control": "public, s-maxage=3600, stale-while-revalidate=86400",
    },
  });
}
