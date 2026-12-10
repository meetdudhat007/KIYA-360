"use client";

// Any record type's form, in Frappe's form markup (form/form.js, layout.js,
// section.js, column.js): the page head with the indicator and the status
// buttons of business_status.bundle.js, the old DocType's tabs, sections and
// columns, the sidebar, and the activity timeline below.

import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Control, fieldtype, Grid, newKey, type GridRow, type Values } from "@/components/frappe/controls";
import { Alert, Dialog, MenuDropdown, Page, useCrumbs, When, type MenuItem } from "@/components/frappe/desk";
import { Icon } from "@/components/frappe/icon";
import { Timeline } from "@/components/frappe/timeline";
import { slug } from "@/components/frappe/workspace";
import { RelatedList } from "@/components/related-list";
import { api, ApiError } from "@/lib/api";
import { useMeta, type FieldMeta, type LayoutSection, type Meta } from "@/lib/meta";
import { labelOf } from "@/lib/resources";

const HIDDEN = new Set(["id", "display", "created_at", "updated_at", "status", "created_by", "updated_by", "code"]);

type Step = { status: string; locks: boolean; terminal: boolean; is_forward: boolean };
type Action = { name: string; label: string };
type Record_ = Values & {
  id?: number;
  display?: string;
  status?: string;
  allowed_next?: string[];
  next_steps?: Step[];
  actions?: Action[];
  can_write?: boolean;
  can_move?: boolean;
  warnings?: string[];
  info_panels?: { title: string; lines: string[] }[];
  created_at?: string;
  updated_at?: string;
  created_by_display?: string;
  updated_by_display?: string;
};

function isTable(field: FieldMeta) {
  return !!field.child?.children;
}

// frappe.get_indicator for a form: Not Saved, then the docstatus of a
// submittable record (from the status that locks it), else enabled/disabled.
function indicatorOf(meta: Meta, record: Record_, dirty: boolean, isNew: boolean) {
  if (dirty || isNew) return { label: "Not Saved", colour: "orange" };
  const layout = meta.layout;
  if (layout?.is_submittable && record.status) {
    if (record.status === "Cancelled") return { label: "Cancelled", colour: "red" };
    if ((layout as { status_flow?: { locking: string[] } }).status_flow?.locking.includes(record.status)) return { label: "Submitted", colour: "blue" };
    return { label: "Draft", colour: "red" };
  }
  if ("enabled" in record) return record.enabled ? { label: "Enabled", colour: "blue" } : { label: "Disabled", colour: "grey" };
  if ("disabled" in record) return record.disabled ? { label: "Disabled", colour: "grey" } : { label: "Enabled", colour: "blue" };
  return null;
}

// The form's plain fields as JSON: empty means "none" for anything but text.
function body(values: Values, fields: Record<string, FieldMeta>, tables: Record<string, GridRow[]>) {
  const out: Record<string, unknown> = {};
  for (const [name, field] of Object.entries(fields)) {
    if (field.read_only || HIDDEN.has(name)) continue;
    if (isTable(field)) {
      out[name] = (tables[name] ?? []).map(({ _key, ...rest }) => (void _key, rest));
      continue;
    }
    if (!(name in values)) continue;
    const value = values[name];
    if (value instanceof File) continue;
    const text = ["string", "email", "url"].includes(field.type) || (field.choices && !field.required);
    out[name] = (value === "" || value === undefined) && !text ? null : (value ?? (text ? "" : null));
  }
  return out;
}

// A new form opened from another record carries it in the address, e.g.
// /tasks/new?lead=5&lead_display=... from a lead's tasks.
function prefill(params: URLSearchParams, fields: Record<string, FieldMeta>) {
  const values: Values = {};
  for (const [key, value] of params.entries()) {
    const field = fields[key.replace(/_display$/, "")];
    if (!field) continue;
    values[key] = field.related && !key.endsWith("_display") ? Number(value) : value;
  }
  return values;
}

