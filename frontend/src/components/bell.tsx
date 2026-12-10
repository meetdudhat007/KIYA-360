"use client";

// Frappe's notification dropdown (ui/notifications/notifications.js): task
// reminders and other messages for the signed-in person, checked every minute.

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Avatar, useDropdown, When } from "@/components/frappe/desk";
import { Icon } from "@/components/frappe/icon";
import { api } from "@/lib/api";
import { useSession } from "@/lib/session";

type Note = { id: number; text: string; link: string; read: boolean; at: string };

export function Bell() {
  const { user } = useSession();
  const [unread, setUnread] = useState(0);
  const [notes, setNotes] = useState<Note[]>([]);
  const { open, setOpen, ref, toggle } = useDropdown<HTMLLIElement>();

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

  async function markAllRead() {
    await api("bell", { method: "POST" });
    setUnread(0);
    setNotes((current) => current.map((note) => ({ ...note, read: true })));
  }

  return (
    <li className={`nav-item dropdown dropdown-notifications dropdown-mobile${open ? " show" : ""}`} ref={ref}>
      <button type="button" className="btn-reset nav-link notifications-icon text-muted" aria-haspopup="true" aria-expanded={open} onClick={toggle}>
        {unread ? (
          <span className="notifications-unseen" style={{ display: "inline" }}>
            <span className="sr-only">You have unseen notifications</span>
            <Icon name="es-line-notifications-unseen" />
          </span>
        ) : (
          <span className="notifications-seen" style={{ display: "inline" }}>
            <span className="sr-only">No new notifications</span>
            <Icon name="es-line-notifications" style={{ stroke: "none" }} />
          </span>
        )}
      </button>
      <div className={`dropdown-menu notifications-list dropdown-menu-right${open ? " show" : ""}`} role="menu">
        <div className="notification-list-header">
          <div className="header-items">
            <ul className="notification-item-tabs nav nav-tabs" role="tablist">
              <li className="notifications-category active" id="notifications">Notifications</li>
            </ul>
          </div>
          <div className="header-actions">
            <span className="mark-all-read pull-right" role="button" title="Mark all as read" onClick={markAllRead}>
              <Icon name="mark-as-read" />
            </span>
          </div>
        </div>
        <div className="notification-list-body">
          <div className="panel-notifications">
            {notes.length ? (
              notes.map((note) => (
                <Link key={note.id} className={`recent-item notification-item${note.read ? "" : " unread"}`} href={note.link || "/"} onClick={() => setOpen(false)}>
                  <div className="notification-body">
                    <Avatar name={user?.full_name || ""} size="avatar-medium user-avatar" />
                    <div className="message">
                      <div>{note.text}</div>
                      <div className="notification-timestamp text-muted">
                        <When at={note.at} />
                      </div>
                    </div>
                  </div>
                  <div className="mark-as-read" title="Mark as Read" />
                </Link>
              ))
            ) : (
              <div className="notification-null-state">
                <div className="text-center">
                  {/* eslint-disable-next-line @next/next/no-img-element -- Frappe's empty state */}
                  <img src="/assets/frappe/images/ui-states/notification-empty-state.svg" alt="Generic Empty State" className="null-state" />
                  <div className="title">No New notifications</div>
                  <div className="subtitle">Looks like you haven’t received any notifications.</div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </li>
  );
}
