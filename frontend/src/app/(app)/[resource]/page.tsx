"use client";

// Any record type's list, in Frappe's list view markup (list/list_view.js,
// base_list.js): standard filters, Filter and sort buttons, the list with
// its header and count, and the 20 / 100 / 500 / 2500 paging. Columns follow
// the Frappe build's DocType (title field, in-list-view fields, then ID),
// and the CRM lists keep the KNIT sizing from crm_lists.bundle.js.

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { MenuDropdown, Page as FrappePage, useCrumbs, useDropdown, When } from "@/components/frappe/desk";
import { Icon } from "@/components/frappe/icon";
import { slug } from "@/components/frappe/workspace";
import { LinkSelect } from "@/components/link-select";
import { api, ApiError, type Page } from "@/lib/api";
import { formatCurrency, formatNumber, guessColour, userDate, userDatetime } from "@/lib/frappe";
import { useMeta, type FieldMeta, type LayoutField, type Meta, type Row } from "@/lib/meta";
import { labelOf } from "@/lib/resources";

const PAGING = [20, 100, 500, 2500];
const HTML_TYPES = ["Text Editor", "Text", "Small Text", "Long Text", "HTML Editor", "Markdown Editor", "Code"];
const NUMERIC = ["Currency", "Float", "Int", "Percent"];
// crm_lists.bundle.js column widths.
const WIDTHS: Record<string, number> = { Select: 160, Link: 190, Date: 110, Datetime: 150, Currency: 120, Float: 110, Int: 90, Check: 80 };
const FRAPPE_SORT: Record<string, string> = { creation: "created_at", modified: "updated_at", name: "id" };
const SORT_LABEL: Record<string, string> = { updated_at: "Last Updated On", id: "ID", created_at: "Created On" };

type Column = { type: "Subject" | "Status" | "Field"; field: string; label: string; fieldtype: string };

function fieldtypeOf(name: string, meta: Meta, layoutField?: LayoutField) {
  if (layoutField?.fieldtype) return layoutField.fieldtype;
  const field = meta.fields[name];
  if (!field) return "Data";
  if (field.related) return "Link";
  if (field.choices) return "Select";
  return { boolean: "Check", date: "Date", datetime: "Datetime", integer: "Int", decimal: "Float", float: "Float" }[field.type] ?? (field.multiline ? "Small Text" : "Data");
}

// list_view.js setup_columns: the subject, the in-list-view fields, cut to
// what the screen width allows (the hidden Tag column counts), then ID.
function columnsOf(meta: Meta, width: number): Column[] {
  const layout = meta.layout;
  if (!layout) {
    const names = meta.list_display.length ? meta.list_display : ["display"];
    return names.map((name, index) => ({ type: index ? "Field" : "Subject", field: name, label: meta.fields[name]?.label ?? meta.title, fieldtype: fieldtypeOf(name, meta) }));
  }
  const title = layout.title_field && meta.fields[layout.title_field] ? layout.title_field : null;
  const columns: Column[] = [
    title
      ? { type: "Subject", field: title, label: layout.fields[title]?.label ?? meta.fields[title].label, fieldtype: fieldtypeOf(title, meta, layout.fields[title]) }
      : { type: "Subject", field: "name", label: "ID", fieldtype: "Data" },
  ];
  // frappe.has_indicator: a submittable record shows Draft / Submitted / Cancelled.
  if (layout.is_submittable) columns.push({ type: "Status", field: "status", label: "Status", fieldtype: "Status" });
  const inList = Object.entries(layout.fields)
    .filter(([name, field]) => field.in_list_view && name !== title && meta.fields[name])
    .map(([name, field]): Column => ({ type: "Field", field: name, label: field.label ?? meta.fields[name].label, fieldtype: fieldtypeOf(name, meta, field) }));
  const total = width <= 1366 ? 4 : width >= 1920 ? 10 : 6;
  // One slot goes to Frappe's hidden Tag column.
  const shown = [...columns, ...inList].slice(0, total - 1);
  if (title) shown.push({ type: "Field", field: "name", label: "ID", fieldtype: "Data" });
  return shown;
}

