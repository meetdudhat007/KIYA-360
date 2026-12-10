"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Avatar, CrumbContext, type Crumb, useDropdown } from "@/components/frappe/desk";
import { Icon } from "@/components/frappe/icon";
import { Bell } from "@/components/bell";
import { SearchBox } from "@/components/search-box";
import { useSession } from "@/lib/session";

const LOGO = "/assets/knit360_core/images/knit360-logo.svg";

// Frappe's navbar (frappe/public/js/frappe/ui/toolbar/navbar.html) as the
// Frappe build had it: logo, breadcrumbs, search, notifications, Help with
// "Frappe Support" hidden, and the user menu.
function Navbar({ crumbs }: { crumbs: Crumb[] }) {
  const { user, signOut } = useSession();
  const router = useRouter();
  const { open: helpOpen, setOpen: setHelpOpen, ref: helpRef, toggle: toggleHelp } = useDropdown<HTMLLIElement>();
  const { open: menuOpen, setOpen: setMenuOpen, ref: menuRef, toggle: toggleMenu } = useDropdown<HTMLLIElement>();
  const [about, setAbout] = useState(false);

  const toggleFullWidth = () => {
    const full = !document.body.classList.contains("full-width");
    document.body.classList.toggle("full-width", full);
    localStorage.setItem("container_fullwidth", String(full));
  };

  return (
    <div className="sticky-top">
      <header className="navbar navbar-expand" role="navigation">
        <div className="container">
          <Link className="navbar-brand navbar-home" href="/">
            {/* eslint-disable-next-line @next/next/no-img-element -- Frappe's own markup */}
            <img className="app-logo" src={LOGO} alt="App Logo" />
          </Link>
          <ul className="nav navbar-nav d-none d-sm-flex" id="navbar-breadcrumbs">
            {crumbs.map((crumb, index) => (
              <li key={index} className={crumb.href ? undefined : "disabled"}>
                {crumb.href ? <Link href={crumb.href}>{crumb.label}</Link> : <a href="#" onClick={(event) => event.preventDefault()}>{crumb.label}</a>}
              </li>
            ))}
          </ul>
          <div className="collapse navbar-collapse justify-content-end">
            <form className="form-inline fill-width justify-content-end" role="search" onSubmit={(event) => event.preventDefault()}>
              <SearchBox />
            </form>
            <ul className="navbar-nav">
              <Bell />
              <li className="vertical-bar d-none d-sm-block" />
              <li className={`nav-item dropdown dropdown-help dropdown-mobile d-none d-lg-block${helpOpen ? " show" : ""}`} ref={helpRef}>
                <button type="button" className="btn-reset nav-link" aria-label="Help Dropdown" aria-expanded={helpOpen} onClick={toggleHelp}>
                  <span>
                    Help <Icon name="es-line-down" size="xs" />
                  </span>
                </button>
                <div className={`dropdown-menu dropdown-menu-right${helpOpen ? " show" : ""}`} id="toolbar-help" role="menu">
                  <button type="button" className="btn-reset dropdown-item" onClick={() => {
                    setHelpOpen(false);
                    setAbout(true);
                  }}>
                    About
                  </button>
                </div>
              </li>
              <li className={`nav-item dropdown dropdown-navbar-user dropdown-mobile${menuOpen ? " show" : ""}`} ref={menuRef}>
                <button type="button" className="btn-reset nav-link" aria-label="User Menu" aria-expanded={menuOpen} onClick={toggleMenu}>
                  <Avatar name={user?.full_name || user?.email || ""} size="avatar-medium" />
                </button>
                <div className={`dropdown-menu dropdown-menu-right${menuOpen ? " show" : ""}`} id="toolbar-user" role="menu">
                  <button type="button" className="btn-reset dropdown-item" onClick={() => window.location.reload()}>Reload</button>
                  <button type="button" className="btn-reset dropdown-item" onClick={() => {
                    setMenuOpen(false);
                    toggleFullWidth();
                  }}>
                    Toggle Full Width
                  </button>
                  <div className="dropdown-divider" />
                  <button type="button" className="btn-reset dropdown-item" onClick={async () => {
                    await signOut();
                    router.replace("/login");
                  }}>
                    Log out
                  </button>
                </div>
              </li>
            </ul>
          </div>
        </div>
      </header>
      {about && (
        <>
          <div className="modal fade show" style={{ display: "block" }} role="dialog" aria-modal="true" aria-labelledby="about-title" onClick={() => setAbout(false)}>
            <div className="modal-dialog" onClick={(event) => event.stopPropagation()}>
              <div className="modal-content">
                <div className="modal-header">
                  <div className="fill-width flex title-section">
                    <h4 className="modal-title" id="about-title">KNIT 360</h4>
                  </div>
                  <div className="modal-actions">
                    <button type="button" className="btn btn-modal-close btn-link" aria-label="Close" onClick={() => setAbout(false)}>
                      <Icon name="close-alt" />
                    </button>
                  </div>
                </div>
                <div className="modal-body">
                  <p>KNIT 360 — unified CRM and ERP platform.</p>
                </div>
              </div>
            </div>
          </div>
          <div className="modal-backdrop fade show" />
        </>
      )}
    </div>
  );
}

export default function Shell({ children }: { children: React.ReactNode }) {
  const { user, loading } = useSession();
  const router = useRouter();
  const pathname = usePathname();
  const [crumbs, setCrumbs] = useState<Crumb[]>([]);
  const setCrumbsStable = useCallback((next: Crumb[]) => setCrumbs(next), []);

  useEffect(() => {
    if (!loading && !user) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
  }, [loading, user, pathname, router]);

  useEffect(() => {
    document.body.classList.toggle("full-width", localStorage.getItem("container_fullwidth") === "true");
    document.body.setAttribute("data-route", pathname.slice(1) || "Workspaces");
  }, [pathname]);

  if (!user) {
    return (
      <div className="centered splash">
        {/* eslint-disable-next-line @next/next/no-img-element -- Frappe's splash */}
        <img src={LOGO} alt="" style={{ maxWidth: 100, maxHeight: 100 }} />
      </div>
    );
  }

  return (
    <CrumbContext value={setCrumbsStable}>
      <div className="main-section">
        <header>
          <Navbar crumbs={crumbs} />
        </header>
        <div id="body">{children}</div>
        <footer />
      </div>
    </CrumbContext>
  );
}
