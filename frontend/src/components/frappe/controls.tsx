"use client";

// Form fields in Frappe's control markup (form/controls/*.js): the
// .frappe-control wrapper with its label, input and help box, and the
// child-table grid (form/grid.js, grid_row.js). Values are held by the form
// page; each control reports changes up.

import { useState } from "react";
import { LinkSelect } from "@/components/link-select";
import { formatCurrency, formatNumber, userDate, userDatetime } from "@/lib/frappe";
import type { FieldMeta, Layout, LayoutField } from "@/lib/meta";
import { Icon } from "./icon";

export type Values = Record<string, unknown>;

const HORIZONTAL = ["Data", "Link", "Select", "Int", "Float", "Currency", "Percent", "Date", "Datetime", "Time", "Phone", "Password", "Read Only", "Duration", "Autocomplete", "Dynamic Link"];
const NUMERIC = ["Int", "Float", "Currency", "Percent"];

// The Frappe fieldtype of a field: the old DocType's, else from Django's description.
export function fieldtype(field: FieldMeta | undefined, layoutField?: LayoutField) {
  if (layoutField?.fieldtype) return layoutField.fieldtype;
  if (!field) return "Data";
  if (field.child?.children) return "Table";
  if (field.related) return "Link";
  if (field.choices) return "Select";
  return (
    {
      boolean: "Check", date: "Date", datetime: "Datetime", time: "Time", integer: "Int", decimal: "Float", float: "Float",
      "file upload": "Attach", "image upload": "Attach Image", email: "Data",
    }[field.type] ?? (field.multiline ? "Small Text" : "Data")
  );
}

export function formatted(type: string, field: FieldMeta | undefined, values: Values, name: string): string {
  const value = values[name];
  if (value === null || value === undefined || value === "") return "";
  if (field?.related) return String(values[`${name}_display`] ?? value);
  if (field?.choices) return field.choices.find((choice) => choice.value === value)?.display_name ?? String(value);
  if (type === "Date") return userDate(String(value));
  if (type === "Datetime") return userDatetime(String(value));
  if (type === "Currency") return formatCurrency(value);
  if (type === "Float" || type === "Percent") return formatNumber(value);
  if (type === "Check") return value ? "Yes" : "No";
  return String(value);
}

type ControlProps = {
  name: string;
  field: FieldMeta;
  layoutField?: LayoutField;
  values: Values;
  onChange: (name: string, value: unknown, extra?: Values) => void;
  readOnly: boolean;
  errors?: string[];
  // KNIT 360 Lead shows descriptions behind an outline "i" (field_help.bundle.js).
  helpIcon?: boolean;
};

function InfoIcon({ label, text }: { label: string; text: string }) {
  const [open, setOpen] = useState(false);
  return (
    <span className="knit-field-info text-muted" role="button" tabIndex={0} aria-label={`About ${label}`} style={{ position: "relative" }}
      onMouseEnter={() => setOpen(true)} onMouseLeave={() => setOpen(false)} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)}>
      <svg className="icon icon-sm" viewBox="0 0 20 20" aria-hidden="true" style={{ fill: "none", stroke: "currentColor" }}>
        <circle cx="10" cy="10" r="7" />
        <path d="M10 9.25v4.5" strokeLinecap="round" />
        <circle cx="10" cy="6.6" r="0.4" style={{ fill: "currentColor" }} />
      </svg>
      {open && (
        <div className="popover fade bs-popover-top show" role="tooltip" style={{ position: "absolute", bottom: "100%", left: -100, width: 220 }}>
          <div className="popover-body">{text}</div>
        </div>
      )}
    </span>
  );
}

