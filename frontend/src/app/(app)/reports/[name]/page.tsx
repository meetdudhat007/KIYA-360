"use client";

// Any report: its title, filters, columns and rows come from
// /api/reports/<name> (core.reports).

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { LinkSelect } from "@/components/link-select";
import { Notice, PageHeader } from "@/components/ui";
import { api, ApiError } from "@/lib/api";

type Report = {
  title: string;
  filters?: { key: string; label: string; related?: string; type?: string }[];
  columns: { key: string; label: string; align?: "right"; money?: boolean }[];
  rows: Record<string, string>[];
  totals?: Record<string, string>;
};

const money = (value: string) =>
  value === "" || value === undefined ? "" : Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export default function ReportPage() {
  const { name } = useParams<{ name: string }>();
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const query = Object.entries(filters).filter(([, value]) => value).map(([key, value]) => `${key}=${encodeURIComponent(value)}`).join("&");
    api<Report>(`reports/${name}${query ? `?${query}` : ""}`)
      .then(setReport)
      .catch((failure) => setError(failure instanceof ApiError ? failure.message : "Could not load the report."));
  }, [name, filters]);

  if (error) return <Notice>{error}</Notice>;
  if (!report) return <p className="text-muted" role="status">Loading…</p>;

  return (
    <>
      <PageHeader title={report.title} />
      {!!report.filters?.length && (
        <div className="mb-4 flex flex-wrap gap-3">
          {report.filters.map((filter) => (
            <div key={filter.key} className="w-56">
              <label htmlFor={`filter-${filter.key}`} className="mb-1 block text-xs font-medium text-muted">{filter.label}</label>
              {filter.related ? (
                <LinkSelect name={`filter-${filter.key}`} label={filter.label} related={filter.related} value={null} display={null}
                  onChange={(id) => setFilters((current) => ({ ...current, [filter.key]: id ? String(id) : "" }))} />
              ) : (
                <input id={`filter-${filter.key}`} type={filter.type ?? "text"} value={filters[filter.key] ?? ""}
                  onChange={(event) => setFilters((current) => ({ ...current, [filter.key]: event.target.value }))}
                  className="block w-full min-h-10 rounded-md border border-line bg-surface px-2 text-sm" />
              )}
            </div>
          ))}
        </div>
      )}
      {report.rows.length === 0 ? (
        <p className="text-muted">Nothing to show.</p>
      ) : (
        <div className="overflow-x-auto rounded-lg border border-line bg-surface">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-line text-xs uppercase tracking-wide text-muted">
              <tr>
                {report.columns.map((column) => (
                  <th key={column.key} scope="col" className={`whitespace-nowrap px-4 py-3 font-medium ${column.align === "right" ? "text-right" : ""}`}>{column.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {report.rows.map((row, index) => (
                <tr key={index} className="border-b border-line last:border-0">
                  {report.columns.map((column) => (
                    <td key={column.key} className={`px-4 py-2 ${column.align === "right" ? "text-right tabular-nums" : ""}`}>
                      {column.money ? money(row[column.key]) : row[column.key]}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
            {report.totals && (
              <tfoot className="border-t border-line font-semibold">
                <tr>
                  {report.columns.map((column) => (
                    <td key={column.key} className={`px-4 py-2 ${column.align === "right" ? "text-right tabular-nums" : ""}`}>
                      {column.money ? money(report.totals![column.key] ?? "") : report.totals![column.key]}
                    </td>
                  ))}
                </tr>
              </tfoot>
            )}
          </table>
        </div>
      )}
    </>
  );
}
