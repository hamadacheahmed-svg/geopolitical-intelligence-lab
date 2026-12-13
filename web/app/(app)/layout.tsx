import { Sidebar } from "@/components/Sidebar";

/** Layout for every page of the lab: sidebar plus main content. Sign-in pages use their own layout. */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-full grid-cols-1 min-[901px]:grid-cols-[248px_minmax(0,1fr)]">
      <Sidebar />
      <main id="main" className="w-full max-w-[1400px] p-[clamp(16px,3vw,32px)] pb-20">
        {children}
      </main>
    </div>
  );
}
