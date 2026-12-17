import type { Metadata } from "next";
import { SiteFooter, SiteHeader } from "@/components/gil/SiteChrome";

export const metadata: Metadata = {
  title: { default: "Geopolitical Intelligence Lab", template: "%s · Geopolitical Intelligence Lab" },
  description:
    "Free, open early warning and analysis of armed conflict and political instability, with transparent methods, sources and a public track record.",
  alternates: { types: { "application/rss+xml": "/feed.xml" } },
};

/** Layout for the public website: top navigation, content, footer. No sign-in. */
export default function PublicLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="gil-public flex min-h-full flex-col">
      <a
        href="#main"
        className="bg-ink text-bg sr-only z-50 px-3 py-2 focus:not-sr-only focus:absolute focus:top-2 focus:left-2"
      >
        Skip to content
      </a>
      <SiteHeader />
      <main
        id="main"
        className="mx-auto flex w-full max-w-[1320px] flex-1 flex-col gap-10 px-[max(16px,3vw)] pt-7"
      >
        {children}
      </main>
      <SiteFooter />
    </div>
  );
}