export function Control({ name, field, layoutField, values, onChange, readOnly, errors, helpIcon }: ControlProps) {
  const type = fieldtype(field, layoutField);
  const label = layoutField?.label ?? field.label;
  const description = layoutField?.description ?? field.help_text;
  const required = !!(layoutField?.reqd || field.required);
  const locked = readOnly || !!field.read_only || type === "Read Only";
  const value = values[name];
  const shown = formatted(type, field, values, name);
  const bold = layoutField?.bold ? " bold" : "";
  const hasError = errors?.length ? " has-error" : "";
  const help = description && !helpIcon ? <p className="help-box small text-muted">{description}</p> : <p className="help-box small text-muted" />;

  // A read-only field with nothing in it is not shown (base_control.js).
  if (locked && (value === null || value === undefined || value === "") && type !== "Check") return null;

  if (type === "Check") {
    return (
      <div className={`frappe-control${hasError}`} data-fieldtype="Check" data-fieldname={name} title={name}>
        <div className="checkbox">
          <label>
            <span className="input-area">
              <input type="checkbox" autoComplete="off" className="input-with-feedback" data-fieldtype="Check" data-fieldname={name}
                checked={!!value} disabled={locked} onChange={(event) => onChange(name, event.target.checked)} />
            </span>
            <span className="label-area">{label}</span>
            {helpIcon && description && <InfoIcon label={label} text={description} />}
          </label>
          {help}
        </div>
      </div>
    );
  }

  let input: React.ReactNode = null;
  if (!locked) {
    const common = {
      className: `input-with-feedback form-control${bold}`,
      "data-fieldtype": type,
      "data-fieldname": name,
      id: name,
      "aria-invalid": errors?.length ? true : undefined,
    } as const;
    if (field.related) {
      input = (
        <LinkSelect key={`${name}-${values[name] ?? ""}`} name={name} related={field.related} value={(value as number) ?? null}
          display={(values[`${name}_display`] as string) ?? null} required={required} invalid={!!errors?.length} className={`input-with-feedback form-control${bold}`}
          onChange={(id, display) => onChange(name, id, { [`${name}_display`]: display })} />
      );
    } else if (type === "Select" || field.choices) {
      const narrowed = values[`${name}_options`] as string[] | undefined;
      const choices = narrowed ? field.choices?.filter((choice) => narrowed.includes(String(choice.value))) : field.choices;
      input = (
        <div className="control-input flex align-center">
          <select {...common} className={`input-with-feedback form-control ellipsis${bold}`} value={(value as string) ?? ""}
            onChange={(event) => onChange(name, event.target.value === "" ? null : event.target.value)}>
            {!required && <option value="" />}
            {choices?.map((choice) => <option key={choice.value} value={choice.value}>{choice.display_name}</option>)}
          </select>
          <div className="select-icon"><Icon name="select" size="sm" /></div>
        </div>
      );
    } else if (["Small Text", "Text", "Long Text", "Text Editor", "Code", "HTML Editor", "Markdown Editor"].includes(type)) {
      input = (
        <textarea {...common} style={{ height: type === "Small Text" ? 150 : 300 }} value={(value as string) ?? ""}
          onChange={(event) => onChange(name, event.target.value)} />
      );
    } else if (type === "Attach" || type === "Attach Image") {
      input = (
        <div className="attach-input-wrap">
          {typeof value === "string" && value && (
            <div className="attached-file flex justify-between align-center">
              <div className="ellipsis">
                <Icon name="es-line-attachment" size="sm" />
                <a href={value.replace(/^https?:\/\/[^/]+/, "")} target="_blank" rel="noopener">{value.split("/").pop()}</a>
              </div>
            </div>
          )}
          <input type="file" className="form-control" onChange={(event) => onChange(name, event.target.files?.[0] ?? null)} />
        </div>
      );
    } else {
      const html = { Date: "date", Datetime: "datetime-local", Time: "time", Int: "number", Float: "number", Currency: "number", Percent: "number" }[type] ?? (field.type === "email" ? "email" : "text");
      input = (
        <input {...common} type={html} autoComplete="off" step={html === "number" ? "any" : undefined} maxLength={field.max_length}
          className={`input-with-feedback form-control${bold}${NUMERIC.includes(type) ? " text-right" : ""}`}
          value={html === "datetime-local" ? String(value ?? "").slice(0, 16) : ((value as string | number) ?? "")}
          onChange={(event) => onChange(name, event.target.value === "" ? null : event.target.value)} />
      );
    }
  }

  return (
    <div className={`frappe-control${HORIZONTAL.includes(type) ? " input-max-width" : ""}${hasError}`} data-fieldtype={type} data-fieldname={name} title={name}>
      <div className="form-group">
        <div className="clearfix">
          <label className={`control-label${required && !locked ? " reqd" : ""}`} htmlFor={locked ? undefined : name} style={{ paddingRight: 0 }}>
            {label}
          </label>
          <span className="help">{helpIcon && description && <InfoIcon label={label} text={description} />}</span>
        </div>
        <div className="control-input-wrapper">
          {!locked && <div className="control-input">{input}</div>}
          <div className={`control-value like-disabled-input${bold}${NUMERIC.includes(type) ? " text-right" : ""}`} style={{ display: locked ? undefined : "none" }}>
            {locked && (field.related && value ? <a href={`/${field.related}/${value}`} data-doctype={field.related} data-name={String(value)}>{shown}</a> : shown)}
          </div>
          {help}
          {errors?.map((error) => <p key={error} className="help-box small text-danger">{error}</p>)}
        </div>
      </div>
    </div>
  );
}

