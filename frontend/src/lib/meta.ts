"use client";

// What the server says about a record type (an OPTIONS request, answered by
// core.api.KnitMetadata), and how to show one of its values.

import { useEffect, useState } from "react";
import { api, ApiError } from "./api";

export type FieldMeta = {
  type: string;
  label: string;
  required?: boolean;
  read_only?: boolean;
  help_text?: string;
  max_length?: number;
  choices?: { value: string | number; display_name: string }[];
  related?: string;
  multiline?: boolean;
  default?: string | number | boolean;
  child?: { children?: Record<string, FieldMeta> };
};

export type Meta = {
  title: string;
  fields: Record<string, FieldMeta>;
  can_write: boolean;
  list_display: string[];
  fieldsets: { title: string; fields: string[] }[] | null;
  searchable: boolean;
  has_status: boolean;
  new_options: Record<string, string[]>;
  printable: boolean;
  list_filters: string[];
  related_lists: { title: string; route: string; field: string; columns: string[]; toggle?: string }[];
  record_type: string;
};

export type Row = Record<string, unknown> & { id: number; display: string };

export function useMeta(route: string) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Meta>(route, { method: "OPTIONS" })
      .then(setMeta)
      .catch((failure) => setError(failure instanceof ApiError && failure.status === 404 ? "This page does not exist." : "Could not load this page."));
  }, [route]);
  return { meta, error };
}

function day(value: string) {
  const [year, month, date] = value.slice(0, 10).split("-");
  return `${date}-${month}-${year}`;
}

export function shown(field: FieldMeta | undefined, row: Row, key: string): string {
  const value = row[key];
  if (value === null || value === undefined || value === "") return "";
  if (field?.related) return String(row[`${key}_display`] ?? value);
  if (field?.type === "boolean") return value ? "Yes" : "No";
  if (field?.choices) return field.choices.find((choice) => choice.value === value)?.display_name ?? String(value);
  if (field?.type === "date") return day(String(value));
  if (field?.type === "time") return String(value).slice(0, 5);
  if (field?.type === "datetime") return `${day(String(value))} ${String(value).slice(11, 16)}`;
  return String(value);
}
