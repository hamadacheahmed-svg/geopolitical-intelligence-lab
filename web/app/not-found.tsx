import Link from "next/link";

export default function NotFound() {
  return (
    <section className="flex flex-col gap-4">
      <h1 className="text-[clamp(26px,3vw,34px)] leading-tight font-semibold">Page not found</h1>
      <p className="text-mut">There is no page at this address.</p>
      <p>
        <Link href="/">Go to the Geopolitical Intelligence Lab home page</Link>
      </p>
    </section>
  );
}