// ---- Child table -------------------------------------------------------

export type GridRow = Values & { _key: string };
let counter = 0;
export const newKey = () => `row-${++counter}`;

type GridProps = {
  name: string;
  label: string;
  description?: string;
  columns: Record<string, FieldMeta>;
  layout?: Layout;
  rows: GridRow[];
  onChange: (rows: GridRow[]) => void;
  readOnly: boolean;
  errors?: unknown;
  required?: boolean;
};

// grid.js setup_visible_columns: in-list-view fields, 2 columns each (Small
// Text 3, Check 1) unless the field says, at most 10, the spare widened.
function gridColumns(columns: Record<string, FieldMeta>, layout?: Layout): [string, number][] {
  const names = Object.keys(columns).filter((key) => key !== "id" && key !== "display");
  const listed = layout ? Object.entries(layout.fields).filter(([key, df]) => df.in_list_view && !df.hidden && names.includes(key)).map(([key]) => key) : [];
  const chosen = listed.length ? listed : names.slice(0, 4);
  const visible: [string, number][] = [];
  let total = 1;
  for (const key of chosen) {
    const df = layout?.fields[key];
    const type = fieldtype(columns[key], df);
    const size = df?.columns ?? (type === "Small Text" ? 3 : type === "Check" ? 1 : 2);
    total += size;
    if (total > 11) break;
    visible.push([key, size]);
  }
  let passes = 0;
  while (total < 11 && passes < 12) {
    for (const entry of visible) {
      const type = fieldtype(columns[entry[0]], layout?.fields[entry[0]]);
      if (entry[1] > 1 && entry[1] < 11) {
        if (passes < 3 && ["Int", "Currency", "Float", "Check", "Percent"].includes(type)) continue;
        entry[1] += 1;
        total += 1;
      }
      if (total > 10) break;
    }
    passes += 1;
  }
  return visible;
}