function columnWidth(column: Column) {
  let width = WIDTHS[column.fieldtype] ?? 180;
  if (column.type === "Subject") width = 220;
  else if (column.field === "name") width = 130;
  else if (/email/.test(column.field)) width = 220;
  return Math.max(width, Math.ceil(column.label.length * 7.5) + 20);
}

function rawValue(row: Row, column: Column) {
  return column.field === "name" ? (row.code ?? row.id) : row[column.field];
}

function text(row: Row, column: Column, field?: FieldMeta): string {
  const value = rawValue(row, column);
  if (value === null || value === undefined || value === "") return "";
  if (field?.related) return String(row[`${column.field}_display`] ?? value);
  if (field?.choices) return field.choices.find((choice) => choice.value === value)?.display_name ?? String(value);
  if (column.fieldtype === "Date") return userDate(String(value));
  if (column.fieldtype === "Datetime") return userDatetime(String(value));
  if (column.fieldtype === "Currency") return formatCurrency(value);
  if (column.fieldtype === "Float" || column.fieldtype === "Percent") return formatNumber(value);
  return String(value);
}

type Filters = Record<string, { value: string; label: string }>;

function Cell({ row, column, meta, href, onFilter, selected, onSelect, style }: {
  row: Row; column: Column; meta: Meta; href: string; onFilter: (field: string, value: string, label: string) => void;
  selected: boolean; onSelect: (on: boolean) => void; style?: React.CSSProperties;
}) {
  const field = meta.fields[column.field];
  const shownText = text(row, column, field);
  const classes = ["list-row-col ellipsis", column.type === "Subject" ? "list-subject level" : "hidden-xs", NUMERIC.includes(column.fieldtype) ? "text-right" : ""].join(" ");
  if (column.type === "Subject") {
    return (
      <div className={classes} style={style}>
        <span className="level-item select-like">
          <input className="list-row-checkbox" type="checkbox" checked={selected} onChange={(event) => onSelect(event.target.checked)} aria-label={`Select ${row.display}`} />
        </span>
        <span className="level-item ellipsis" title={shownText || String(row.display)}>
          <Link className="ellipsis" href={href} title={shownText || String(row.display)}>{shownText || row.display}</Link>
        </span>
      </div>
    );
  }
  if (column.type === "Status") {
    const status = String(row.status ?? "");
    const [label, colour] = status === "Cancelled" ? ["Cancelled", "red"] : meta.layout?.status_flow?.locking.includes(status) ? ["Submitted", "blue"] : ["Draft", "red"];
    return (
      <div className="list-row-col hidden-xs ellipsis" style={style}>
        <span className={`indicator-pill ${colour} filterable no-indicator-dot ellipsis`} title={label}>
          <span className="ellipsis"> {label}</span>
        </span>
      </div>
    );
  }
  const raw = rawValue(row, column);
  const filter = (event: React.MouseEvent) => {
    event.preventDefault();
    if (raw !== null && raw !== undefined && raw !== "" && column.field !== "name") onFilter(column.field, String(raw), shownText);
  };
  let body: React.ReactNode;
  if (column.fieldtype === "Select")
    body = shownText ? (
      <span className={`filterable indicator-pill ${guessColour(shownText)} ellipsis`} onClick={filter}>
        <span className="ellipsis"> {shownText} </span>
      </span>
    ) : null;
  else if (column.fieldtype === "Check")
    body = (
      <a className="filterable ellipsis" onClick={filter}>
        <input type="checkbox" disabled className="disabled-selected" checked={!!raw} readOnly />
      </a>
    );
  else if (HTML_TYPES.includes(column.fieldtype)) body = <span className="ellipsis">{shownText}</span>;
  else if (column.field === "name") body = <a className="filterable ellipsis">{shownText}</a>;
  else body = <a className="filterable ellipsis" onClick={filter}>{shownText}</a>;
  return (
    <div className={classes} style={style}>
      <span className="ellipsis" title={`${column.label}: ${shownText}`}>{body}</span>
    </div>
  );
}

