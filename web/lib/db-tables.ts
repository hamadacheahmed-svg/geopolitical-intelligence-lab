/**
 * The database tables created by supabase/migrations, with the version 1 collection each one replaces.
 * A unit test checks that this list and the migration files stay in step.
 */
export interface DbTable {
  table: string;
  label: string;
  v1: string;
}

export const DB_TABLES: readonly DbTable[] = [
  { table: "projects", label: "Projects", v1: "projects" },
  { table: "sources", label: "Library sources", v1: "sources" },
  { table: "profiles", label: "Country and organisation profiles", v1: "countries" },
  { table: "datasets", label: "Datasets", v1: "datasets" },
  { table: "targets", label: "Forecast questions", v1: "targets" },
  { table: "notes", label: "Notes", v1: "notes" },
  { table: "timeline", label: "Timeline", v1: "timeline" },
  { table: "priorities", label: "Priorities", v1: "priorities" },
  { table: "actors", label: "Actors", v1: "actors" },
  { table: "events", label: "Events", v1: "events" },
  { table: "relationships", label: "Relationships", v1: "relations" },
  { table: "indicators", label: "Indicators", v1: "indicators" },
  { table: "scenarios", label: "Scenarios", v1: "scenarios" },
  { table: "models", label: "Models", v1: "models" },
  { table: "documents", label: "Documents", v1: "documents" },
  { table: "goals", label: "Goals", v1: "goals" },
  { table: "risks", label: "Risks", v1: "risks" },
  { table: "theory_applications", label: "Theory applications", v1: "theoryapps" },
  { table: "ai_saves", label: "Saved AI answers", v1: "aisaves" },
  { table: "activity_log", label: "Activity log", v1: "meta (activity)" },
  { table: "settings", label: "Settings", v1: "meta" },
];
