import type { Metadata } from "next";
import Link from "next/link";
import { PageTitle, Panel } from "@/components/gil/ui";
import { DATA, INCONSISTENT_COUNT, MATERIALLY_INCONSISTENT_COUNT, pct } from "@/lib/gil/data";

export const metadata: Metadata = { title: "Forecasting methodology" };

export default function Methodology() {
  const m = DATA.meta;
  return (
    <>
      <PageTitle
        title="Forecasting methodology"
        lead={`How model ${m.modelVersion} produces forecasts and alerts, how it is tested, and where it is known to be weak.`}
      />
      <Panel title="1. What is forecast">
        <p className="m-0 text-[14px]">{m.targetDefinition}</p>
        <p className="text-mut mt-2 mb-0 text-[14px]">
          This is a deliberately narrow, verifiable target: any state-based armed-conflict event, not
          escalation, intensity, coups or other instability. A high probability says conflict events are
          likely, not that a crisis is new or worsening.
        </p>
      </Panel>
      <Panel title="2. Data">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            Conflict history (UCDP GED and Candidate Events): counts, deaths and recency of organised
            violence.
          </li>
          <li>
            Structural indicators: World Bank population, GDP per capita, growth, infant mortality; V-Dem
            democracy indices.
          </li>
          <li>
            Monitoring only, not model inputs: GDELT machine-coded news events and VIEWS forecasts (external
            comparison).
          </li>
        </ul>
        <p className="text-mut mt-2 mb-0 text-[14px]">
          Full list, licences and last collection times: <Link href="/sources">data sources</Link>.
        </p>
      </Panel>
      <Panel title="3. Model and validation">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            Gradient-boosted trees (XGBoost), compared every run with a logistic regression and two baselines.
          </li>
          <li>
            Rolling-origin validation: for each test year from 2012, the model is trained only on earlier
            months and scored on that year. No information from the test year is used in training.
          </li>
          <li>
            Scores: Brier score, log loss, ROC and precision-recall AUC, calibration by probability band;
            reported separately for ongoing conflicts and for new onsets. Results:{" "}
            <Link href="/performance">track record</Link>.
          </li>
          <li>Uncertainty: {m.uncertaintyMethod}.</li>
        </ul>
      </Panel>
      <Panel title="4. Alerts">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>Warning: 90-day probability ≥ {pct(m.thresholds.warning)}.</li>
          <li>
            Watch: 90-day probability from {pct(m.thresholds.watch)} to below {pct(m.thresholds.warning)}.
          </li>
          <li>
            Observed onset: UCDP records a state-based event after 12 months without any (observation, not
            forecast).
          </li>
          <li>
            Thresholds are fixed in configuration, versioned with the model, and changed only with a
            documented decision. Every alert is archived unchanged.
          </li>
        </ul>
      </Panel>
      <Panel title="5. Known limitations">
        <ul className="m-0 flex list-disc flex-col gap-2 pl-5 text-[14px]">
          <li>
            <b>Persistence.</b> Most of the model&apos;s accuracy comes from predicting that existing
            conflicts continue. It rarely gives a high probability to a new conflict.
          </li>
          <li>
            <b>Horizon inconsistency.</b> In the current run, {INCONSISTENT_COUNT} of {DATA.countries.length}{" "}
            countries have a 180-day probability below the 90-day one ({MATERIALLY_INCONSISTENT_COUNT} by one
            percentage point or more). GIL&apos;s investigation links the larger cases to a World Bank
            indicator (infant mortality) missing for all countries in the latest months. A fix is prepared but
            not yet applied to the published model.
          </li>
          <li>
            <b>Lead time.</b> Windows start the day after the data cutoff, but forecasts are published several
            weeks later because of UCDP&apos;s release cycle, so part of each window has passed on
            publication.
          </li>
          <li>
            <b>Preliminary data.</b> Recent months use UCDP Candidate Events, which UCDP may revise.
          </li>
          <li>
            <b>Geography.</b> UCDP assigns events to countries by its own coding; for example, events in Gaza
            and the West Bank are assigned to Israel in this target.
          </li>
          <li>
            <b>Calibration criterion.</b> The model does not meet GIL&apos;s strict calibration criterion for
            operational use, so it is labelled provisional.
          </li>
        </ul>
      </Panel>
      <Panel title="6. Changes to the model">
        <p className="m-0 text-[14px]">
          Experimental work is kept separate from the published model. A new model version is published only
          after out-of-sample evaluation against the current version and baselines, a documented decision and
          a version number change. Earlier forecasts stay in the archive under the version that produced them.
        </p>
      </Panel>
    </>
  );
}
