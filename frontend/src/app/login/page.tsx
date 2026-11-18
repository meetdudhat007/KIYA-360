"use client";

import Image from "next/image";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Button, Field, Notice } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useSession } from "@/lib/session";

function SignInForm() {
  const router = useRouter();
  const next = useSearchParams().get("next");
  const { refresh } = useSession();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api("auth/login", {
        method: "POST",
        body: { email: form.get("email"), password: form.get("password") },
      });
      await refresh();
      // Only ever go back to a page of this app, never to another site.
      router.replace(next?.startsWith("/") && !next.startsWith("//") ? next : "/");
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : "Could not reach the server. Try again.");
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4" noValidate={false}>
      {error && <Notice>{error}</Notice>}
      <Field label="Email" name="email" type="email" autoComplete="username" required autoFocus />
      <Field label="Password" name="password" type="password" autoComplete="current-password" required />
      <Button type="submit" disabled={busy} className="w-full">
        {busy ? "Signing in…" : "Sign in"}
      </Button>
    </form>
  );
}

export default function LoginPage() {
  return (
    <main className="flex flex-1 items-center justify-center px-4 py-12">
      <div className="w-full max-w-sm rounded-lg border border-line bg-surface p-8">
        <div className="mb-6 flex items-center gap-3">
          <Image src="/knit360-logo.svg" alt="" width={36} height={36} />
          <div>
            <h1 className="text-lg font-semibold">KNIT 360</h1>
            <p className="text-sm text-muted">Sign in to continue</p>
          </div>
        </div>
        <Suspense>
          <SignInForm />
        </Suspense>
      </div>
    </main>
  );
}
