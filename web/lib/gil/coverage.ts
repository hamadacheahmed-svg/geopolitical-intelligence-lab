/**
 * GIL's monitoring domains. Each domain is one entry here, so a new domain, model or data source is
 * added by editing this list (and, for live data, the pipeline), not by redesigning pages.
 *
 * status:
 *   live        data is collected automatically and shown on the site
 *   partial     some relevant data is collected, but there is no dedicated indicator set or model
 *   planned     nothing is collected yet; candidate sources are listed but NOT integrated or checked
 */
export type DomainStatus = "live" | "partial" | "planned";

export interface Domain {
  id: string;
  title: string;
  question: string;
  status: DomainStatus;
  /** What the site shows today for this domain, stated plainly. */
  today: string;
  /** Sources already in the pipeline that touch this domain. */
  integrated: string[];
  /** Candidate sources. Licence and access must be checked before any is integrated. */
  candidates: string[];
  model: string | null;
}

export const DOMAINS: readonly Domain[] = [
  {
    id: "armed-conflict",
    title: "Interstate tensions, military escalation and armed conflict",
    question: "Will organised armed conflict involving a state occur in this country in the coming months?",
    status: "live",
    today:
      "Monthly forecasts for 217 countries at 30, 90 and 180 days, observed UCDP events, alerts and a public evaluation record.",
    integrated: [
      "UCDP GED and Candidate Events",
      "World Bank WDI",
      "V-Dem (via Our World in Data)",
      "VIEWS (external comparison)",
      "GDELT (monitoring only)",
    ],
    candidates: [
      "ACLED (needs an account; redistribution restricted)",
      "UCDP Dyadic and interstate conflict data",
    ],
    model: "ew-cm-sb-1.0.0 (provisional)",
  },
  {
    id: "political-violence",
    title: "Terrorism, insurgencies and political violence",
    question: "Is non-state and one-sided violence rising in this country?",
    status: "partial",
    today:
      "UCDP non-state and one-sided violence events are shown on country pages. There is no separate model or alert for this domain.",
    integrated: ["UCDP GED and Candidate Events (types 2 and 3)"],
    candidates: ["ACLED", "Global Terrorism Database (licence to be checked)"],
    model: null,
  },
  {
    id: "regime-instability",
    title: "Coups, regime instability and political transitions",
    question: "How likely is an irregular change of government?",
    status: "planned",
    today: "Not monitored yet. V-Dem indices are shown as context only.",
    integrated: ["V-Dem (context only)"],
    candidates: [
      "Powell and Thyne coup dataset",
      "Cline Center Coup d'État Project",
      "Archigos leaders data",
    ],
    model: null,
  },
  {
    id: "economic-disruption",
    title: "Economic crises, sanctions and geopolitical disruption",
    question: "Is the country exposed to an economic shock that raises political risk?",
    status: "planned",
    today: "Not monitored yet. World Bank GDP indicators are shown as context only.",
    integrated: ["World Bank WDI (context only)"],
    candidates: ["IMF data portal", "UN and national sanctions lists", "Global Sanctions Data Base"],
    model: null,
  },
  {
    id: "elections-backsliding",
    title: "Elections, democratic backsliding and institutional instability",
    question: "Are democratic institutions weakening, and which elections carry risk?",
    status: "planned",
    today: "Not monitored yet. V-Dem electoral and liberal democracy indices are shown as context only.",
    integrated: ["V-Dem (context only)"],
    candidates: ["V-Dem episodes data (ERT)", "NELDA elections data", "IFES ElectionGuide"],
    model: null,
  },
];

export const DOMAIN_STATUS_LABEL: Record<DomainStatus, string> = {
  live: "Live",
  partial: "Partial",
  planned: "Planned",
};