export function Grid({ name, label, description, columns, layout, rows, onChange, readOnly, errors, required }: GridProps) {
  const [editing, setEditing] = useState<string | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [checked, setChecked] = useState<Set<string>>(new Set());
  const visible = gridColumns(columns, layout);
  const rowErrors = Array.isArray(errors) ? (errors as Record<string, string[]>[]) : [];
  const set = (key: string, field: string, value: unknown, extra: Values = {}) =>
    onChange(rows.map((row) => (row._key === key ? { ...row, [field]: value, ...extra } : row)));
  const allFields = Object.entries(columns).filter(([key, field]) => key !== "id" && key !== "display" && !field.read_only);

  return (
    <div className="frappe-control" data-fieldtype="Table" data-fieldname={name} title={name}>
      <div className="form-group">
        <div className="clearfix">
          <label className={`control-label${required && !readOnly ? " reqd" : ""}`} style={{ paddingRight: 0 }}>{label}</label>
          <span className="help" />
        </div>
        <div className="form-grid-container">
          <div className="form-grid">
            <div className="grid-heading-row">
              <div className="grid-row">
                <div className="data-row row">
                  <div className="row-check sortable-handle col">
                    <input type="checkbox" className="grid-row-check" checked={!!rows.length && checked.size === rows.length} disabled={readOnly}
                      onChange={(event) => setChecked(event.target.checked ? new Set(rows.map((row) => row._key)) : new Set())} aria-label="Select all rows" />
                  </div>
                  <div className="row-index sortable-handle col"><span>No.</span></div>
                  {visible.map(([key, size]) => {
                    const df = layout?.fields[key];
                    const type = fieldtype(columns[key], df);
                    const reqd = df?.reqd || columns[key].required;
                    return (
                      <div key={key} className={`col grid-static-col col-xs-${size}${NUMERIC.includes(type) ? " text-right" : ""}`} data-fieldname={key} data-fieldtype={type}>
                        <div className="field-area" style={{ display: "none" }} />
                        <div className={`static-area ellipsis${reqd ? " reqd" : ""}`}>{df?.label ?? columns[key].label}</div>
                      </div>
                    );
                  })}
                  <div className="col grid-static-col d-flex justify-content-center" style={{ cursor: "pointer" }}>
                    <a><Icon name="setting-gear" size="sm" /></a>
                  </div>
                </div>
              </div>
            </div>
            <div className="grid-body">
              <div className="rows">
                {rows.map((row, index) => (
                  <div key={row._key} className={`grid-row${editing === row._key ? " editable-row" : ""}${open === row._key ? " grid-row-open" : ""}`} data-idx={index + 1}>
                    <div className="data-row row" onClick={() => !readOnly && setEditing(row._key)}>
                      <div className="row-check sortable-handle col">
                        <input type="checkbox" className="grid-row-check" checked={checked.has(row._key)} disabled={readOnly} aria-label={`Select row ${index + 1}`}
                          onClick={(event) => event.stopPropagation()}
                          onChange={(event) => setChecked((current) => {
                            const next = new Set(current);
                            if (event.target.checked) next.add(row._key);
                            else next.delete(row._key);
                            return next;
                          })} />
                      </div>
                      <div className="row-index sortable-handle col"><span>{index + 1}</span></div>
                      {visible.map(([key, size]) => {
                        const field = columns[key];
                        const type = fieldtype(field, layout?.fields[key]);
                        const cellErrors = rowErrors[index]?.[key];
                        const active = editing === row._key && !readOnly && !field.read_only;
                        return (
                          <div key={key} className={`col grid-static-col col-xs-${size}${NUMERIC.includes(type) ? " text-right" : ""}${cellErrors ? " has-error" : ""}`}
                            data-fieldname={key} data-fieldtype={type}>
                            <div className="field-area" style={{ display: active ? "block" : "none" }}>
                              {active && (
                                <div className="frappe-control" data-fieldtype={type} data-fieldname={key}>
                                  <GridInput field={field} type={type} name={key} row={row} label={`${field.label}, row ${index + 1}`} onChange={(value, extra) => set(row._key, key, value, extra)} />
                                </div>
                              )}
                            </div>
                            <div className="static-area ellipsis" style={{ display: active ? "none" : undefined }} title={cellErrors?.join(" ")}>
                              {type === "Check" ? <input type="checkbox" disabled checked={!!row[key]} readOnly /> : formatted(type, field, row, key)}
                            </div>
                          </div>
                        );
                      })}
                      <div className="col">
                        <div className="btn-open-row" title="Edit" role="button" onClick={(event) => {
                          event.stopPropagation();
                          setOpen(open === row._key ? null : row._key);
                        }}>
                          <a><Icon name="edit" size="xs" /></a>
                        </div>
                      </div>
                    </div>
                    {open === row._key && (
                      <div className="form-in-grid">
                        <div className="grid-form-heading">
                          <div className="toolbar grid-header-toolbar">
                            <span className="panel-title">Editing Row #<span className="grid-form-row-index">{index + 1}</span></span>
                            <button type="button" className="btn btn-secondary btn-sm pull-right grid-collapse-row" onClick={() => setOpen(null)}>
                              <Icon name="collapse" size="sm" />
                            </button>
                          </div>
                        </div>
                        <div className="grid-form-body">
                          <div className="form-area">
                            <div className="form-layout">
                              <div className="form-page">
                                <div className="row form-section card-section">
                                  <div className="section-body">
                                    {[0, 1].map((half) => (
                                      <div key={half} className="form-column col-sm-6">
                                        <form onSubmit={(event) => event.preventDefault()}>
                                          {allFields.filter((_, at) => at % 2 === half).map(([key, field]) => (
                                            <Control key={key} name={key} field={field} layoutField={layout?.fields[key]} values={row} readOnly={readOnly}
                                              errors={rowErrors[index]?.[key]} onChange={(fieldName, value, extra) => set(row._key, fieldName, value, extra)} />
                                          ))}
                                        </form>
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
              {!rows.length && (
                <div className="grid-empty text-center">
                  {/* eslint-disable-next-line @next/next/no-img-element -- Frappe's empty state */}
                  <img src="/assets/frappe/images/ui-states/grid-empty-state.svg" alt="Grid Empty State" className="grid-empty-illustration" />
                  No Data
                </div>
              )}
            </div>
          </div>
        </div>
        {!readOnly && (
          <div className="small form-clickable-section grid-footer">
            <div className="flex justify-between">
              <div className="grid-buttons">
                {checked.size > 0 && (
                  <button type="button" className="btn btn-xs btn-danger grid-remove-rows" onClick={() => {
                    onChange(rows.filter((row) => !checked.has(row._key)));
                    setChecked(new Set());
                  }}>
                    Delete
                  </button>
                )}
                <button type="button" className="btn btn-xs btn-secondary grid-add-row" onClick={() => {
                  const key = newKey();
                  onChange([...rows, { _key: key }]);
                  setEditing(key);
                }}>
                  Add Row
                </button>
              </div>
            </div>
          </div>
        )}
        {description && <p className="help-box small text-muted">{description}</p>}
        {typeof errors === "string" && <p className="help-box small text-danger">{errors}</p>}
        {Array.isArray(errors) && typeof errors[0] === "string" && <p className="help-box small text-danger">{errors[0] as string}</p>}
      </div>
    </div>
  );
}

function GridInput({ field, type, name, row, label, onChange }: { field: FieldMeta; type: string; name: string; row: GridRow; label: string; onChange: (value: unknown, extra?: Values) => void }) {
  const value = row[name];
  if (field.related)
    return (
      <LinkSelect name={name} label={label} related={field.related} value={(value as number) ?? null} display={(row[`${name}_display`] as string) ?? null}
        className="input-with-feedback form-control input-sm" onChange={(id, display) => onChange(id, { [`${name}_display`]: display })} />
    );
  if (field.choices)
    return (
      <select className="input-with-feedback form-control input-sm" aria-label={label} value={(value as string) ?? ""} onChange={(event) => onChange(event.target.value || null)}>
        <option value="" />
        {field.choices.map((choice) => <option key={choice.value} value={choice.value}>{choice.display_name}</option>)}
      </select>
    );
  if (type === "Check") return <input type="checkbox" aria-label={label} checked={!!value} onChange={(event) => onChange(event.target.checked)} />;
  const html = { Date: "date", Datetime: "datetime-local", Time: "time", Int: "number", Float: "number", Currency: "number", Percent: "number" }[type] ?? "text";
  return (
    <input type={html} aria-label={label} className={`input-with-feedback form-control input-sm${NUMERIC.includes(type) ? " text-right" : ""}`}
      step={html === "number" ? "any" : undefined} value={(value as string | number) ?? ""} onChange={(event) => onChange(event.target.value === "" ? null : event.target.value)} />
  );
}
