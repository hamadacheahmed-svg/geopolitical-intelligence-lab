<!-- Generated from pipeline/ewlab/history/sources.json. Do not edit by hand: run `python -m ewlab.history inventory --markdown <file>`. -->

## Summary by GIL risk category

| Category | Sources | Earliest stated year | Sources reaching back to 1926 |
| --- | --- | --- | --- |
| Political instability | 14 | 1789 | archigos, vdem, csp-inscr, navco, gw-statelist |
| Interstate tensions | 14 | 1494 | icb, cow-war, cow-mid, cow-nmc, cow-alliance-diplomatic, atop, thompson-rivalry, gw-statelist |
| Terrorism and political violence | 11 | 1800 | cow-war, csp-inscr, navco, gw-statelist |
| Economic and geopolitical crises | 14 | 1 | cow-nmc, maddison, jst-macrohistory, reinhart-rogoff, imf-hpdd, owid-energy, gw-statelist |
| Elections and democracy | 6 | 1789 | archigos, vdem, bmr, csp-inscr, gw-statelist |

## Licence position for each use

Environment follows Med's decision of 18 December 2026: only verified commercial licences in the core; verified non-commercial research terms in a separate research environment; everything else on hold.

| Source | Licence | Verified | Environment | Internal research | Publish derived | Redistribute raw | Commercial |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ucdp-prio-acd | CC BY 4.0 | yes | core | allowed | allowed | allowed | allowed |
| ucdp-ged | CC BY 4.0 | yes | core | allowed | allowed | allowed | allowed |
| ucdp-nonstate-onesided | CC BY 4.0 | yes | core | allowed | allowed | allowed | allowed |
| icb | No licence stated; citation requested | yes | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| cow-war | COW Terms and Conditions | yes | research-only environment | allowed-with-conditions | ask-owner | blocked | blocked |
| cow-mid | COW Terms and Conditions | yes | research-only environment | allowed-with-conditions | ask-owner | blocked | blocked |
| cow-nmc | COW Terms and Conditions | yes | research-only environment | allowed-with-conditions | ask-owner | blocked | blocked |
| cow-alliance-diplomatic | COW Terms and Conditions | yes | research-only environment | allowed-with-conditions | ask-owner | blocked | blocked |
| atop | Not stated on the page checked | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| thompson-rivalry | Book (copyright) | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| unga-votes | To check on Dataverse | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| powell-thyne | Free academic data; terms to confirm with the authors | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| cline-coups | CC BY | yes | core | allowed | allowed | allowed | allowed |
| archigos | No licence stated; citation requested | yes | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| vdem | CC BY-SA 4.0 | yes | core | allowed | allowed-with-conditions | allowed-with-conditions | allowed-with-conditions |
| bmr | Not stated on the page checked | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| csp-inscr | Copyright Center for Systemic Peace | yes | research-only environment | allowed-with-conditions | ask-owner | blocked | blocked |
| navco | To check on Dataverse | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| mass-mobilization | To check | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| epr | To check | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| gtd | GTD Terms of Use | yes | research-only environment | allowed-with-conditions | allowed-with-conditions | blocked | blocked |
| maddison | CC BY 4.0 | yes | core | allowed | allowed | allowed | allowed |
| jst-macrohistory | JST licence terms | no | on hold until licence confirmed | allowed | ask-owner | ask-owner | blocked |
| reinhart-rogoff | No terms stated | yes | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| laeven-valencia | IMF copyright and usage terms | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| imf-hpdd | IMF Copyright and Usage | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| boc-boe-defaults | Bank of Canada Terms of Use | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| wb-inflation | Not stated on the page | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| worldbank-wdi | CC BY 4.0 | yes | core | allowed | allowed | allowed | allowed |
| gsdb | GSDB terms | yes | research-only environment | allowed-with-conditions | ask-owner | blocked | blocked |
| official-sanctions-lists | Public government data (US works public domain; UN and EU reuse terms to check) | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| owid-energy | CC BY 4.0 (OWID processing); upstream terms apply | yes | core | allowed | allowed | allowed | allowed |
| energy-institute | EI terms and conditions (not read) | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| nelda | Not stated on the page checked | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| gw-statelist | To check | no | on hold until licence confirmed | allowed-with-conditions | ask-owner | ask-owner | ask-owner |
| gdelt | Free use with citation | no | on hold until licence confirmed | allowed | ask-owner | ask-owner | ask-owner |
| acled | ACLED terms of use | yes | on hold until licence confirmed | ask-owner | ask-owner | blocked | ask-owner |

## Sources

### Tier A: Integrate: open licence and reliable

#### UCDP/PRIO Armed Conflict Dataset (`ucdp-prio-acd`)

