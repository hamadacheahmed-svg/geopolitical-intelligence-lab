"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { isSupabaseConfigured } from "@/lib/supabase/env";

type State = { kind: "loading" } | { kind: "signed-in"; email: string } | { kind: "signed-out" };

/** Sidebar footer: who is signed in, with links to the account page and to sign out. */
export function AccountStatus() {
  const [state, setState] = useState<State>({ kind: "loading" });

  useEffect(() => {
    if (!isSupabaseConfigured) return;
    const supabase = createClient();
    supabase.auth.getUser().then(({ data }) => {
      setState(data.user ? { kind: "signed-in", email: data.user.email ?? "" } : { kind: "signed-out" });
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      setState(
        session?.user ? { kind: "signed-in", email: session.user.email ?? "" } : { kind: "signed-out" },
      );
    });
    return () => sub.subscription.unsubscribe();
  }, []);

  if (!isSupabaseConfigured) {
    return (
      <p className="m-0" data-testid="account-status">
        <i className="bg-dim mr-1.5 inline-block h-2 w-2 rounded-full" />
        Not connected to a database
      </p>
    );
  }

  if (state.kind !== "signed-in") {
    return (
      <p className="m-0" data-testid="account-status">
        <i className="bg-dim mr-1.5 inline-block h-2 w-2 rounded-full" />
        {state.kind === "loading" ? "Checking sign-in…" : "Not signed in"}
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-1.5" data-testid="account-status">
      <p className="m-0 break-all">
        <i className="bg-ok mr-1.5 inline-block h-2 w-2 rounded-full" />
        {state.email}
      </p>
      <div className="flex gap-3">
        <Link href="/account">Account</Link>
        <form action="/auth/signout" method="post">
          <button type="submit" className="text-accink cursor-pointer underline">
            Sign out
          </button>
        </form>
      </div>
    </div>
  );
}
