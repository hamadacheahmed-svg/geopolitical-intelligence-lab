"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

/** Main navigation links; marks the current section with aria-current so it is not shown by colour alone. */
export function NavLinks({
  items,
  variant,
}: {
  items: readonly { href: string; label: string }[];
  variant: "bar" | "menu";
}) {
  const path = usePathname() ?? "/";
  return items.map((n) => {
    const current = n.href === "/" ? path === "/" : path === n.href || path.startsWith(n.href + "/");
    return (
      <li key={n.href} className={variant === "bar" ? "flex" : undefined}>
        <Link
          href={n.href}
          aria-current={current ? "page" : undefined}
          className={
            variant === "bar"
              ? "text-bandmut hover:text-bandink aria-[current=page]:border-bandink aria-[current=page]:text-bandink flex items-center border-b-[3px] border-transparent px-2.5 pt-[3px] text-[14px] no-underline"
              : "text-ink hover:bg-panel aria-[current=page]:bg-panel block px-3 py-2.5 no-underline aria-[current=page]:font-semibold"
          }
        >
          {n.label}
        </Link>
      </li>
    );
  });
}
