# Historical data-source inventory (1926–2026)

18 December 2026. The record is [`pipeline/ewlab/history/sources.json`](../../../pipeline/ewlab/history/sources.json);
the full per-source tables are generated from it in [INVENTORY_TABLES.md](INVENTORY_TABLES.md)
(a test fails if the two disagree).

## How to read it

* **37 sources** across GIL's five risk categories and Med's eight research themes.
* **Coverage status** says how the dates were established: `observed-in-gil` (9 sources: read by a
  GIL run), `stated-on-page` (17: read on the owner's page on 18 December 2026, with the URL),
  `unverified` (11: from the literature; must be confirmed before use). Owners' stated dates and
  the files often differ (examples below), so a source is not used until its file is profiled.
* **Licence** is recorded with its evidence. 19 licences were read on the owner's page or are
  already recorded in GIL; the rest are "not verified" and are treated as "ask the owner" for
  anything beyond internal research. This is a guard rail, not legal advice.
* **Tiers:** A = open licence, integrate (8); B = integrate for lab research, confirm licence
  before publishing (20); C = internal research only (8); D = not used now (1: ACLED).

## Key findings

1. **Open licences are rare in long-run data.** Only UCDP (CC BY 4.0), Cline coups (CC BY),
   Maddison (CC BY 4.0), World Bank WDI (CC BY 4.0), OWID (CC BY 4.0) and V-Dem (CC BY-SA 4.0)
   were confirmed as open. V-Dem's share-alike term means derived V-Dem data must stay
   share-alike even in a paid product.
2. **Several standard datasets forbid commercial use or redistribution:** Correlates of War
   ("Data are not to be used for any commercial activity"), the Center for Systemic Peace
   (Polity5, PITF; redistribution prohibited without permission), GSDB ("Commercial use of the
   GSDB is prohibited"), GTD (non-commercial licence; commercial use needs an agreement) and JST
   (commercial data providers forbidden). GIL can learn from them internally but cannot build
   a product on them.
3. **Coverage back to 1926 exists for a minority of themes:** interstate crises (ICB, from
   1918), leaders (Archigos, from 1875), regimes (V-Dem, BMR), income (Maddison), crises in
   about 70 countries (Reinhart-Rogoff) and campaigns (NAVCO, 1900). Coups start in 1945/1950,
   armed conflict in 1946, terrorism in 1970, sanctions in 1950, event data in 1989.
4. **Stated and observed coverage differ.** Archigos' page describes v5.0 (1875–2025), but the
   only files linked for download are v2.9 (1840–2004). The ICB CSV linked on its page runs to
   2022 while the page says 2021. The Gleditsch-Ward state list was last updated in 2018.
5. **Five hosts refused GitHub's servers** (Illinois Data Bank, Harvard scholar pages, Bank of
   Canada, IMF, Energy Institute); see the [acquisition plan](ACQUISITION_PLAN.md).

## Coverage by GIL category (stated)

See the first table in [INVENTORY_TABLES.md](INVENTORY_TABLES.md).