- **Owner:** Uppsala Conflict Data Program (UCDP) and PRIO (https://ucdp.uu.se/downloads/)
- **Coverage:** 1946–2025 (observed-in-gil). Version 26.1 is read by GIL's Phase 3 lab (draft PR 11).
- **Unit and geography:** conflict-year; Global (state system)
- **GIL categories:** Interstate tensions, Terrorism and political violence, Political instability
- **Variables:** conflict type (extrasystemic, interstate, intrastate, internationalised); intensity (25+ / 1,000+ battle deaths); parties incl. supporting states; start dates; incompatibility (territory/government)
- **Updates:** Annual (June). **Access:** open-download
- **Licence:** CC BY 4.0 (class `open-commercial`, verified): Recorded in GIL's source catalogue (pipeline/ewlab/catalog.py) for UCDP data.
- **Quality and known biases:** Gold standard for 1946+; 25-death threshold misses low-level violence; state-centred; party coding changes between versions.
- **Use in GIL:** Core outcome table for interstate and intrastate war onsets 1946-2025; recurrence and duration features.
- **Cite as:** Gleditsch, N.P., Wallensteen, P., Eriksson, M., Sollenberg, M. and Strand, H. (2002) 'Armed conflict 1946-2001: A new dataset', Journal of Peace Research, 39(5), pp. 615-637. https://doi.org/10.1177/0022343302039005007

#### UCDP Georeferenced Event Dataset and Candidate Events (`ucdp-ged`)

- **Owner:** UCDP (https://ucdp.uu.se/downloads/)
- **Coverage:** 1989–2026 (observed-in-gil). GED 26.1 to 31 Dec 2025; Candidate to Oct 2026 (Phase 2 audit, 17 Dec 2026).
- **Unit and geography:** event (day, location); Global (Syria and some others partial in early years)
- **GIL categories:** Terrorism and political violence, Interstate tensions
- **Variables:** type of violence (state-based, non-state, one-sided); fatalities best/low/high; date and location precision; actors
- **Updates:** Annual + monthly candidate. **Access:** open-download
- **Licence:** CC BY 4.0 (class `open-commercial`, verified): pipeline/ewlab/catalog.py
- **Quality and known biases:** Media-based; reporting density varies by country and era; candidate events are preliminary.
- **Use in GIL:** Production target (model 1.0.0); monthly granularity from 1989 only.
- **Cite as:** Sundberg, R. and Melander, E. (2013) 'Introducing the UCDP Georeferenced Event Dataset', Journal of Peace Research, 50(4), pp. 523-532. https://doi.org/10.1177/0022343313484347

#### UCDP Non-State Conflict and One-Sided Violence datasets (`ucdp-nonstate-onesided`)

- **Owner:** UCDP (https://ucdp.uu.se/downloads/)
- **Coverage:** 1989–2025 (observed-in-gil). Version 26.1 reached from GitHub Actions in Phase 3.
- **Unit and geography:** actor-year; Global
- **GIL categories:** Terrorism and political violence
- **Variables:** non-state dyads; one-sided violence by actor; fatalities
- **Updates:** Annual. **Access:** open-download
- **Licence:** CC BY 4.0 (class `open-commercial`, verified): pipeline/ewlab/catalog.py
- **Quality and known biases:** Starts 1989; no historical depth.
- **Use in GIL:** Political violence outcomes 1989+.
- **Cite as:** Sundberg, R., Eck, K. and Kreutz, J. (2012) 'Introducing the UCDP Non-State Conflict Dataset', Journal of Peace Research, 49(2), pp. 351-362. https://doi.org/10.1177/0022343311431598

#### Cline Center Coup d'Etat Project Dataset (`cline-coups`)

- **Owner:** Cline Center for Advanced Social Research, University of Illinois (https://databank.illinois.edu/datasets/IDB-8049473)
- **Coverage:** 1945–2022 (stated-on-page). v2.1.1: 975 events, 1945-2022, published 22 Dec 2022. Page says a newer version exists (up to 2.2.2); its coverage is to check.
- **Unit and geography:** coup event; Global
- **GIL categories:** Political instability
- **Variables:** realised / attempted / conspiracy; coup type (military, palace, rebel, auto-coup, etc.); actors
- **Updates:** Irregular. **Access:** open-download (Illinois Data Bank)
- **Licence:** CC BY (class `open-commercial`, verified): Illinois Data Bank page: licence 'CC BY' (version 2.1.1).
- **Quality and known biases:** Broader definition than Powell-Thyne (includes conspiracies and auto-coups): definitions must not be mixed silently.
- **Use in GIL:** Second coup outcome; cross-check of Powell-Thyne; open licence suits publication.
- **Cite as:** Peyton, B., Bajjalieh, J., Shalmon, D., Martin, M., Bonaguro, J. and Soto, E. (2022) Cline Center Coup d'Etat Project Dataset, v2.1.1. University of Illinois at Urbana-Champaign. https://doi.org/10.13012/B2IDB-9651987_V5
- **Checked 2026-12-18:** https://databank.illinois.edu/datasets/IDB-8049473 (Version, coverage, licence, DOI read.)

#### Varieties of Democracy (V-Dem) Country-Year dataset v16 (`vdem`)

- **Owner:** V-Dem Institute, University of Gothenburg (https://v-dem.net/data/the-v-dem-dataset/)
- **Coverage:** 1789–2025 (observed-in-gil). v16 published March 2026; GIL already reads it via OWID (indicator years from 1789).
- **Unit and geography:** country-year; Global (incl. historical polities)
- **GIL categories:** Elections and democracy, Political instability
- **Variables:** electoral/liberal democracy indices; episodes of regime transformation (ERT); civil liberties; election quality; mobilisation
- **Updates:** Annual (March). **Access:** open-download (official CSV by form; OWID copy)
- **Licence:** CC BY-SA 4.0 (class `open-sharealike`, verified): V-Dem FAQ: 'published under a Creative Commons Attribution-ShareAlike (CC BY-SA) 4.0 license'.
- **Quality and known biases:** Expert-coded with measurement models; historical (pre-1900) coder density lower; revised every release, so vintages matter for backtests.
- **Use in GIL:** Regime and backsliding features 1926-2025; ERT episodes as outcomes.
- **Cite as:** Coppedge, M. et al. (2026) V-Dem Country-Year Dataset v16. Varieties of Democracy (V-Dem) Project.
- **Checked 2026-12-18:** https://v-dem.net/data/the-v-dem-dataset/ (Version and licence read.)

#### Maddison Project Database 2023 (`maddison`)

- **Owner:** Groningen Growth and Development Centre, University of Groningen (https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023?lang=en)
- **Coverage:** 1–2022 (stated-on-page). 169 countries to 2022; annual coverage for most countries from 1950, sparse before (start year not given on the page).
- **Unit and geography:** country-year; Global
- **GIL categories:** Economic and geopolitical crises
- **Variables:** GDP per capita (2011 PPP); population
- **Updates:** Every 2-3 years. **Access:** open-download
- **Licence:** CC BY 4.0 (class `open-commercial`, verified): Page: 'licensed under a Creative Commons Attribution 4.0 International License'.
- **Quality and known biases:** Pre-1950 values for many countries are interpolated benchmarks; not suitable for detecting annual shocks there.
- **Use in GIL:** Long-run income and growth shocks, 1926-2022.
- **Cite as:** Bolt, J. and van Zanden, J.L. (2025) 'Maddison-style estimates of the evolution of the world economy: A new 2023 update', Journal of Economic Surveys, 39(2), pp. 631-671. https://doi.org/10.1111/joes.12618
- **Checked 2026-12-18:** https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023?lang=en (Licence, coverage, citation, dataset DOI 10.34894/INZBF2 read.)

#### World Development Indicators (`worldbank-wdi`)

- **Owner:** World Bank (https://data.worldbank.org/)
- **Coverage:** 1960–2025 (observed-in-gil). Used by the production pipeline; series start 1960 at the earliest.
- **Unit and geography:** country-year; Global
- **GIL categories:** Economic and geopolitical crises, Political instability
- **Variables:** GDP; inflation; reserves; current account; military spending; population
- **Updates:** Continuous. **Access:** open-download (API)
- **Licence:** CC BY 4.0 (class `open-commercial`, verified): pipeline/ewlab/catalog.py
- **Quality and known biases:** Revised retroactively: backtests must use vintages or lag rules.
- **Use in GIL:** Structural features 1960+.
- **Cite as:** World Bank (2026) World Development Indicators. Washington, DC: World Bank.

#### Our World in Data energy dataset (`owid-energy`)

- **Owner:** Our World in Data (from Energy Institute, EIA, Ember)
- **Coverage:** 1900–2025 (unverified). Most series start 1965 (Energy Institute); some from 1900. Reached in Phase 3.
- **Unit and geography:** country-year; Global
- **GIL categories:** Economic and geopolitical crises
- **Variables:** energy production/consumption by fuel; import dependence proxies
- **Updates:** Annual. **Access:** open-download (GitHub CSV)
- **Licence:** CC BY 4.0 (OWID processing); upstream terms apply (class `open-commercial`, verified): Phase 3 source check: OWID energy CC BY 4.0.
- **Quality and known biases:** Upstream Energy Institute terms limit some reuse; check before commercial use.
- **Use in GIL:** Energy dependence and shock exposure.
- **Cite as:** Ritchie, H., Rosado, P. and Roser, M. (2023) 'Energy', Our World in Data.

### Tier B: Integrate for lab research; confirm licence before publishing

#### International Crisis Behavior (ICB) Project data, version 16 (`icb`)

- **Owner:** ICB Project (Duke University / University of Maryland) (https://sites.duke.edu/icbdata/data-collections/)
- **Coverage:** 1918–2021 (stated-on-page). Page: 'all crises occurring during the 1918-2021 period' (512 crises, 1,131 crisis actors, 1,000 dyads). GIL probe 18 Dec 2026: the linked CSV (1,388 rows) has years 1918-2022, so the end year needs checking in the codebook.
- **Unit and geography:** crisis; crisis-actor; crisis-dyad; Global (interstate)
- **GIL categories:** Interstate tensions
- **Variables:** trigger; crisis start/end dates; gravity of threat; violence level; outcome; great-power involvement; crisis management technique
- **Updates:** Irregular (v16 is current). **Access:** open-download
- **Licence:** No licence stated; citation requested (class `unknown`, verified): Data page names no licence and asks users to cite Brecher and Wilkenfeld (2000) and the v16 codebook.
- **Quality and known biases:** Covers the whole 1926-2021 window: the best long-run record of interstate crises below war. Crises are coded retrospectively, so 'onset' dates may reflect hindsight.
- **Use in GIL:** Interstate tension outcomes and crisis recurrence features for 1926+; historical analogues for scenario analysis.
- **Cite as:** Brecher, M. and Wilkenfeld, J. (2000) A Study of Crisis. Ann Arbor: University of Michigan Press.
- **Checked 2026-12-18:** https://sites.duke.edu/icbdata/data-collections/ (Coverage, counts and citation request read on the page.)

#### Alliance Treaty Obligations and Provisions (ATOP) v5.1 (`atop`)

- **Owner:** ATOP Project (Leeds et al., Rice University) (https://datafinder.qog.gu.se/datasource/atop)
- **Coverage:** 1815–2018 (stated-on-page). QoG Data Finder: v5.1, 1815-2018.
- **Unit and geography:** alliance; member-year; dyad-year; Global
- **GIL categories:** Interstate tensions
- **Variables:** defence, offence, neutrality, consultation obligations; conditions; institutionalisation
- **Updates:** Irregular. **Access:** open-download
- **Licence:** Not stated on the page checked (class `unknown`, not verified): QoG page names no licence; the project site must be checked.
- **Quality and known biases:** Treaty text based; does not measure alliance credibility.
- **Use in GIL:** Alliance commitments for interstate risk and escalation scenarios.
- **Cite as:** Leeds, B.A., Ritter, J.M., Mitchell, S.M. and Long, A.G. (2002) 'Alliance Treaty Obligations and Provisions, 1815-1944', International Interactions, 28(3), pp. 237-260. https://doi.org/10.1080/03050620213653
- **Checked 2026-12-18:** https://datafinder.qog.gu.se/datasource/atop (Version and coverage read.)

#### United Nations General Assembly voting data (Voeten) (`unga-votes`)

- **Owner:** E. Voeten, Georgetown University (Harvard Dataverse)
- **Coverage:** 1946–? (unverified). Updated yearly; end year to confirm on Dataverse.
- **Unit and geography:** country-vote; dyad-year ideal points; UN members
- **GIL categories:** Interstate tensions
- **Variables:** roll-call votes; ideal points; dyadic agreement
- **Updates:** Annual. **Access:** open-download (Dataverse)
- **Licence:** To check on Dataverse (class `unknown`, not verified): Not checked (the R package page could not be read).
- **Quality and known biases:** Votes are a noisy proxy for alignment; agenda composition changes over time.
- **Use in GIL:** Foreign-policy alignment and drift between states.
- **Cite as:** Bailey, M.A., Strezhnev, A. and Voeten, E. (2017) 'Estimating dynamic state preferences from United Nations voting data', Journal of Conflict Resolution, 61(2), pp. 430-456. https://doi.org/10.1177/0022002715595700

#### Global instances of coups (Powell and Thyne) (`powell-thyne`)

- **Owner:** J. Powell and C. Thyne (https://jonathanmpowell.com/coups/)
- **Coverage:** 1950–2026 (observed-in-gil). GIL probe 18 Dec 2026: pt_20260829.csv, 497 attempts, 1950-2026, 97 countries. The same page also offers election, leader and regime lists (xlsx), not yet assessed.
- **Unit and geography:** coup attempt (day); Global
- **GIL categories:** Political instability
- **Variables:** date; success/failure
- **Updates:** Continuous. **Access:** open-download
- **Licence:** Free academic data; terms to confirm with the authors (class `unknown`, not verified): Phase 3 notes: cite Powell and Thyne (2011); reuse terms not stated.
- **Quality and known biases:** Narrow definition (attempts by military/elites to unseat the executive); starts 1950.
- **Use in GIL:** Coup outcome 1950-2026.
- **Cite as:** Powell, J.M. and Thyne, C.L. (2011) 'Global instances of coups from 1950 to 2010: A new dataset', Journal of Peace Research, 48(2), pp. 249-259. https://doi.org/10.1177/0022343310397436

#### Archigos: a dataset of political leaders (`archigos`)

- **Owner:** H. Goemans, K.S. Gleditsch and G. Chiozza (https://rochester.edu/college/faculty/hgoemans/data.htm)
- **Coverage:** 1875–2025 (stated-on-page). Page describes v5.0 (1875-2025) but the only files linked for download are v2.9 (GIL probe 18 Dec 2026: 3,042 leader spells, years 1840-2004) and an elections file (1900-2006). v4.1/v5.0 files must be obtained from the authors.
- **Unit and geography:** leader spell; Global (state system)
- **GIL categories:** Political instability, Elections and democracy
- **Variables:** entry and exit dates; manner of entry/exit (regular, irregular, foreign); post-tenure fate
- **Updates:** Irregular. **Access:** open-download
- **Licence:** No licence stated; citation requested (class `unknown`, verified): Page asks users to cite the 2009 JPR article; no licence.
- **Quality and known biases:** Irregular exits span the full 1926-2025 window: one of the few instability series reaching back to 1926.
- **Use in GIL:** Irregular leader removal 1926-2025 as a long-run instability outcome; leader tenure features.
- **Cite as:** Goemans, H.E., Gleditsch, K.S. and Chiozza, G. (2009) 'Introducing Archigos: A dataset of political leaders', Journal of Peace Research, 46(2), pp. 269-283. https://doi.org/10.1177/0022343308100719
- **Checked 2026-12-18:** https://rochester.edu/college/faculty/hgoemans/data.htm (Versions and coverage read.)

#### Boix-Miller-Rosato dichotomous coding of democracy, 1800-2020 (`bmr`)

- **Owner:** C. Boix, M. Miller and S. Rosato (https://datafinder.qog.gu.se/dataset/bmr)
- **Coverage:** 1800–2020 (stated-on-page). 222 countries; Harvard Dataverse DOI 10.7910/DVN/FENWWR.
- **Unit and geography:** country-year; Global
- **GIL categories:** Elections and democracy
- **Variables:** democracy (0/1); democratic transitions and breakdowns
- **Updates:** Irregular. **Access:** open-download (Dataverse)
- **Licence:** Not stated on the page checked (class `unknown`, not verified): Check Dataverse terms (often CC0).
- **Quality and known biases:** Binary; transition dates are yearly.
- **Use in GIL:** Democratic breakdown outcome 1926-2020 (cross-check of V-Dem).
- **Cite as:** Boix, C., Miller, M. and Rosato, S. (2013) 'A complete data set of political regimes, 1800-2007', Comparative Political Studies, 46(12), pp. 1523-1554. https://doi.org/10.1177/0010414012463905
- **Checked 2026-12-18:** https://datafinder.qog.gu.se/dataset/bmr (Coverage and DOI read.)

#### NAVCO: Nonviolent and Violent Campaigns and Outcomes (`navco`)

- **Owner:** E. Chenoweth et al., Harvard Ash Center (https://ash.harvard.edu/programs/nonviolent-and-violent-campaigns-and-outcomes-data-project)
- **Coverage:** 1900–2021 (stated-on-page). '627 mass mobilizations ... from 1900-2021' (maximalist campaigns excluded per page wording; check the codebook).
- **Unit and geography:** campaign; Global
- **GIL categories:** Political instability, Terrorism and political violence
- **Variables:** campaign start/end; violent vs nonviolent; goals; outcome
- **Updates:** Irregular. **Access:** open-download (Harvard Dataverse)
- **Licence:** To check on Dataverse (class `unknown`, not verified): Programme page states no licence.
- **Quality and known biases:** Campaign-level, coded with hindsight (success known).
- **Use in GIL:** Revolution and mass-uprising outcomes from 1926.
- **Cite as:** Chenoweth, E. and Shay, C.W. (2020) NAVCO 1.3 List. Harvard Dataverse.
- **Checked 2026-12-18:** https://ash.harvard.edu/programs/nonviolent-and-violent-campaigns-and-outcomes-data-project (Coverage read.)

#### Mass Mobilization protest data (`mass-mobilization`)

- **Owner:** D. Clark and P. Regan
- **Coverage:** 1990–2020 (unverified). To confirm on Dataverse.
- **Unit and geography:** protest event; 162 countries (as commonly cited)
- **GIL categories:** Political instability
- **Variables:** protester demands; size; state response
- **Updates:** Irregular. **Access:** open-download (Dataverse)
- **Licence:** To check (class `unknown`, not verified): Not checked.
- **Quality and known biases:** Newspaper-based; no 1926-1989 coverage.
- **Use in GIL:** Civil unrest outcome 1990-2020.
- **Cite as:** Clark, D. and Regan, P. (2016) Mass Mobilization Protest Data. Harvard Dataverse.

#### Ethnic Power Relations (EPR) core dataset (`epr`)

- **Owner:** ETH Zurich, International Conflict Research
- **Coverage:** 1946–2021 (unverified). Wikipedia gives 1946-2017 for an older release; EPR 2021 to confirm on the GROWup portal.
- **Unit and geography:** group-year; Politically relevant ethnic groups, global
- **GIL categories:** Political instability, Terrorism and political violence
- **Variables:** access to power (excluded, junior partner, dominant); group size
- **Updates:** Irregular. **Access:** open-download
- **Licence:** To check (class `unknown`, not verified): Not checked.
- **Quality and known biases:** Expert coding of 'political relevance'.
- **Use in GIL:** Exclusion features for civil war onset models.
- **Cite as:** Vogt, M., Bormann, N.-C., Ruegger, S., Cederman, L.-E., Hunziker, P. and Girardin, L. (2015) 'Integrating data on ethnicity, geography, and conflict: The Ethnic Power Relations data set family', Journal of Conflict Resolution, 59(7), pp. 1327-1342. https://doi.org/10.1177/0022002715591215

#### Jorda-Schularick-Taylor Macrohistory Database (`jst-macrohistory`)

- **Owner:** O. Jorda, M. Schularick and A.M. Taylor (https://www.nber.org/research/data/jorda-schularick-taylor-macrohistory)
- **Coverage:** 1870–? (stated-on-page). 17 advanced economies, annual since 1870; end year not given on the page.
- **Unit and geography:** country-year; 17 advanced economies only
- **GIL categories:** Economic and geopolitical crises
- **Variables:** credit; house prices; financial crises; GDP; inflation; public debt
- **Updates:** Irregular. **Access:** open-download
- **Licence:** JST licence terms (class `noncommercial-public`, not verified): NBER page: free, 'expressly forbidding commercial data providers from integrating' it; full terms not read.
- **Quality and known biases:** Rich but only rich countries: unsuitable for global models; good for crisis mechanisms.
- **Use in GIL:** Financial-crisis research on advanced economies 1926+.
- **Cite as:** Jorda, O., Schularick, M. and Taylor, A.M. (2017) 'Macrofinancial history and the new business cycle facts', NBER Macroeconomics Annual, 31, pp. 213-263. https://doi.org/10.1086/690241
- **Checked 2026-12-18:** https://www.nber.org/research/data/jorda-schularick-taylor-macrohistory (Coverage and terms summary read.)

#### Reinhart and Rogoff 'This Time Is Different' crisis data (`reinhart-rogoff`)

- **Owner:** C. Reinhart and K. Rogoff (https://rogoff.scholars.harvard.edu/time-different%E2%80%94data-files)
- **Coverage:** 1800–2008 (stated-on-page). Banking crises 1800-2008; external defaults 1800-2008 (Europe from 1300); inflation 1500-2008. Later updates on Reinhart's site to check.
- **Unit and geography:** country-year; Around 70 countries (book)
- **GIL categories:** Economic and geopolitical crises
- **Variables:** banking crises; sovereign external/domestic default; inflation crises; currency crashes
- **Updates:** Irregular. **Access:** open-download (spreadsheets)
- **Licence:** No terms stated (class `unknown`, verified): Data page states no terms of use.
- **Quality and known biases:** Crisis dating is judgemental; country set skewed to larger economies.
- **Use in GIL:** Long-run economic crisis outcomes 1926-2008.
- **Cite as:** Reinhart, C.M. and Rogoff, K.S. (2009) This Time Is Different: Eight Centuries of Financial Folly. Princeton: Princeton University Press.
- **Checked 2026-12-18:** https://rogoff.scholars.harvard.edu/time-different%E2%80%94data-files (File index read.)

#### Systemic Banking Crises Database (Laeven and Valencia) (`laeven-valencia`)

- **Owner:** IMF (L. Laeven and F. Valencia) (https://www.imf.org/en/publications/wp/issues/2018/09/14/systemic-banking-crises-revisited-46232)
- **Coverage:** 1970–2017 (stated-on-page). 151 systemic banking crises 1970-2017; also currency crises and sovereign debt crises in the same release.
- **Unit and geography:** crisis episode; Global
- **GIL categories:** Economic and geopolitical crises
- **Variables:** banking, currency, sovereign debt crisis dates; fiscal costs; output losses
- **Updates:** Irregular (2008, 2012, 2018). **Access:** open-download (working paper annex)
- **Licence:** IMF copyright and usage terms (class `unknown`, not verified): Page gives no data licence; IMF general terms apply.
- **Quality and known biases:** Crisis definitions require policy interventions, so they are partly ex post.
- **Use in GIL:** Economic crisis outcome 1970-2017.
- **Cite as:** Laeven, L. and Valencia, F. (2018) Systemic Banking Crises Revisited. IMF Working Paper 18/206. Washington, DC: International Monetary Fund. https://doi.org/10.5089/9781484376379.001
- **Checked 2026-12-18:** https://www.imf.org/en/publications/wp/issues/2018/09/14/systemic-banking-crises-revisited-46232/index.md (Coverage read; no data link on the page.)

#### IMF Historical Public Debt Database (`imf-hpdd`)

- **Owner:** International Monetary Fund (https://data.imf.org/en/datasets/IMF.FAD:HPD)
- **Coverage:** 1800–2015 (stated-on-page). 187 countries, unbalanced (depends on independence and data).
- **Unit and geography:** country-year; Global
- **GIL categories:** Economic and geopolitical crises
- **Variables:** gross government debt / GDP
- **Updates:** Discontinued. **Access:** open-download (but IMF hosts returned HTTP 403 to GitHub runners in Phase 3)
- **Licence:** IMF Copyright and Usage (class `unknown`, not verified): Page links to imf.org/external/terms.htm; not read.
- **Quality and known biases:** Ends 2015; definitions of government vary.
- **Use in GIL:** Debt burden before crises.
- **Cite as:** Abbas, S.M.A., Belhocine, N., El-Ganainy, A. and Horton, M. (2011) 'Historical patterns and dynamics of public debt: Evidence from a new database', IMF Economic Review, 59(4), pp. 717-742. https://doi.org/10.1057/imfer.2011.24
- **Checked 2026-12-18:** https://data.imf.org/en/datasets/IMF.FAD:HPD (Coverage read.)

#### BoC-BoE Sovereign Default Database (`boc-boe-defaults`)

- **Owner:** Bank of Canada and Bank of England (https://www.bankofcanada.ca/2026/10/staff-analytical-paper-2026-48/)
- **Coverage:** 1960–2025 (stated-on-page). 2026 edition: defaults 1960-2025 by creditor; domestic arrears mostly 1990-2025.
- **Unit and geography:** country-year; Global
- **GIL categories:** Economic and geopolitical crises
- **Variables:** defaulted amounts by creditor type (IMF, World Bank, Paris Club, bonds, banks, etc.)
- **Updates:** Annual. **Access:** open-download (Valet API: CSV/JSON/XML)
- **Licence:** Bank of Canada Terms of Use (class `unknown`, not verified): Page links to general terms (bankofcanada.ca/terms/), not read.
- **Quality and known biases:** Includes arrears to official creditors, so 'default' is broader than in rating-agency data.
- **Use in GIL:** Sovereign debt distress outcome 1960-2025, annually updated.
- **Cite as:** Beers, D., Ndukwe, O. and Berry, J. (2026) BoC-BoE Sovereign Default Database: What's new in 2026? Staff Analytical Paper 2026-48. Ottawa: Bank of Canada.
- **Checked 2026-12-18:** https://www.bankofcanada.ca/2026/10/staff-analytical-paper-2026-48/ (Coverage and access read.)

#### World Bank Global Database of Inflation (`wb-inflation`)

- **Owner:** World Bank Prospects Group (Ha, Kose and Ohnsorge) (https://www.worldbank.org/en/research/brief/inflation-database)
- **Coverage:** 1970–2025 (stated-on-page). Up to 209 countries, 1970-2025, six measures; April 2025 version; updated twice a year.
- **Unit and geography:** country-year/quarter/month; Global
- **GIL categories:** Economic and geopolitical crises
- **Variables:** headline, food, energy, core CPI; PPI; GDP deflator; commodity prices
- **Updates:** Twice a year. **Access:** open-download
- **Licence:** Not stated on the page (class `unknown`, not verified): Page asks for citation of Ha, Kose and Ohnsorge (2023); World Bank data are usually CC BY 4.0 but this was not confirmed for this file.
- **Quality and known biases:** Monthly series start later for many developing countries.
- **Use in GIL:** High-inflation episodes 1970+ as crisis outcomes and features.
- **Cite as:** Ha, J., Kose, M.A. and Ohnsorge, F. (2023) 'One-stop source: A global database of inflation', Journal of International Money and Finance, 137, 102896. https://doi.org/10.1016/j.jimonfin.2023.102896
- **Checked 2026-12-18:** https://www.worldbank.org/en/research/brief/inflation-database (Coverage and citation read.)

#### Official sanctions lists (OFAC SDN, UN Security Council Consolidated List, EU Financial Sanctions) (`official-sanctions-lists`)

- **Owner:** US Treasury, United Nations, European Commission
- **Coverage:** ?–2026 (observed-in-gil). Current lists reached from GitHub Actions in Phase 3; historical depth limited to listing dates in the files.
- **Unit and geography:** listed entity with dates; Global
- **GIL categories:** Economic and geopolitical crises, Interstate tensions
- **Variables:** listed persons/entities; programme; listing date
- **Updates:** Daily. **Access:** open-download
- **Licence:** Public government data (US works public domain; UN and EU reuse terms to check) (class `unknown`, not verified): Phase 3 notes: lists public.
- **Quality and known biases:** Lists show current designations; removed entries need archived copies for history.
- **Use in GIL:** Current sanctions exposure (verified facts).
- **Cite as:** Office of Foreign Assets Control (2026) Specially Designated Nationals and Blocked Persons List. Washington, DC: US Department of the Treasury.

#### Energy Institute Statistical Review of World Energy (`energy-institute`)

- **Owner:** Energy Institute (formerly BP) (https://www.energyinst.org/statistical-review/about)
- **Coverage:** 1965–2025 (unverified). Most series from 1965; the 'about' page says the Review has been published since 1952.
- **Unit and geography:** country-year; Global (smaller countries in regional aggregates)
- **GIL categories:** Economic and geopolitical crises
- **Variables:** oil, gas, coal production/consumption; prices; reserves
- **Updates:** Annual (June). **Access:** open-download
- **Licence:** EI terms and conditions (not read) (class `unknown`, not verified): 'completely free for users to access'; terms page not read.
- **Quality and known biases:** Small producers aggregated.
- **Use in GIL:** Energy shock and dependence history.
- **Cite as:** Energy Institute (2026) Statistical Review of World Energy 2026. London: Energy Institute.
- **Checked 2026-12-18:** https://www.energyinst.org/statistical-review/about (Access statement read.)

#### National Elections Across Democracy and Autocracy (NELDA) v6 (`nelda`)

- **Owner:** S. Hyde and N. Marinov (https://datafinder.qog.gu.se/datasource/nelda)
- **Coverage:** 1945–2020 (stated-on-page). QoG: version 6, 1945-2020.
- **Unit and geography:** election; Global
- **GIL categories:** Elections and democracy, Political instability
- **Variables:** election type; opposition allowed; boycotts; post-election riots and protests; Western condemnation
- **Updates:** Irregular. **Access:** open-download
- **Licence:** Not stated on the page checked (class `unknown`, not verified): QoG page names no licence.
- **Quality and known biases:** Ends 2020; analysts must extend the calendar.
- **Use in GIL:** Election timing and post-election unrest 1945-2020; basis for an analyst-maintained election calendar.
- **Cite as:** Hyde, S.D. and Marinov, N. (2012) 'Which elections can be lost?', Political Analysis, 20(2), pp. 191-210. https://doi.org/10.1093/pan/mpr040
- **Checked 2026-12-18:** https://datafinder.qog.gu.se/datasource/nelda (Version and coverage read.)

#### Gleditsch-Ward list of independent states (`gw-statelist`)

- **Owner:** K.S. Gleditsch and M.D. Ward
- **Coverage:** 1816–2017 (observed-in-gil). GIL HX001 run 18 Dec 2026: iisystem.dat, 216 spells, last end date 2017, server date 4 Jul 2018. Surviving states are carried forward to 2025 in GIL panels; states created after 2017 would be missed (none so far).
- **Unit and geography:** state spell; Global state system
- **GIL categories:** Interstate tensions, Political instability, Terrorism and political violence, Economic and geopolitical crises, Elections and democracy
- **Variables:** state code; start/end of independence
- **Updates:** Irregular. **Access:** open-download
- **Licence:** To check (class `unknown`, not verified): Not checked.
- **Quality and known biases:** Defines which units exist each year: needed so missing states are not treated as 'no event'.
- **Use in GIL:** Entity backbone for 1926-2026 (states that appear, merge, split).
- **Cite as:** Gleditsch, K.S. and Ward, M.D. (1999) 'A revised list of independent states since the Congress of Vienna', International Interactions, 25(4), pp. 393-413. https://doi.org/10.1080/03050629908434958

#### GDELT event database (`gdelt`)

- **Owner:** The GDELT Project (https://www.gdeltproject.org/)
- **Coverage:** 1979–2026 (observed-in-gil). Daily files used for monitoring (Phase 2).
- **Unit and geography:** machine-coded event; Global
- **GIL categories:** Terrorism and political violence, Interstate tensions, Political instability
- **Variables:** CAMEO event codes; actors; tone
- **Updates:** Daily. **Access:** open-download
- **Licence:** Free use with citation (class `open-commercial`, not verified): pipeline/ewlab/catalog.py: 'Free use with citation'.
- **Quality and known biases:** Machine coded, duplicate-prone, volume grows with media coverage: unsuitable as a long-run outcome.
- **Use in GIL:** Monitoring only.
- **Cite as:** Leetaru, K. and Schrodt, P.A. (2013) 'GDELT: Global data on events, location, and tone, 1979-2012', ISA Annual Convention, San Francisco.

### Tier C: Internal research only (non-commercial or no-redistribution terms)

#### Correlates of War: Inter-State, Intra-State, Extra-State and Non-State War data (v4) (`cow-war`)

- **Owner:** Correlates of War Project (https://correlatesofwar.org/data-sets/)
- **Coverage:** 1816–2007 (unverified). Commonly cited range for v4.0; to confirm from the codebook.
- **Unit and geography:** war; war-participant; Global (state system)
- **GIL categories:** Interstate tensions, Terrorism and political violence
- **Variables:** war type; participants; start/end dates; battle deaths; outcome
- **Updates:** Irregular. **Access:** open-download
- **Licence:** COW Terms and Conditions (class `research-only`, verified): 'Data are not to be used for any commercial activity.' No distribution to third parties without written permission; permission needed for dissemination or posting.
- **Quality and known biases:** 1,000 battle-death threshold; only war-level violence; ends 2007.
- **Use in GIL:** Long-run (pre-1946) war onsets for internal research only.
- **Cite as:** Sarkees, M.R. and Wayman, F.W. (2010) Resort to War: 1816-2007. Washington, DC: CQ Press.
- **Checked 2026-12-18:** https://correlatesofwar.org/?p=66 (Terms and Conditions read.)

#### Correlates of War: Militarized Interstate Disputes (MID) v5.0 (`cow-mid`)

- **Owner:** Correlates of War Project (https://correlatesofwar.org/data-sets/mids/)
- **Coverage:** 1816–2014 (unverified). v5.0 commonly cited as 1816-2014; MID5 article covers the 2011-2014 update.
- **Unit and geography:** dispute; dispute-participant; incident; Global
- **GIL categories:** Interstate tensions
- **Variables:** threat, display, use of force; hostility level; fatality level; revision type
- **Updates:** Irregular. **Access:** open-download
- **Licence:** COW Terms and Conditions (class `research-only`, verified): Same COW terms: no commercial use, no redistribution without permission.
- **Quality and known biases:** Ends 2014; coding of low-level incidents depends on historical records available.
- **Use in GIL:** Interstate tension history for internal models; not publishable as raw data.
- **Cite as:** Palmer, G., McManus, R.W., D'Orazio, V., Kenwick, M.R., Karstens, M., Bloch, C., Dietrich, N., Kahn, K., Ritter, K. and Soules, M.J. (2022) 'The MID5 Dataset, 2011-2014: Procedures, coding rules, and description', Conflict Management and Peace Science, 39(4), pp. 470-482. https://doi.org/10.1177/0738894221995743
- **Checked 2026-12-18:** https://correlatesofwar.org/?p=66 (Terms read.)

#### Correlates of War: National Material Capabilities (v6.0) (`cow-nmc`)

- **Owner:** Correlates of War Project (https://correlatesofwar.org/data-sets/)
- **Coverage:** 1816–2016 (unverified). To confirm from the v6.0 codebook.
- **Unit and geography:** country-year; Global
- **GIL categories:** Interstate tensions, Economic and geopolitical crises
- **Variables:** military expenditure; military personnel; iron and steel; energy consumption; population; CINC
- **Updates:** Irregular. **Access:** open-download
- **Licence:** COW Terms and Conditions (class `research-only`, verified): COW terms.
- **Quality and known biases:** Many interpolated values; energy series spliced from several sources.
- **Use in GIL:** Power balance and energy-use history (internal).
- **Cite as:** Singer, J.D., Bremer, S. and Stuckey, J. (1972) 'Capability distribution, uncertainty, and major power war, 1820-1965', in Russett, B. (ed.) Peace, War, and Numbers. Beverly Hills: Sage, pp. 19-48.
- **Checked 2026-12-18:** https://correlatesofwar.org/?p=66 (Terms read.)

#### Correlates of War: Formal Alliances (v4.1) and Diplomatic Exchange (v2006.1) (`cow-alliance-diplomatic`)

- **Owner:** Correlates of War Project (https://correlatesofwar.org/data-sets/)
- **Coverage:** 1816–2012 (unverified). Alliances commonly cited 1816-2012; diplomatic exchange 1817-2005. To confirm.
- **Unit and geography:** dyad-year; Global
- **GIL categories:** Interstate tensions
- **Variables:** defence pact, neutrality, entente; diplomatic representation level
- **Updates:** Irregular. **Access:** open-download
- **Licence:** COW Terms and Conditions (class `research-only`, verified): COW terms.
- **Quality and known biases:** Diplomatic exchange is sampled every 5 years in places.
- **Use in GIL:** Alliance and diplomatic-tie history (internal).
- **Cite as:** Gibler, D.M. (2009) International Military Alliances, 1648-2008. Washington, DC: CQ Press.
- **Checked 2026-12-18:** https://correlatesofwar.org/?p=66 (Terms read.)

#### Strategic rivalries (Thompson and Dreyer) (`thompson-rivalry`)

- **Owner:** W.R. Thompson and D.R. Dreyer
- **Coverage:** 1494–2010 (unverified). From the 2011 handbook; no data page checked.
- **Unit and geography:** rival dyad; Global
- **GIL categories:** Interstate tensions
- **Variables:** rivalry type (spatial, positional, ideological, interventionary); start/end years
- **Updates:** None (book). **Access:** book appendix
- **Licence:** Book (copyright) (class `unknown`, not verified): Not checked.
- **Quality and known biases:** Expert judgement of perceived rivalry; ends 2010.
- **Use in GIL:** Rivalry indicator; candidate for an analyst-maintained update.
- **Cite as:** Thompson, W.R. and Dreyer, D.R. (2011) Handbook of International Rivalries, 1494-2010. Washington, DC: CQ Press.

#### Center for Systemic Peace INSCR data (Polity5, PITF State Failure Problem Set, MEPV, CSP coups) (`csp-inscr`)

- **Owner:** Center for Systemic Peace (https://systemicpeace.org/inscrdata.html)
- **Coverage:** 1800–2021 (stated-on-page). Polity5 1946-2018 (case format 1800-2018); PITF Problem Set 1955-2018; MEPV 1946-2018; CSP coups 1946-2021.
- **Unit and geography:** country-year; episode; Countries > 500,000 population
- **GIL categories:** Political instability, Elections and democracy, Terrorism and political violence
- **Variables:** polity score; adverse regime changes; revolutionary and ethnic wars; genocide/politicide; coups
- **Updates:** Discontinued (last 2018-2021). **Access:** open-download
- **Licence:** Copyright Center for Systemic Peace (class `research-only`, verified): 'Reproduction or redistribution of these resources, or substantial portions thereof, is prohibited without prior, written permission'.
- **Quality and known biases:** PITF Problem Set is the classic instability target (Goldstone et al. 2010) but stops in 2018.
- **Use in GIL:** Benchmark target for replicating the PITF instability model internally; not publishable.
- **Cite as:** Goldstone, J.A., Bates, R.H., Epstein, D.L., Gurr, T.R., Lustik, M.B., Marshall, M.G., Ulfelder, J. and Woodward, M. (2010) 'A global model for forecasting political instability', American Journal of Political Science, 54(1), pp. 190-208. https://doi.org/10.1111/j.1540-5907.2009.00426.x
- **Checked 2026-12-18:** https://systemicpeace.org/inscrdata.html (Coverage list and copyright statement read.)

#### Global Terrorism Database (GTD) (`gtd`)

- **Owner:** START, University of Maryland (https://start.umd.edu/gtd-terms)
- **Coverage:** 1970–2020 (stated-on-page). Required citation reads 'Global Terrorism Database, 1970 - 2020'. 1993 records were lost and are incomplete.
- **Unit and geography:** attack (day, location); Global
- **GIL categories:** Terrorism and political violence
- **Variables:** attack type; target; perpetrator; casualties
- **Updates:** Irregular (commercial partner since 2024). **Access:** registration
- **Licence:** GTD Terms of Use (class `research-only`, verified): Licence 'solely for non-commercial research and analysis'; no public posting of the data without written permission; commercial use needs a separate agreement; non-commercial analysis and visualisation may be published.
- **Quality and known biases:** Media-based; collection-method breaks in 1998 and 2012.
- **Use in GIL:** Internal research on terrorism history only; GIL may publish non-commercial analysis, never the records.
- **Cite as:** START (National Consortium for the Study of Terrorism and Responses to Terrorism) (2022) Global Terrorism Database 1970-2020. College Park: University of Maryland.
- **Checked 2026-12-18:** https://start.umd.edu/gtd-terms (Terms read.)

#### Global Sanctions Data Base (GSDB), Release 5 (`gsdb`)

- **Owner:** Drexel University, WIFO and partners (https://globalsanctionsdatabase.com/)
- **Coverage:** 1950–2025 (stated-on-page). R5 extends coverage to end-2025; 1,794 cases.
- **Unit and geography:** sanction case (sender-target-year); Global
- **GIL categories:** Economic and geopolitical crises, Interstate tensions
- **Variables:** sanction type (trade, financial, arms, military, travel); objective; success
- **Updates:** Irregular releases. **Access:** request form (email, affiliation, intended use)
- **Licence:** GSDB terms (class `research-only`, verified): 'Commercial use of the GSDB is prohibited.' 'Please do not pass the data on to others.'
- **Quality and known biases:** The most complete sanctions history; 'success' is judgemental.
- **Use in GIL:** Sanctions history for internal models; public site uses official lists instead.
- **Cite as:** Felbermayr, G., Kirilakha, A., Syropoulos, C., Yalcin, E. and Yotov, Y.V. (2020) 'The global sanctions data base', European Economic Review, 129, 103561. https://doi.org/10.1016/j.euroecorev.2020.103561
- **Checked 2026-12-18:** https://globalsanctionsdatabase.com/ (Coverage, access and terms read.)

### Tier D: Not used now

#### Armed Conflict Location & Event Data (ACLED) (`acled`)

- **Owner:** ACLED (https://acleddata.com/)
- **Coverage:** 1997–2026 (unverified). Start year varies by region (Africa 1997; most others 2018+).
- **Unit and geography:** event; Global (staggered)
- **GIL categories:** Terrorism and political violence, Political instability
- **Variables:** battles; protests; riots; violence against civilians
- **Updates:** Weekly. **Access:** credentials
- **Licence:** ACLED terms of use (class `restricted`, verified): Phase 2 audit: API needs myACLED Research/Partner/Enterprise; redistribution restricted.
- **Quality and known biases:** Staggered coverage makes pre-2018 global comparisons invalid.
- **Use in GIL:** Not used until Med holds an account.
- **Cite as:** Raleigh, C., Linke, A., Hegre, H. and Karlsen, J. (2010) 'Introducing ACLED: An Armed Conflict Location and Event Dataset', Journal of Peace Research, 47(5), pp. 651-660. https://doi.org/10.1177/0022343310378914