function GroupBy({ resource, field, label, filters, onPick }: { resource: string; field: string; label: string; filters: Filters; onPick: (value: string, label: string) => void }) {
  const { open, setOpen, ref, toggle } = useDropdown<HTMLLIElement>();
  const [rows, setRows] = useState<{ value: number; label: string; count: number }[] | null>(null);
  const [search, setSearch] = useState("");
  useEffect(() => {
    if (!open) return;
    const narrowed = Object.entries(filters).filter(([key]) => key !== field).map(([key, value]) => `&${key}=${encodeURIComponent(value.value)}`).join("");
    api<{ value: number; label: string; count: number }[]>(`${resource}/group-by?field=${field}${narrowed}`).then(setRows).catch(() => setRows([]));
  }, [open, resource, field, filters]);
  const applied = filters[field]?.value;
  const visible = (rows ?? []).filter((row) => row.label.toLowerCase().includes(search.toLowerCase()));
  return (
    <li className={`group-by-field list-link${open ? " show" : ""}`} ref={ref}>
      <a className="btn btn-default btn-sm list-sidebar-button" aria-haspopup="true" aria-expanded={open} href="#"
        onClick={(event) => {
          event.preventDefault();
          toggle();
        }}>
        <span className="ellipsis">{label}</span>
        <span><Icon name="select" size="xs" /></span>
      </a>
      <ul className={`dropdown-menu group-by-dropdown${applied ? " has-selected" : ""}${open ? " show" : ""}`} role="menu">
        <div className="dropdown-search">
          <input type="text" placeholder="Search" className="dropdown-search-input form-control input-xs" value={search} onChange={(event) => setSearch(event.target.value)} />
        </div>
        {rows === null && <div className="empty-state group-by-loading">Loading...</div>}
        {rows !== null && !visible.length && <div className="empty-state group-by-empty">No filters found</div>}
        {visible.map((row) => (
          <li key={row.value} className={`group-by-item${String(row.value) === applied ? " selected" : ""}`}>
            <a className="dropdown-item" href="#" onClick={(event) => {
              event.preventDefault();
              setOpen(false);
              onPick(String(row.value), row.label);
            }}>
              {String(row.value) === applied && <span className="applied"> <Icon name="tick" size="xs" /> </span>}
              <span className="group-by-value ellipsis">{row.label}</span>
              <span className="group-by-count">{row.count}</span>
            </a>
          </li>
        ))}
      </ul>
    </li>
  );
}

function SortSelector({ options, sortBy, order, onChange }: { options: { field: string; label: string }[]; sortBy: string; order: "asc" | "desc"; onChange: (field: string, order: "asc" | "desc") => void }) {
  const { open, setOpen, ref, toggle } = useDropdown();
  return (
    <div className="sort-selector" ref={ref}>
      <div className="btn-group">
        <button className="btn btn-default btn-sm btn-order" data-value={order} title={order === "desc" ? "descending" : "ascending"}
          onClick={() => onChange(sortBy, order === "desc" ? "asc" : "desc")}>
          <span className="sort-order">
            <Icon name={order === "desc" ? "sort-descending" : "sort-ascending"} />
          </span>
        </button>
        <button type="button" className={`btn btn-default btn-sm sort-selector-button${open ? " show" : ""}`} onClick={toggle}>
          <span className="dropdown-text">{options.find((option) => option.field === sortBy)?.label ?? sortBy}</span>
          <ul className={`dropdown-menu dropdown-menu-right${open ? " show" : ""}`}>
            {options.map((option) => (
              <li key={option.field}>
                <a className="dropdown-item option" onClick={(event) => {
                  event.stopPropagation();
                  setOpen(false);
                  onChange(option.field, order);
                }}>
                  {option.label}
                </a>
              </li>
            ))}
          </ul>
        </button>
      </div>
    </div>
  );
}

