import Link from "next/link";
import { DATA, formatDate } from "@/lib/gil/data";

export const NAV = [
  { href: "/", label: "Overview" },
  { href: "/early-warning", label: "Early warning" },
  { href: "/countries", label: "Countries" },
  { href: "/publications", label: "Publications" },
  { href: "/alerts", label: "Alert archive" },
  { href: "/performance", label: "Track record" },
  { href: "/methodology", label: "Methodology" },
  { href: "/about", label: "About" },
] as const;

export function SiteHeader() {
  return (
    <header className="border-line bg-side sticky top-0 z-30 border-b">
      <div className="mx-auto flex max-w-[1280px] flex-wrap items-center gap-x-6 gap-y-2 px-[clamp(14px,3vw,28px)] py-2.5">
        <Link href="/" className="text-ink flex items-center gap-2 no-underline">
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
            className="stroke-acc h-6 w-6 fill-none [stroke-width:1.8]"
          >
            <circle cx="12" cy="12" r="9" />
            <path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" />
          </svg>
          <span className="text-[15px] leading-tight font-semibold">
            Geopolitical Intelligence Lab
            <span className="text-dim block text-[11px] font-normal">
              Early warning · Analysis · Forecasting
            </span>
          </span>
        </Link>
        <nav aria-label="Main" className="ml-auto">
          {/* Narrow screens: a native disclosure menu that works without JavaScript. */}
          <details className="group relative min-[1000px]:hidden">
            <summary className="border-line2 cursor-pointer list-none rounded-md border px-3 py-1.5 text-[14px]">
              Menu
            </summary>
            <ul className="border-line bg-panel absolute right-0 z-40 mt-2 flex w-56 flex-col rounded-lg border p-2">
              {NAV.map((n) => (
                <li key={n.href}>
                  <Link
                    className="text-ink hover:bg-panel2 block rounded px-3 py-2 no-underline"
                    href={n.href}
                  >
                    {n.label}
                  </Link>
                </li>
              ))}
            </ul>
          </details>
          <ul className="hidden items-center gap-1 min-[1000px]:flex">
            {NAV.map((n) => (
              <li key={n.href}>
                <Link
                  className="text-mut hover:text-ink hover:bg-panel rounded px-2.5 py-1.5 text-[14px] no-underline"
                  href={n.href}
                >
                  {n.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="border-line text-mut mt-16 border-t text-[13px]">
      <div className="mx-auto grid max-w-[1280px] gap-6 px-[clamp(14px,3vw,28px)] py-8 min-[800px]:grid-cols-3">
        <div className="flex flex-col gap-2">
          <b className="text-ink">Geopolitical Intelligence Lab (GIL)</b>
          <p className="m-0">
            Free, open early warning and analysis of political violence and instability. No subscription, no
            paywall, no account needed.
          </p>
          <p className="m-0">
            Latest data cutoff: {formatDate(DATA.meta.dataCutoff)}. Model {DATA.meta.modelVersion}{" "}
            (provisional).
          </p>
        </div>
        <ul className="flex flex-col gap-1.5">
          <li>
            <Link href="/standards">Editorial and evidence standards</Link>
          </li>
          <li>
            <Link href="/standards#corrections">Corrections policy</Link>
          </li>
          <li>
            <Link href="/methodology">Forecasting methodology</Link>
          </li>
          <li>
            <Link href="/coverage">Coverage and roadmap</Link>
          </li>
          <li>
            <Link href="/sources">Data sources and freshness</Link>
          </li>
          <li>
            <Link href="/transparency">Funding and interests register</Link>
          </li>
          <li>
            <Link href="/contact">Contact</Link>
          </li>
        </ul>
        <ul className="flex flex-col gap-1.5">
          <li>
            <a href="/feed.xml">Alerts and publications (RSS feed)</a>
          </li>
          <li>
            <a href="/api/v1/forecasts?horizon=90">Open data API (JSON)</a>
          </li>
          <li>
            <Link href="/lab">Research OS (analyst workspace)</Link>
          </li>
          <li className="text-dim">
            Conflict data: UCDP (CC BY 4.0). Indicators: World Bank (CC BY 4.0), V-Dem (CC BY-SA 4.0). Map:
            Natural Earth.
          </li>
        </ul>
      </div>
    </footer>
  );
}