// The old DocType's layout, or one section of everything when there is none.
function layoutOf(meta: Meta, names: string[]): { label: string; sections: LayoutSection[] }[] {
  if (meta.layout?.tabs.length) return meta.layout.tabs;
  if (meta.fieldsets) return [{ label: "", sections: meta.fieldsets.map((set) => ({ label: set.title, columns: [{ fields: set.fields }] })) }];
  return [
    {
      label: "",
      sections: [
        { columns: [{ fields: names.filter((name) => !isTable(meta.fields[name])) }] },
        ...names.filter((name) => isTable(meta.fields[name])).map((name) => ({ columns: [{ fields: [name] }] })),
      ],
    },
  ];
}

function Section({ section, children, hasError }: { section: LayoutSection; children: React.ReactNode; hasError: boolean }) {
  const [collapsed, setCollapsed] = useState(!!section.collapsible && !hasError);
  return (
    <div className={`row form-section card-section${section.hide_border ? " hide-border" : ""}${collapsed ? " collapsed" : ""}`}>
      {section.label && (
        <div className={`section-head${section.collapsible ? " collapsible" : ""}${collapsed ? " collapsed" : ""}`}
          role={section.collapsible ? "button" : undefined} onClick={() => section.collapsible && setCollapsed(!collapsed)}>
          {section.label}
          <span className="ml-2 collapse-indicator mb-1">
            {section.collapsible && <Icon name={collapsed ? "es-line-down" : "es-line-up"} size="sm" />}
          </span>
        </div>
      )}
      {section.description && <div className="col-sm-12 form-section-description">{section.description}</div>}
      <div className={`section-body${collapsed ? " hide" : ""}`}>{children}</div>
    </div>
  );
}

