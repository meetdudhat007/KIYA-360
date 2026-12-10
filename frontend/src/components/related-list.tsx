"use client";

// Records that point at this one, shown inside its form -- a lead's tasks.
// "New" opens the other record's form with this one already filled in.

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Page } from "@/lib/api";
import { shown, useMeta, type Row } from "@/lib/meta";
import { ButtonLink, Panel } from "./ui";

type Props = {
  title: string;
  route: string;
  field: string;
  columns: string[];
  toggle?: string;
  parentId: string;
  parentDisplay: string;
};

export function RelatedList({ title, route, field, columns, toggle, parentId, parentDisplay }: Props) {
  const { meta } = useMeta(route);
  const [rows, setRows] = useState<Row[] | null>(null);

  useEffect(() => {
    api<Page<Row>>(`${route}?${field}=${parentId}&page_size=100`).then((page) => setRows(page.results)).catch(() => setRows([]));
  }, [route, field, parentId]);

  async function flip(row: Row) {
    if (!toggle) return;
    const saved = await api<Row>(`${route}/${row.id}`, { method: "PATCH", body: { [toggle]: !row[toggle] } });
    setRows((current) => current?.map((item) => (item.id === row.id ? { ...item, ...saved } : item)) ?? null);
  }

  return (
    <Panel title={title}>
      {meta?.can_write && (
        <div className="mb-3">
          <ButtonLink variant="secondary" href={`/${route}/new?${field}=${parentId}&${field}_display=${encodeURIComponent(parentDisplay)}`}>
            New
          </ButtonLink>
        </div>
      )}
      {rows?.length === 0 && <p className="text-sm text-muted">None yet.</p>}
      <ul className="divide-y divide-line">
        {rows?.map((row) => (
          <li key={row.id} className="flex items-start gap-3 py-2 text-sm">
            {toggle && (
              <input type="checkbox" checked={!!row[toggle]} onChange={() => flip(row)} aria-label={`${meta?.fields[toggle]?.label ?? toggle}: ${row.display}`}
                className="mt-0.5 size-5 accent-brand" />
            )}
            <Link href={`/${route}/${row.id}`} className={`flex-1 hover:underline ${toggle && row[toggle] ? "text-muted line-through" : ""}`}>
              {columns.map((key) => shown(meta?.fields[key], row, key)).filter(Boolean).join(" · ")}
            </Link>
          </li>
        ))}
      </ul>
    </Panel>
  );
}
