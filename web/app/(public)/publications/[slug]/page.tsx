import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { EvidenceTag, PageTitle } from "@/components/gil/ui";
import { DATA, formatDate, getCountry, getPublication, visiblePublications } from "@/lib/gil/data";
import { SITE_URL } from "@/lib/gil/site";

export function generateStaticParams() {
  // Every publication file gets a page; drafts render only where SHOW_DRAFTS is on (see getPublication).
  const slugs = DATA.publications.map((p) => ({ slug: p.slug }));
  return slugs.length ? slugs : [{ slug: "none" }];
}

export async function generateMetadata({ params }: PageProps<"/publications/[slug]">): Promise<Metadata> {
  const { slug } = await params;
  const p = getPublication(slug);
  return p ? { title: p.title, description: p.summary } : { title: "Publication not found" };
}

export default async function PublicationPage({ params }: PageProps<"/publications/[slug]">) {
  const { slug } = await params;
  const p = getPublication(slug);
  if (!p) notFound();
  const year = p.date.slice(0, 4);
  const others = visiblePublications()
    .filter((x) => x.slug !== p.slug)
    .slice(0, 3);

  return (
    <article className="mx-auto flex w-full max-w-[78ch] flex-col gap-6">
      <nav aria-label="Breadcrumb" className="text-dim text-[13.5px]">
        <Link href="/publications">Publications</Link> / {p.type}
      </nav>
      {p.status === "draft" && (
        <p
          role="note"
          className="border-watchfill bg-watchbg text-ink m-0 border-l-[3px] px-4 py-2.5 text-[14px]"
        >
          <b>Draft for review.</b> Not approved for publication. This page is visible only on preview builds.
        </p>
      )}
      {p.status === "withdrawn" && (
        <p role="note" className="border-bad bg-badbg text-ink m-0 border-l-[3px] px-4 py-2.5 text-[14px]">
          <b>Withdrawn.</b> Kept for the record; see the corrections note below.
        </p>
      )}
      <PageTitle title={p.title} lead={p.summary}>
        <dl className="text-mut border-ink grid grid-cols-[auto_1fr] gap-x-5 gap-y-1.5 border-y py-4 text-[13.5px]">
          <dt>Type</dt>
          <dd className="m-0 flex items-center gap-2">
            {p.type} <EvidenceTag kind="judgement" />
          </dd>
          <dt>Published</dt>
          <dd className="m-0">{formatDate(p.date)}</dd>
          {p.reference && (
            <>
              <dt>Reference</dt>
              <dd className="m-0">{p.reference}</dd>
            </>
          )}
          <dt>Author</dt>
          <dd className="m-0">{p.authors}</dd>
          {p.dataCutoff && (
            <>
              <dt>Data to</dt>
              <dd className="m-0">{formatDate(p.dataCutoff)}</dd>
            </>
          )}
          {p.confidence && (
            <>
              <dt>Confidence</dt>
              <dd className="m-0">{p.confidence}</dd>
            </>
          )}
          {p.countries.length > 0 && (
            <>
              <dt>Countries</dt>
              <dd className="m-0">
                {p.countries.map((c, i) => (
                  <span key={c}>
                    {i > 0 && ", "}
                    <Link href={`/countries/${c}`}>{getCountry(c)?.name ?? c}</Link>
                  </span>
                ))}
              </dd>
            </>
          )}
        </dl>
      </PageTitle>
      <div className="gil-prose" dangerouslySetInnerHTML={{ __html: p.html }} />
      <section id="corrections" className="border-ink border-t-[3px] pt-3 text-[14px]">
        <h2 className="font-display mt-0 mb-1.5 text-[17px] font-bold">Corrections and updates</h2>
        <p className="text-mut m-0">{p.corrections ?? "None."}</p>
      </section>
      <section className="border-line border-t pt-4 text-[14px]">
        <h2 className="font-display mt-0 mb-1.5 text-[17px] font-bold">How to cite</h2>
        <p className="text-mut m-0">
          Geopolitical Intelligence Lab ({year}) <i>{p.title}</i>.{p.reference ? ` ${p.reference}.` : ""}{" "}
          Available at: {SITE_URL}/publications/{p.slug} (Accessed: [date]).
        </p>
      </section>
      {others.length > 0 && (
        <section className="border-line border-t pt-4 text-[14px]">
          <h2 className="font-display mt-0 mb-1.5 text-[17px] font-bold">More from GIL</h2>
          <ul className="m-0 flex flex-col gap-1">
            {others.map((o) => (
              <li key={o.slug}>
                <Link href={`/publications/${o.slug}`}>{o.title}</Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
