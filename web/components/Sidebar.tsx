"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { MODULES } from "@/lib/modules";

function Icon({ path }: { path: string }) {
  return (
    <svg
      viewBox="0 0 24 24"
      aria-hidden="true"
      className="h-[18px] w-[18px] flex-none fill-none stroke-current [stroke-width:1.8]"
      dangerouslySetInnerHTML={{ __html: path }}
    />
  );
}

export function Sidebar() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <>
      {/* Top bar, shown on narrow screens only */}
      <div className="border-line bg-side sticky top-0 z-30 flex items-center gap-2.5 border-b px-3 py-1.5 min-[901px]:hidden">
        <button
          type="button"
          aria-label="Open menu"
          aria-expanded={open}
          aria-controls="sidebar"
          onClick={() => setOpen(true)}
          className="text-ink hover:bg-panel flex h-11 w-11 items-center justify-center rounded-lg"
        >
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
            className="h-5 w-5 fill-none stroke-current [stroke-width:2]"
          >
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <b className="text-[15px]">Geopolitical Intelligence Lab</b>
      </div>

      {open && (
        <div
          aria-hidden="true"
          onClick={() => setOpen(false)}
          className="fixed inset-0 z-30 bg-black/55 min-[901px]:hidden"
        />
      )}

      <aside
        id="sidebar"
        data-open={open}
        className="border-line bg-side fixed inset-y-0 left-0 z-40 flex w-[min(280px,86vw)] -translate-x-[102%] flex-col gap-1 overflow-y-auto border-r px-3 py-[18px] transition-transform duration-200 data-[open=true]:translate-x-0 min-[901px]:sticky min-[901px]:top-0 min-[901px]:h-screen min-[901px]:w-auto min-[901px]:translate-x-0"
      >
        <div className="px-2.5 pt-1 pb-[18px]">
          <b className="block text-[15px] tracking-[.01em]">Geopolitical Intelligence Lab</b>
          <span className="text-mut text-[13px]">Research OS · version 2 (in development)</span>
        </div>

        <nav aria-label="Modules" className="flex flex-col gap-1">
          {MODULES.map((m) => {
            const href = `/${m.slug}`;
            const current = pathname === href || (pathname === "/" && m.slug === "dashboard");
            return (
              <div key={m.slug}>
                {m.separatorBefore && <div className="bg-line mx-2 my-2.5 h-px" />}
                <Link
                  href={href}
                  aria-current={current ? "page" : undefined}
                  onClick={() => setOpen(false)}
                  className="text-mut hover:bg-panel hover:text-ink aria-[current=page]:bg-panel2 aria-[current=page]:text-ink flex min-h-11 items-center gap-2.5 rounded-lg px-3 py-2 font-medium no-underline aria-[current=page]:shadow-[inset_3px_0_0_var(--color-acc)]"
                >
                  <Icon path={m.icon} />
                  <span>{m.label}</span>
                </Link>
              </div>
            );
          })}
        </nav>

        <div className="border-line text-mut mt-auto border-t px-3 pt-2.5 text-[13px]">
          <i className="bg-dim mr-1.5 inline-block h-2 w-2 rounded-full" />
          Not connected to a database yet
        </div>
      </aside>
    </>
  );
}
