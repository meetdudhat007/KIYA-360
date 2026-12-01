"use client";

// The bell: task reminders and other messages for the signed-in person,
// checked every minute.

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

type Note = { id: number; text: string; link: string; read: boolean; at: string };

export function Bell() {
  const [unread, setUnread] = useState(0);
  const [notes, setNotes] = useState<Note[]>([]);
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  const load = useCallback(
    () => api<{ unread: number; results: Note[] }>("bell").then((data) => {
      setUnread(data.unread);
      setNotes(data.results);
    }).catch(() => undefined),
    [],
  );

  useEffect(() => {
    load();
    const timer = setInterval(load, 60_000);
    return () => clearInterval(timer);
  }, [load]);

  async function toggle() {
    setOpen(!open);
    if (!open && unread) {
      await api("bell", { method: "POST" });
      setUnread(0);
    }
  }

  return (
    <div ref={box} className="relative" onBlur={(event) => !box.current?.contains(event.relatedTarget as Node) && setOpen(false)}>
      <button type="button" onClick={toggle} aria-expanded={open} aria-label={unread ? `Notifications, ${unread} new` : "Notifications"}
        className="relative flex min-h-10 min-w-10 items-center justify-center rounded-md hover:bg-background">
        <svg aria-hidden="true" viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2">
          <path d="M18 8a6 6 0 1 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0" />
        </svg>
        {unread > 0 && <span className="absolute right-1 top-1 min-w-4 rounded-full bg-danger px-1 text-center text-[10px] font-bold text-white">{unread}</span>}
      </button>
      {open && (
        <div className="absolute right-0 z-20 mt-1 w-80 rounded-md border border-line bg-surface shadow-lg">
          <p className="border-b border-line px-3 py-2 text-sm font-semibold">Notifications</p>
          {notes.length === 0 && <p className="px-3 py-3 text-sm text-muted">Nothing yet.</p>}
          <ul className="max-h-80 overflow-auto">
            {notes.map((note) => (
              <li key={note.id} className="border-b border-line last:border-0">
                <Link href={note.link || "/"} onClick={() => setOpen(false)} className={`block px-3 py-2 text-sm hover:bg-background ${note.read ? "text-muted" : ""}`}>
                  {note.text}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
