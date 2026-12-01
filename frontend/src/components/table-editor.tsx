"use client";

// A child table inside a form, such as a lead's people: one row per record,
// added and removed here, saved with the parent. Columns come from the
// server's description of the row.

import { LinkSelect } from "./link-select";
import type { FieldMeta } from "@/lib/meta";

export type TableRow = Record<string, unknown> & { _key: string };

const cell =
  "block w-full min-h-10 rounded-md border border-line bg-surface px-2 py-1.5 text-sm disabled:bg-background";

let counter = 0;
export const newKey = () => `row-${++counter}`;

type Props = {
  name: string;
  label: string;
  columns: Record<string, FieldMeta>;
  rows: TableRow[];
  onChange: (rows: TableRow[]) => void;
  disabled: boolean;
  errors?: unknown;
};

export function TableEditor({ name, label, columns, rows, onChange, disabled, errors }: Props) {
  const shownColumns = Object.entries(columns).filter(([key]) => key !== "id" && key !== "display");
  const set = (index: number, key: string, value: unknown, extra: Record<string, unknown> = {}) =>
    onChange(rows.map((row, at) => (at === index ? { ...row, [key]: value, ...extra } : row)));
  const rowErrors = Array.isArray(errors) ? (errors as Record<string, string[]>[]) : [];

  return (
    <div className="space-y-2">
      <div className="overflow-x-auto rounded-md border border-line">
        <table className="w-full min-w-[40rem] text-left text-sm">
          <caption className="sr-only">{label}</caption>
          <thead className="bg-background text-xs uppercase tracking-wide text-muted">
            <tr>
              {shownColumns.map(([key, field]) => (
                <th key={key} scope="col" className="px-2 py-2 font-medium">
                  {field.label}
                  {field.required && !field.read_only && <span className="text-danger"> *</span>}
                </th>
              ))}
              {!disabled && <th scope="col" className="w-10"><span className="sr-only">Remove</span></th>}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr>
                <td colSpan={shownColumns.length + 1} className="px-2 py-3 text-muted">No rows yet.</td>
              </tr>
            )}
            {rows.map((row, index) => (
              <tr key={row._key} className="border-t border-line align-top">
                {shownColumns.map(([key, field]) => {
                  const label = `${field.label}, row ${index + 1}`;
                  const value = row[key];
                  const fieldErrors = rowErrors[index]?.[key];
                  return (
                    <td key={key} className="px-2 py-1.5">
                      {field.read_only ? (
                        <span className="block py-2">{String(row[`${key}_display`] ?? value ?? "")}</span>
                      ) : field.related ? (
                        <LinkSelect name={`${name}-${index}-${key}`} label={label} related={field.related} disabled={disabled}
                          value={(value as number) ?? null} display={(row[`${key}_display`] as string) ?? null}
                          required={field.required} onChange={(id, text) => set(index, key, id, { [`${key}_display`]: text })} />
                      ) : field.choices ? (
                        <select aria-label={label} className={cell} disabled={disabled} value={String(value ?? "")} onChange={(event) => set(index, key, event.target.value)}>
                          {!field.required && <option value="">—</option>}
                          {field.choices.map((choice) => (
                            <option key={choice.value} value={choice.value}>{choice.display_name}</option>
                          ))}
                        </select>
                      ) : field.type === "boolean" ? (
                        <input type="checkbox" aria-label={label} disabled={disabled} checked={!!value} onChange={(event) => set(index, key, event.target.checked)} className="mt-2 size-5 accent-brand" />
                      ) : (
                        <input
                          aria-label={label}
                          className={cell}
                          disabled={disabled}
                          type={["integer", "decimal", "float"].includes(field.type) ? "number" : field.type === "email" ? "email" : "text"}
                          step="any"
                          value={String(value ?? "")}
                          aria-invalid={fieldErrors ? true : undefined}
                          onChange={(event) => set(index, key, event.target.value)}
                        />
                      )}
                      {fieldErrors?.map((error) => <p key={error} className="mt-1 text-xs text-danger">{error}</p>)}
                    </td>
                  );
                })}
                {!disabled && (
                  <td className="px-1 py-1.5">
                    <button type="button" aria-label={`Remove row ${index + 1}`} onClick={() => onChange(rows.filter((_, at) => at !== index))}
                      className="min-h-10 min-w-10 rounded-md text-muted hover:bg-background hover:text-danger">
                      ×
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!disabled && (
        <button type="button" onClick={() => onChange([...rows, { _key: newKey() }])}
          className="min-h-10 rounded-md border border-line px-3 text-sm hover:bg-background">
          Add row
        </button>
      )}
    </div>
  );
}
