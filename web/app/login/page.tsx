import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/components/LoginForm";

export const metadata: Metadata = { title: "Sign in · Geopolitical Intelligence Lab" };

export default function LoginPage() {
  return (
    <main className="grid min-h-full place-items-center p-4">
      <section
        aria-labelledby="login-title"
        className="border-line bg-panel flex w-full max-w-[420px] flex-col gap-5 rounded-xl border p-6"
      >
        <header>
          <h1 id="login-title" className="text-[26px] leading-tight font-semibold">
            Sign in
          </h1>
          <p className="text-mut mt-1 mb-0">Geopolitical Intelligence Lab · Research OS</p>
        </header>
        <Suspense fallback={<p className="text-mut m-0">Loading…</p>}>
          <LoginForm />
        </Suspense>
        <p className="text-dim m-0 text-[13px]">
          No password needed: you receive a one-time link by email. Only approved email addresses can sign in.
        </p>
      </section>
    </main>
  );
}
