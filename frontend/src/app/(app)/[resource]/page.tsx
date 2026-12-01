"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { LinkSelect } from "@/components/link-select";
import { ButtonLink, Notice, PageHeader } from "@/components/ui";
import { api, ApiError, type Page } from "@/lib/api";
import { shown, useMeta, type Row } from "@/lib/meta";
import { labelOf } from "@/lib/resources";

// Any record type's list: columns, search and paging come from the server.
export default function RecordList() {
  const { resource } = useParams<{ resource: string }>();
  const { meta, error: metaError } = useMeta(resource);
  const [rows, setRows] = useState<Page<Row> | null>(null);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [filters, setFilters] = useState<Record<string, string>>({});

  useEffect(() => {
    const timer = setTimeout(() => setQuery(search.trim()), 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    const narrowed = Object.entries(filters).filter(([, value]) => value).map(([key, value]) => `&${key}=${encodeURIComponent(value)}`).join("");
    api<Page<Row>>(`${resource}?page=${page}${query ? `&search=${encodeURIComponent(query)}` : ""}${narrowed}`)
      .then(setRows)
      .catch((failure) => setError(failure instanceof ApiError ? failure.message : "Could not load the list."));
  }, [resource, page, query, filters]);

  const filterBy = (key: string, value: string) => {
    setFilters((current) => ({ ...current, [key]: value }));
    setPage(1);
  };

  const title = labelOf(resource) ?? meta?.title ?? "";
  if (metaError) return <Notice>{metaError}</Notice>;
  if (!meta) return <p className="text-muted" role="status">Loading…</p>;
  const columns = meta.list_display.length ? meta.list_display : ["display"];

  return (
    <>
      <PageHeader title={title}>
        {meta.can_write && <ButtonLink href={`/${resource}/new`}>New</ButtonLink>}
      </PageHeader>
      <div className="mb-4 flex flex-wrap items-end gap-3">
      {meta.searchable && (
        <div className="w-full max-w-sm">
          <label htmlFor="search" className="sr-only">Search {title}</label>
          <input
            id="search"
            type="search"
            value={search}
            placeholder={`Search ${title.toLowerCase()}`}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
            className="block w-full min-h-10 rounded-md border border-line bg-surface px-3 py-2 text-sm placeholder:text-muted"
          />
        </div>
      )}
      {meta.list_filters.map((key) => {
        const field = meta.fields[key];
        if (!field) return null;
        return (
          <div key={key} className="w-48">
            <label htmlFor={`filter-${key}`} className="mb-1 block text-xs font-medium text-muted">{field.label}</label>
            {field.related ? (
              <LinkSelect name={`filter-${key}`} label={field.label} related={field.related} value={null} display={null}
                onChange={(id) => filterBy(key, id ? String(id) : "")} />
            ) : (
              <select id={`filter-${key}`} value={filters[key] ?? ""} onChange={(event) => filterBy(key, event.target.value)}
                className="block w-full min-h-10 rounded-md border border-line bg-surface px-2 text-sm">
                <option value="">All</option>
                {field.choices?.map((choice) => <option key={choice.value} value={choice.value}>{choice.display_name}</option>)}
              </select>
            )}
          </div>
        );
      })}
      </div>
      {error && <Notice>{error}</Notice>}
      {!rows && !error && <p className="text-muted" role="status">Loading…</p>}
      {rows?.count === 0 && <p className="text-muted">{query || Object.values(filters).some(Boolean) ? "Nothing matches." : `No ${title.toLowerCase()} yet.`}</p>}
      {!!rows?.count && (
        <>
          <div className="overflow-x-auto rounded-lg border border-line bg-surface">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-line text-xs uppercase tracking-wide text-muted">
                <tr>
                  {columns.map((key) => (
                    <th key={key} scope="col" className="whitespace-nowrap px-4 py-3 font-medium">
                      {meta.fields[key]?.label ?? title}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.results.map((row) => (
                  <tr key={row.id} className="border-b border-line last:border-0 hover:bg-background">
                    {columns.map((key, index) => (
                      <td key={key} className="px-4 py-3">
                        {index === 0 ? (
                          <Link href={`/${resource}/${row.id}`} className="font-medium text-brand hover:underline">
                            {shown(meta.fields[key], row, key) || row.display}
                          </Link>
                        ) : (
                          shown(meta.fields[key], row, key)
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <nav aria-label="Pages" className="mt-3 flex items-center justify-between text-sm text-muted">
            <span>{rows.count} in all</span>
            <span className="flex gap-2">
              <button type="button" disabled={!rows.previous} onClick={() => setPage(page - 1)} className="min-h-10 rounded-md border border-line px-3 disabled:opacity-50">
                Previous
              </button>
              <button type="button" disabled={!rows.next} onClick={() => setPage(page + 1)} className="min-h-10 rounded-md border border-line px-3 disabled:opacity-50">
                Next
              </button>
            </span>
          </nav>
        </>
      )}
    </>
  );
}
