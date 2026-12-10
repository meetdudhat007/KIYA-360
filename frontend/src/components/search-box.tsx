"use client";

// The navbar search (Frappe's awesomebar, ui/toolbar/awesome_bar.js): any
// document by its number, part of it, or what is on it. Results render as
// Frappe's awesomplete list: the label, and the description below it.

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Icon } from "@/components/frappe/icon";
import { api } from "@/lib/api";

type Result = { label: string; description: string; route: string };

export function SearchBox() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [results, setResults] = useState<Result[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);

  useEffect(() => {
    const query = text.trim();
    if (!query) return;
    const timer = setTimeout(() => {
      api<{ results: Result[] }>(`search?q=${encodeURIComponent(query)}`)
        .then((data) => {
          setResults(data.results);
          setActive(data.results.length ? 0 : -1);
          setOpen(true);
        })
        .catch(() => undefined);
    }, 250);
    return () => clearTimeout(timer);
  }, [text]);

  // Ctrl + G focuses the bar, as the placeholder says.
  useEffect(() => {
    const focus = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "g") {
        event.preventDefault();
        document.getElementById("navbar-search")?.focus();
      }
    };
    document.addEventListener("keydown", focus);
    return () => document.removeEventListener("keydown", focus);
  }, []);

  function go(result: Result | undefined) {
    if (!result) return;
    setOpen(false);
    setText("");
    setResults([]);
    router.push(result.route);
  }

  return (
    <div className="input-group search-bar text-muted">
      <div className="awesomplete">
        <input
          id="navbar-search"
          type="text"
          className="form-control"
          placeholder="Search or type a command (Ctrl + G)"
          aria-haspopup="true"
          autoComplete="off"
          role="combobox"
          aria-expanded={open}
          aria-owns="awesomplete_list_1"
          aria-controls="awesomplete_list_1"
          aria-activedescendant={open && active >= 0 ? `awesomplete_list_1_item_${active}` : undefined}
          value={text}
          onChange={(event) => {
            setText(event.target.value);
            if (!event.target.value.trim()) {
              setResults([]);
              setOpen(false);
            }
          }}
          onFocus={() => results.length && setOpen(true)}
          onBlur={() => setOpen(false)}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") setActive((index) => Math.min(index + 1, results.length - 1));
            else if (event.key === "ArrowUp") setActive((index) => Math.max(index - 1, 0));
            else if (event.key === "Enter") go(results[active]);
            else if (event.key === "Escape") setOpen(false);
            else return;
            event.preventDefault();
          }}
        />
        <ul role="listbox" id="awesomplete_list_1" hidden={!open || !results.length}>
          {results.map((result, index) => (
            <li key={result.route} id={`awesomplete_list_1_item_${index}`} role="option" aria-selected={index === active}
              onMouseDown={(event) => {
                event.preventDefault();
                go(result);
              }}>
              <a style={{ fontWeight: "normal" }} href={result.route} onClick={(event) => event.preventDefault()}>
                <span>{result.label}</span>
                {result.description && result.description !== result.label && (
                  <>
                    <br />
                    <span className="text-muted ellipsis">{result.description}</span>
                  </>
                )}
              </a>
            </li>
          ))}
        </ul>
        <span className="visually-hidden" role="status" aria-live="assertive" aria-relevant="additions">
          {open ? `${results.length} results found` : ""}
        </span>
      </div>
      <span className="search-icon">
        <Icon name="search" />
      </span>
    </div>
  );
}
