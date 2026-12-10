"use client";

// Records that point at this one, shown as a section of its form -- a
// lead's tasks. "New" opens the other record's form with this one filled in.

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type Page } from "@/lib/api";
import { shown, useMeta, type Row } from "@/lib/meta";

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
    <div className="row form-section card-section">
      <div className="section-head">{title}</div>
      <div className="section-body">
        <div className="form-column col-sm-12">
          {rows?.length === 0 && <p className="text-muted small">None yet.</p>}
          {rows?.map((row) => (
            <div key={row.id} className="flex align-center" style={{ gap: 8, padding: "4px 0" }}>
              {toggle && (
                <input type="checkbox" checked={!!row[toggle]} onChange={() => flip(row)} aria-label={`${meta?.fields[toggle]?.label ?? toggle}: ${row.display}`} />
              )}
              <Link href={`/${route}/${row.id}`} className={toggle && row[toggle] ? "text-muted" : undefined}
                style={toggle && row[toggle] ? { textDecoration: "line-through" } : undefined}>
                {columns.map((key) => shown(meta?.fields[key], row, key)).filter(Boolean).join(" · ")}
              </Link>
            </div>
          ))}
          {meta?.can_write && (
            <Link className="btn btn-xs btn-secondary" style={{ marginTop: 8 }}
              href={`/${route}/new?${field}=${parentId}&${field}_display=${encodeURIComponent(parentDisplay)}`}>
              Add {title.replace(/s$/, "")}
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
