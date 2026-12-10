"use client";

// Any report, in Frappe's query report layout (views/reports/query_report.js):
// the filters in the page form, then Frappe's own DataTable. The title,
// filters, columns and rows come from /api/reports/<name> (core.reports).

import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Page, useCrumbs } from "@/components/frappe/desk";
import { LinkSelect } from "@/components/link-select";
import { api, ApiError } from "@/lib/api";
import { formatNumber } from "@/lib/frappe";

type Report = {
  title: string;
  filters?: { key: string; label: string; related?: string; type?: string }[];
  columns: { key: string; label: string; align?: "right"; money?: boolean }[];
  rows: Record<string, string>[];
  totals?: Record<string, string>;
};

function Table({ report }: { report: Report }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!box.current) return;
    let live = true;
    const node = box.current;
    import("frappe-datatable").then(({ default: DataTable }) => {
      if (!live) return;
      node.innerHTML = "";
      const shown = (column: Report["columns"][number], value: string | undefined) =>
        column.money ? (value === "" || value === undefined ? "" : formatNumber(value)) : (value ?? "");
      new DataTable(node, {
        columns: report.columns.map((column) => ({
          id: column.key,
          name: column.label,
          align: column.align ?? "left",
          editable: false,
          width: 150,
          format: (value: string) => String(value ?? ""),
        })),
        data: [
          ...report.rows.map((row) => report.columns.map((column) => shown(column, row[column.key]))),
          ...(report.totals ? [report.columns.map((column) => shown(column, report.totals![column.key]))] : []),
        ],
        inlineFilters: true,
        layout: "fixed",
        cellHeight: 33,
        serialNoColumn: true,
        checkboxColumn: false,
        noDataMessage: "Nothing to show",
      });
    });
    return () => {
      live = false;
    };
  }, [report]);
  return <div className="report-wrapper" ref={box} />;
}

export default function ReportPage() {
  const { name } = useParams<{ name: string }>();
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");
  useCrumbs([]);

  useEffect(() => {
    const query = Object.entries(filters).filter(([, value]) => value).map(([key, value]) => `${key}=${encodeURIComponent(value)}`).join("&");
    api<Report>(`reports/${name}${query ? `?${query}` : ""}`)
      .then(setReport)
      .catch((failure) => setError(failure instanceof ApiError ? failure.message : "Could not load the report."));
  }, [name, filters]);

  if (error) return <div className="container page-body"><div className="form-message red"><div>{error}</div></div></div>;
  if (!report) return null;

  const pageForm = report.filters?.map((filter) => (
    <div key={filter.key} className="form-group frappe-control input-max-width col-md-2" data-fieldtype={filter.related ? "Link" : "Data"} data-fieldname={filter.key} title={filter.label}>
      {filter.related ? (
        <LinkSelect name={`filter-${filter.key}`} label={filter.label} placeholder={filter.label} related={filter.related} value={null} display={null}
          className="input-with-feedback form-control input-xs"
          onChange={(id) => setFilters((current) => ({ ...current, [filter.key]: id ? String(id) : "" }))} />
      ) : (
        <input type={filter.type ?? "text"} className="input-with-feedback form-control input-xs" placeholder={filter.label} aria-label={filter.label}
          value={filters[filter.key] ?? ""} onChange={(event) => setFilters((current) => ({ ...current, [filter.key]: event.target.value }))} />
      )}
    </div>
  ));

  return (
    <>
      {/* eslint-disable-next-line @next/next/no-css-tags -- Frappe's compiled stylesheets (DEC-066) */}
      <link rel="stylesheet" href="/assets/frappe/css/report.bundle.css" precedence="frappe-page" />
      <Page route={`query-report/${report.title}`} title={report.title} pageForm={pageForm?.length ? pageForm : undefined}>
        <Table report={report} />
        <div className="report-footer text-muted">
          <div className="col-md-12">
            <span className="text-muted">For comparison, use &gt;5, &lt;10 or =324. For ranges, use 5:10 (for values between 5 &amp; 10).</span>
          </div>
        </div>
      </Page>
    </>
  );
}
