import type { Metadata } from "next";
import { IBM_Plex_Mono, IBM_Plex_Sans } from "next/font/google";
import { Sidebar } from "@/components/Sidebar";
import "./globals.css";

const plexSans = IBM_Plex_Sans({
  variable: "--font-plex-sans",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

const plexMono = IBM_Plex_Mono({
  variable: "--font-plex-mono",
  subsets: ["latin"],
  weight: ["400"],
});

export const metadata: Metadata = {
  title: "Geopolitical Intelligence Lab",
  description:
    "Research OS for international relations, conflict analysis and forecasting (version 2, in development).",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en-GB" className={`${plexSans.variable} ${plexMono.variable} antialiased`}>
      <body className="font-sans text-base leading-normal">
        <div className="grid min-h-full grid-cols-1 min-[901px]:grid-cols-[248px_minmax(0,1fr)]">
          <Sidebar />
          <main id="main" className="w-full max-w-[1400px] p-[clamp(16px,3vw,32px)] pb-20">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
