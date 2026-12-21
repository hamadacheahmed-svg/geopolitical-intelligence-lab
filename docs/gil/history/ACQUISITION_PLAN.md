# Research and data acquisition plan

Status: proposal, 18 December 2026. Inventory: [INVENTORY.md](INVENTORY.md). Source probe run on
GitHub Actions (run 50317443761).

## 1. What 1926–2026 coverage is realistic

| Period | What exists globally | What does not |
| --- | --- | --- |
| 1926–1945 | Interstate crises (ICB from 1918), wars and disputes (COW, research-only), leaders and irregular exits (Archigos), regimes (V-Dem, BMR), income (Maddison, sparse), crises for about 70 countries (Reinhart-Rogoff), 17-country macro-finance (JST), campaigns (NAVCO) | Civil conflict below war level, coups (datasets start 1945/1950), terrorism, sanctions, systematic election records, monthly data of any kind |
| 1946–1969 | Armed conflict (ACD), coups (Cline 1945, Powell-Thyne 1950), elections (NELDA 1945), sanctions (GSDB 1950, research-only), instability episodes (PITF 1955, research-only) | Event-level violence, most economic series |
| 1970–1988 | Adds terrorism (GTD, research-only), banking crises (Laeven-Valencia), inflation (World Bank), World Bank indicators (1960+) | Event-level violence outside a few datasets |
| 1989–2026 | Everything GIL uses now: UCDP GED monthly events, World Bank, V-Dem, sovereign defaults (BoC-BoE), sanctions lists | — |

Conclusion: a *global, annual* database is feasible from 1946; 1926–1945 is feasible for
interstate crises, leaders, regimes and income, not for civil conflict, coups or terrorism. The
inventory records this per source; nothing is filled in where data do not exist.

## 2. Order of acquisition

| Step | Sources | Why first | Blocker |
| --- | --- | --- | --- |
| 1 (done in this branch) | ACD 26.1, Gleditsch-Ward states | Open licence; backbone for every country-year panel; HX001 | — |
| 2 | V-Dem (incl. ERT episodes) via OWID, Maddison 2023, Powell-Thyne, Cline coups | Open or citable; reach back to 1926 (V-Dem, Maddison) or 1945–50 (coups); HX003 | Cline Illinois Data Bank refused GitHub (HTTP 403); download once by hand and store the checksum |
| 3 | Archigos v4.1/v5.0, ICB v16, ATOP 5.1, NELDA v6 | Instability and interstate history 1919/1926+; HX002, HX004 | Licences not stated: e-mail the authors (template in §4); Archigos v5.0 not linked for download |
| 4 | BoC-BoE defaults, World Bank inflation database, Laeven-Valencia | Economic crises; HX005 | BoC and IMF hosts refused GitHub (403); terms of use not read yet |
| 5 | Research-only sources: COW (wars, MIDs, NMC, alliances), CSP (PITF, Polity5), GSDB, GTD | Benchmarks for internal research only | Downloading means accepting their terms: needs Med's decision per source. Never published, never in Supabase |
| Not now | ACLED | Needs an account; terms restrict redistribution | Med's account decision (open since Phase 2) |

## 3. Hosts that refuse GitHub's servers

The probe found HTTP 403 from: Illinois Data Bank (Cline coups), Harvard scholar pages
(Reinhart-Rogoff), Bank of Canada, IMF, Energy Institute. Options, in order of preference:

1. a stable API the owner offers (Bank of Canada Valet API: test it before giving up);
2. a one-off manual download on Med's laptop, recorded with its checksum in the provenance
   manifest and kept in the private lab folder (open-licence files may also go to Supabase
   Storage);
3. a mirror the owner endorses (for example the Harvard Dataverse copy of a dataset).

Bypassing a refusal (fake browser headers, scraping behind a login) is not an option.

## 4. Licence enquiries (drafts for Med to send, not sent)

For each "licence not stated" source (ICB, Archigos, ATOP, NELDA, BMR, NAVCO, Powell-Thyne,
Reinhart-Rogoff, Gleditsch-Ward): ask the authors whether GIL, a free, non-profit research site,
may (a) use the data in forecasting models, (b) publish aggregated results and charts with
citation, and (c) whether the answer changes if GIL later offers paid services. Record the reply
in `sources.json` (licence evidence) before tier B sources are used in anything published.

## 5. University of Sussex Library

On 18 December 2026 the Library Search page opened in the browser on Med's computer, but it was
not signed in and returned no results, so no subscription material was consulted. Open
scholarly metadata (Crossref, OpenAlex) was used instead to check every citation. With Med signed
in, the Library could add: ICPSR membership (older ICB, COW and Banks/CNTS files), the Cross-
National Time-Series Data Archive if subscribed (commercial; internal research only), and full
text of the methods literature. Subscription material would only inform GIL's methods and be
cited; it would never be copied into GIL.

## 6. Bibliography

Data citations are in the inventory (each DOI checked against Crossref on 18 December 2026;
DataCite DOIs such as Cline's are taken from the publisher's page). Methods literature:
[BIBLIOGRAPHY.md](BIBLIOGRAPHY.md).
