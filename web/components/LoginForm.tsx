"use client";

import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { WORKSPACE_HOME, safeNextPath } from "@/lib/auth-paths";
import { createClient } from "@/lib/supabase/client";
import { isSupabaseConfigured } from "@/lib/supabase/env";

type Status =
  | { kind: "idle" }
  | { kind: "sending" }
  | { kind: "sent"; email: string }
  | { kind: "error"; message: string };

const ERRORS: Record<string, string> = {
  "link-invalid": "That sign-in link has expired or was already used. Ask for a new one below.",
  "no-code": "That sign-in link was incomplete. Ask for a new one below.",
};

/** Explain Supabase errors in plain English. */
function explain(message: string): string {
  const m = message.toLowerCase();
  if (m.includes("signups not allowed") || m.includes("user not found"))
    return "This email address is not approved for this lab. Check the spelling, or use the address you were invited with.";
  if (m.includes("rate limit") || m.includes("security purposes"))
    return "Too many sign-in emails were requested. Wait a minute, then try again.";
  if (m.includes("invalid") && m.includes("email")) return "Enter a valid email address.";
  return `Sign-in failed: ${message}`;
}

export function LoginForm() {
  const params = useSearchParams();
  const linkError = params.get("error");
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState<Status>(
    linkError
      ? { kind: "error", message: ERRORS[linkError] ?? "Sign-in failed. Ask for a new link." }
      : { kind: "idle" },
  );

  if (!isSupabaseConfigured) {
    return (
      <p role="status" className="border-warn/50 text-warn m-0 rounded-lg border p-3">
        Sign-in is not available yet: this copy of the app is not connected to a database.
      </p>
    );
  }

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const address = email.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(address)) {
      setStatus({ kind: "error", message: "Enter a valid email address." });
      return;
    }
    setStatus({ kind: "sending" });
    const next = safeNextPath(params.get("next"));
    const callback = new URL("/auth/callback", window.location.origin);
    if (next !== WORKSPACE_HOME) callback.searchParams.set("next", next);
    const { error } = await createClient().auth.signInWithOtp({
      email: address,
      // Only people already added in Supabase can sign in; nobody can create an account from this page.
      options: { shouldCreateUser: false, emailRedirectTo: callback.toString() },
    });
    setStatus(error ? { kind: "error", message: explain(error.message) } : { kind: "sent", email: address });
  }

  if (status.kind === "sent") {
    return (
      <div role="status" className="flex flex-col gap-2">
        <p className="m-0 font-medium">Check your email.</p>
        <p className="text-mut m-0">
          We sent a sign-in link to <b className="text-ink">{status.email}</b>. Open it on this device and in
          this browser. The link works once and expires after an hour.
        </p>
        <button
          type="button"
          onClick={() => setStatus({ kind: "idle" })}
          className="text-accink mt-2 self-start underline"
        >
          Use a different email
        </button>
      </div>
    );
  }

  return (
    <form onSubmit={onSubmit} noValidate className="flex flex-col gap-3">
      <label htmlFor="email" className="font-medium">
        Email address
      </label>
      <input
        id="email"
        type="email"
        autoComplete="email"
        required
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        aria-describedby={status.kind === "error" ? "login-error" : undefined}
        aria-invalid={status.kind === "error"}
        className="border-line2 bg-panel2 text-ink focus:border-acc min-h-11 rounded-lg border px-3 outline-none"
      />
      {status.kind === "error" && (
        <p id="login-error" role="alert" className="text-bad m-0 text-[14px]">
          {status.message}
        </p>
      )}
      <button
        type="submit"
        disabled={status.kind === "sending"}
        className="bg-acc2 hover:bg-acc min-h-11 rounded-lg px-4 font-medium text-white disabled:opacity-60"
      >
        {status.kind === "sending" ? "Sending…" : "Email me a sign-in link"}
      </button>
    </form>
  );
}