export default function RecordForm() {
  const { resource, id } = useParams<{ resource: string; id: string }>();
  const isNew = id === "new";
  const router = useRouter();
  const params = useSearchParams();
  const { meta, error: metaError } = useMeta(resource);
  const [record, setRecord] = useState<Record_ | null>(isNew ? {} : null);
  // What the person has typed; until then the record (or a new one's defaults).
  const [edited, setEdited] = useState<Values | null>(null);
  const [tables, setTables] = useState<Record<string, GridRow[]>>({});
  const [dirty, setDirty] = useState(false);
  const [version, setVersion] = useState(0);
  const [errors, setErrors] = useState<Record<string, unknown>>({});
  const [message, setMessage] = useState<string>("");
  const [alert, setAlert] = useState<{ text: string; colour: string } | null>(params.get("saved") === "1" ? { text: "Saved", colour: "green" } : null);
  const [busy, setBusy] = useState(false);
  const [tab, setTab] = useState(0);
  const [confirm, setConfirm] = useState<Step | null>(null);
  const [reason, setReason] = useState("");

  const load = useCallback((data: Record_) => {
    setRecord(data);
    setEdited(null);
    setTables(
      Object.fromEntries(
        Object.entries(data)
          .filter(([, value]) => Array.isArray(value) && value.every((item) => item && typeof item === "object"))
          .map(([key, value]) => [key, (value as Values[]).map((item) => ({ ...item, _key: newKey() }))]),
      ),
    );
    setDirty(false);
    setVersion((current) => current + 1);
  }, []);

  useEffect(() => {
    if (!isNew) api<Record_>(`${resource}/${id}`).then(load).catch(() => setMessage("This record could not be loaded."));
  }, [resource, id, isNew, load]);

  // A new record starts from the model's defaults, such as Is active ticked.
  const values: Values = useMemo(
    () =>
      edited ??
      (isNew && meta
        ? {
            ...Object.fromEntries(Object.entries(meta.fields).filter(([, field]) => field.default !== undefined).map(([name, field]) => [name, field.default])),
            ...meta.new_options,
            ...prefill(params, meta.fields),
          }
        : (record ?? {})),
    [edited, isNew, meta, params, record],
  );

  const doctype = meta?.layout?.doctype ?? labelOf(resource) ?? meta?.title ?? "";
  const moduleName = meta?.layout?.module;
  const titleField = meta?.layout?.title_field;
  const title = isNew ? `New ${doctype}` : String((titleField && values[titleField]) || record?.display || "");
  useCrumbs([
    ...(moduleName ? [{ label: moduleName, href: `/workspace/${slug(moduleName)}` }] : []),
    { label: doctype, href: `/${resource}` },
    ...(isNew ? [] : [{ label: String(record?.code ?? record?.display ?? id) }]),
  ]);

  const save = useCallback(async () => {
    if (!meta) return;
    const files = Object.entries(values).filter(([, value]) => value instanceof File);
    let payload: FormData | Record<string, unknown> = body(values, meta.fields, tables);
    if (files.length) {
      const form = new FormData();
      for (const [key, value] of Object.entries(payload)) if (!Array.isArray(value)) form.set(key, value === null ? "" : String(value));
      for (const [key, file] of files) form.set(key, file as File);
      payload = form;
    }
    setBusy(true);
    setMessage("");
    setErrors({});
    try {
      const saved = await api<Record_>(isNew ? resource : `${resource}/${id}`, { method: isNew ? "POST" : "PATCH", body: payload });
      if (isNew) return router.replace(`/${resource}/${saved.id}?saved=1`);
      load(saved);
      setAlert({ text: "Saved", colour: "green" });
    } catch (failure) {
      if (!(failure instanceof ApiError)) throw failure;
      setErrors(failure.fields);
      setMessage(failure.message);
    } finally {
      setBusy(false);
    }
  }, [meta, values, tables, isNew, resource, id, router, load]);

  // Ctrl + S saves, as in Frappe.
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
        event.preventDefault();
        if (dirty || isNew) save();
      }
    };
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, [dirty, isNew, save]);

  async function post(path: string, payload: Record<string, unknown> = {}, done?: string) {
    setBusy(true);
    setMessage("");
    try {
      const result = await api<Record_ & { redirect?: string }>(`${resource}/${id}/${path}`, { method: "POST", body: payload });
      if (result.redirect) {
        setAlert({ text: done ?? "Done", colour: "green" });
        return router.push(result.redirect);
      }
      load(result);
      setAlert({ text: done ?? "Done", colour: "green" });
    } catch (failure) {
      setMessage(failure instanceof ApiError ? (Object.values(failure.fields)[0] as string[] | undefined)?.[0] ?? failure.message : "Could not do that.");
    } finally {
      setBusy(false);
      setConfirm(null);
      setReason("");
    }
  }

  async function remove() {
    if (!window.confirm(`Permanently delete ${title}?`)) return;
    try {
      await api(`${resource}/${id}`, { method: "DELETE" });
      router.replace(`/${resource}`);
    } catch (failure) {
      setMessage(failure instanceof ApiError ? failure.message : "Could not delete.");
    }
  }

  if (metaError) return <div className="container page-body"><div className="form-message red"><div>{metaError}</div></div></div>;
  if (!meta || !record) return message ? <div className="container page-body"><div className="form-message red"><div>{message}</div></div></div> : null;

  const canWrite = isNew ? meta.can_write : (record.can_write ?? meta.can_write);
  const canMove = !isNew && (record.can_move ?? canWrite);
  const names = Object.keys(meta.fields).filter((name) => !HIDDEN.has(name) && !(isNew && meta.fields[name].read_only));
  const tabs = layoutOf(meta, names);
  const placed = new Set(tabs.flatMap((entry) => entry.sections.flatMap((section) => section.columns.flatMap((column) => column.fields))));
  // Fields the old DocType did not have still need a place on the form.
  const extra = names.filter((name) => !placed.has(name));
  if (extra.length && meta.layout) tabs[tabs.length - 1].sections.push({ columns: [{ fields: extra }] });
  const helpIcon = doctype === "KNIT 360 Lead";
  const steps = record.next_steps ?? [];
  const forward = !dirty ? steps.find((step) => step.is_forward) : undefined;
  const setField = (name: string, value: unknown, extra_: Values = {}) => {
    setEdited({ ...values, [name]: value, ...extra_ });
    setDirty(true);
  };

  const menu: MenuItem[] = [
    ...(meta.printable && !isNew ? [{ label: "Print", onClick: () => window.open(`/api/${resource}/${id}/print`, "_blank", "noopener") }] : []),
    ...(!isNew ? [{ label: "Reload", onClick: () => api<Record_>(`${resource}/${id}`).then(load) }] : []),
    ...(meta.can_write ? [{ label: `New ${doctype}`, href: `/${resource}/new` }] : []),
    ...(canWrite && !isNew ? [{ label: "Delete", onClick: remove }] : []),
  ];

  const customActions = !isNew && canMove && !dirty && (
    <>
      {record.actions?.map((action) => (
        <button key={action.name} className="btn btn-primary ellipsis btn-sm" disabled={busy} onClick={() => post(action.name, {}, `${action.label} done`)}>
          {action.label}
        </button>
      ))}
      {steps.filter((step) => step !== forward).map((step) => (
        <button key={step.status} className="btn btn-default ellipsis btn-sm" disabled={busy} onClick={() => (step.locks || step.terminal ? setConfirm(step) : post("transition", { to: step.status }, `Now ${step.status}`))}>
          {step.status}
        </button>
      ))}
    </>
  );

  const actions = (
    <>
      {meta.printable && !isNew && (
        <span className="page-icon-group hidden-xs hidden-sm">
          <a className="text-muted btn btn-default icon-btn" title="Print" href={`/api/${resource}/${id}/print`} target="_blank" rel="noopener">
            <Icon name="printer" />
          </a>
        </span>
      )}
      <MenuDropdown items={menu} />
      {canWrite && (dirty || isNew || !forward) && (
        <button className="btn btn-primary btn-sm primary-action" disabled={busy} onClick={save}>
          <span className="hidden-xs">Save</span>
        </button>
      )}
      {forward && canMove && (
        <button className="btn btn-primary btn-sm primary-action" disabled={busy}
          onClick={() => (forward.locks || forward.terminal ? setConfirm(forward) : post("transition", { to: forward.status }, `Now ${forward.status}`))}>
          {forward.status}
        </button>
      )}
    </>
  );

  const sidebar = !isNew ? (
    <div className="form-sidebar overlay-sidebar hidden-xs hidden-sm">
      <ul className="list-unstyled sidebar-menu text-muted">
        {record.updated_at && (
          <li className="modified-by">
            {record.updated_by_display || record.created_by_display || "Someone"} edited this · <When at={record.updated_at} />
          </li>
        )}
        {record.created_at && (
          <li className="created-by">
            {record.created_by_display || "Someone"} created this · <When at={record.created_at} />
          </li>
        )}
      </ul>
    </div>
  ) : null;

  const endOfLife = !isNew && meta.has_status && !steps.length && !!record.status;
  const fieldErrors = (name: string) => (Array.isArray(errors[name]) && typeof (errors[name] as unknown[])[0] === "string" ? (errors[name] as string[]) : undefined);

  return (
    <Page route={`Form/${doctype}/${isNew ? "new" : id}`} title={title} indicator={indicatorOf(meta, record, dirty, isNew)}
      customActions={customActions} actions={actions} sidebar={sidebar}
      footer={!isNew ? <Timeline key={version} recordType={meta.record_type} recordId={id} refresh={version} typed={helpIcon}
        created={record.created_at ? { by: record.created_by_display || "Someone", at: record.created_at } : undefined} /> : undefined}>
      <div className="form-layout" key={version}>
        <div className="form-message-container">
          {message && <div className="form-message red"><div>{message}</div></div>}
          {record.warnings?.map((warning) => <div key={warning} className="form-message yellow"><div>{warning}</div></div>)}
          {endOfLife && (
            <div className="form-message blue">
              <div>This {doctype.replace("KNIT 360 ", "")} has reached the end of its life. Nothing further happens to it.</div>
            </div>
          )}
        </div>
        {tabs.length > 1 && (
          <div className="form-tabs-list">
            <ul className="nav form-tabs" id="form-tabs" role="tablist">
              {tabs.map((entry, index) => (
                <li key={index} className="nav-item">
                  <a className={`nav-link${index === tab ? " active" : ""}`} role="tab" aria-selected={index === tab} href="#"
                    onClick={(event) => {
                      event.preventDefault();
                      setTab(index);
                    }}>
                    {entry.label || "Details"}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        )}
        <div className="form-page">
          <div className={tabs.length > 1 ? "form-tab-content tab-content" : undefined}>
            {tabs.map((entry, index) => (
              <div key={index} className={tabs.length > 1 ? `tab-pane fade${index === tab ? " show active" : ""}` : undefined} hidden={tabs.length > 1 && index !== tab}>
                {entry.sections.map((section, sectionIndex) => {
                  const columns = section.columns
                    .map((column) => ({ ...column, fields: column.fields.filter((name) => names.includes(name)) }))
                    .filter((column) => column.fields.length);
                  if (!columns.length) return null;
                  const span = columns.length === 5 ? 20 : Math.floor(12 / Math.max(section.columns.length, 1));
                  const hasError = columns.some((column) => column.fields.some((name) => errors[name]));
                  return (
                    <Section key={`${version}-${sectionIndex}`} section={section} hasError={hasError}>
                      {columns.map((column, columnIndex) => (
                        <div key={columnIndex} className={`form-column col-sm-${span}`}>
                          {column.label && <label className="column-label">{column.label}</label>}
                          <form onSubmit={(event) => event.preventDefault()}>
                            {column.fields.map((name) => {
                              const field = meta.fields[name];
                              const layoutField = meta.layout?.fields[name];
                              if (layoutField?.hidden) return null;
                              if (isTable(field))
                                return (
                                  <Grid key={name} name={name} label={layoutField?.label ?? field.label} description={layoutField?.description}
                                    columns={field.child!.children!} layout={meta.child_layouts[name]} rows={tables[name] ?? []} required={!!layoutField?.reqd}
                                    onChange={(rows) => {
                                      setTables({ ...tables, [name]: rows });
                                      setDirty(true);
                                    }}
                                    readOnly={!canWrite} errors={errors[name]} />
                                );
                              return (
                                <Control key={name} name={name} field={field} layoutField={layoutField} values={values} onChange={setField}
                                  readOnly={!canWrite} errors={fieldErrors(name)} helpIcon={helpIcon && fieldtype(field, layoutField) !== "Table"} />
                              );
                            })}
                          </form>
                        </div>
                      ))}
                    </Section>
                  );
                })}
              </div>
            ))}
          </div>
          {!isNew && record.info_panels?.map((panel) => (
            <div key={panel.title} className="row form-section card-section">
              <div className="section-head">{panel.title}</div>
              <div className="section-body">
                <div className="form-column col-sm-12">
                  <ul className="list-unstyled">
                    {panel.lines.map((line) => <li key={line}>{line}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          ))}
          {!isNew && meta.related_lists.map((list) => (
            <RelatedList key={list.route} {...list} parentId={id} parentDisplay={String(record.display ?? "")} />
          ))}
        </div>
      </div>
      {confirm && (
        confirm.terminal ? (
          <Dialog title={`Move to ${confirm.status}?`} primary={`Move to ${confirm.status}`} busy={busy}
            onPrimary={() => post("transition", { to: confirm.status, reason }, `Now ${confirm.status}`)} onClose={() => setConfirm(null)}>
            <div className="frappe-control" data-fieldtype="Small Text" data-fieldname="reason">
              <div className="form-group">
                <div className="clearfix"><label className="control-label" htmlFor="move-reason">Reason (optional)</label></div>
                <div className="control-input-wrapper">
                  <div className="control-input">
                    <textarea id="move-reason" className="input-with-feedback form-control" style={{ height: 150 }} value={reason} onChange={(event) => setReason(event.target.value)} />
                  </div>
                  <p className="help-box small text-muted">Recorded against this change in the status history.</p>
                </div>
              </div>
            </div>
          </Dialog>
        ) : (
          <Dialog title="Confirm" primary="Yes" secondary="No" busy={busy} onPrimary={() => post("transition", { to: confirm.status }, `Now ${confirm.status}`)} onClose={() => setConfirm(null)}>
            <div className="frappe-confirm-message">Move this to {confirm.status}? Its lines can no longer be changed after this.</div>
          </Dialog>
        )
      )}
      {alert && <Alert message={alert.text} colour={alert.colour} onClose={() => setAlert(null)} />}
    </Page>
  );
}
