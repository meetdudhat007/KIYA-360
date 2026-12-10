"use client";

// The pieces every desk page shares, in Frappe's own markup (DEC-066):
// a dropdown, the avatar, a relative timestamp, and the page frame of
// frappe/public/js/frappe/ui/page.html with its head, sidebar and body.

import Link from "next/link";
import { createContext, useContext, useEffect, useRef, useState } from "react";
import { abbr, palette, prettyDate, userDatetime } from "@/lib/frappe";
import { Icon } from "./icon";

// Bootstrap's dropdown, opened by React: .show on the menu, closed by a
// click outside or Escape.
export function useDropdown<T extends HTMLElement = HTMLDivElement>() {
  const [open, setOpen] = useState(false);
  const ref = useRef<T>(null);
  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent | KeyboardEvent) => {
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !ref.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);
  return { open, setOpen, ref, toggle: () => setOpen((value) => !value) };
}

export function Avatar({ name, size = "avatar-small", image }: { name: string; size?: string; image?: string | null }) {
  if (image)
    return (
      <span className={`avatar ${size}`} title={name}>
        <span className="avatar-frame" style={{ backgroundImage: `url("${image}")` }} title={name} />
      </span>
    );
  const [bg, fg] = palette(name);
  const letters = size === "avatar-small" || size === "avatar-xs" ? abbr(name).slice(0, 1) : abbr(name);
  return (
    <span className={`avatar ${size}`} title={name}>
      <div className="avatar-frame standard-image" style={{ backgroundColor: `var(${bg})`, color: `var(${fg})` }} title={name}>
        {letters}
      </div>
    </span>
  );
}

// comment_when: a relative time with the full date and time on hover.
export function When({ at, mini = false }: { at: string | null | undefined; mini?: boolean }) {
  const [, tick] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => tick((n) => n + 1), 60_000);
    return () => clearInterval(timer);
  }, []);
  if (!at) return null;
  return (
    <span className={`frappe-timestamp${mini ? " mini" : ""}`} data-timestamp={at} title={userDatetime(at)}>
      {prettyDate(at, mini)}
    </span>
  );
}

export type Crumb = { label: string; href?: string };

// The navbar's breadcrumbs belong to the page being shown; a page sets them.
export const CrumbContext = createContext<(crumbs: Crumb[]) => void>(() => undefined);

export function useCrumbs(crumbs: Crumb[]) {
  const set = useContext(CrumbContext);
  const key = JSON.stringify(crumbs);
  useEffect(() => {
    set(JSON.parse(key));
  }, [key, set]);
}

export type MenuItem = { label: string; onClick?: () => void; href?: string; icon?: string; divider?: boolean };

export function MenuDropdown({ items, label, icon = "dot-horizontal", className = "menu-btn-group" }: { items: MenuItem[]; label?: React.ReactNode; icon?: string; className?: string }) {
  const { open, setOpen, ref, toggle } = useDropdown();
  if (!items.length) return null;
  return (
    <div className={`${className}${open ? " show" : ""}`} ref={ref}>
      <button type="button" className="btn btn-default icon-btn" aria-expanded={open} aria-label="Menu" onClick={toggle}>
        <span>
          <span className="menu-btn-group-label">{label ?? <Icon name={icon} />}</span>
        </span>
      </button>
      <ul className={`dropdown-menu dropdown-menu-right${open ? " show" : ""}`} role="menu">
        {items.map((item, index) =>
          item.divider ? (
            <li key={index} className="dropdown-divider" />
          ) : (
            <li key={item.label}>
              {item.href ? (
                <Link className="grey-link dropdown-item" href={item.href} onClick={() => setOpen(false)}>
                  {item.icon && <span className="menu-item-icon"><Icon name={item.icon} /></span>}
                  <span className="menu-item-label">{item.label}</span>
                </Link>
              ) : (
                <a className="grey-link dropdown-item" href="#" onClick={(event) => {
                  event.preventDefault();
                  setOpen(false);
                  item.onClick?.();
                }}>
                  {item.icon && <span className="menu-item-icon"><Icon name={item.icon} /></span>}
                  <span className="menu-item-label">{item.label}</span>
                </a>
              )}
            </li>
          ),
        )}
      </ul>
    </div>
  );
}

