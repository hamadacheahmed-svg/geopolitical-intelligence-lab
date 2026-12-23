"""The five GIL risk categories: what is monitored, how, and which forecast targets exist.

Each indicator carries an evidence class, so the website can keep verified events, external data,
analytical judgements and model forecasts apart:

* verified-event : an event recorded by a named, curated dataset (UCDP, Powell and Thyne)
* external-data  : a statistic published by a named institution (World Bank, V-Dem)
* gil-judgement  : written by a GIL analyst, signed and dated
* model-forecast : a probability from a validated GIL model (only after the protocol's pass rule)
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Indicator:
    id: str
    label: str
    source: str
    evidence: str  # verified-event | reported | external-data | gil-judgement | model-forecast
    cadence: str
    direction: str = "higher = more risk"


@dataclass(frozen=True)
class TargetSpec:
    id: str
    unit: str  # country-month | country-year
    definition: str
    features: tuple[str, ...]
    history_features: tuple[str, ...]  # the persistence baseline uses only these
    onset_feature: str  # 0 = no outcome event in the previous period (onset subset)
    threshold: float  # probability at which the category flags a country for analyst review
    # Simple-rule baseline (protocol v1.1): (feature, ">"|"<=", value). The rule's two groups get their
    # training-sample outcome rates as probabilities.
    rule: tuple[str, str, float] | None = None
    outcome: str = ""  # outcome column when shared with another target (e.g. PI-COUP2 uses PI-COUP)
    protocol: str = "1.0"


@dataclass(frozen=True)
class Category:
    id: str
    domain_id: str  # id in ewlab/domains.py and web/lib/gil/coverage.ts
    title: str
    question: str
    indicators: tuple[Indicator, ...]
    targets: tuple[TargetSpec, ...] = ()
    method: str = ""
    limits: tuple[str, ...] = field(default=())


STRUCT = ("wb_log_pop", "wb_log_gdppc", "wb_gdp_growth", "vdem_polyarchy")

CATEGORIES: tuple[Category, ...] = (
    Category(
        "political-instability", "regime-instability", "Political instability",
        "Is the government at risk of an unconstitutional or disorderly change of power?",
        (
            Indicator("coups_5y", "Coup attempts in the last five years", "powell-thyne", "verified-event", "event-based"),
            Indicator("last_coup", "Date of the most recent coup attempt", "powell-thyne", "verified-event", "event-based"),
            Indicator("polyarchy", "V-Dem electoral democracy index (0-1)", "vdem", "external-data", "annual (March)",
                      "middle values (hybrid regimes) carry most coup risk"),
            Indicator("sb_events_12m", "State-based armed-conflict events, last 12 months", "ucdp-ged", "verified-event", "monthly"),
            Indicator("gdp_growth", "Real GDP growth, %", "worldbank-wdi", "external-data", "annual (July)",
                      "lower = more risk"),
        ),
        (
            TargetSpec("PI-COUP", "country-year",
                       "At least one coup attempt (successful or failed, Powell and Thyne) in year y+1.",
                       ("coup_any_1y", "coup_n_5y", "coup_n_10y", "coup_years_since", "coup_success_10y",
                        "sb_any_y", "sb_log_events_y", "vdem_polyarchy", "vdem_polyarchy_sq", "vdem_polyarchy_d3",
                        "wb_log_pop", "wb_log_gdppc", "wb_gdp_growth"),
                       ("coup_any_1y", "coup_n_5y", "coup_n_10y", "coup_years_since"), "coup_any_1y", 0.10,
                       rule=("coup_n_5y", ">", 0)),
            TargetSpec("PI-COUP2", "country-year",
                       "Same outcome as PI-COUP, with protocol v1.1 early-warning features: leader tenure and "
                       "military background, regime type, coups in the region, time since the last election, "
                       "free and fair elections.",
                       ("coup_any_1y", "coup_n_5y", "coup_n_10y", "coup_years_since", "coup_success_10y",
                        "sb_any_y", "sb_log_events_y", "vdem_polyarchy", "vdem_polyarchy_sq", "vdem_polyarchy_d3",
                        "wb_log_pop", "wb_log_gdppc", "wb_gdp_growth", "leader_tenure", "leader_military",
                        "gwf_military", "gwf_personal", "gwf_party", "gwf_monarchy", "gwf_democracy",
                        "region_coups_2y", "years_since_election", "vdem_freefair"),
                       ("coup_any_1y", "coup_n_5y", "coup_n_10y", "coup_years_since"), "coup_any_1y", 0.10,
                       rule=("coup_n_5y", ">", 0), outcome="PI-COUP", protocol="1.1"),
        ),
        "Coup attempts are rare and cluster in countries with recent coups, hybrid regimes, low income and "
        "armed conflict. GIL monitors the verified coup record and the structural conditions, and runs a "
        "country-year model that must pass the Phase 3 protocol before any probability is shown.",
        ("Protest data: GDELT protest events are machine-coded and unverified; ACLED needs a licence.",
         "Coup data are updated by hand by the dataset authors, usually within weeks."),
    ),
    Category(
        "interstate-tensions", "armed-conflict", "Interstate tensions",
        "Is the country at risk of armed conflict with another state?",
        (
            Indicator("interstate_now", "Party to an interstate armed conflict (UCDP/PRIO), latest year", "ucdp-acd",
                      "verified-event", "annual (June)"),
            Indicator("interstate_10y", "Years in interstate armed conflict, last ten years", "ucdp-acd", "verified-event", "annual"),
            Indicator("milex", "Military expenditure, % of GDP (SIPRI via World Bank)", "worldbank-wdi", "external-data", "annual"),
            Indicator("sb_events_12m", "State-based armed-conflict events, last 12 months", "ucdp-ged", "verified-event", "monthly"),
        ),
        (
            TargetSpec("IS-WAR", "country-year",
                       "Primary or secondary party to an interstate armed conflict (UCDP/PRIO ACD type 2) in year y+1.",
                       ("inter_any_y", "inter_n_10y", "inter_years_since", "intra_any_y", "sb_log_events_y",
                        "wb_milex", "wb_log_pop", "wb_log_gdppc", "vdem_polyarchy"),
                       ("inter_any_y", "inter_n_10y", "inter_years_since"), "inter_any_y", 0.10,
                       rule=("inter_any_y", ">", 0)),
        ),
        "Interstate war is very rare and highly persistent, so the record of current and recent interstate "
        "conflict carries most of the signal. GIL pairs it with military burden and conflict activity, and "
        "writes analyst assessments for live crises rather than relying on a model.",
        ("Crisis-level tension below armed conflict (threats, mobilisation) is not in UCDP; it needs analyst "
         "monitoring of official statements.",),
    ),
    Category(
        "political-violence", "political-violence", "Terrorism and political violence",
        "Is violence by non-state groups, or against civilians, likely in the coming months?",
        (
            Indicator("ns_events_12m", "Non-state conflict events, last 12 months", "ucdp-ged", "verified-event", "monthly"),
            Indicator("os_events_12m", "One-sided violence events (against civilians), last 12 months", "ucdp-ged",
                      "verified-event", "monthly"),
            Indicator("os_fat_12m", "Civilian deaths in one-sided violence, last 12 months (best estimate)", "ucdp-ged",
                      "verified-event", "monthly"),
        ),
        (
            TargetSpec("PV-NS", "country-month",
                       "At least one UCDP GED non-state conflict event (type 2) in months t+1..t+3.",
                       ("ns_events_1", "ns_events_3", "ns_events_12", "ns_months_since", "os_events_12", "os_fat_12",
                        "sb_events_12", "sb_any_12", *STRUCT),
                       ("ns_events_1", "ns_events_3", "ns_events_12", "ns_months_since"), "ns_any_12", 0.30,
                       rule=("ns_any_12", ">", 0)),
            TargetSpec("PV-OS", "country-month",
                       "At least one UCDP GED one-sided violence event (type 3) in months t+1..t+3.",
                       ("os_events_1", "os_events_3", "os_events_12", "os_months_since", "os_fat_12", "ns_events_12",
                        "sb_events_12", "sb_any_12", *STRUCT),
                       ("os_events_1", "os_events_3", "os_events_12", "os_months_since"), "os_any_12", 0.30,
                       rule=("os_any_12", ">", 0)),
        ),
        "UCDP's verified event data cover violence between non-state groups and deliberate attacks on "
        "civilians, the core of terrorism and insurgent violence. Two monthly models are validated separately.",
        ("UCDP counts only organised violence with at least 25 deaths per year in a dyad, so isolated attacks "
         "can be missing.", "The Global Terrorism Database is not used: its licence does not allow republication."),
    ),
    Category(
        "economic-crises", "economic-disruption", "Economic and geopolitical crises",
        "Is the economy at risk of a severe contraction or an inflation crisis?",
        (
            Indicator("inflation", "Consumer-price inflation, %", "worldbank-wdi", "external-data", "annual (July)"),
            Indicator("gdp_growth", "Real GDP growth, %", "worldbank-wdi", "external-data", "annual (July)",
                      "lower = more risk"),
            Indicator("reserves", "Reserves in months of imports", "worldbank-wdi", "external-data", "annual",
                      "lower = more risk"),
            Indicator("current_account", "Current account balance, % of GDP", "worldbank-wdi", "external-data", "annual",
                      "lower = more risk"),
            Indicator("sanctions_un", "Subject to a UN Security Council sanctions regime (designations listed)",
                      "un-sanctions", "verified-event", "daily"),
            Indicator("sanctions_ofac", "US Treasury (OFAC) country sanctions programmes and listed designations",
                      "ofac-sdn", "verified-event", "daily"),
        ),
        (
            TargetSpec("EC-DIST", "country-year",
                       "Real GDP growth below -2% or consumer-price inflation above 20% in year y+1.",
                       ("dist_l1", "dist_n_5", "wb_gdp_growth", "wb_gdp_growth_d", "wb_log_infl", "wb_reserves_months",
                        "wb_current_account", "sb_any_y", "sb_log_events_y", "coup_any_1y", "vdem_polyarchy",
                        "wb_log_pop", "wb_log_gdppc"),
                       ("dist_l1", "dist_n_5"), "dist_l1", 0.30,
                       rule=("dist_l1", ">", 0)),
        ),
        "Macroeconomic distress is measured from World Bank data. Because those data arrive with a lag, the "
        "model looks two years ahead from the latest published year. Sanctions are monitored from the official "
        "lists, not modelled.",
        ("Global shocks (2009, 2020) hit many countries at once; a country model cannot foresee them.",
         "Energy-security monitoring needs a licensed price series; not yet included."),
    ),
    Category(
        "elections-democracy", "elections-backsliding", "Elections and democracy",
        "Are democratic institutions eroding, and which elections need watching?",
        (
            Indicator("polyarchy", "V-Dem electoral democracy index (0-1)", "vdem", "external-data", "annual (March)",
                      "lower = more risk"),
            Indicator("polyarchy_change_3y", "Change in the electoral democracy index over three years", "vdem",
                      "external-data", "annual", "falling = more risk"),
            Indicator("elections", "Scheduled national elections, each with its cited source (Wikipedia national "
                      "electoral calendar, CC BY-SA 4.0); not yet verified by GIL", "wikipedia-calendar",
                      "reported", "weekly"),
        ),
        (
            TargetSpec("EL-BACK", "country-year",
                       "The V-Dem electoral democracy index falls by 0.05 or more between year y-1 and year y+1.",
                       ("vdem_polyarchy", "vdem_polyarchy_sq", "vdem_polyarchy_d1", "vdem_polyarchy_d3",
                        "vdem_polyarchy_d5", "vdem_libdem", "back_l", "coup_n_5y", "sb_any_y", "wb_log_gdppc",
                        "wb_gdp_growth", "wb_log_pop"),
                       ("vdem_polyarchy_d1", "vdem_polyarchy_d3", "back_l"), "back_l", 0.30,
                       rule=("vdem_polyarchy_d1", "<=", -0.02)),
            TargetSpec("EL-BACK2", "country-year",
                       "Same outcome as EL-BACK, with protocol v1.1 features (free and fair elections and their "
                       "change, leader tenure, regime type, recent elections, regional backsliding) and a "
                       "calibrated model option.",
                       ("vdem_polyarchy", "vdem_polyarchy_sq", "vdem_polyarchy_d1", "vdem_polyarchy_d3",
                        "vdem_polyarchy_d5", "vdem_libdem", "back_l", "coup_n_5y", "sb_any_y", "wb_log_gdppc",
                        "wb_gdp_growth", "wb_log_pop", "vdem_freefair", "vdem_freefair_d3", "leader_tenure",
                        "gwf_personal", "gwf_democracy", "years_since_election", "region_back_share"),
                       ("vdem_polyarchy_d1", "vdem_polyarchy_d3", "back_l"), "back_l", 0.30,
                       rule=("vdem_polyarchy_d1", "<=", -0.02), outcome="EL-BACK", protocol="1.1"),
        ),
        "Democratic backsliding is measured with V-Dem's expert-coded index. Elections are tracked in a "
        "sourced calendar written by analysts; GIL does not forecast election results.",
        ("V-Dem is published once a year, so backsliding is seen with up to 15 months' delay.",),
    ),
)


def all_targets() -> list[tuple[Category, TargetSpec]]:
    return [(c, t) for c in CATEGORIES for t in c.targets]