// The Filter button's popover: field equals value, as many as wanted.
function FilterButton({ meta, filters, choices, onApply, onClear }: { meta: Meta; filters: Filters; choices: { field: string; label: string }[]; onApply: (field: string, value: string, label: string) => void; onClear: () => void }) {
  const { open, setOpen, ref, toggle } = useDropdown();
  const [field, setField] = useState(choices[0]?.field ?? "");
  const [value, setValue] = useState<{ value: string; label: string }>({ value: "", label: "" });
  const count = Object.keys(filters).length;
  const target = meta.fields[field];
  return (
    <div className="filter-selector" ref={ref}>
      <div className="btn-group">
        <button className={`btn btn-default btn-sm filter-button${count ? " btn-primary-light" : ""}`} onClick={toggle}>
          <span className="filter-icon"><Icon name="es-line-filter" /></span>
          <span className="button-label hidden-xs">{count ? `${count} filter${count > 1 ? "s" : ""}` : "Filter"}</span>
        </button>
        {!!count && (
          <button className="btn btn-default btn-sm filter-x-button" title="Clear all filters" onClick={onClear}>
            <span className="filter-icon"><Icon name="es-small-close" /></span>
          </button>
        )}
      </div>
      {open && (
        <div className="popover fade bs-popover-bottom show filter-popover" role="tooltip" style={{ position: "absolute", top: "100%", zIndex: 1030 }}>
          <div className="popover-body popover-content">
            <div className="filter-area">
              <div className="filter-edit-area">
                <div className="filter-box">
                  <div className="list_filter row">
                    <div className="fieldname-select-area col-sm-4 ui-front form-group">
                      <select className="form-control form-control-sm" value={field} onChange={(event) => {
                        setField(event.target.value);
                        setValue({ value: "", label: "" });
                      }}>
                        {choices.map((choice) => <option key={choice.field} value={choice.field}>{choice.label}</option>)}
                      </select>
                    </div>
                    <div className="col-sm-3 form-group">
                      <select className="condition form-control form-control-sm" disabled><option>Equals</option></select>
                    </div>
                    <div className="col-sm-5 col-xs-12">
                      <div className="filter-field">
                        {target?.related ? (
                          <LinkSelect key={field} name={`filter-${field}`} label={target.label} related={target.related} value={null} display={null}
                            className="input-with-feedback form-control form-control-sm"
                            onChange={(id, label) => setValue({ value: id ? String(id) : "", label })} />
                        ) : target?.choices ? (
                          <select className="form-control form-control-sm" value={value.value}
                            onChange={(event) => setValue({ value: event.target.value, label: event.target.selectedOptions[0]?.text ?? "" })}>
                            <option value="" />
                            {target.choices.map((choice) => <option key={choice.value} value={choice.value}>{choice.display_name}</option>)}
                          </select>
                        ) : (
                          <input className="form-control form-control-sm" value={value.value} onChange={(event) => setValue({ value: event.target.value, label: event.target.value })} />
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              <hr className="divider" />
              <div className="filter-action-buttons">
                <div className="text-muted add-filter" />
                <div>
                  <button className="btn btn-secondary btn-xs clear-filters" onClick={() => {
                    onClear();
                    setOpen(false);
                  }}>
                    Clear Filters
                  </button>
                  <button className="btn btn-primary btn-xs apply-filters" disabled={!value.value} onClick={() => {
                    onApply(field, value.value, value.label);
                    setValue({ value: "", label: "" });
                    setOpen(false);
                  }}>
                    Apply Filters
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function RecordList() {
  const { resource } = useParams<{ resource: string }>();
  const { meta, error: metaError } = useMeta(resource);
  const [rows, setRows] = useState<Row[] | null>(null);
  const [count, setCount] = useState(0);
  const [pageLength, setPageLength] = useState(20);
  const [loaded, setLoaded] = useState(1);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState<Filters>({});
  const [idFilter, setIdFilter] = useState("");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ field: string; order: "asc" | "desc" } | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [width, setWidth] = useState(1440);

  useEffect(() => {
    const measure = () => setWidth(window.innerWidth);
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => setQuery(idFilter.trim()), 300);
    return () => clearTimeout(timer);
  }, [idFilter]);

  const sortBy = sort ?? (meta ? { field: FRAPPE_SORT[meta.layout?.sort_field ?? "creation"] ?? meta.layout?.sort_field ?? "created_at", order: (meta.layout?.sort_order?.toLowerCase() ?? "desc") as "asc" | "desc" } : null);

  const load = useCallback(() => {
    if (!sortBy) return;
    const narrowed = Object.entries(filters).map(([key, value]) => `&${key}=${encodeURIComponent(value.value)}`).join("");
    const ordering = `${sortBy.order === "desc" ? "-" : ""}${sortBy.field}`;
    api<Page<Row>>(`${resource}?page=1&page_size=${pageLength * loaded}&ordering=${ordering}${query ? `&search=${encodeURIComponent(query)}` : ""}${narrowed}`)
      .then((page) => {
        setRows(page.results);
        setCount(page.count);
        setError("");
      })
      .catch((failure) => setError(failure instanceof ApiError ? failure.message : "Could not load the list."));
  }, [resource, pageLength, loaded, query, filters, sortBy?.field, sortBy?.order]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(load, [load]);

  const doctype = meta?.layout?.doctype ?? labelOf(resource) ?? meta?.title ?? "";
  const moduleName = meta?.layout?.module;
  useCrumbs(moduleName ? [{ label: moduleName, href: `/workspace/${slug(moduleName)}` }] : []);
  const crm = moduleName === "CRM";
  const columns = useMemo(() => (meta ? columnsOf(meta, width) : []), [meta, width]);

  const addFilter = (field: string, value: string, label: string) => {
    setFilters((current) => ({ ...current, [field]: { value, label } }));
    setLoaded(1);
  };
  const dropFilter = (field: string) => {
    setFilters((current) => {
      const next = { ...current };
      delete next[field];
      return next;
    });
    setLoaded(1);
  };

  if (metaError) return <div className="container page-body"><div className="msgprint">{metaError}</div></div>;
  if (!meta || !sortBy) return null;

  // Standard filters: ID, then the DocType's in-standard-filter fields.
  const standard = Object.entries(meta.layout?.fields ?? {})
    .filter(([name, field]) => field.in_standard_filter && meta.fields[name])
    .map(([name, field]) => ({ name, label: field.label ?? meta.fields[name].label, field: meta.fields[name] }));
  if (!meta.layout) standard.push(...meta.list_filters.filter((name) => meta.fields[name]).map((name) => ({ name, label: meta.fields[name].label, field: meta.fields[name] })));
  const sortOptions = [
    { field: "updated_at", label: SORT_LABEL.updated_at },
    ...(meta.layout?.title_field && meta.fields[meta.layout.title_field] ? [{ field: meta.layout.title_field, label: meta.layout.fields[meta.layout.title_field]?.label ?? meta.layout.title_field }] : []),
    { field: "id", label: SORT_LABEL.id },
    { field: "created_at", label: SORT_LABEL.created_at },
    ...Object.entries(meta.layout?.fields ?? {})
      .filter(([name, field]) => (field.bold || field.in_list_view || field.reqd) && meta.fields[name] && !meta.fields[name].child && !["Small Text", "Text", "Table"].includes(field.fieldtype))
      .map(([name, field]) => ({ field: name, label: field.label ?? name })),
  ].filter((option, index, all) => all.findIndex((other) => other.field === option.field) === index);
  const filterChoices = Object.entries(meta.fields)
    .filter(([, field]) => !field.child && !field.read_only)
    .map(([name, field]) => ({ field: name, label: meta.layout?.fields[name]?.label ?? field.label }));
  const sidebarFields = [
    ...(meta.fields.assigned_to?.related ? [{ field: "assigned_to", label: "Assigned To" }] : []),
    { field: "created_by", label: "Created By" },
  ];
  const sized = (column: Column): React.CSSProperties | undefined => (crm && width >= 768 ? { flex: `${column.type === "Subject" ? 1 : 0} 0 ${columnWidth(column)}px` } : undefined);
  const allSelected = !!rows?.length && rows.every((row) => selected.has(row.id));

  async function deleteSelected() {
    if (!window.confirm(`Delete ${selected.size} items permanently?`)) return;
    for (const id of selected) {
      try {
        await api(`${resource}/${id}`, { method: "DELETE" });
      } catch (failure) {
        setError(failure instanceof ApiError ? failure.message : "Could not delete.");
      }
    }
    setSelected(new Set());
    load();
  }

  const actions = (
    <>
      {selected.size > 0 && meta.can_write ? (
        <MenuDropdown className="actions-btn-group" label={<span className="hidden-xs actions-btn-group-label">Actions</span>}
          items={[{ label: "Delete", onClick: deleteSelected }]} />
      ) : (
        <>
          <MenuDropdown icon={crm ? "setting-gear" : "dot-horizontal"} items={[{ label: "Reload", onClick: load }]} />
          {meta.can_write && (
            <Link className="btn btn-primary btn-sm primary-action" href={`/${resource}/new`}>
              <Icon name="add" size="xs" /> <span className="hidden-xs"> Add {doctype} </span>
            </Link>
          )}
        </>
      )}
    </>
  );

  const sidebar = (
    <div className="list-sidebar overlay-sidebar hidden-xs hidden-sm">
      <ul className="list-unstyled sidebar-menu">
        <div className="sidebar-section filter-section">
          <li className="sidebar-label">Filter By</li>
          <div className="list-group-by">
            <div className="list-group-by-fields">
              {sidebarFields.map((entry) => (
                <GroupBy key={entry.field} resource={resource} field={entry.field} label={entry.label} filters={filters}
                  onPick={(value, label) => (filters[entry.field]?.value === value ? dropFilter(entry.field) : addFilter(entry.field, value, label))} />
              ))}
            </div>
          </div>
        </div>
      </ul>
    </div>
  );

  const pageForm = (
    <>
      <div className="standard-filter-section flex">
        <div className="form-group frappe-control input-max-width col-md-2" data-fieldtype="Data" data-fieldname="name" title="ID">
          <input type="text" autoComplete="off" className="input-with-feedback form-control input-xs" placeholder="ID" value={idFilter}
            onChange={(event) => {
              setIdFilter(event.target.value);
              setLoaded(1);
            }} />
        </div>
        {standard.map(({ name, label, field }) => (
          <div key={name} className="form-group frappe-control input-max-width col-md-2" data-fieldtype={field.related ? "Link" : field.choices ? "Select" : "Data"} data-fieldname={name} title={label}>
            {field.related ? (
              <LinkSelect name={`filter-${name}`} label={label} placeholder={label} related={field.related} value={null} display={null}
                className="input-with-feedback form-control input-xs"
                onChange={(id, display) => (id ? addFilter(name, String(id), display) : dropFilter(name))} />
            ) : field.choices ? (
              <div className="control-input flex align-center">
                <select className={`input-with-feedback form-control ellipsis input-xs${filters[name] ? "" : " placeholder"}`} value={filters[name]?.value ?? ""}
                  onChange={(event) => (event.target.value ? addFilter(name, event.target.value, event.target.selectedOptions[0].text) : dropFilter(name))}>
                  <option value="">{label}</option>
                  {field.choices.map((choice) => <option key={choice.value} value={choice.value}>{choice.display_name}</option>)}
                </select>
                <div className="select-icon"><Icon name="select" size="sm" /></div>
              </div>
            ) : (
              <input type="text" className="input-with-feedback form-control input-xs" placeholder={label} value={filters[name]?.value ?? ""}
                onChange={(event) => (event.target.value ? addFilter(name, event.target.value, event.target.value) : dropFilter(name))} />
            )}
          </div>
        ))}
      </div>
      <div className="filter-section flex">
        <FilterButton meta={meta} filters={filters} choices={filterChoices} onApply={addFilter} onClear={() => {
          setFilters({});
          setLoaded(1);
        }} />
        <SortSelector options={sortOptions} sortBy={sortBy.field} order={sortBy.order} onChange={(field, order) => setSort({ field, order })} />
      </div>
    </>
  );

  return (
    <FrappePage route={`List/${doctype}/List`} title={doctype} actions={actions} sidebar={sidebar} sidebarHidden={resource === "leads"}
      mainClass="frappe-card" pageForm={pageForm} wrapperClass={crm ? `knit-crm-list${resource === "leads" ? " knit-no-sidebar" : ""}` : ""}>
      <div className="frappe-list">
        {error && <div className="form-message red"><div>{error}</div></div>}
        {rows && rows.length > 0 && (
          <div className="result">
            <header className="level list-row-head text-muted">
              <div className="level-left list-header-subject">
                {columns.map((column) => (
                  <div key={column.field} style={sized(column)}
                    className={["list-row-col ellipsis", column.type === "Subject" ? "list-subject level" : "hidden-xs", NUMERIC.includes(column.fieldtype) ? "text-right" : ""].join(" ")}>
                    {column.type === "Subject" ? (
                      <>
                        <input className="level-item list-check-all" type="checkbox" title="Select All" checked={allSelected}
                          onChange={(event) => setSelected(event.target.checked ? new Set(rows.map((row) => row.id)) : new Set())} />
                        <span className="level-item" data-sort-by={column.field} title={`Click to sort by ${column.label}`}>{column.label}</span>
                      </>
                    ) : (
                      <span data-sort-by={column.field} title={`Click to sort by ${column.label}`}>{column.label}</span>
                    )}
                  </div>
                ))}
              </div>
              <div className="level-right">
                <span className="list-count"><span>{`${rows.length} of ${count}`}</span></span>
              </div>
            </header>
            {rows.map((row) => (
              <div key={row.id} className="list-row-container" tabIndex={1}>
                <div className="level list-row">
                  <div className="level-left ellipsis">
                    {columns.map((column) => (
                      <Cell key={column.field} style={sized(column)} row={row} column={column} meta={meta} href={`/${resource}/${row.id}`} onFilter={addFilter}
                        selected={selected.has(row.id)} onSelect={(on) => setSelected((current) => {
                          const next = new Set(current);
                          if (on) next.add(row.id);
                          else next.delete(row.id);
                          return next;
                        })} />
                    ))}
                  </div>
                  <div className="level-right text-muted ellipsis">
                    <div className="level-item list-row-activity hidden-xs">
                      <span className="modified"><When at={String(row.updated_at ?? row.created_at ?? "")} mini /></span>
                    </div>
                  </div>
                </div>
                <div className="list-row-border" />
              </div>
            ))}
          </div>
        )}
        {rows && rows.length === 0 && (
          <div className="no-result text-muted flex justify-center align-center">
            <div className="msg-box no-border">
              <div>
                {/* eslint-disable-next-line @next/next/no-img-element -- Frappe's empty state */}
                <img src="/assets/frappe/images/ui-states/list-empty-state.svg" alt="Generic Empty State" className="null-state" />
              </div>
              <p>
                {Object.keys(filters).length || query
                  ? `No ${doctype} found with matching filters. Clear filters to see all ${doctype}.`
                  : (meta.layout?.description ?? `You haven't created a ${doctype} yet`)}
              </p>
              {meta.can_write && (
                <p>
                  <Link className="btn btn-default btn-sm btn-new-doc hidden-xs" href={`/${resource}/new`}>
                    {Object.keys(filters).length || query ? `Create a new ${doctype}` : `Create your first ${doctype}`}
                  </Link>
                </p>
              )}
            </div>
          </div>
        )}
        {rows && rows.length > 0 && (
          <div className="list-paging-area level">
            <div className="level-left">
              <div className="btn-group">
                {PAGING.map((value) => (
                  <button key={value} type="button" className={`btn btn-default btn-sm btn-paging${value === pageLength ? " btn-info" : ""}`} data-value={value}
                    onClick={() => {
                      setPageLength(value);
                      setLoaded(1);
                    }}>
                    {value}
                  </button>
                ))}
              </div>
            </div>
            <div className="level-right">
              {rows.length < count && (
                <button className="btn btn-default btn-more btn-sm" onClick={() => setLoaded(loaded + 1)}>Load More</button>
              )}
            </div>
          </div>
        )}
      </div>
    </FrappePage>
  );
}
