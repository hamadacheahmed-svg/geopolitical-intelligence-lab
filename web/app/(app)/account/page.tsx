import type { Metadata } from "next";
import { Suspense } from "react";
import { StatusBadge } from "@/components/StatusBadge";
import { DB_TABLES } from "@/lib/db-tables";
import { isSupabaseConfigured } from "@/lib/supabase/env";
import { createClient } from "@/lib/supabase/server";

export const metadata: Metadata = { title: "Account · Geopolitical Intelligence Lab" };

async function DatabaseCheck() {
  if (!isSupabaseConfigured) {
    return <p className="text-mut m-0">This copy of the app is not connected to a database.</p>;
  }
  const supabase = await createClient();
  const { data: auth } = await supabase.auth.getUser();
  const counts = await Promise.all(
    DB_TABLES.map(async (t) => {
      const { count, error } = await supabase.from(t.table).select("*", { count: "exact", head: true });
      return { ...t, count, error: error?.message };
    }),
  );
  const failed = counts.filter((c) => c.error);

  return (
    <div className="flex flex-col gap-4">
      <p className="m-0">
        Signed in as <b>{auth.user?.email ?? "unknown"}</b>.
      </p>
      {failed.length === 0 ? (
        <p role="status" className="text-ok m-0">
          Database connected: all {counts.length} tables are reachable, and you can only see your own records.
        </p>
      ) : (
        <p role="alert" className="text-bad m-0">
          {failed.length} of {counts.length} tables could not be read. If you have not yet run the database
          setup in Supabase (SQL Editor), that is the cause.
        </p>
      )}
      <div className="border-line overflow-x-auto rounded-lg border">
        <table className="w-full border-collapse text-left text-[15px]">
          <thead className="bg-panel2 text-mut">
            <tr>
              <th scope="col" className="px-4 py-2.5 font-medium">
                Record type
              </th>
              <th scope="col" className="px-4 py-2.5 font-medium">
                Your records
              </th>
              <th scope="col" className="px-4 py-2.5 font-medium">
                Version 1 name
              </th>
            </tr>
          </thead>
          <tbody>
            {counts.map((c) => (
              <tr key={c.table} className="border-line bg-panel border-t">
                <th scope="row" className="px-4 py-2 font-medium">
                  {c.label}
                </th>
                <td className="px-4 py-2">
                  {c.error ? <span className="text-bad">Not reachable</span> : c.count}
                </td>
                <td className="text-mut px-4 py-2">{c.v1}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default function AccountPage() {
  return (
    <section aria-labelledby="account-title" className="flex flex-col gap-5">
      <header className="flex flex-wrap items-center gap-3">
        <h1 id="account-title" className="text-[clamp(26px,3vw,34px)] leading-tight font-semibold">
          Account and database
        </h1>
        <StatusBadge status="functional" />
      </header>
      <p className="text-mut max-w-[70ch]">
        Your records are stored in your own Supabase database. Row-level security means each signed-in person
        can read and change only their own records. Importing your version 1 data arrives in phase 3.
      </p>
      <Suspense fallback={<p className="text-mut m-0">Checking the database…</p>}>
        <DatabaseCheck />
      </Suspense>
    </section>
  );
}
