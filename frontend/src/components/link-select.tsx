"use client";

// A link field in Frappe's markup (form/controls/link.js): an awesomplete
// input with clear and open buttons. Type to search the target record type,
// pick one. The chosen id travels in a hidden input named after the field,
// so the form posts it.

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { Icon } from "@/components/frappe/icon";
import { api, type Page } from "@/lib/api";
import type { Row } from "@/lib/meta";

type Props = {
  name: string;
  label?: string;
  placeholder?: string;
  onChange?: (id: number | null, text: string) => void;
  related: string;
  value: number | null;
  display: string | null;
  disabled?: boolean;
  required?: boolean;
  invalid?: boolean;
  describedBy?: string;
  className?: string;
};

export function LinkSelect({ name, label, placeholder, onChange, related, value, display, disabled, required, invalid, describedBy, className = "input-with-feedback form-control" }: Props) {
  const [chosen, setChosen] = useState<{ id: number | null; text: string }>({ id: value, text: display ?? "" });
  const [query, setQuery] = useState(display ?? "");
  const [options, setOptions] = useState<Row[]>([]);
  const [open, setOpen] = useState(false);
  const [focused, setFocused] = useState(false);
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
      className="link-field ui-front"
      style={{ position: "relative" }}
      onBlur={(event) => {
        if (!box.current?.contains(event.relatedTarget as Node)) {
          setOpen(false);
          setFocused(false);
          if (!query.trim()) {
            if (chosen.id !== null) pick(null);
          } else setQuery(chosen.text);
        }
      }}
    >
      {!onChange && <input type="hidden" name={name} value={chosen.id ?? ""} />}
      <div className="awesomplete">
        <input
          type="text"
          className={className}
          id={label ? undefined : name}
          aria-label={label}
          role="combobox"
          aria-expanded={open}
          aria-owns={listId}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={open && options[active] ? `${listId}-${active}` : undefined}
          aria-invalid={invalid || undefined}
          aria-describedby={describedBy}
          aria-required={required || undefined}
          autoComplete="off"
          disabled={disabled}
          value={query}
          placeholder={placeholder}
          data-fieldtype="Link"
          data-fieldname={name}
          onChange={(event) => {
            setQuery(event.target.value);
            setOpen(true);
          }}
          onFocus={() => {
            setFocused(true);
            setOpen(true);
          }}
          onKeyDown={onKey}
        />
        <ul role="listbox" id={listId} hidden={!open || !options.length}>
          {options.map((row, index) => (
            <div key={row.id} id={`${listId}-${index}`} role="option" aria-selected={index === active}
              onMouseDown={(event) => event.preventDefault()} onClick={() => pick(row)}>
              <p title={row.display}>
                <strong>{row.display}</strong>
              </p>
            </div>
          ))}
        </ul>
      </div>
      {!disabled && focused && chosen.id !== null && (
        <span className="link-btn" style={{ display: "inline-block" }}>
          <a className="btn-clear" style={{ display: "inline-block" }} title="Clear Link" role="button" tabIndex={-1}
            onMouseDown={(event) => event.preventDefault()} onClick={() => pick(null)}>
            <Icon name="close" size="xs" className="es-icon" />
          </a>
          <Link className="btn-open" tabIndex={-1} style={{ display: "inline-block" }} title="Open Link" href={`/${related}/${chosen.id}`}>
            <Icon name="arrow-right" size="xs" />
          </Link>
        </span>
      )}
    </div>
  );
}
