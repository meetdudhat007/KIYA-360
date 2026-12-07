"use client";

// The search bar: any document by its number, part of it, or what is on it.

import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";
import { api } from "@/lib/api";

type Result = { label: string; description: string; route: string };

export function SearchBox() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [results, setResults] = useState<Result[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const listId = useId();

  useEffect(() => {
    const query = text.trim();
    if (!query) return;
    const timer = setTimeout(() => {
      api<{ results: Result[] }>(`search?q=${encodeURIComponent(query)}`)
        .then((data) => {
          setResults(data.results);
          setActive(0);
          setOpen(true);
        })
        .catch(() => undefined);
    }, 250);
    return () => clearTimeout(timer);
  }, [text]);

  function go(result: Result | undefined) {
    if (!result) return;
    setOpen(false);
    setText("");
    setResults([]);
    router.push(result.route);
  }

  return (
    <div ref={box} className="relative w-full max-w-md" onBlur={(event) => !box.current?.contains(event.relatedTarget as Node) && setOpen(false)}>
      <input
        type="search"
        role="combobox"
        aria-label="Search documents"
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={open && results[active] ? `${listId}-${active}` : undefined}
        placeholder="Search by number, name, item…"
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          if (!event.target.value.trim()) {
            setResults([]);
            setOpen(false);
          }
        }}
        onFocus={() => results.length && setOpen(true)}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") setActive((index) => Math.min(index + 1, results.length - 1));
          else if (event.key === "ArrowUp") setActive((index) => Math.max(index - 1, 0));
          else if (event.key === "Enter") go(results[active]);
          else if (event.key === "Escape") setOpen(false);
          else return;
          event.preventDefault();
        }}
        className="min-h-10 w-full rounded-md border border-line bg-surface px-3 text-sm"
      />
      {open && (
        <ul id={listId} role="listbox" className="absolute left-0 right-0 z-20 mt-1 max-h-96 overflow-auto rounded-md border border-line bg-surface shadow-lg">
          {results.length === 0 && <li className="px-3 py-3 text-sm text-muted">Nothing found.</li>}
          {results.map((result, index) => (
            <li
              key={result.route}
              id={`${listId}-${index}`}
              role="option"
              aria-selected={index === active}
              tabIndex={-1}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => go(result)}
              className="cursor-pointer border-b border-line px-3 py-2 text-sm last:border-0 aria-selected:bg-brand/10"
            >
              <span className="block font-medium">{result.label}</span>
              <span className="block text-xs text-muted">{result.description}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