type PageProps = {
  route: string;
  title: React.ReactNode;
  indicator?: { label: string; colour: string } | null;
  subHeading?: React.ReactNode;
  // Custom buttons (status moves), shown left of the standard ones.
  customActions?: React.ReactNode;
  // The right-hand buttons: icons, the ⋯ menu, secondary, primary.
  actions?: React.ReactNode;
  sidebar?: React.ReactNode;
  // Frappe hides the sidebar column entirely on some pages.
  sidebarHidden?: boolean;
  pageForm?: React.ReactNode;
  mainClass?: string;
  wrapperClass?: string;
  footer?: React.ReactNode;
  children: React.ReactNode;
};

// frappe.ui.Page: page-head (title, indicator, actions) then the body, with
// the sidebar column only when the page has one.
export function Page({ route, title, indicator, subHeading, customActions, actions, sidebar, sidebarHidden, pageForm, mainClass = "", wrapperClass = "", footer, children }: PageProps) {
  return (
    <div className={`content page-container ${wrapperClass}`} id={`page-${route}`} data-page-route={route}>
      <div className="page-head flex">
        <div className="container">
          <div className="row flex align-center page-head-content justify-between">
            <div className="col-md-4 col-sm-6 col-xs-7 page-title">
              <div className="flex fill-width title-area">
                <div>
                  <div className="flex">
                    <h3 className="ellipsis title-text" title={typeof title === "string" ? title : undefined}>{title}</h3>
                    {indicator && (
                      <span className={`indicator-pill whitespace-nowrap ${indicator.colour}`}>
                        <span>{indicator.label}</span>
                      </span>
                    )}
                  </div>
                  {subHeading && <div className="ellipsis sub-heading text-muted">{subHeading}</div>}
                </div>
              </div>
            </div>
            <div className="flex col page-actions justify-content-end">
              {customActions && <div className="custom-actions hidden-xs hidden-md">{customActions}</div>}
              <div className="standard-actions flex">{actions}</div>
            </div>
          </div>
        </div>
      </div>
      <div className="container page-body">
        <div className="page-wrapper">
          <div className="page-content">
            <div className="clearfix" />
            <div className="row layout-main">
              {sidebar !== undefined && !sidebarHidden && <div className="col-lg-2 layout-side-section">{sidebar}</div>}
              <div className={`${sidebar !== undefined && !sidebarHidden ? "col" : "col-md-12"} layout-main-section-wrapper`}>
                <div className={`layout-main-section ${mainClass}`}>
                  {pageForm && <div className="page-form row">{pageForm}</div>}
                  {children}
                </div>
                {footer}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export function Alert({ message, colour = "green", onClose }: { message: string; colour?: string; onClose: () => void }) {
  useEffect(() => {
    const timer = setTimeout(onClose, 7000);
    return () => clearTimeout(timer);
  }, [onClose]);
  return (
    <div id="alert-container">
      <div className="desk-alert">
        <div className="alert-message-container">
          <div className="alert-title-container">
            <div>
              <div className={`indicator ${colour}`} />
            </div>
            <div className="alert-message">{message}</div>
          </div>
          <div className="alert-body" style={{ display: "none" }} />
        </div>
        <a className="close" role="button" aria-label="Close" onClick={onClose}>
          <Icon name="close-alt" />
        </a>
      </div>
    </div>
  );
}

// frappe.ui.Dialog / frappe.confirm: a modal with a title, body and Yes/No style buttons.
export function Dialog({ title, children, primary, onPrimary, secondary, onClose, busy }: {
  title: string; children: React.ReactNode; primary: string; onPrimary: () => void; secondary?: string; onClose: () => void; busy?: boolean;
}) {
  useEffect(() => {
    const close = (event: KeyboardEvent) => event.key === "Escape" && onClose();
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [onClose]);
  return (
    <>
      <div className="modal fade show" style={{ display: "block" }} role="dialog" aria-modal="true" aria-label={title} onClick={onClose}>
        <div className="modal-dialog" onClick={(event) => event.stopPropagation()}>
          <div className="modal-content">
            <div className="modal-header">
              <div className="fill-width flex title-section">
                <h4 className="modal-title">{title}</h4>
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-modal-close btn-link" aria-label="Close" onClick={onClose}>
                  <Icon name="close-alt" />
                </button>
              </div>
            </div>
            <div className="modal-body ui-front">{children}</div>
            <div className="modal-footer">
              <div className="standard-actions">
                {secondary && <button type="button" className="btn btn-secondary btn-sm btn-modal-secondary" onClick={onClose}>{secondary}</button>}
                <button type="button" className="btn btn-primary btn-sm btn-modal-primary" disabled={busy} onClick={onPrimary}>{primary}</button>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div className="modal-backdrop fade show" />
    </>
  );
}
