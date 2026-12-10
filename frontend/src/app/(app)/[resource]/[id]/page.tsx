"use client";

import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Activity } from "@/components/activity";
import { LinkSelect } from "@/components/link-select";
import { RelatedList } from "@/components/related-list";
import { newKey, TableEditor, type TableRow } from "@/components/table-editor";
import { Button, Notice, PageHeader, Panel } from "@/components/ui";
import { api, ApiError } from "@/lib/api";
import { useMeta, type FieldMeta, type Row } from "@/lib/meta";
import { labelOf } from "@/lib/resources";

const HIDDEN = new Set(["id", "display", "created_at", "updated_at", "status"]);
const input =
  "block w-full min-h-10 rounded-md border border-line bg-surface px-3 py-2 text-sm placeholder:text-muted disabled:bg-background aria-invalid:border-danger";

type Action = { name: string; label: string };
type Record_ = Partial<Row> & {
  allowed_next?: string[];
  actions?: Action[];
  can_write?: boolean;
  can_move?: boolean;
  status?: string;
  warnings?: string[];
  info_panels?: { title: string; lines: string[] }[];
};

function isTable(field: FieldMeta) {
  return !!field.child?.children;
}

function Control({ name, field, row, disabled, errors }: { name: string; field: FieldMeta; row: Record_; disabled: boolean; errors?: string[] }) {
  const value = row[name];
  const describedBy = [field.help_text && `${name}-help`, errors?.length && `${name}-error`].filter(Boolean).join(" ") || undefined;
  const shared = { id: name, name, disabled, "aria-invalid": errors?.length ? true : undefined, "aria-describedby": describedBy, required: field.required };
  // A field may narrow its choices for this record, e.g. a lead's Stage Detail.
  const narrowed = row[`${name}_options`] as string[] | undefined;
  const choices = narrowed ? field.choices?.filter((choice) => narrowed.includes(String(choice.value))) : field.choices;

  if (field.read_only) return <p className="min-h-10 py-2 text-sm">{String(row[`${name}_display`] ?? value ?? "") || "—"}</p>;
  if (field.related)
    return (
      <LinkSelect name={name} related={field.related} value={(value as number) ?? null} display={(row[`${name}_display`] as string) ?? null}
        disabled={disabled} required={field.required} invalid={!!errors?.length} describedBy={describedBy} />
    );
  if (field.type === "boolean")
    return <input type="checkbox" {...shared} required={false} defaultChecked={!!value} className="size-5 accent-brand" />;
  if (choices)
    return (
      <select {...shared} defaultValue={(value as string) ?? ""} className={input}>
        {!field.required && <option value="">—</option>}
        {choices.map((choice) => (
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

// The form's plain fields as JSON: empty means "none" for anything but text.
function readForm(form: FormData, fields: Record<string, FieldMeta>) {
  const body: Record<string, unknown> = {};
  for (const [name, field] of Object.entries(fields)) {
    if (field.read_only || isTable(field) || HIDDEN.has(name)) continue;
    if (field.type === "boolean") body[name] = form.has(name);
    else if (form.has(name)) {
      const value = String(form.get(name) ?? "");
      const text = ["string", "email", "url"].includes(field.type) || (field.choices && !field.required);
      body[name] = value === "" && !text ? null : value;
    }
  }
  return body;
}

// A new form opened from another record carries it in the address, e.g.
// /tasks/new?lead=5&lead_display=... from a lead's tasks.
function prefill(params: URLSearchParams, fields: Record<string, FieldMeta>) {
  const values: Record<string, unknown> = {};
  for (const [key, value] of params.entries()) {
    const field = fields[key.replace(/_display$/, "")];
    if (!field) continue;
    values[key] = field.related && !key.endsWith("_display") ? Number(value) : value;
  }
  return values;
}

// Any record type's form: fields, sections, rows, status and permissions
// all come from the server.
export default function RecordForm() {
  const { resource, id } = useParams<{ resource: string; id: string }>();
  const isNew = id === "new";
  const router = useRouter();
  const params = useSearchParams();
  const justSaved = params.get("saved") === "1";
  const { meta, error: metaError } = useMeta(resource);
  const [row, setRow] = useState<Record_ | null>(isNew ? {} : null);
  const [tables, setTables] = useState<Record<string, TableRow[]>>({});
  const [version, setVersion] = useState(0);
  const [errors, setErrors] = useState<Record<string, string[]>>({});
  const [message, setMessage] = useState<{ tone: "danger" | "success"; text: string } | null>(justSaved ? { tone: "success", text: "Saved." } : null);
  const [busy, setBusy] = useState(false);

  function load(record: Record_) {
    setRow(record);
    setTables(
      Object.fromEntries(
        Object.entries(record)
          .filter(([, value]) => Array.isArray(value) && value.every((item) => item && typeof item === "object"))
          .map(([key, value]) => [key, (value as Record<string, unknown>[]).map((item) => ({ ...item, _key: newKey() }))]),
      ),
    );
    setVersion((current) => current + 1);
  }

  useEffect(() => {
    if (!isNew) api<Record_>(`${resource}/${id}`).then(load).catch(() => setMessage({ tone: "danger", text: "This record could not be loaded." }));
  }, [resource, id, isNew]);

  if (metaError) return <Notice>{metaError}</Notice>;
  if (!meta || !row) return message ? <Notice>{message.text}</Notice> : <p className="text-muted" role="status">Loading…</p>;

  const canWrite = isNew ? meta.can_write : (row.can_write ?? meta.can_write);
  // A new record starts from the model's defaults, such as Is active ticked.
  const values: Record_ = isNew
    ? { ...Object.fromEntries(Object.entries(meta.fields).filter(([, field]) => field.default !== undefined).map(([name, field]) => [name, field.default])), ...meta.new_options, ...prefill(params, meta.fields), ...row }
    : row;
  const names = Object.keys(meta.fields).filter((name) => !HIDDEN.has(name) && !(isNew && meta.fields[name].read_only));
  const sections = meta.fieldsets ?? [
    { title: "", fields: names.filter((name) => !isTable(meta.fields[name])) },
    ...names.filter((name) => isTable(meta.fields[name])).map((name) => ({ title: meta.fields[name].label, fields: [name] })),
  ];

  async function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const hasFile = [...form.values()].some((value) => value instanceof File && value.size > 0);
    let body: FormData | Record<string, unknown>;
    if (hasFile) {
      for (const [name, field] of Object.entries(meta!.fields)) {
        if (field.type === "boolean" && !field.read_only) form.set(name, form.has(name) ? "true" : "false");
        const file = form.get(name);
        if (file instanceof File && file.size === 0) form.delete(name);
      }
      body = form;
    } else {
      body = readForm(form, meta!.fields);
      for (const [name, rows] of Object.entries(tables)) {
        if (meta!.fields[name] && !meta!.fields[name].read_only) body[name] = rows.map(({ _key, ...rest }) => (void _key, rest));
      }
    }
    setBusy(true);
    setMessage(null);
    setErrors({});
    try {
      const saved = await api<Record_>(isNew ? resource : `${resource}/${id}`, { method: isNew ? "POST" : "PATCH", body });
      if (isNew) return router.replace(`/${resource}/${saved.id}?saved=1`);
      load(saved);
      setMessage({ tone: "success", text: "Saved." });
    } catch (failure) {
      if (!(failure instanceof ApiError)) throw failure;
      setErrors(failure.fields);
      setMessage({ tone: "danger", text: failure.message });
    } finally {
      setBusy(false);
    }
  }

  async function post(path: string, body: Record<string, unknown> = {}) {
    setBusy(true);
    setMessage(null);
    try {
      const result = await api<Record_ & { redirect?: string }>(`${resource}/${id}/${path}`, { method: "POST", body });
      if (result.redirect) return router.push(result.redirect);
      load(result);
      setMessage({ tone: "success", text: "Done." });
    } catch (failure) {
      setMessage({ tone: "danger", text: failure instanceof ApiError ? Object.values(failure.fields)[0]?.[0] ?? failure.message : "Could not do that." });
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

  const title = isNew ? `New ${(labelOf(resource) ?? meta.title).replace(/s$/, "").replace(/^My /, "")}` : String(row.display ?? "");

  return (
    <form key={version} onSubmit={save} className="max-w-5xl space-y-5" noValidate>
      <PageHeader title={title}>
        {meta.printable && !isNew && (
          <a href={`/api/${resource}/${id}/print`} target="_blank" rel="noopener"
            className="inline-flex min-h-10 items-center rounded-md border border-line bg-surface px-4 text-sm font-medium hover:bg-background">
            Print
          </a>
        )}
        {canWrite && !isNew && <Button type="button" variant="secondary" onClick={remove}>Delete</Button>}
        {canWrite && <Button type="submit" disabled={busy}>{busy ? "Saving…" : "Save"}</Button>}
      </PageHeader>
      {message && <Notice tone={message.tone}>{message.text}</Notice>}
      {!!row.warnings?.length && (
        <div role="status" className="rounded-md border border-amber-500 px-3 py-2 text-sm text-amber-700 dark:text-amber-400">
          {row.warnings.map((warning) => <p key={warning}>Note: {warning}</p>)}
        </div>
      )}
      {row.info_panels?.map((panel) => (
        <Panel key={panel.title} title={panel.title}>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {panel.lines.map((line) => <li key={line}>{line}</li>)}
          </ul>
        </Panel>
      ))}

      {meta.has_status && !isNew && (
        <Panel>
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-sm text-muted">Status</span>
            <span className="rounded-full bg-brand/10 px-3 py-1 text-sm font-medium text-brand">{row.status}</span>
            {(row.can_move ?? canWrite) && !!row.allowed_next?.length && (
              <>
                <span className="text-sm text-muted">Move to</span>
                {row.allowed_next.map((to) => (
                  <Button key={to} type="button" variant="secondary" disabled={busy} onClick={() => post("transition", { to })}>{to}</Button>
                ))}
              </>
            )}
            {row.actions?.map((action) => (
              <Button key={action.name} type="button" disabled={busy} onClick={() => post(action.name)}>{action.label}</Button>
            ))}
          </div>
        </Panel>
      )}

      {sections.map((section) => (
        <Panel key={section.title || "fields"} title={section.title || undefined}>
          <fieldset disabled={!canWrite} className="grid gap-4 sm:grid-cols-2">
            {section.fields.filter((name) => names.includes(name)).map((name) => {
              const field = meta.fields[name];
              if (isTable(field))
                return (
                  <div key={name} className="sm:col-span-2">
                    <TableEditor name={name} label={field.label} columns={field.child!.children!} rows={tables[name] ?? []}
                      onChange={(rows) => setTables({ ...tables, [name]: rows })} disabled={!canWrite} errors={errors[name]} />
                    {Array.isArray(errors[name]) && typeof errors[name][0] === "string" && (
                      <p className="mt-1 text-xs text-danger">{errors[name][0]}</p>
                    )}
                  </div>
                );
              return (
                <div key={name} className={field.multiline ? "sm:col-span-2" : ""}>
                  <label htmlFor={name} className="mb-1 block text-sm font-medium">
                    {field.label}
                    {field.required && !field.read_only && <span className="text-danger"> *</span>}
                  </label>
                  <Control name={name} field={field} row={values} disabled={!canWrite} errors={errors[name]} />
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

      {!isNew &&
        meta.related_lists.map((list) => (
          <RelatedList key={list.route} {...list} parentId={id} parentDisplay={String(row.display ?? "")} />
        ))}
      {!isNew && <Activity recordType={meta.record_type} recordId={id} refresh={version} />}
    </form>
  );
}
