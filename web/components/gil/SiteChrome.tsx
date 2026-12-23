import Link from "next/link";
import { NavLinks } from "@/components/gil/NavLinks";
import { DATA, formatDate } from "@/lib/gil/data";

export const NAV = [
  { href: "/", label: "Overview" },
  { href: "/early-warning", label: "Early warning" },
  { href: "/countries", label: "Countries" },
  { href: "/alerts", label: "Alerts" },
  { href: "/publications", label: "Publications" },
  { href: "/performance", label: "Track record" },
  { href: "/methodology", label: "Methodology" },
  { href: "/about", label: "About" },
] as const;

/** GIL wordmark: a solid monogram block and the full name. */
export function Wordmark({ sub = true }: { sub?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <span
        aria-hidden="true"
        className="bg-bandink text-band font-display px-1.5 py-1 text-[13px] leading-none font-extrabold tracking-[0.02em] [font-stretch:125%]"
      >
        GIL
      </span>
      <span className="font-display text-[15px] leading-tight font-bold min-[420px]:text-[16px]">
        Geopolitical Intelligence Lab
        {sub && (
          <span className="text-bandmut block font-sans text-[11.5px] font-normal [font-stretch:100%]">
            Conflict early warning and analysis
          </span>
        )}
      </span>
    </span>
  );
}

function SearchIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="h-3.5 w-3.5 fill-none stroke-current [stroke-width:2]"
    >
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-3.5-3.5" />
    </svg>
  );
}

export function SiteHeader() {
  return (
    <>
      {/* Status strip: what the site's figures are based on, on every page. */}
      <div className="bg-band text-bandmut text-[12.5px]">
        <div className="mx-auto flex max-w-[1320px] flex-wrap items-center gap-x-5 gap-y-1 px-[max(16px,3vw)] py-1.5">
          <span className="inline-flex items-center gap-1.5">
            <span aria-hidden="true" className="inline-block h-[7px] w-[7px] rounded-full bg-[#3ccf7c]" />
            Data to <b className="text-bandink font-medium">{formatDate(DATA.meta.dataCutoff)}</b>
          </span>
          <span>
            Model <b className="text-bandink font-medium">{DATA.meta.modelVersion}</b> · provisional
          </span>
          <span className="max-[640px]:hidden">Updated weekly</span>
          <span className="ml-auto flex gap-3">
            <a className="text-bandink no-underline hover:underline" href="/feed.xml">
              RSS
            </a>
            <a className="text-bandink no-underline hover:underline" href="/api/v1/forecasts?horizon=90">
              Open data API
            </a>
          </span>
        </div>
      </div>
      <header className="bg-band text-bandink sticky top-0 z-30 border-t border-white/10">
        <div className="mx-auto flex min-h-[60px] max-w-[1320px] items-center gap-5 px-[max(16px,3vw)]">
          <Link href="/" className="text-bandink no-underline">
            <Wordmark />
          </Link>
          <nav aria-label="Main" className="ml-auto flex items-center gap-3">
            {/* Narrow screens: a native disclosure menu that works without JavaScript. */}
            <details className="group relative min-[1180px]:hidden">
              <summary className="text-bandink cursor-pointer list-none border border-white/25 px-3 py-2 text-[14px] [&::-webkit-details-marker]:hidden">
                <span className="group-open:hidden">Menu</span>
                <span className="hidden group-open:inline">Close</span>
              </summary>
              <ul className="border-line bg-bg absolute right-0 z-40 mt-2 flex w-64 flex-col border p-2 shadow-[0_10px_30px_rgba(0,0,0,0.25)]">
                <NavLinks variant="menu" items={NAV} />
                <li className="border-line mt-1 border-t pt-1">
                  <Link className="text-ink hover:bg-panel block px-3 py-2.5 no-underline" href="/countries">
                    Find a country
                  </Link>
                </li>
              </ul>
            </details>
            <ul className="hidden items-stretch min-[1180px]:flex">
              <NavLinks variant="bar" items={NAV} />
            </ul>
            <Link
              href="/countries"
              className="text-bandmut hover:text-bandink hidden min-w-[180px] items-center gap-2 border border-white/25 px-3 py-1.5 text-[13.5px] no-underline min-[1180px]:flex"
            >
              <SearchIcon />
              Find a country
            </Link>
          </nav>
        </div>
      </header>
    </>
  );
}

const FOOTER = [
  {
    title: "Standards",
    links: [
      { href: "/standards", label: "Editorial and evidence standards" },
      { href: "/standards#corrections", label: "Corrections policy" },
      { href: "/transparency", label: "Funding and interests register" },
      { href: "/contact", label: "Contact" },
    ],
  },
  {
    title: "Methods and data",
    links: [
      { href: "/methodology", label: "Forecasting methodology" },
      { href: "/performance", label: "Track record" },
      { href: "/sources", label: "Data sources and freshness" },
      { href: "/coverage", label: "Coverage and roadmap" },
      { href: "/risk-monitor", label: "Risk monitor (in development)" },
    ],
  },
  {
    title: "Open access",
    links: [
      { href: "/feed.xml", label: "Alerts and publications (RSS)", plain: true },
      { href: "/api/v1/forecasts?horizon=90", label: "Open data API (JSON)", plain: true },
      { href: "/lab", label: "Research OS (analyst workspace)" },
    ],
  },
] as const;

export function SiteFooter() {
  return (
    <footer className="bg-band text-bandmut mt-16 text-[13.5px]">
      <div className="mx-auto grid max-w-[1320px] gap-8 px-[max(16px,3vw)] py-10 min-[600px]:grid-cols-2 min-[1000px]:grid-cols-[1.4fr_1fr_1fr_1fr]">
        <div className="text-bandink flex flex-col gap-3">
          <Wordmark sub={false} />
          <p className="text-bandmut m-0 max-w-[42ch]">
            Free, open early warning and analysis of political violence and instability. No subscription, no
            paywall, no account needed.
          </p>
          <p className="text-bandmut m-0">
            Latest data cutoff: {formatDate(DATA.meta.dataCutoff)}. Model {DATA.meta.modelVersion}{" "}
            (provisional).
          </p>
        </div>
        {FOOTER.map((col) => (
          <div key={col.title}>
            <h2 className="text-bandink mt-0 mb-3 text-[13.5px] font-semibold">{col.title}</h2>
            <ul className="flex flex-col gap-2">
              {col.links.map((l) => (
                <li key={l.href}>
                  {"plain" in l ? (
                    <a className="text-bandink no-underline hover:underline" href={l.href}>
                      {l.label}
                    </a>
                  ) : (
                    <Link className="text-bandink no-underline hover:underline" href={l.href}>
                      {l.label}
                    </Link>
                  )}
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-white/10">
        <p className="m-0 mx-auto max-w-[1320px] px-[max(16px,3vw)] py-4 text-[12.5px]">
          Conflict data: UCDP (CC BY 4.0). Indicators: World Bank (CC BY 4.0), V-Dem (CC BY-SA 4.0). Map:
          Natural Earth.
        </p>
      </div>
    </footer>
  );
}
