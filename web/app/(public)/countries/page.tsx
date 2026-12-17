import type { Metadata } from "next";
import { CountryTable, type CountryRow } from "@/components/gil/CountryTable";
import { EvidenceTag, Freshness, ModelNotice, PageTitle } from "@/components/gil/ui";
import { COUNTRIES, REGIONS, levelFor } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Countries" };

export default function Countries() {
  const rows: CountryRow[] = COUNTRIES.map((c) => ({
    iso3: c.iso3,
    name: c.name,
    region: c.region,
    p30: c.forecasts["30"].p,
    p90: c.forecasts["90"].p,
    p180: c.forecasts["180"].p,
    ev12: c.indicators.sb_events_12_raw ?? 0,
    level: levelFor(c.forecasts["90"].p),
  }));
  return (
    <>
      <PageTitle
        title="Country intelligence"
        lead="Forecasts, recorded conflict events and structural indicators for every country the model covers."
      >
        <Freshness />
      </PageTitle>
      <ModelNotice compact />
      <p className="text-mut m-0 text-[14px]">
        <EvidenceTag kind="model" /> Probabilities of at least one UCDP state-based armed-conflict event in
        the window. Event counts are UCDP observations.
      </p>
      <CountryTable rows={rows} regions={REGIONS} />
    </>
  );
}
