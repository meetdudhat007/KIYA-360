"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { useSession } from "@/lib/session";

const LOGO = "/assets/knit360_core/images/knit360-logo.svg";

// Frappe's login page (frappe/www/login.html and its login.js), as the
// Frappe build served it: status shows on the Login button, a failed
// sign-in turns the fields red. Only email-and-password sign-in exists here.
function SignInForm() {
  const router = useRouter();
  const next = useSearchParams().get("next");
  const { refresh } = useSession();
  const [status, setStatus] = useState("Login");
  const [invalid, setInvalid] = useState(false);
  const [shake, setShake] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const email = (form.elements.namedItem("login_email") as HTMLInputElement).value.trim();
    const password = (form.elements.namedItem("login_password") as HTMLInputElement).value;
    if (!email || !password) {
      setStatus("Both login and password required");
      setInvalid(true);
      return;
    }
    setStatus("Verifying...");
    try {
      await api("auth/login", { method: "POST", body: { email, password } });
      setStatus("Success");
      await refresh();
      // Only ever go back to a page of this app, never to another site.
      router.replace(next?.startsWith("/") && !next.startsWith("//") ? next : "/");
    } catch (failure) {
      const message =
        failure instanceof ApiError
          ? failure.status === 429
            ? "Too many requests. Please try again later."
            : failure.status >= 500
              ? "Something went wrong."
              : "Invalid Login. Try again."
          : "Oops! Something went wrong.";
      setShake(true);
      setTimeout(() => setShake(false), 500);
      setStatus(message);
      setInvalid(true);
      (form.elements.namedItem("login_password") as HTMLInputElement).focus();
    }
  }

  return (
    <div className={`login-content page-card${shake ? " invalid-login" : ""}`}>
      <form className="form-signin form-login" role="form" onSubmit={submit} noValidate>
        <div className={`page-card-body${invalid ? " invalid" : ""}`}>
          <div className="form-group">
            <label className="form-label sr-only" htmlFor="login_email">Email</label>
            <div className="email-field">
              <input type="text" id="login_email" name="login_email" className="form-control" placeholder="jane@example.com"
                required autoFocus autoComplete="username" />
              <svg className="field-icon email-icon" width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                <use className="es-lock" href="#es-line-email" />
              </svg>
            </div>
          </div>
          <div className="form-group">
            <label className="form-label sr-only" htmlFor="login_password">Password</label>
            <div className="password-field">
              <input type={showPassword ? "text" : "password"} id="login_password" name="login_password" className="form-control"
                placeholder="•••••" autoComplete="current-password" required />
              <svg className="field-icon password-icon" width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg">
                <use className="es-lock" href="#es-line-lock" />
              </svg>
              <span className="toggle-password text-muted" role="button" tabIndex={0}
                onClick={() => setShowPassword(!showPassword)}
                onKeyDown={(event) => event.key === "Enter" && setShowPassword(!showPassword)}>
                {showPassword ? "Hide" : "Show"}
              </span>
            </div>
          </div>
        </div>
        <div className="page-card-actions">
          <button className="btn btn-sm btn-primary btn-block btn-login" type="submit">{status}</button>
        </div>
      </form>
    </div>
  );
}

export default function LoginPage() {
  useEffect(() => {
    document.body.setAttribute("frappe-session-status", "logged-out");
    document.body.setAttribute("data-path", "login");
    return () => {
      document.body.removeAttribute("frappe-session-status");
      document.body.removeAttribute("data-path");
    };
  }, []);

  return (
    <>
      <nav className="navbar navbar-light navbar-expand-lg">
        <div className="container">
          <Link className="navbar-brand" href="/">KNIT 360</Link>
        </div>
      </nav>
      <div id="page-login" data-path="login">
        <div className="page-content-wrapper">
          <div className="page-breadcrumbs" />
          <main className="container my-4">
            <div className="page-header-wrapper">
              <div className="page-header" />
            </div>
            <div className="page_content">
              <div>
                <section className="for-login">
                  <div className="page-card-head">
                    {/* eslint-disable-next-line @next/next/no-img-element -- Frappe's own markup */}
                    <img className="app-logo" src={LOGO} alt="" />
                    <h4>Login to KNIT 360</h4>
                  </div>
                  <Suspense>
                    <SignInForm />
                  </Suspense>
                </section>
              </div>
            </div>
            <div className="page-footer" />
          </main>
        </div>
      </div>
      <footer className="web-footer">
        <div className="container">
          <div className="footer-info">
            <div className="row">
              <div className="footer-col-left col-sm-6 col-12" />
              <div className="footer-col-right col-sm-6 col-12 footer-powered">KNIT 360</div>
            </div>
          </div>
        </div>
      </footer>
    </>
  );
}
