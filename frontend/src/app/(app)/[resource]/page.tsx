"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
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

  useEffect(() => {
    const timer = setTimeout(() => setQuery(search.trim()), 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    api<Page<Row>>(`${resource}?page=${page}${query ? `&search=${encodeURIComponent(query)}` : ""}`)
      .then(setRows)
      .catch((failure) => setError(failure instanceof ApiError ? failure.message : "Could not load the list."));
  }, [resource, page, query]);

  const title = labelOf(resource) ?? meta?.title ?? "";
  if (metaError) return <Notice>{metaError}</Notice>;
  if (!meta) return <p className="text-muted" role="status">Loading…</p>;
  const columns = meta.list_display.length ? meta.list_display : ["display"];

  return (
    <>
      <PageHeader title={title}>
        {meta.can_write && <ButtonLink href={`/${resource}/new`}>New</ButtonLink>}
      </PageHeader>
      {meta.searchable && (
        <div className="mb-4 max-w-sm">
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
      {error && <Notice>{error}</Notice>}
      {!rows && !error && <p className="text-muted" role="status">Loading…</p>}
      {rows?.count === 0 && <p className="text-muted">{query ? "Nothing matches that search." : `No ${title.toLowerCase()} yet.`}</p>}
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
