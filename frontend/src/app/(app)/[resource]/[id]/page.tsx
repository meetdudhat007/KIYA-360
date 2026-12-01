"use client";

import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { LinkSelect } from "@/components/link-select";
import { Button, Notice, PageHeader, Panel } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useMeta, type FieldMeta, type Row } from "@/lib/meta";
import { labelOf } from "@/lib/resources";

const HIDDEN = new Set(["id", "display", "created_at", "updated_at"]);
const input =
  "block w-full min-h-10 rounded-md border border-line bg-surface px-3 py-2 text-sm placeholder:text-muted disabled:bg-background aria-invalid:border-danger";

function Control({ name, field, row, disabled, errors }: { name: string; field: FieldMeta; row: Partial<Row>; disabled: boolean; errors?: string[] }) {
  const value = row[name];
  const describedBy = [field.help_text && `${name}-help`, errors?.length && `${name}-error`].filter(Boolean).join(" ") || undefined;
  const shared = { id: name, name, disabled, "aria-invalid": errors?.length ? true : undefined, "aria-describedby": describedBy, required: field.required };

  if (field.read_only) return <p className="min-h-10 py-2 text-sm">{String(value ?? "") || "—"}</p>;
  if (field.related)
    return (
      <LinkSelect name={name} related={field.related} value={(value as number) ?? null} display={(row[`${name}_display`] as string) ?? null}
        disabled={disabled} required={field.required} invalid={!!errors?.length} describedBy={describedBy} />
    );
  if (field.type === "boolean")
    return <input type="checkbox" {...shared} required={false} defaultChecked={!!value} className="size-5 accent-brand" />;
  if (field.choices)
    return (
      <select {...shared} defaultValue={(value as string) ?? ""} className={input}>
        {!field.required && <option value="">—</option>}
        {field.choices.map((choice) => (
          <option key={choice.value} value={choice.value}>{choice.display_name}</option>
        ))}
      </select>
    );
  if (field.type === "file upload" || field.type === "image upload")
    return (
      <div>
        {/* eslint-disable-next-line @next/next/no-img-element -- an uploaded file of any size */}
        {typeof value === "string" && value && <img src={value.replace(/^https?:\/\/[^/]+/, "")} alt="Current file" className="mb-2 max-h-12" />}
        <input type="file" {...shared} required={false} className="block text-sm" />
      </div>
    );
  if (field.multiline) return <textarea rows={4} {...shared} defaultValue={(value as string) ?? ""} className={input} />;
  const type = { integer: "number", decimal: "number", float: "number", email: "email", url: "url", date: "date", time: "time", datetime: "datetime-local" }[field.type] ?? "text";
  return (
    <input type={type} step={type === "number" ? "any" : undefined} maxLength={field.max_length} {...shared}
      defaultValue={type === "datetime-local" ? String(value ?? "").slice(0, 16) : ((value as string) ?? "")} className={input} />
  );
}

// Any record type's form: fields, sections and permissions come from the server.
export default function RecordForm() {
  const { resource, id } = useParams<{ resource: string; id: string }>();
  const isNew = id === "new";
  const router = useRouter();
  const justSaved = useSearchParams().get("saved") === "1";
  const { meta, error: metaError } = useMeta(resource);
  const [row, setRow] = useState<Partial<Row> | null>(isNew ? {} : null);
  const [version, setVersion] = useState(0);
  const [errors, setErrors] = useState<Record<string, string[]>>({});
  const [message, setMessage] = useState<{ tone: "danger" | "success"; text: string } | null>(justSaved ? { tone: "success", text: "Saved." } : null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!isNew) api<Row>(`${resource}/${id}`).then(setRow).catch(() => setMessage({ tone: "danger", text: "This record could not be loaded." }));
  }, [resource, id, isNew]);

  if (metaError) return <Notice>{metaError}</Notice>;
  if (!meta || !row) return message ? <Notice>{message.text}</Notice> : <p className="text-muted" role="status">Loading…</p>;

  // A new record starts from the model's defaults, such as Is active ticked.
  const values: Partial<Row> = isNew
    ? { ...Object.fromEntries(Object.entries(meta.fields).filter(([, field]) => field.default !== undefined).map(([name, field]) => [name, field.default])), ...row }
    : row;
  const names = Object.keys(meta.fields).filter((name) => !HIDDEN.has(name) && !(isNew && meta.fields[name].read_only));
  const sections = meta.fieldsets ?? [{ title: "", fields: names }];

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    for (const [name, field] of Object.entries(meta!.fields)) {
      if (field.read_only) continue;
      if (field.type === "boolean") form.set(name, form.has(name) ? "true" : "false");
      const file = form.get(name);
      if (file instanceof File && file.size === 0) form.delete(name);
    }
    setBusy(true);
    setMessage(null);
    setErrors({});
    try {
      const saved = await api<Row>(isNew ? resource : `${resource}/${id}`, { method: isNew ? "POST" : "PATCH", body: form });
      if (isNew) return router.replace(`/${resource}/${saved.id}?saved=1`);
      setRow(saved);
      setVersion(version + 1);
      setMessage({ tone: "success", text: "Saved." });
    } catch (failure) {
      if (!(failure instanceof ApiError)) throw failure;
      setErrors(failure.fields);
      setMessage({ tone: "danger", text: failure.message });
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Delete ${row!.display}? This cannot be undone.`)) return;
    try {
      await api(`${resource}/${id}`, { method: "DELETE" });
      router.replace(`/${resource}`);
    } catch (failure) {
      setMessage({ tone: "danger", text: failure instanceof ApiError ? failure.message : "Could not delete." });
    }
  }

  const title = isNew ? `New ${(labelOf(resource) ?? meta.title).replace(/s$/, "")}` : String(row.display ?? "");

  return (
    <form key={version} onSubmit={save} className="max-w-4xl space-y-5" noValidate>
      <PageHeader title={title}>
        {meta.can_write && !isNew && (
          <Button type="button" variant="secondary" onClick={remove}>Delete</Button>
        )}
        {meta.can_write && <Button type="submit" disabled={busy}>{busy ? "Saving…" : "Save"}</Button>}
      </PageHeader>
      {message && <Notice tone={message.tone}>{message.text}</Notice>}
      {sections.map((section) => (
        <Panel key={section.title || "fields"} title={section.title || undefined}>
          <fieldset disabled={!meta.can_write} className="grid gap-4 sm:grid-cols-2">
            {section.fields.filter((name) => names.includes(name)).map((name) => {
              const field = meta.fields[name];
              return (
                <div key={name} className={field.multiline ? "sm:col-span-2" : ""}>
                  <label htmlFor={name} className="mb-1 block text-sm font-medium">
                    {field.label}
                    {field.required && !field.read_only && <span className="text-danger"> *</span>}
                  </label>
                  <Control name={name} field={field} row={values} disabled={!meta.can_write} errors={errors[name]} />
                  {field.help_text && <p id={`${name}-help`} className="mt-1 text-xs text-muted">{field.help_text}</p>}
                  {errors[name]?.map((error) => (
                    <p key={error} id={`${name}-error`} className="mt-1 text-xs text-danger">{error}</p>
                  ))}
                </div>
              );
            })}
          </fieldset>
        </Panel>
      ))}
    </form>
  );
}
