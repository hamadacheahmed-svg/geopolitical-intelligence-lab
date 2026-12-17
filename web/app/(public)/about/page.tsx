import type { Metadata } from "next";
import Link from "next/link";
import { PageTitle, Panel } from "@/components/gil/ui";

export const metadata: Metadata = { title: "About GIL" };

export default function About() {
  return (
    <>
      <PageTitle
        title="About the Geopolitical Intelligence Lab"
        lead="GIL is an independent research project that monitors armed conflict and political instability, forecasts risk with transparent models, and publishes its own analysis free of charge."
      />
      <Panel title="Mission">
        <p className="m-0 text-[14px]">
          To give researchers, analysts, journalists, policymakers and NGOs free, honest early warning of
          political violence and instability: evidence they can check, forecasts whose accuracy is measured in
          public, and analysis that states what it knows, what it infers and how sure it is.
        </p>
      </Panel>
      <Panel title="Scope">
        <p className="m-0 text-[14px]">
          GIL&apos;s planned coverage has five areas: armed conflict and escalation; terrorism, insurgency and
          political violence; coups and regime instability; economic crises and sanctions; and elections and
          democratic backsliding. Today only armed conflict is monitored with a forecasting model. See{" "}
          <Link href="/coverage">coverage and roadmap</Link>.
        </p>
      </Panel>
      <Panel title="Who runs GIL">
        <p className="m-0 text-[14px]">
          GIL was founded by, and is run by, a University of Sussex student as an independent personal
          project. The University does not fund, sponsor or endorse it. GIL has no external funding. Full
          details are in the <Link href="/transparency">funding and interests register</Link>.
        </p>
      </Panel>
      <Panel title="What GIL is not">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            Not a government body or a university unit, and not affiliated with the data providers whose data
            it uses.
          </li>
          <li>Not a news service: it analyses reporting and data; it does not report from the field.</li>
          <li>
            Not an operational forecasting service yet: its model is provisional and has no live track record.
          </li>
        </ul>
      </Panel>
      <Panel title="How GIL works">
        <ul className="m-0 flex list-disc flex-col gap-1 pl-5 text-[14px]">
          <li>
            An automated pipeline collects public data every week, scores the model and publishes forecasts
            and alerts.
          </li>
          <li>
            Everything published follows the <Link href="/standards">editorial and evidence standards</Link>{" "}
            and the <Link href="/methodology">forecasting methodology</Link>.
          </li>
          <li>
            Free to use, with no account. Follow new alerts and publications through the{" "}
            <a href="/feed.xml">RSS feed</a> or reuse the data through the{" "}
            <Link href="/sources">open data API</Link>.
          </li>
        </ul>
      </Panel>
    </>
  );
}
