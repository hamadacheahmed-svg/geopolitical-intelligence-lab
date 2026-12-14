"""Source catalogue: what each source is, how it is reached and how to cite it.
References are Harvard style; check them against the publisher before use in
assessed work."""

SOURCES = [
    {
        "id": "ucdp-ged", "name": "UCDP Georeferenced Event Dataset (GED) and Candidate Events",
        "provider": "Uppsala Conflict Data Program", "url": "https://ucdp.uu.se/downloads/",
        "licence": "CC BY 4.0", "access": "public",
        "role": "Target variable and conflict-history features of the forecasting model; observed events.",
        "citation": "Sundberg, R. and Melander, E. (2013) 'Introducing the UCDP Georeferenced Event Dataset', "
                    "Journal of Peace Research, 50(4), pp. 523-532. Candidate data: Hegre, H., Croicu, M., Eck, K. "
                    "and Högbladh, S. (2020) 'Introducing the UCDP Candidate Events Dataset', Research & Politics, 7(3). "
                    "Also cite the annual release article listed on the UCDP download page.",
    },
    {
        "id": "worldbank-wdi", "name": "World Development Indicators",
        "provider": "World Bank", "url": "https://data.worldbank.org/",
        "licence": "CC BY 4.0", "access": "public",
        "role": "Structural features (population, GDP per capita, growth, infant mortality); country list.",
        "citation": "World Bank (2026) World Development Indicators. Washington, DC: World Bank. Available at: "
                    "https://data.worldbank.org/ (Accessed: date of the pipeline run).",
    },
    {
        "id": "vdem", "name": "V-Dem democracy indices (via Our World in Data, or the official CSV)",
        "provider": "V-Dem Institute; republished by Our World in Data", "url": "https://v-dem.net/",
        "licence": "CC BY-SA 4.0 (V-Dem); OWID processing CC BY 4.0", "access": "public (official CSV: manual download)",
        "role": "Political-institution features (electoral and liberal democracy indices).",
        "citation": "Coppedge, M. et al. (2026) V-Dem Country-Year Dataset v16. Varieties of Democracy (V-Dem) Project. "
                    "Processed by Our World in Data. Check the exact citation in the V-Dem codebook.",
    },
    {
        "id": "gdelt-events", "name": "GDELT event database (daily files) and DOC 2.0 news API",
        "provider": "The GDELT Project", "url": "https://www.gdeltproject.org/",
        "licence": "Free use with citation", "access": "public",
        "role": "Monitoring only: recent machine-coded event counts and news headlines. Not a model feature.",
        "citation": "Leetaru, K. and Schrodt, P.A. (2013) 'GDELT: Global data on events, location, and tone, 1979-2012', "
                    "paper presented at the International Studies Association Annual Convention, San Francisco.",
    },
    {
        "id": "acled", "name": "Armed Conflict Location & Event Data (ACLED)",
        "provider": "ACLED", "url": "https://acleddata.com/",
        "licence": "ACLED terms of use (registration; redistribution restricted)", "access": "credentials",
        "role": "Monitoring: country-month counts of political violence and protest, once credentials are supplied.",
        "citation": "Raleigh, C., Linke, A., Hegre, H. and Karlsen, J. (2010) 'Introducing ACLED: An Armed Conflict "
                    "Location and Event Dataset', Journal of Peace Research, 47(5), pp. 651-660.",
    },
    {
        "id": "views", "name": "VIEWS country-month forecasts",
        "provider": "VIEWS (Uppsala University and PRIO)", "url": "https://viewsforecasting.org/",
        "licence": "See VIEWS terms", "access": "public",
        "role": "External benchmark shown beside this lab's forecasts (different target: fatalities).",
        "citation": "Hegre, H. et al. (2019) 'ViEWS: A political violence early-warning system', Journal of Peace "
                    "Research, 56(2), pp. 155-174.",
    },
]
