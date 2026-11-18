"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ButtonLink, Notice, PageHeader } from "@/components/ui";
import { api, ApiError, type Page } from "@/lib/api";
import { useSession } from "@/lib/session";
import type { Company } from "./types";

export default function CompanyList() {
  const { can } = useSession();
  const [companies, setCompanies] = useState<Company[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Page<Company>>("companies")
      .then((page) => setCompanies(page.results))
      .catch((failure) => setError(failure instanceof ApiError ? failure.message : "Could not load companies."));
  }, []);

  return (
    <>
      <PageHeader title="Company">
        {can("System Manager") && <ButtonLink href="/settings/company/new">New company</ButtonLink>}
      </PageHeader>
      {error && <Notice>{error}</Notice>}
      {companies === null && !error && <p className="text-muted" role="status">Loading…</p>}
      {companies?.length === 0 && <p className="text-muted">No company yet.</p>}
      {!!companies?.length && (
        <div className="overflow-x-auto rounded-lg border border-line bg-surface">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line text-xs uppercase tracking-wide text-muted">
              <tr>
                <th scope="col" className="px-4 py-3 font-medium">Name</th>
                <th scope="col" className="px-4 py-3 font-medium">GSTIN</th>
                <th scope="col" className="px-4 py-3 font-medium">Phone</th>
                <th scope="col" className="px-4 py-3 font-medium">Currency</th>
              </tr>
            </thead>
            <tbody>
              {companies.map((company) => (
                <tr key={company.id} className="border-b border-line last:border-0 hover:bg-background">
                  <td className="px-4 py-3">
                    <Link href={`/settings/company/${company.id}`} className="font-medium text-brand hover:underline">
                      {company.company_name}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{company.tax_registration_number}</td>
                  <td className="px-4 py-3">{company.contact_phone}</td>
                  <td className="px-4 py-3">{company.default_currency}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
