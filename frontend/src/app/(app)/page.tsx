"use client";

import { useEffect, useState } from "react";
import { ButtonLink, PageHeader, Panel } from "@/components/ui";
import { api, type Page } from "@/lib/api";
import { useSession } from "@/lib/session";
import type { Company } from "./settings/company/types";

export default function Home() {
  const { user, can } = useSession();
  const [companies, setCompanies] = useState<Company[] | null>(null);

  useEffect(() => {
    api<Page<Company>>("companies").then((page) => setCompanies(page.results));
  }, []);

  return (
    <>
      <PageHeader title={`Welcome, ${user?.full_name}`} />
      <Panel>
        {companies === null ? (
          <p className="text-muted" role="status">Loading…</p>
        ) : companies.length === 0 ? (
          <div className="space-y-3">
            <p>No company is set up yet. Its name, address, GSTIN and bank details print on every document.</p>
            {can("System Manager") ? (
              <ButtonLink href="/settings/company/new">Set up the company</ButtonLink>
            ) : (
              <p className="text-muted">Ask a System Manager to set it up.</p>
            )}
          </div>
        ) : (
          <p>
            Working for <strong>{companies.map((company) => company.company_name).join(", ")}</strong>. Your roles:{" "}
            {user?.roles.length ? user.roles.join(", ") : "none yet"}.
          </p>
        )}
      </Panel>
    </>
  );
}
