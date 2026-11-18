"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Button, Field, Notice, PageHeader, Panel } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useSession } from "@/lib/session";
import type { Company } from "../types";

type Text = Exclude<keyof Company, "id" | "logo">;

// The form, section by section, in the order the Frappe build showed it.
const SECTIONS: { title: string; fields: { name: Text; label: string; help?: string; multiline?: boolean; type?: string; required?: boolean }[] }[] = [
  {
    title: "Details",
    fields: [
      { name: "company_name", label: "Company name", required: true },
      { name: "abbreviation", label: "Abbreviation", help: "Short code added to account names, e.g. KIS." },
      { name: "legal_entity", label: "Legal entity" },
      { name: "business_type", label: "Business type" },
      { name: "tax_registration_number", label: "GSTIN", help: "The company's PAN and state are read out of it." },
      { name: "default_currency", label: "Currency", required: true },
      { name: "country", label: "Country" },
      { name: "fiscal_year_start_date", label: "Fiscal year starts", type: "date" },
      { name: "fiscal_year_end_date", label: "Fiscal year ends", type: "date" },
    ],
  },
  {
    title: "Contact",
    fields: [
      { name: "registered_address", label: "Registered address", multiline: true, help: "Printed on every document." },
      { name: "contact_phone", label: "Phone" },
      { name: "contact_email", label: "Email", type: "email" },
    ],
  },
  {
    title: "Bank, printed on invoices and orders",
    fields: [
      { name: "bank_name", label: "Bank name" },
      { name: "bank_account_number", label: "Account number" },
      { name: "bank_branch", label: "Branch" },
      { name: "bank_ifsc", label: "IFSC code" },
    ],
  },
  {
    title: "Quotation",
    fields: [
      { name: "quotation_intro_title", label: "Introduction heading", help: "e.g. Working Ethics" },
      { name: "quotation_intro", label: "Introduction", multiline: true },
      { name: "quotation_terms", label: "Default terms and conditions", multiline: true, help: "One term per line, e.g. Freight: As actual paid by customer." },
    ],
  },
];

export default function CompanyForm() {
  const { id } = useParams<{ id: string }>();
  const isNew = id === "new";
  const router = useRouter();
  const { can } = useSession();
  const editable = can("System Manager");
  const [company, setCompany] = useState<Partial<Company> | null>(isNew ? { default_currency: "INR", country: "India" } : null);
  const [errors, setErrors] = useState<Record<string, string[]>>({});
  const [message, setMessage] = useState<{ tone: "danger" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!isNew) api<Company>(`companies/${id}`).then(setCompany).catch(() => setMessage({ tone: "danger", text: "This company could not be loaded." }));
  }, [id, isNew]);

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const logo = form.get("logo");
    if (logo instanceof File && logo.size === 0) form.delete("logo");
    setBusy(true);
    setMessage(null);
    setErrors({});
    try {
      const saved = await api<Company>(isNew ? "companies" : `companies/${id}`, { method: isNew ? "POST" : "PATCH", body: form });
      setCompany(saved);
      setMessage({ tone: "success", text: "Saved." });
      if (isNew) router.replace(`/settings/company/${saved.id}`);
    } catch (failure) {
      if (!(failure instanceof ApiError)) throw failure;
      setErrors(failure.fields);
      setMessage({ tone: "danger", text: failure.message });
    } finally {
      setBusy(false);
    }
  }

  if (!company) return message ? <Notice>{message.text}</Notice> : <p className="text-muted" role="status">Loading…</p>;

  return (
    <form onSubmit={save} className="max-w-4xl space-y-5">
      <PageHeader title={isNew ? "New company" : company.company_name ?? ""}>
        {editable && (
          <Button type="submit" disabled={busy}>
            {busy ? "Saving…" : "Save"}
          </Button>
        )}
      </PageHeader>
      {message && <Notice tone={message.tone}>{message.text}</Notice>}
      {SECTIONS.map((section) => (
        <Panel key={section.title} title={section.title}>
          <fieldset disabled={!editable} className="grid gap-4 sm:grid-cols-2">
            {section.fields.map((field) => (
              <Field
                key={field.name}
                {...field}
                className={field.multiline ? "sm:col-span-2" : ""}
                defaultValue={company[field.name] ?? ""}
                errors={errors[field.name]}
              />
            ))}
            {section.title.startsWith("Bank") && (
              <div className="sm:col-span-2">
                <label htmlFor="logo" className="mb-1 block text-sm font-medium">Logo</label>
                {company.logo && (
                  // eslint-disable-next-line @next/next/no-img-element -- an uploaded file of any size
                  <img src={company.logo.replace(/^https?:\/\/[^/]+/, "")} alt="Current logo" className="mb-2 max-h-12" />
                )}
                <input id="logo" name="logo" type="file" accept="image/*" className="block text-sm" />
                <p className="mt-1 text-xs text-muted">Printed at the top of invoices, orders and quotations.</p>
                {errors.logo?.map((error) => <p key={error} className="mt-1 text-xs text-danger">{error}</p>)}
              </div>
            )}
          </fieldset>
        </Panel>
      ))}
    </form>
  );
}
