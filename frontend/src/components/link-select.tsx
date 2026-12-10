"use client";

// A link field: type to search the target record type, pick one. The chosen
// id travels in a hidden input named after the field, so the form posts it.

import { useEffect, useId, useRef, useState } from "react";
import { api, type Page } from "@/lib/api";
import type { Row } from "@/lib/meta";

type Props = {
  name: string;
  label?: string;
  onChange?: (id: number | null, text: string) => void;
  related: string;
  value: number | null;
  display: string | null;
  disabled?: boolean;
  required?: boolean;
  invalid?: boolean;
  describedBy?: string;
};

export function LinkSelect({ name, label, onChange, related, value, display, disabled, required, invalid, describedBy }: Props) {
  const [chosen, setChosen] = useState<{ id: number | null; text: string }>({ id: value, text: display ?? "" });
  const [query, setQuery] = useState(display ?? "");
  const [options, setOptions] = useState<Row[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const listId = useId();
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const timer = setTimeout(() => {
      api<Page<Row>>(`${related}?page_size=10&search=${encodeURIComponent(query === chosen.text ? "" : query)}`)
        .then((page) => {
          setOptions(page.results);
          setActive(0);
        })
        .catch(() => setOptions([]));
    }, 200);
    return () => clearTimeout(timer);
  }, [open, query, related, chosen.text]);

  function pick(row: Row | null) {
    setChosen(row ? { id: row.id, text: row.display } : { id: null, text: "" });
    setQuery(row ? row.display : "");
    setOpen(false);
    onChange?.(row ? row.id : null, row ? row.display : "");
  }

  function onKey(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setOpen(true);
      setActive((index) => Math.min(index + 1, options.length - 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive((index) => Math.max(index - 1, 0));
    } else if (event.key === "Enter" && open && options[active]) {
      event.preventDefault();
      pick(options[active]);
    } else if (event.key === "Escape") {
      setOpen(false);
      setQuery(chosen.text);
    }
  }

  return (
    <div
      ref={box}
      className="relative"
      onBlur={(event) => {
        if (!box.current?.contains(event.relatedTarget as Node)) {
          setOpen(false);
          if (!query.trim()) pick(null);
          else setQuery(chosen.text);
        }
      }}
    >
      {!onChange && <input type="hidden" name={name} value={chosen.id ?? ""} />}
      <input
        id={label ? undefined : name}
        aria-label={label}
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={open && options[active] ? `${listId}-${active}` : undefined}
        aria-invalid={invalid || undefined}
        aria-describedby={describedBy}
        aria-required={required || undefined}
        autoComplete="off"
        disabled={disabled}
        value={query}
        placeholder="Type to search"
        onChange={(event) => {
          setQuery(event.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={onKey}
        className="block w-full min-h-10 rounded-md border border-line bg-surface px-3 py-2 text-sm placeholder:text-muted disabled:bg-background aria-invalid:border-danger"
      />
      {open && (
        <ul id={listId} role="listbox" className="absolute z-10 mt-1 max-h-60 w-full overflow-auto rounded-md border border-line bg-surface py-1 shadow-lg">
          {!required && chosen.id !== null && (
            <li role="option" aria-selected={false} tabIndex={-1} className="cursor-pointer px-3 py-2 text-sm text-muted hover:bg-background" onMouseDown={(event) => event.preventDefault()} onClick={() => pick(null)}>
              Clear
            </li>
          )}
          {options.length === 0 && <li className="px-3 py-2 text-sm text-muted">No matches</li>}
          {options.map((row, index) => (
            <li
              key={row.id}
              id={`${listId}-${index}`}
              role="option"
              aria-selected={index === active}
              tabIndex={-1}
              className="cursor-pointer px-3 py-2 text-sm aria-selected:bg-brand/10 hover:bg-background"
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => pick(row)}
            >
              {row.display}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
