/**
 * The modules of the Research OS, in sidebar order.
 *
 * These mirror the navigation of version 1 (js/app.js at the repository root),
 * so the two versions stay recognisable side by side during the migration.
 * `phase` is the migration-plan phase that will build the module
 * (see docs/MIGRATION_PLAN.md).
 */

export type FeatureStatus = "functional" | "demonstration" | "needs-integration" | "planned";

export interface ModuleInfo {
  slug: string;
  label: string;
  /** SVG path data drawn in a 24×24 viewBox with a stroked, unfilled style. */
  icon: string;
  /** Short description shown on the module page. */
  summary: string;
  status: FeatureStatus;
  phase: string;
  /** Draw a separator line above this item in the sidebar. */
  separatorBefore?: boolean;
}

export const MODULES: readonly ModuleInfo[] = [
  {
    slug: "dashboard",
    label: "Dashboard",
    icon: '<rect x="3" y="3" width="7" height="9"/><rect x="14" y="3" width="7" height="5"/><rect x="14" y="12" width="7" height="9"/><rect x="3" y="16" width="7" height="5"/>',
    summary: "Overview of active projects, deadlines, forecasts and recent activity.",
    status: "planned",
    phase: "Phase 4.7",
  },
  {
    slug: "centre",
    label: "Intelligence centre",
    icon: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
    summary: "Global regions, themes and organisations, with links into profiles and events.",
    status: "planned",
    phase: "Phase 4.4",
  },
  {
    slug: "map",
    label: "World map",
    icon: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
    summary: "Natural Earth world map showing your own country profiles and events.",
    status: "planned",
    phase: "Phase 4.4",
  },
  {
    slug: "intel",
    label: "Intelligence workspace",
    icon: '<path d="M4 19V5M4 19h16M8 15l4-5 3 3 5-6"/>',
    summary: "Country and actor profiles, relationships, events, indicators and scenarios.",
    status: "planned",
    phase: "Phase 4.3",
  },
  {
    slug: "research",
    label: "Research",
    icon: '<path d="M4 4h12l4 4v12H4z"/><path d="M8 12h8M8 16h5"/>',
    summary: "Projects, notes, timeline and priorities.",
    status: "planned",
    phase: "Phase 4.1",
  },
  {
    slug: "library",
    label: "Library",
    icon: '<path d="M5 4v16M10 4v16M15 5l4 15"/>',
    summary:
      "Sources with Harvard (Cite Them Right) references; missing details are flagged, never invented.",
    status: "planned",
    phase: "Phase 4.2",
  },
  {
    slug: "theory",
    label: "Theory lab",
    icon: '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8 7l3 9M16 7l-3 9M8.5 6h7"/>',
    summary: "Apply IR frameworks to cases and compare their explanations.",
    status: "planned",
    phase: "Phase 4.5",
  },
  {
    slug: "forecast",
    label: "Conflict and forecasting",
    icon: '<path d="M3 20h18M6 16l4-6 4 3 5-8"/><circle cx="19" cy="5" r="1.5"/>',
    summary: "Forecast log, Brier scores and calibration, datasets and regression.",
    status: "planned",
    phase: "Phase 4.6",
  },
  {
    slug: "early",
    label: "Early Warning Centre",
    icon: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/>',
    summary:
      "Global probabilities of armed conflict in the next 30, 90 and 180 days, with evidence, alerts and validation. Built by the version 2.0 data pipeline.",
    status: "functional",
    phase: "Version 2.0",
  },
  {
    slug: "writing",
    label: "Writing studio",
    icon: '<path d="M4 20h4L19 9l-4-4L4 16z"/>',
    summary: "Structured drafts for essays, briefs and dissertation chapters.",
    status: "planned",
    phase: "Phase 4.7",
  },
  {
    slug: "assistant",
    label: "AI assistant",
    icon: '<rect x="4" y="5" width="16" height="12" rx="2"/><path d="M8 21h8M9 10h.01M15 10h.01M9 13h6"/>',
    summary:
      "Claude and OpenAI called from the server only. Until keys are added, the app says so instead of simulating answers.",
    status: "needs-integration",
    phase: "Phase 5",
  },
  {
    slug: "progress",
    label: "Progress",
    icon: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    summary: "Goals, skills and application milestones.",
    status: "planned",
    phase: "Phase 4.7",
  },
  {
    slug: "data",
    label: "Data and backup",
    icon: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    summary: "CSV and JSON import and export, full backup and restore, and import of version 1 backups.",
    status: "planned",
    phase: "Phase 3",
    separatorBefore: true,
  },
  {
    slug: "status",
    label: "Feature status",
    icon: '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>',
    summary: "What works, what is a demonstration, what needs an integration and what is planned.",
    status: "functional",
    phase: "Phase 1",
  },
];

export const STATUS_LABELS: Record<FeatureStatus, string> = {
  functional: "Functional",
  demonstration: "Demonstration",
  "needs-integration": "Needs integration",
  planned: "Planned",
};

export function getModule(slug: string): ModuleInfo {
  const found = MODULES.find((m) => m.slug === slug);
  if (!found) throw new Error(`Unknown module: ${slug}`);
  return found;
}
